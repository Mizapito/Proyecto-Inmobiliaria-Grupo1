"""API-03 Personas externas.

  - Inquilinos de renta tradicional (RF-06): ficha como persona natural o empresa.
  - Administradores externos de renta temporal (RF-14): registrar, consultar,
    actualizar y eliminar.

Los dos funcionan igual, por eso comparten el código. Cada registro pertenece
a un propietario (RNF-01):
  - el PROPIETARIO registra los suyos;
  - el ADMIN y el CONTADOR indican para qué propietario lo registran
    (el contador solo para los propietarios que tiene asignados, CR-04).

«Eliminar» no borra la fila: la marca como inactiva, porque sus contratos
anteriores deben conservarse (RF-05). Solo el administrador del sistema o el
propietario pueden eliminar.
"""
from flask import Blueprint, abort, jsonify, request
from flask_login import current_user, login_required
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from ..servicios.bitacora import registrar
from ..servicios.extensiones import db
from ..servicios.permisos import (dueno_que_atiende, filtro_propietarios_visibles,
                                  puede_atender_propietario)
from ..servicios.personas_externas import (COLUMNAS_PERSONA, actualizar_persona, leer_persona,
                                 obtener_o_crear_persona)
from ..servicios.validar import a_json, entero

bp = Blueprint("externos", __name__)

# Solo atiende /inquilinos y /administradores-externos
TIPO = "/<any(inquilinos, 'administradores-externos'):tipo>"

# ruta de la API -> (tabla, columna id, módulo para la bitácora, texto para mensajes)
TIPOS = {
    "inquilinos": ("inquilino", "id_inquilino", "INQUILINOS", "inquilino"),
    "administradores-externos": ("administrador_externo", "id_admin_externo",
                                 "ADMIN_EXTERNOS", "administrador externo"),
}


def _tipo(tipo):
    if tipo not in TIPOS:
        abort(404)
    return TIPOS[tipo]


def _sql_lista(tabla, columna_id):
    return f"""
        SELECT x.{columna_id} AS id, x.id_propietario, x.activo, x.id_persona, {COLUMNAS_PERSONA},
               TRIM(pp.nombres || ' ' || COALESCE(pp.apellidos, '')) AS propietario
        FROM {tabla} x
        JOIN persona p ON p.id_persona = x.id_persona
        JOIN usuario_sistema u ON u.id_usuario = x.id_propietario
        JOIN persona pp ON pp.id_persona = u.id_persona
    """


def _buscar(tipo, id_registro):
    tabla, columna_id, _, _ = _tipo(tipo)
    fila = db.session.execute(
        text(_sql_lista(tabla, columna_id) + f" WHERE x.{columna_id} = :id"), {"id": id_registro}
    ).mappings().first()
    if fila is None:
        abort(404)
    if not puede_atender_propietario(fila["id_propietario"]):
        abort(403)  # RNF-01: no se ven los de otro propietario
    return fila


def _tiene_propietarios():
    condicion, params = filtro_propietarios_visibles("u.id_usuario")
    return db.session.execute(
        text(f"SELECT 1 FROM usuario_sistema u WHERE u.rol = 'PROPIETARIO' AND {condicion} LIMIT 1"),
        params).first() is not None


@bp.get("/propietarios")
@login_required
def propietarios_visibles():
    """Propietarios que el usuario puede atender (para los formularios)."""
    condicion, params = filtro_propietarios_visibles("u.id_usuario")
    filas = db.session.execute(
        text(f"""SELECT u.id_usuario AS id,
                        TRIM(p.nombres || ' ' || COALESCE(p.apellidos, '')) AS nombre
                 FROM usuario_sistema u JOIN persona p ON p.id_persona = u.id_persona
                 WHERE u.rol = 'PROPIETARIO' AND u.activo AND {condicion}
                 ORDER BY p.apellidos, p.nombres"""), params
    ).mappings().all()
    return jsonify([dict(f) for f in filas])


@bp.get(TIPO)
@login_required
def listar(tipo):
    tabla, columna_id, _, _ = _tipo(tipo)
    condicion, params = filtro_propietarios_visibles("x.id_propietario")
    solo_activos = "" if request.args.get("todos") == "1" else " AND x.activo"
    filas = db.session.execute(
        text(_sql_lista(tabla, columna_id) + f" WHERE {condicion}{solo_activos} "
             "ORDER BY p.apellidos NULLS FIRST, p.nombres"), params
    ).mappings().all()
    return jsonify([a_json(f) for f in filas])


@bp.get(TIPO + "/<int:id_registro>")
@login_required
def ver(tipo, id_registro):
    return jsonify(a_json(_buscar(tipo, id_registro)))


@bp.post(TIPO)
@login_required
def crear(tipo):
    tabla, columna_id, modulo, nombre = _tipo(tipo)
    d = request.get_json(silent=True) or {}
    if current_user.rol == "PROPIETARIO":
        id_propietario = current_user.id
    else:
        if current_user.rol == "CONTADOR" and not _tiene_propietarios():
            abort(400, description="Todavía no tiene propietarios asignados, por eso no puede "
                                   "registrar. Pida al administrador del sistema que le asigne "
                                   "uno en Usuarios > Propietarios")
        if d.get("id_inmueble") and not d.get("id_propietario"):
            # Viene de la pantalla Contratos: el dueño sale del inmueble elegido
            id_propietario = dueno_que_atiende(entero(d, "id_inmueble"))
        else:
            id_propietario = entero(d, "id_propietario")
    if not puede_atender_propietario(id_propietario):
        abort(403)
    datos = leer_persona(d)
    try:
        id_persona = obtener_o_crear_persona(datos)
        # Si ya existía pero estaba eliminado (inactivo), se vuelve a activar con los datos nuevos
        id_nuevo = db.session.execute(
            text(f"""UPDATE {tabla} SET activo = TRUE
                     WHERE id_propietario = :p AND id_persona = :per AND NOT activo
                     RETURNING {columna_id}"""),
            {"p": id_propietario, "per": id_persona},
        ).scalar()
        if id_nuevo is not None:
            actualizar_persona(id_persona, datos)
        else:
            id_nuevo = db.session.execute(
                text(f"""INSERT INTO {tabla} (id_propietario, id_persona)
                         VALUES (:p, :per) RETURNING {columna_id}"""),
                {"p": id_propietario, "per": id_persona},
            ).scalar_one()
        registrar(modulo, "CREAR", tabla, id_nuevo)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error=f"Ya hay un {nombre} con ese número de documento para este propietario. "
                             "Búsquelo en la lista", campo="identificacion"), 409
    return jsonify(id=id_nuevo), 201


@bp.put(TIPO + "/<int:id_registro>")
@login_required
def actualizar(tipo, id_registro):
    tabla, _, modulo, nombre = _tipo(tipo)
    fila = _buscar(tipo, id_registro)
    datos = leer_persona(request.get_json(silent=True) or {})
    try:
        actualizar_persona(fila["id_persona"], datos)
        registrar(modulo, "ACTUALIZAR", tabla, id_registro)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="Ese número de documento ya es de otra persona registrada",
                       campo="identificacion"), 409
    return jsonify(mensaje=f"Datos del {nombre} actualizados")


@bp.delete(TIPO + "/<int:id_registro>")
@login_required
def eliminar(tipo, id_registro):
    tabla, columna_id, modulo, nombre = _tipo(tipo)
    if current_user.rol not in ("ADMIN", "PROPIETARIO"):
        abort(403)
    _buscar(tipo, id_registro)
    db.session.execute(text(f"UPDATE {tabla} SET activo = FALSE WHERE {columna_id} = :id"),
                       {"id": id_registro})
    registrar(modulo, "ELIMINAR", tabla, id_registro, "desactivado (se conservan sus contratos)")
    db.session.commit()
    return jsonify(mensaje=f"{nombre.capitalize()} eliminado. Sus contratos anteriores se conservan")

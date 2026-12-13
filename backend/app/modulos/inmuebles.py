"""API-02 Inmuebles: portafolio, modalidad con historial y copropietarios
(RF-04, RF-05, RNF-01, RNF-04, RNF-11, CR-05)."""
from datetime import date

from flask import Blueprint, abort, jsonify, request
from flask_login import current_user, login_required
from sqlalchemy import text

from ..servicios.bitacora import registrar
from ..servicios.extensiones import db
from ..servicios.permisos import (filtro_inmuebles_visibles, puede_editar_inmueble,
                        puede_ver_inmueble, requiere_rol)
from ..servicios.validar import decimal, entero, error_campo, opcion, texto

bp = Blueprint("inmuebles", __name__)

MODALIDADES = ("TRADICIONAL", "TEMPORAL")

SQL_INMUEBLE = """
    SELECT i.id_inmueble AS id, i.nombre, i.ubicacion, i.metros_cuadrados,
           i.caracteristicas_infra, i.precio, i.anio_adquisicion, i.es_amoblado,
           i.modalidad_actual, i.activo, i.id_propietario AS registrado_por,
           COALESCE((SELECT string_agg(p.nombres || ' ' || COALESCE(p.apellidos, ''), ', '
                                       ORDER BY p.apellidos)
                     FROM inmueble_propietario ip
                     JOIN usuario_sistema u ON u.id_usuario = ip.id_propietario
                     JOIN persona p ON p.id_persona = u.id_persona
                     WHERE ip.id_inmueble = i.id_inmueble), '') AS propietarios
    FROM inmueble i
"""


def _a_json(fila):
    d = dict(fila)
    # Los NUMERIC llegan como Decimal: se envían como texto para no perder precisión (RNF-04)
    d["metros_cuadrados"] = str(d["metros_cuadrados"])
    d["precio"] = str(d["precio"])
    return d


def _leer_datos(d):
    return {
        "nombre": texto(d, "nombre", maximo=150),
        "ubicacion": texto(d, "ubicacion"),
        "m2": decimal(d, "metros_cuadrados", mayor_que=0),
        "infra": texto(d, "caracteristicas_infra", obligatorio=False, maximo=2000),
        "precio": decimal(d, "precio", minimo=0),
        "anio": entero(d, "anio_adquisicion", minimo=1900, maximo=date.today().year),
        "amoblado": bool(d.get("es_amoblado", False)),
    }


@bp.get("/inmuebles")
@login_required
def listar():
    condicion, params = filtro_inmuebles_visibles()
    filas = db.session.execute(
        text(SQL_INMUEBLE + f" WHERE {condicion} ORDER BY i.nombre"), params
    ).mappings().all()
    return jsonify([_a_json(f) for f in filas])


@bp.get("/inmuebles/<int:id_inmueble>")
@login_required
def ver(id_inmueble):
    fila = db.session.execute(text(SQL_INMUEBLE + " WHERE i.id_inmueble = :id"),
                              {"id": id_inmueble}).mappings().first()
    if fila is None:
        abort(404)
    if not puede_ver_inmueble(id_inmueble):
        abort(403)  # RNF-01: cero accesos cruzados, aunque se escriba la URL a mano
    return jsonify(_a_json(fila))


@bp.post("/inmuebles")
@requiere_rol("ADMIN", "PROPIETARIO")
def crear():
    d = request.get_json(silent=True) or {}
    datos = _leer_datos(d)
    modalidad = opcion(d, "modalidad_actual", MODALIDADES)
    if current_user.rol == "PROPIETARIO":
        dueno = current_user.id
    else:  # el administrador indica para qué propietario lo registra
        dueno = entero(d, "id_propietario")
        rol = db.session.execute(text("SELECT rol FROM usuario_sistema WHERE id_usuario = :id"),
                                 {"id": dueno}).scalar()
        if rol != "PROPIETARIO":
            error_campo("id_propietario", "Elija al propietario del inmueble")

    id_inmueble = db.session.execute(
        text("""INSERT INTO inmueble (id_propietario, nombre, ubicacion, metros_cuadrados,
                    caracteristicas_infra, precio, anio_adquisicion, es_amoblado, modalidad_actual)
                VALUES (:dueno, :nombre, :ubicacion, :m2, :infra, :precio, :anio, :amoblado, :mod)
                RETURNING id_inmueble"""),
        dict(datos, dueno=dueno, mod=modalidad),
    ).scalar_one()
    db.session.execute(
        text("INSERT INTO inmueble_propietario (id_inmueble, id_propietario) VALUES (:i, :p)"),
        {"i": id_inmueble, "p": dueno},
    )
    db.session.execute(
        text("""INSERT INTO historial_modalidad (id_inmueble, modalidad, fecha_inicio, observacion)
                VALUES (:i, :m, CURRENT_DATE, 'Modalidad inicial')"""),
        {"i": id_inmueble, "m": modalidad},
    )
    registrar("INMUEBLES", "CREAR", "inmueble", id_inmueble)
    db.session.commit()
    return jsonify(id=id_inmueble), 201


@bp.put("/inmuebles/<int:id_inmueble>")
@login_required
def actualizar(id_inmueble):
    if not puede_ver_inmueble(id_inmueble) or not puede_editar_inmueble(id_inmueble):
        abort(403)
    datos = _leer_datos(request.get_json(silent=True) or {})
    resultado = db.session.execute(
        text("""UPDATE inmueble SET nombre = :nombre, ubicacion = :ubicacion,
                    metros_cuadrados = :m2, caracteristicas_infra = :infra, precio = :precio,
                    anio_adquisicion = :anio, es_amoblado = :amoblado
                WHERE id_inmueble = :id"""),
        dict(datos, id=id_inmueble),
    )
    if resultado.rowcount == 0:
        abort(404)
    registrar("INMUEBLES", "ACTUALIZAR", "inmueble", id_inmueble)
    db.session.commit()
    return jsonify(mensaje="Inmueble actualizado")


@bp.put("/inmuebles/<int:id_inmueble>/modalidad")
@login_required
def cambiar_modalidad(id_inmueble):
    """RF-05: cierra la modalidad actual y abre la nueva; no borra nada anterior.
    En el I1 el nuevo contrato se registra después en el módulo de contratos."""
    if not puede_ver_inmueble(id_inmueble) or not puede_editar_inmueble(id_inmueble):
        abort(403)
    d = request.get_json(silent=True) or {}
    nueva = opcion(d, "modalidad", MODALIDADES)
    actual = db.session.execute(text("SELECT modalidad_actual FROM inmueble WHERE id_inmueble = :id"),
                                {"id": id_inmueble}).scalar()
    if actual == nueva:
        abort(400, description="El inmueble ya está en esa modalidad. Elija la otra")
    db.session.execute(
        text("""UPDATE historial_modalidad SET fecha_fin = CURRENT_DATE
                WHERE id_inmueble = :i AND fecha_fin IS NULL"""), {"i": id_inmueble})
    db.session.execute(
        text("""INSERT INTO historial_modalidad (id_inmueble, modalidad, fecha_inicio, observacion)
                VALUES (:i, :m, CURRENT_DATE, :o)"""),
        {"i": id_inmueble, "m": nueva, "o": texto(d, "observacion", obligatorio=False)},
    )
    db.session.execute(text("UPDATE inmueble SET modalidad_actual = :m WHERE id_inmueble = :i"),
                       {"m": nueva, "i": id_inmueble})
    registrar("INMUEBLES", "ACTUALIZAR", "inmueble", id_inmueble, f"modalidad {actual} -> {nueva}")
    db.session.commit()
    return jsonify(mensaje="Modalidad cambiada")


@bp.get("/inmuebles/<int:id_inmueble>/historial")
@login_required
def historial(id_inmueble):
    if not puede_ver_inmueble(id_inmueble):
        abort(403)
    filas = db.session.execute(
        text("""SELECT modalidad, fecha_inicio, fecha_fin, observacion
                FROM historial_modalidad WHERE id_inmueble = :i
                ORDER BY fecha_inicio DESC, id_historial DESC"""), {"i": id_inmueble}
    ).mappings().all()
    return jsonify([
        {**dict(f), "fecha_inicio": f["fecha_inicio"].isoformat(),
         "fecha_fin": f["fecha_fin"].isoformat() if f["fecha_fin"] else None}
        for f in filas
    ])


@bp.post("/inmuebles/<int:id_inmueble>/propietarios")
@requiere_rol("ADMIN")
def agregar_copropietario(id_inmueble):
    """CR-05: agrega otro dueño (por ejemplo, un hermano)."""
    d = request.get_json(silent=True) or {}
    id_p = entero(d, "id_propietario")
    rol = db.session.execute(text("SELECT rol FROM usuario_sistema WHERE id_usuario = :id"),
                             {"id": id_p}).scalar()
    if rol != "PROPIETARIO":
        abort(400, description="Solo se agregan usuarios con rol propietario")
    db.session.execute(
        text("""INSERT INTO inmueble_propietario (id_inmueble, id_propietario) VALUES (:i, :p)
                ON CONFLICT DO NOTHING"""), {"i": id_inmueble, "p": id_p})
    registrar("INMUEBLES", "ACTUALIZAR", "inmueble_propietario", id_inmueble,
              f"copropietario {id_p}")
    db.session.commit()
    return jsonify(mensaje="Copropietario agregado"), 201

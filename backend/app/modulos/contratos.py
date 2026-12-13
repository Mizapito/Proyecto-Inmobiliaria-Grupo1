"""API-04 Contratos y sus PDF.

  - RF-08  Contrato de renta TRADICIONAL: inmueble, inquilino, fechas, valor
           mensual, garantía y días de aviso (15 o 30).
  - RF-15  Contrato con un ADMINISTRADOR EXTERNO (renta temporal): plataforma,
           comisión entre 20 % y 30 %, vigencia y días de aviso. El administrador
           puede ser uno ya registrado o uno nuevo desde el mismo formulario.
  - RF-09  PDF digitalizado de cada contrato: solo se acepta PDF y lo descargan
           los usuarios que pueden ver el inmueble.
  - RF-02  El contador registra contratos, pero NO los elimina (anula).
"""
from flask import Blueprint, abort, jsonify, request
from flask_login import current_user, login_required
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from ..servicios import documentos
from ..servicios.bitacora import registrar
from ..servicios.extensiones import db
from ..servicios.permisos import (dueno_que_atiende, es_dueno, filtro_inmuebles_visibles, propietario_es_dueno,
                        puede_registrar_en_inmueble, puede_ver_inmueble)
from ..servicios.personas_externas import leer_persona, obtener_o_crear_persona
from ..servicios.validar import a_json, decimal, entero, error_campo, fecha, opcion, texto

bp = Blueprint("contratos", __name__)

PLATAFORMAS = ("AIRBNB", "BOOKING", "OTRA")

SQL_TRADICIONAL = """
    SELECT c.id_contrato_trad AS id, c.id_inmueble, i.nombre AS inmueble, c.id_inquilino,
           TRIM(p.nombres || ' ' || COALESCE(p.apellidos, '')) AS inquilino,
           c.fecha_inicio, c.fecha_fin, c.valor_mensual, c.monto_garantia,
           c.dias_aviso_vencimiento, c.estado, c.nombre_archivo_pdf,
           (c.ruta_pdf IS NOT NULL) AS tiene_pdf, c.fecha_registro
    FROM contrato_tradicional c
    JOIN inmueble i ON i.id_inmueble = c.id_inmueble
    JOIN inquilino q ON q.id_inquilino = c.id_inquilino
    JOIN persona p ON p.id_persona = q.id_persona
"""

SQL_TEMPORAL = """
    SELECT c.id_contrato_admin AS id, c.id_inmueble, i.nombre AS inmueble, c.id_admin_externo,
           TRIM(p.nombres || ' ' || COALESCE(p.apellidos, '')) AS administrador,
           c.plataforma, c.porcentaje_comision, c.fecha_inicio, c.fecha_fin,
           c.dias_aviso_vencimiento, c.estado, c.nombre_archivo_pdf,
           (c.ruta_pdf IS NOT NULL) AS tiene_pdf, c.fecha_registro
    FROM contrato_admin_externo c
    JOIN inmueble i ON i.id_inmueble = c.id_inmueble
    JOIN administrador_externo a ON a.id_admin_externo = c.id_admin_externo
    JOIN persona p ON p.id_persona = a.id_persona
"""

# tipo de la URL -> (tabla, columna id, consulta, modalidad que exige, carpeta de PDF)
TIPOS = {
    "tradicionales": ("contrato_tradicional", "id_contrato_trad", SQL_TRADICIONAL,
                      "TRADICIONAL", "contratos_tradicionales"),
    "temporales": ("contrato_admin_externo", "id_contrato_admin", SQL_TEMPORAL,
                   "TEMPORAL", "contratos_temporales"),
}
TIPO = "/contratos/<any(tradicionales, temporales):tipo>"


def _buscar(tipo, id_contrato):
    tabla, columna_id, sql, _, _ = TIPOS[tipo]
    fila = db.session.execute(text(sql + f" WHERE c.{columna_id} = :id"),
                              {"id": id_contrato}).mappings().first()
    if fila is None:
        abort(404)
    if not puede_ver_inmueble(fila["id_inmueble"]):
        abort(403)
    return fila


def _validar_inmueble(id_inmueble, modalidad):
    if not puede_registrar_en_inmueble(id_inmueble):
        abort(403)
    inm = db.session.execute(
        text("SELECT modalidad_actual, activo FROM inmueble WHERE id_inmueble = :i"),
        {"i": id_inmueble}).first()
    if inm is None or not inm.activo:
        abort(404)
    if inm.modalidad_actual != modalidad:
        error_campo("id_inmueble", f"Este inmueble está en renta {inm.modalidad_actual.lower()} y el "
                                   f"contrato es de renta {modalidad.lower()}. Elija otro inmueble")
    return inm


def _fechas_y_aviso(d):
    inicio = fecha(d, "fecha_inicio")
    fin = fecha(d, "fecha_fin")
    if fin <= inicio:
        error_campo("fecha_fin", "La fecha de fin debe ser posterior a la fecha de inicio")
    dias = entero({"dias_aviso_vencimiento": d.get("dias_aviso_vencimiento", 30)}, "dias_aviso_vencimiento")
    if dias not in (15, 30):
        error_campo("dias_aviso_vencimiento", "Elija 15 o 30 días de aviso")
    return inicio, fin, dias


def _sin_cruce(tabla, id_inmueble, inicio, fin):
    """No se permiten dos contratos vigentes del mismo tipo con fechas que se cruzan."""
    cruce = db.session.execute(
        text(f"""SELECT 1 FROM {tabla} WHERE id_inmueble = :i AND estado = 'VIGENTE'
                 AND fecha_inicio < :fin AND fecha_fin > :ini"""),
        {"i": id_inmueble, "ini": inicio, "fin": fin}).first()
    if cruce:
        abort(409, description="Este inmueble ya tiene un contrato vigente en esas fechas. "
                               "Cambie las fechas o elija otro inmueble")


@bp.get(TIPO)
@login_required
def listar(tipo):
    _, _, sql, _, _ = TIPOS[tipo]
    condicion, params = filtro_inmuebles_visibles()
    extra = ""
    if request.args.get("id_inmueble"):
        extra = " AND c.id_inmueble = :inm"
        params = dict(params, inm=int(request.args["id_inmueble"]))
    filas = db.session.execute(
        text(sql + f" WHERE {condicion}{extra} ORDER BY c.fecha_inicio DESC"), params
    ).mappings().all()
    return jsonify([a_json(f) for f in filas])


@bp.get(TIPO + "/<int:id_contrato>")
@login_required
def ver(tipo, id_contrato):
    return jsonify(a_json(_buscar(tipo, id_contrato)))


@bp.post("/contratos/tradicionales")
@login_required
def crear_tradicional():
    """RF-08"""
    d = request.get_json(silent=True) or {}
    id_inmueble = entero(d, "id_inmueble")
    _validar_inmueble(id_inmueble, "TRADICIONAL")
    id_inquilino = entero(d, "id_inquilino")
    inq = db.session.execute(
        text("SELECT id_propietario, activo FROM inquilino WHERE id_inquilino = :q"),
        {"q": id_inquilino}).first()
    if inq is None or not inq.activo:
        error_campo("id_inquilino", "Ese inquilino fue eliminado. Elija otro")
    if not propietario_es_dueno(inq.id_propietario, id_inmueble):
        error_campo("id_inquilino", "Ese inquilino está registrado con otro propietario. Elija otro "
                                    "o regístrelo para el dueño de este inmueble")
    inicio, fin, dias = _fechas_y_aviso(d)
    _sin_cruce("contrato_tradicional", id_inmueble, inicio, fin)
    id_c = db.session.execute(
        text("""INSERT INTO contrato_tradicional (id_inmueble, id_inquilino, fecha_inicio,
                    fecha_fin, valor_mensual, monto_garantia, dias_aviso_vencimiento)
                VALUES (:i, :q, :ini, :fin, :valor, :gar, :dias) RETURNING id_contrato_trad"""),
        {"i": id_inmueble, "q": id_inquilino, "ini": inicio, "fin": fin, "dias": dias,
         "valor": decimal(d, "valor_mensual", mayor_que=0),
         "gar": decimal(d, "monto_garantia", minimo=0)},
    ).scalar_one()
    registrar("CONTRATOS", "CREAR", "contrato_tradicional", id_c)
    db.session.commit()
    return jsonify(id=id_c), 201


@bp.post("/contratos/temporales")
@login_required
def crear_temporal():
    """RF-15: asocia un administrador externo a un inmueble de renta temporal."""
    d = request.get_json(silent=True) or {}
    id_inmueble = entero(d, "id_inmueble")
    _validar_inmueble(id_inmueble, "TEMPORAL")
    porcentaje = decimal(d, "porcentaje_comision")
    if porcentaje < 20 or porcentaje > 30:
        error_campo("porcentaje_comision", "La comisión debe estar entre 20 % y 30 %")
    plataforma = opcion(d, "plataforma", PLATAFORMAS)
    if plataforma == "OTRA":
        plataforma = texto(d, "plataforma_otra", maximo=50).upper()
    inicio, fin, dias = _fechas_y_aviso(d)

    if d.get("nuevo_administrador"):
        # Registrado desde el mismo formulario (RF-15)
        dueno = current_user.id if current_user.rol == "PROPIETARIO" else dueno_que_atiende(id_inmueble)
        id_persona = obtener_o_crear_persona(leer_persona(d["nuevo_administrador"]))
        try:
            with db.session.begin_nested():
                id_admin = db.session.execute(
                    text("""INSERT INTO administrador_externo (id_propietario, id_persona)
                            VALUES (:p, :per) RETURNING id_admin_externo"""),
                    {"p": dueno, "per": id_persona}).scalar_one()
        except IntegrityError:
            id_admin = db.session.execute(
                text("""SELECT id_admin_externo FROM administrador_externo
                        WHERE id_propietario = :p AND id_persona = :per"""),
                {"p": dueno, "per": id_persona}).scalar_one()
        registrar("ADMIN_EXTERNOS", "CREAR", "administrador_externo", id_admin)
    else:
        id_admin = entero(d, "id_admin_externo")
        adm = db.session.execute(
            text("SELECT id_propietario, activo FROM administrador_externo "
                 "WHERE id_admin_externo = :a"), {"a": id_admin}).first()
        if adm is None or not adm.activo:
            error_campo("id_admin_externo", "Ese administrador externo fue eliminado. Elija otro")
        if not propietario_es_dueno(adm.id_propietario, id_inmueble):
            error_campo("id_admin_externo", "Ese administrador externo está registrado con otro "
                                            "propietario. Elija otro")

    _sin_cruce("contrato_admin_externo", id_inmueble, inicio, fin)
    id_c = db.session.execute(
        text("""INSERT INTO contrato_admin_externo (id_inmueble, id_admin_externo, plataforma,
                    porcentaje_comision, fecha_inicio, fecha_fin, dias_aviso_vencimiento)
                VALUES (:i, :a, :pla, :por, :ini, :fin, :dias) RETURNING id_contrato_admin"""),
        {"i": id_inmueble, "a": id_admin, "pla": plataforma, "por": porcentaje,
         "ini": inicio, "fin": fin, "dias": dias},
    ).scalar_one()
    registrar("CONTRATOS", "CREAR", "contrato_admin_externo", id_c)
    db.session.commit()
    return jsonify(id=id_c, id_admin_externo=id_admin), 201


@bp.put(TIPO + "/<int:id_contrato>/anular")
@login_required
def anular(tipo, id_contrato):
    """RF-02: el contador NO puede eliminar contratos. No se borra: queda ANULADO."""
    tabla, columna_id, _, _, _ = TIPOS[tipo]
    fila = _buscar(tipo, id_contrato)
    if current_user.rol != "ADMIN" and not (current_user.rol == "PROPIETARIO"
                                            and es_dueno(fila["id_inmueble"])):
        abort(403)
    db.session.execute(text(f"UPDATE {tabla} SET estado = 'ANULADO' WHERE {columna_id} = :id"),
                       {"id": id_contrato})
    registrar("CONTRATOS", "ACTUALIZAR", tabla, id_contrato, "anulado")
    db.session.commit()
    return jsonify(mensaje="Contrato anulado")


@bp.post(TIPO + "/<int:id_contrato>/pdf")
@login_required
def subir_pdf(tipo, id_contrato):
    """RF-09: solo PDF."""
    tabla, columna_id, _, _, carpeta = TIPOS[tipo]
    fila = _buscar(tipo, id_contrato)
    if not puede_registrar_en_inmueble(fila["id_inmueble"]):
        abort(403)
    ruta, nombre = documentos.guardar(request.files.get("archivo"), carpeta, documentos.SOLO_PDF)
    db.session.execute(
        text(f"UPDATE {tabla} SET ruta_pdf = :r, nombre_archivo_pdf = :n WHERE {columna_id} = :id"),
        {"r": ruta, "n": nombre, "id": id_contrato})
    registrar("CONTRATOS", "ACTUALIZAR", tabla, id_contrato, f"PDF cargado: {nombre}")
    db.session.commit()
    return jsonify(mensaje="PDF del contrato guardado"), 201


@bp.get(TIPO + "/<int:id_contrato>/pdf")
@login_required
def descargar_pdf(tipo, id_contrato):
    tabla, columna_id, _, _, _ = TIPOS[tipo]
    fila = _buscar(tipo, id_contrato)
    ruta = db.session.execute(text(f"SELECT ruta_pdf FROM {tabla} WHERE {columna_id} = :id"),
                              {"id": id_contrato}).scalar()
    return documentos.enviar(ruta, fila["nombre_archivo_pdf"])

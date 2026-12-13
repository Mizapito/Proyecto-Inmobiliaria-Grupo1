"""API-06 Ingresos y egresos (COMP-B06). Los ingresos son los cobros de renta y garantía.

  - RF-19  Cobro mensual de renta y cobro inicial de la garantía de un contrato
           de renta tradicional: inquilino, concepto, monto y fecha de pago.
           La base de datos impide cobrar dos veces el mismo mes o la garantía.
  - RF-21  Egreso de un inmueble: categoría, monto, fecha, número de factura y
           archivo del comprobante (PDF, JPG o PNG).
  - RF-22  Quién asume el egreso lo decide el sistema, no el usuario:
             * MANTENIMIENTO                    -> siempre el PROPIETARIO
             * servicios y alícuota en TEMPORAL  -> el PROPIETARIO
             * servicios y alícuota en TRADICIONAL -> el INQUILINO

Registran: administrador, dueños y contador asignado (RF-02).
Corregir un cobro o un egreso ya guardado (PUT) también lo pueden hacer los tres
roles, porque el contador o asistente «registra ingresos y egresos» (RN-04) y
corregir un error de digitación es parte de registrar. Eliminarlos (DELETE) también
lo pueden los tres roles; lo único que el contador no puede eliminar son los contratos (RF-02).
Cada corrección o eliminación queda en la bitácora con los datos anteriores (12/12/2026).
"""
import json
from datetime import date

from flask import Blueprint, abort, jsonify, request
from flask_login import current_user, login_required
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException

from ..servicios import documentos
from ..servicios.bitacora import registrar
from ..servicios.extensiones import db
from ..servicios.permisos import filtro_inmuebles_visibles, puede_registrar_en_inmueble, puede_ver_inmueble
from ..servicios.validar import a_json, decimal, entero, error_campo, fecha, opcion, texto

bp = Blueprint("ingresos_egresos", __name__)

CONCEPTOS = ("RENTA_MENSUAL", "GARANTIA")
CATEGORIAS = ("AGUA", "LUZ", "TELEFONO", "INTERNET", "ALICUOTA", "MANTENIMIENTO")


def quien_asume(categoria, modalidad):
    """RF-22 (regla RN-09)."""
    if categoria == "MANTENIMIENTO":
        return "PROPIETARIO"
    return "PROPIETARIO" if modalidad == "TEMPORAL" else "INQUILINO"


def _filtros_periodo(params, alias):
    """Filtros opcionales ?id_inmueble=&anio=&mes= para las listas."""
    extra = ""
    if request.args.get("id_inmueble"):
        extra += f" AND {alias}.id_inmueble = :inm"
        params["inm"] = int(request.args["id_inmueble"])
    return extra


# ------------------------------- Cobros (RF-19) -------------------------------

@bp.get("/cobros")
@login_required
def listar_cobros():
    condicion, params = filtro_inmuebles_visibles()
    params = dict(params)
    extra = _filtros_periodo(params, "c")
    if request.args.get("anio"):
        extra += " AND c.anio = :anio"
        params["anio"] = int(request.args["anio"])
    if request.args.get("mes"):
        extra += " AND c.mes = :mes"
        params["mes"] = int(request.args["mes"])
    filas = db.session.execute(
        text(f"""SELECT c.id_cobro AS id, c.id_contrato_trad, c.id_inmueble, i.nombre AS inmueble,
                        TRIM(p.nombres || ' ' || COALESCE(p.apellidos, '')) AS inquilino,
                        c.concepto, c.anio, c.mes, c.monto, c.fecha_pago, c.observacion
                 FROM cobro_tradicional c
                 JOIN inmueble i ON i.id_inmueble = c.id_inmueble
                 JOIN inquilino q ON q.id_inquilino = c.id_inquilino
                 JOIN persona p ON p.id_persona = q.id_persona
                 WHERE {condicion}{extra}
                 ORDER BY c.fecha_pago DESC, c.id_cobro DESC"""), params
    ).mappings().all()
    return jsonify([a_json(f) for f in filas])


@bp.post("/cobros")
@login_required
def registrar_cobro():
    d = request.get_json(silent=True) or {}
    id_contrato = entero(d, "id_contrato_trad")
    contrato = db.session.execute(
        text("""SELECT id_inmueble, id_inquilino, estado FROM contrato_tradicional
                WHERE id_contrato_trad = :c"""), {"c": id_contrato}).first()
    if contrato is None:
        abort(404)
    if not puede_registrar_en_inmueble(contrato.id_inmueble):
        abort(403)
    if contrato.estado == "ANULADO":
        error_campo("id_contrato_trad", "Ese contrato fue eliminado. Elija otro")
    concepto = opcion(d, "concepto", CONCEPTOS)
    fecha_pago = fecha(d, "fecha_pago")
    if fecha_pago > date.today():
        error_campo("fecha_pago", "La fecha de pago no puede ser después de hoy")
    if concepto == "GARANTIA":   # la garantía se cobra una vez; se anota en el mes del pago
        anio, mes = fecha_pago.year, fecha_pago.month
    else:
        anio = entero(d, "anio", minimo=2000, maximo=date.today().year + 1)
        mes = entero(d, "mes", minimo=1, maximo=12)
    try:
        id_cobro = db.session.execute(
            text("""INSERT INTO cobro_tradicional (id_contrato_trad, id_inmueble, id_inquilino,
                        concepto, anio, mes, monto, fecha_pago, observacion)
                    VALUES (:c, :i, :q, :con, :a, :m, :monto, :f, :obs) RETURNING id_cobro"""),
            {"c": id_contrato, "i": contrato.id_inmueble, "q": contrato.id_inquilino,
             "con": concepto, "a": anio, "m": mes, "f": fecha_pago,
             "monto": decimal(d, "monto", mayor_que=0),
             "obs": texto(d, "observacion", obligatorio=False)},
        ).scalar_one()
        registrar("COBROS", "CREAR", "cobro_tradicional", id_cobro, f"{concepto} {mes}/{anio}")
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        if concepto == "GARANTIA":
            return jsonify(error="La garantía de este contrato ya fue cobrada", campo="concepto"), 409
        return jsonify(error=f"La renta de {mes}/{anio} de este contrato ya fue cobrada. Elija otro mes",
                       campo="mes"), 409
    return jsonify(id=id_cobro), 201


@bp.put("/cobros/<int:id_cobro>")
@login_required
def corregir_cobro(id_cobro):
    """Corrige un cobro ya guardado. El contrato no cambia; sí el concepto, el mes, el monto,
    la fecha de pago y la observación."""
    actual = db.session.execute(
        text("SELECT id_inmueble, concepto, anio, mes, monto, fecha_pago FROM cobro_tradicional WHERE id_cobro = :c"),
        {"c": id_cobro}).first()
    if actual is None:
        abort(404)
    if not puede_registrar_en_inmueble(actual.id_inmueble):
        abort(403)
    d = request.get_json(silent=True) or {}
    concepto = opcion(d, "concepto", CONCEPTOS)
    fecha_pago = fecha(d, "fecha_pago")
    if fecha_pago > date.today():
        error_campo("fecha_pago", "La fecha de pago no puede ser después de hoy")
    if concepto == "GARANTIA":
        anio, mes = fecha_pago.year, fecha_pago.month
    else:
        anio = entero(d, "anio", minimo=2000, maximo=date.today().year + 1)
        mes = entero(d, "mes", minimo=1, maximo=12)
    monto = decimal(d, "monto", mayor_que=0)
    try:
        db.session.execute(
            text("""UPDATE cobro_tradicional SET concepto = :con, anio = :a, mes = :m, monto = :monto,
                        fecha_pago = :f, observacion = :obs WHERE id_cobro = :c"""),
            {"c": id_cobro, "con": concepto, "a": anio, "m": mes, "monto": monto, "f": fecha_pago,
             "obs": texto(d, "observacion", obligatorio=False)})
        registrar("COBROS", "ACTUALIZAR", "cobro_tradicional", id_cobro,
                  f"antes: {actual.concepto} {actual.mes}/{actual.anio} {actual.monto} {actual.fecha_pago}")
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        if concepto == "GARANTIA":
            return jsonify(error="La garantía de este contrato ya fue cobrada en otro ingreso", campo="concepto"), 409
        return jsonify(error=f"La renta de {mes}/{anio} de este contrato ya está en otro ingreso. Elija otro mes",
                       campo="mes"), 409
    return jsonify(id=id_cobro)


@bp.delete("/cobros/<int:id_cobro>")
@login_required
def eliminar_cobro(id_cobro):
    fila = db.session.execute(
        text("""SELECT id_inmueble, id_contrato_trad, concepto, anio, mes, monto, fecha_pago
                FROM cobro_tradicional WHERE id_cobro = :c"""), {"c": id_cobro}).first()
    if fila is None:
        abort(404)
    if not puede_registrar_en_inmueble(fila.id_inmueble):
        abort(403)
    db.session.execute(text("DELETE FROM cobro_tradicional WHERE id_cobro = :c"), {"c": id_cobro})
    registrar("COBROS", "ELIMINAR", "cobro_tradicional", id_cobro,
              f"contrato {fila.id_contrato_trad}: {fila.concepto} {fila.mes}/{fila.anio} {fila.monto} {fila.fecha_pago}")
    db.session.commit()
    return jsonify(mensaje="Ingreso eliminado")


# ------------------------------ Egresos (RF-21, RF-22) ------------------------------

@bp.get("/egresos")
@login_required
def listar_egresos():
    condicion, params = filtro_inmuebles_visibles()
    params = dict(params)
    extra = _filtros_periodo(params, "e")
    filas = db.session.execute(
        text(f"""SELECT e.id_egreso AS id, e.id_inmueble, i.nombre AS inmueble, e.categoria,
                        e.asumido_por, e.monto, e.fecha_egreso, e.numero_factura, e.descripcion,
                        (e.ruta_comprobante IS NOT NULL) AS tiene_comprobante,
                        us.nombre_usuario AS registrado_por
                 FROM egreso e
                 JOIN inmueble i ON i.id_inmueble = e.id_inmueble
                 JOIN usuario_sistema us ON us.id_usuario = e.id_usuario_registro
                 WHERE {condicion}{extra}
                 ORDER BY e.fecha_egreso DESC, e.id_egreso DESC"""), params
    ).mappings().all()
    return jsonify([a_json(f) for f in filas])


def _leer_egreso(d):
    """Valida un egreso y devuelve los datos listos para guardar (sin el archivo)."""
    id_inmueble = entero(d, "id_inmueble")
    if not puede_registrar_en_inmueble(id_inmueble):
        abort(403)
    modalidad = db.session.execute(
        text("SELECT modalidad_actual FROM inmueble WHERE id_inmueble = :i"),
        {"i": id_inmueble}).scalar()
    categoria = opcion(d, "categoria", CATEGORIAS)
    fecha_egreso = fecha(d, "fecha_egreso")
    if fecha_egreso > date.today():
        error_campo("fecha_egreso", "La fecha del egreso no puede ser después de hoy")
    return {
        "i": id_inmueble, "u": current_user.id, "cat": categoria,
        "asume": quien_asume(categoria, modalidad),
        "monto": decimal(d, "monto", mayor_que=0),
        "f": fecha_egreso,
        "fac": texto(d, "numero_factura", obligatorio=False, maximo=50),
        "desc": texto(d, "descripcion", obligatorio=False),
        "ruta": None,
    }


def _insertar_egreso(datos):
    id_egreso = db.session.execute(
        text("""INSERT INTO egreso (id_inmueble, id_usuario_registro, categoria, asumido_por,
                    monto, fecha_egreso, numero_factura, ruta_comprobante, descripcion)
                VALUES (:i, :u, :cat, :asume, :monto, :f, :fac, :ruta, :desc)
                RETURNING id_egreso"""), datos).scalar_one()
    registrar("EGRESOS", "CREAR", "egreso", id_egreso, f"{datos['cat']} asumido por {datos['asume']}")
    return id_egreso


@bp.post("/egresos")
@login_required
def registrar_egreso():
    """Llega como formulario (multipart) porque puede traer el comprobante."""
    datos = _leer_egreso(request.form)
    archivo = request.files.get("comprobante")
    if archivo is not None and archivo.filename:
        datos["ruta"], _ = documentos.guardar(archivo, "comprobantes", documentos.PDF_O_IMAGEN)
    id_egreso = _insertar_egreso(datos)
    db.session.commit()
    return jsonify(id=id_egreso, asumido_por=datos["asume"]), 201


@bp.post("/egresos/lote")
@login_required
def registrar_egresos_lote():
    """Varios egresos de una vez (sesión de validación 10/12/2026, INC-15).

    La pantalla acumula las filas (confirmar / editar / quitar) y las envía
    juntas con un solo «Guardar». Llega como multipart:
      - filas: JSON con la lista de egresos
      - comprobante_<n>: archivo opcional de la fila n
    Se guardan TODAS o NINGUNA: si una fila tiene un error, se indica cuál.
    """
    try:
        filas = json.loads(request.form.get("filas") or "[]")
    except ValueError:
        abort(400, description="No se pudo leer la lista de egresos. Recargue la página e intente otra vez")
    if not isinstance(filas, list) or not filas:
        abort(400, description="Agregue al menos un egreso antes de guardar")
    if len(filas) > 50:
        abort(400, description="Máximo 50 egresos por envío")

    lote = []
    for n, fila in enumerate(filas):
        try:
            datos = _leer_egreso(fila if isinstance(fila, dict) else {})
        except HTTPException as e:
            if e.code == 400:
                abort(400, description=f"Fila {n + 1}: {e.description}")
            raise
        lote.append((n, datos))

    ids = []
    for n, datos in lote:
        archivo = request.files.get(f"comprobante_{n}")
        if archivo is not None and archivo.filename:
            try:
                datos["ruta"], _ = documentos.guardar(archivo, "comprobantes", documentos.PDF_O_IMAGEN)
            except HTTPException as e:
                db.session.rollback()
                abort(400, description=f"Fila {n + 1}: {e.description}")
        ids.append({"id": _insertar_egreso(datos), "asumido_por": datos["asume"]})
    db.session.commit()
    return jsonify(guardados=len(ids), egresos=ids), 201


@bp.put("/egresos/<int:id_egreso>")
@login_required
def corregir_egreso(id_egreso):
    """Corrige un egreso ya guardado (multipart). Si llega un comprobante nuevo reemplaza al
    anterior; si no llega, se conserva. Quién lo asume se vuelve a calcular (RF-22)."""
    actual = db.session.execute(
        text("SELECT id_inmueble, categoria, monto, fecha_egreso, ruta_comprobante FROM egreso WHERE id_egreso = :e"),
        {"e": id_egreso}).first()
    if actual is None:
        abort(404)
    if not puede_registrar_en_inmueble(actual.id_inmueble):
        abort(403)
    datos = _leer_egreso(request.form)          # revisa también el permiso sobre el inmueble nuevo
    datos["ruta"] = actual.ruta_comprobante
    archivo = request.files.get("comprobante")
    if archivo is not None and archivo.filename:
        datos["ruta"], _ = documentos.guardar(archivo, "comprobantes", documentos.PDF_O_IMAGEN)
    datos["e"] = id_egreso
    db.session.execute(
        text("""UPDATE egreso SET id_inmueble = :i, categoria = :cat, asumido_por = :asume, monto = :monto,
                    fecha_egreso = :f, numero_factura = :fac, ruta_comprobante = :ruta, descripcion = :desc
                WHERE id_egreso = :e"""), datos)
    registrar("EGRESOS", "ACTUALIZAR", "egreso", id_egreso,
              f"antes: {actual.categoria} {actual.monto} {actual.fecha_egreso}")
    db.session.commit()
    return jsonify(id=id_egreso, asumido_por=datos["asume"])


@bp.delete("/egresos/<int:id_egreso>")
@login_required
def eliminar_egreso(id_egreso):
    fila = db.session.execute(
        text("""SELECT id_inmueble, categoria, monto, fecha_egreso, numero_factura, ruta_comprobante
                FROM egreso WHERE id_egreso = :e"""), {"e": id_egreso}).first()
    if fila is None:
        abort(404)
    if not puede_registrar_en_inmueble(fila.id_inmueble):
        abort(403)
    db.session.execute(text("DELETE FROM egreso WHERE id_egreso = :e"), {"e": id_egreso})
    # el archivo del comprobante se conserva en el servidor; su ruta queda en la bitácora
    registrar("EGRESOS", "ELIMINAR", "egreso", id_egreso,
              f"inmueble {fila.id_inmueble}: {fila.categoria} {fila.monto} {fila.fecha_egreso} "
              f"factura {fila.numero_factura or '-'} comprobante {fila.ruta_comprobante or '-'}")
    db.session.commit()
    return jsonify(mensaje="Egreso eliminado")


@bp.get("/egresos/<int:id_egreso>/comprobante")
@login_required
def descargar_comprobante(id_egreso):
    fila = db.session.execute(
        text("SELECT id_inmueble, ruta_comprobante FROM egreso WHERE id_egreso = :e"),
        {"e": id_egreso}).first()
    if fila is None:
        abort(404)
    if not puede_ver_inmueble(fila.id_inmueble):
        abort(403)
    return documentos.enviar(fila.ruta_comprobante, f"comprobante_{id_egreso}"
                             + fila.ruta_comprobante[fila.ruta_comprobante.rfind("."):]
                             if fila.ruta_comprobante else None)

"""API-05 Inventario valorizado de inmuebles amoblados.

  - RF-11  Registrar y actualizar bienes (descripción, cantidad, estado físico
           y valor unitario). Cada cambio queda en historial_inventario y los
           bienes NO se borran: se dan de baja (activo = FALSE).
  - RF-12  Valor total del inventario = suma de cantidad × valor unitario de los
           bienes activos. Inversión total = precio del inmueble + ese valor.
           Se calcula en la base de datos con NUMERIC, sin redondeos (RNF-04).

Registran y actualizan: el administrador del sistema y los dueños del inmueble.
El contador solo consulta.
"""
from flask import Blueprint, abort, jsonify, request
from flask_login import current_user, login_required
from sqlalchemy import text

from ..servicios.bitacora import registrar
from ..servicios.extensiones import db
from ..servicios.permisos import puede_editar_inmueble, puede_ver_inmueble
from ..servicios.validar import a_json, decimal, entero, opcion, texto

bp = Blueprint("inventario", __name__)

ESTADOS = ("NUEVO", "BUENO", "REGULAR", "DANADO", "FALTANTE")


def _inmueble_amoblado(id_inmueble, para_editar=False):
    inm = db.session.execute(
        text("SELECT nombre, precio, es_amoblado FROM inmueble WHERE id_inmueble = :i"),
        {"i": id_inmueble}).mappings().first()
    if inm is None:
        abort(404)
    if not puede_ver_inmueble(id_inmueble):
        abort(403)
    if para_editar and not puede_editar_inmueble(id_inmueble):
        abort(403)
    if para_editar and not inm["es_amoblado"]:
        abort(400, description="El inventario solo se registra en inmuebles amoblados")
    return inm


def _bien(id_bien):
    fila = db.session.execute(
        text("SELECT * FROM bien_inventario WHERE id_bien = :b"), {"b": id_bien}
    ).mappings().first()
    if fila is None:
        abort(404)
    return fila


def _leer(d):
    return {
        "desc": texto(d, "descripcion", maximo=200),
        "cant": entero(d, "cantidad", minimo=0),
        "estado": opcion(d, "estado_fisico", ESTADOS),
        "valor": decimal(d, "valor_unitario", minimo=0),
    }


@bp.get("/inmuebles/<int:id_inmueble>/inventario")
@login_required
def ver_inventario(id_inmueble):
    inm = _inmueble_amoblado(id_inmueble)
    ver_bajas = request.args.get("todos") == "1"
    bienes = db.session.execute(
        text(f"""SELECT id_bien AS id, descripcion, cantidad, estado_fisico, valor_unitario,
                        cantidad * valor_unitario AS valor_total, activo, fecha_registro
                 FROM bien_inventario WHERE id_inmueble = :i {'' if ver_bajas else 'AND activo'}
                 ORDER BY activo DESC, descripcion"""), {"i": id_inmueble}
    ).mappings().all()
    # RF-12: cálculo automático
    totales = db.session.execute(
        text("""SELECT COALESCE(SUM(b.cantidad * b.valor_unitario), 0) AS valor_inventario,
                       i.precio + COALESCE(SUM(b.cantidad * b.valor_unitario), 0) AS inversion_total
                FROM inmueble i
                LEFT JOIN bien_inventario b ON b.id_inmueble = i.id_inmueble AND b.activo
                WHERE i.id_inmueble = :i GROUP BY i.precio"""), {"i": id_inmueble}
    ).mappings().first()
    return jsonify({
        "inmueble": inm["nombre"],
        "es_amoblado": inm["es_amoblado"],
        "precio_inmueble": str(inm["precio"]),
        "valor_inventario": str(totales["valor_inventario"]),
        "inversion_total": str(totales["inversion_total"]),
        "bienes": [a_json(b) for b in bienes],
    })


@bp.post("/inmuebles/<int:id_inmueble>/inventario")
@login_required
def agregar_bien(id_inmueble):
    _inmueble_amoblado(id_inmueble, para_editar=True)
    datos = _leer(request.get_json(silent=True) or {})
    id_bien = db.session.execute(
        text("""INSERT INTO bien_inventario (id_inmueble, descripcion, cantidad, estado_fisico,
                    valor_unitario) VALUES (:i, :desc, :cant, :estado, :valor) RETURNING id_bien"""),
        dict(datos, i=id_inmueble)).scalar_one()
    db.session.execute(
        text("""INSERT INTO historial_inventario (id_bien, id_usuario, accion, cantidad_nueva,
                    estado_nuevo, valor_nuevo, observacion)
                VALUES (:b, :u, 'CREACION', :cant, :estado, :valor, 'Registro inicial')"""),
        dict(datos, b=id_bien, u=current_user.id))
    registrar("INVENTARIO", "CREAR", "bien_inventario", id_bien)
    db.session.commit()
    return jsonify(id=id_bien), 201


@bp.put("/inventario/<int:id_bien>")
@login_required
def actualizar_bien(id_bien):
    antes = _bien(id_bien)
    _inmueble_amoblado(antes["id_inmueble"], para_editar=True)
    if not antes["activo"]:
        abort(400, description="El bien está dado de baja")
    d = request.get_json(silent=True) or {}
    datos = _leer(d)
    db.session.execute(
        text("""UPDATE bien_inventario SET descripcion = :desc, cantidad = :cant,
                    estado_fisico = :estado, valor_unitario = :valor WHERE id_bien = :b"""),
        dict(datos, b=id_bien))
    db.session.execute(
        text("""INSERT INTO historial_inventario (id_bien, id_usuario, accion, cantidad_anterior,
                    cantidad_nueva, estado_anterior, estado_nuevo, valor_anterior, valor_nuevo,
                    observacion)
                VALUES (:b, :u, 'ACTUALIZACION', :ca, :cant, :ea, :estado, :va, :valor, :obs)"""),
        dict(datos, b=id_bien, u=current_user.id, ca=antes["cantidad"],
             ea=antes["estado_fisico"], va=antes["valor_unitario"],
             obs=texto(d, "observacion", obligatorio=False)))
    registrar("INVENTARIO", "ACTUALIZAR", "bien_inventario", id_bien)
    db.session.commit()
    return jsonify(mensaje="Bien actualizado")


@bp.put("/inventario/<int:id_bien>/baja")
@login_required
def dar_de_baja(id_bien):
    """RF-11: el bien no se elimina; queda inactivo y con su historial."""
    antes = _bien(id_bien)
    _inmueble_amoblado(antes["id_inmueble"], para_editar=True)
    if not antes["activo"]:
        abort(400, description="El bien ya estaba dado de baja")
    d = request.get_json(silent=True) or {}
    db.session.execute(text("UPDATE bien_inventario SET activo = FALSE WHERE id_bien = :b"),
                       {"b": id_bien})
    db.session.execute(
        text("""INSERT INTO historial_inventario (id_bien, id_usuario, accion, cantidad_anterior,
                    estado_anterior, valor_anterior, observacion)
                VALUES (:b, :u, 'BAJA', :ca, :ea, :va, :obs)"""),
        {"b": id_bien, "u": current_user.id, "ca": antes["cantidad"],
         "ea": antes["estado_fisico"], "va": antes["valor_unitario"],
         "obs": texto(d, "observacion", obligatorio=False)})
    registrar("INVENTARIO", "ACTUALIZAR", "bien_inventario", id_bien, "baja")
    db.session.commit()
    return jsonify(mensaje="Bien dado de baja")


@bp.get("/inventario/<int:id_bien>/historial")
@login_required
def historial_bien(id_bien):
    bien = _bien(id_bien)
    _inmueble_amoblado(bien["id_inmueble"])
    filas = db.session.execute(
        text("""SELECT h.accion, h.cantidad_anterior, h.cantidad_nueva, h.estado_anterior,
                       h.estado_nuevo, h.valor_anterior, h.valor_nuevo, h.observacion,
                       h.fecha_cambio, us.nombre_usuario AS usuario
                FROM historial_inventario h
                JOIN usuario_sistema us ON us.id_usuario = h.id_usuario
                WHERE h.id_bien = :b ORDER BY h.fecha_cambio DESC, h.id_historial_inv DESC"""),
        {"b": id_bien}).mappings().all()
    return jsonify([a_json(f) for f in filas])

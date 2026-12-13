"""API-01 Usuarios: el administrador del sistema registra, actualiza y
desactiva cuentas de propietarios y contadores (RF-03), y asigna
propietarios a cada contador (CR-04). Los datos personales van en la
tabla persona (CR-06)."""
from flask import Blueprint, abort, jsonify, request
from flask_login import current_user
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from ..servicios.bitacora import registrar
from ..servicios.extensiones import bcrypt, db
from ..servicios.permisos import requiere_rol
from ..servicios.validar import correo, error_campo, identificacion, opcion, telefono, texto

bp = Blueprint("usuarios", __name__)

ROLES_CREABLES = ("PROPIETARIO", "CONTADOR", "ADMIN")
SQL_LISTA = """
    SELECT u.id_usuario AS id, u.nombre_usuario, u.rol, u.activo,
           p.nombres, p.apellidos, p.tipo_identificacion, p.identificacion,
           p.correo, p.telefono, p.direccion,
           (SELECT count(*) FROM contador_propietario cp
            WHERE cp.id_contador = u.id_usuario AND cp.activo) AS propietarios_asignados
    FROM usuario_sistema u JOIN persona p ON p.id_persona = u.id_persona
"""


def _validar_contrasena(contrasena):
    if len(contrasena) < 8:
        error_campo("contrasena", "La contraseña debe tener 8 letras o números como mínimo")


def _dato_repetido(e):
    """Dice cuál dato está repetido, según la regla de la base que falló."""
    regla = getattr(getattr(e.orig, "diag", None), "constraint_name", "") or ""
    if "correo" in regla:
        return jsonify(error="Ese correo ya lo usa otro usuario. Escriba otro", campo="correo"), 409
    if "nombre_usuario" in regla:
        return jsonify(error="Ese nombre de usuario ya está ocupado. Escriba otro",
                       campo="nombre_usuario"), 409
    if "identificacion" in regla:
        return jsonify(error="Ya hay una persona registrada con ese número de documento",
                       campo="identificacion"), 409
    return jsonify(error="Algunos de estos datos ya están registrados para otra persona"), 409


@bp.get("/usuarios")
@requiere_rol("ADMIN")
def listar():
    rol = request.args.get("rol")
    sql = SQL_LISTA + (" WHERE u.rol = :rol" if rol else "") + " ORDER BY p.apellidos, p.nombres"
    filas = db.session.execute(text(sql), {"rol": rol}).mappings().all()
    return jsonify([dict(f) for f in filas])


@bp.post("/usuarios")
@requiere_rol("ADMIN")
def crear():
    d = request.get_json(silent=True) or {}
    rol = opcion(d, "rol", ROLES_CREABLES)
    nombre_usuario = texto(d, "nombre_usuario", maximo=120)
    contrasena = str(d.get("contrasena", ""))
    _validar_contrasena(contrasena)
    try:
        id_persona = db.session.execute(
            text("""INSERT INTO persona (tipo_usuario, tipo_persona, tipo_identificacion,
                        identificacion, nombres, apellidos, correo, telefono, direccion)
                    VALUES ('SISTEMA', 'NATURAL', :ti, :ident, :nom, :ape, :correo, :tel, :dir)
                    RETURNING id_persona"""),
            {
                "ti": (ti := opcion(d, "tipo_identificacion", ("CEDULA", "RUC", "PASAPORTE"), "CEDULA")),
                "ident": identificacion(ti, texto(d, "identificacion", maximo=20)),
                "nom": texto(d, "nombres", maximo=100),
                "ape": texto(d, "apellidos", maximo=100),
                "correo": correo(d),
                "tel": telefono(d),
                "dir": texto(d, "direccion", obligatorio=False),
            },
        ).scalar_one()
        id_usuario = db.session.execute(
            text("""INSERT INTO usuario_sistema (nombre_usuario, password_hash, rol, id_persona)
                    VALUES (:n, :h, :r, :p) RETURNING id_usuario"""),
            {"n": nombre_usuario, "h": bcrypt.generate_password_hash(contrasena).decode(),
             "r": rol, "p": id_persona},
        ).scalar_one()
        registrar("USUARIOS", "CREAR", "usuario_sistema", id_usuario, f"rol={rol}")
        db.session.commit()
    except IntegrityError as e:
        db.session.rollback()
        return _dato_repetido(e)
    return jsonify(id=id_usuario), 201


@bp.get("/usuarios/<int:id_usuario>")
@requiere_rol("ADMIN")
def ver(id_usuario):
    fila = db.session.execute(text(SQL_LISTA + " WHERE u.id_usuario = :id"),
                              {"id": id_usuario}).mappings().first()
    if fila is None:
        abort(404)
    return jsonify(dict(fila))


@bp.put("/usuarios/<int:id_usuario>")
@requiere_rol("ADMIN")
def actualizar(id_usuario):
    """Actualiza datos personales, activa/desactiva la cuenta o cambia la contraseña."""
    d = request.get_json(silent=True) or {}
    fila = db.session.execute(
        text("SELECT id_persona FROM usuario_sistema WHERE id_usuario = :id"), {"id": id_usuario}
    ).first()
    if fila is None:
        abort(404)
    if id_usuario == current_user.id and d.get("activo") is False:
        abort(400, description="No puede desactivar su propia cuenta")
    try:
        db.session.execute(
            text("""UPDATE persona SET nombres = :nom, apellidos = :ape, correo = :correo,
                        telefono = :tel, direccion = :dir WHERE id_persona = :p"""),
            {"nom": texto(d, "nombres", maximo=100), "ape": texto(d, "apellidos", maximo=100),
             "correo": correo(d),
             "tel": telefono(d),
             "dir": texto(d, "direccion", obligatorio=False), "p": fila.id_persona},
        )
        if "activo" in d:
            db.session.execute(text("UPDATE usuario_sistema SET activo = :a WHERE id_usuario = :id"),
                               {"a": bool(d["activo"]), "id": id_usuario})
        if d.get("contrasena"):
            _validar_contrasena(str(d["contrasena"]))
            db.session.execute(
                text("UPDATE usuario_sistema SET password_hash = :h WHERE id_usuario = :id"),
                {"h": bcrypt.generate_password_hash(str(d["contrasena"])).decode(), "id": id_usuario},
            )
        registrar("USUARIOS", "ACTUALIZAR", "usuario_sistema", id_usuario)
        db.session.commit()
    except IntegrityError as e:
        db.session.rollback()
        return _dato_repetido(e)
    return jsonify(mensaje="Usuario actualizado")


@bp.get("/usuarios/<int:id_contador>/propietarios")
@requiere_rol("ADMIN")
def propietarios_asignados(id_contador):
    filas = db.session.execute(
        text("""SELECT cp.id_propietario AS id, p.nombres, p.apellidos
                FROM contador_propietario cp
                JOIN usuario_sistema u ON u.id_usuario = cp.id_propietario
                JOIN persona p ON p.id_persona = u.id_persona
                WHERE cp.id_contador = :c AND cp.activo
                ORDER BY p.apellidos"""),
        {"c": id_contador},
    ).mappings().all()
    return jsonify([dict(f) for f in filas])


@bp.put("/usuarios/<int:id_contador>/propietarios")
@requiere_rol("ADMIN")
def asignar_propietarios(id_contador):
    """Recibe {"propietarios": [ids]} y deja asignados exactamente esos."""
    d = request.get_json(silent=True) or {}
    ids = d.get("propietarios")
    if not isinstance(ids, list):
        abort(400, description="No se pudo leer la lista de propietarios. Recargue la página e intente otra vez")
    rol = db.session.execute(text("SELECT rol FROM usuario_sistema WHERE id_usuario = :id"),
                             {"id": id_contador}).scalar()
    if rol != "CONTADOR":
        abort(400, description="Solo se asignan propietarios a un contador o asistente")
    for id_p in ids:
        rol_p = db.session.execute(text("SELECT rol FROM usuario_sistema WHERE id_usuario = :id"),
                                   {"id": id_p}).scalar()
        if rol_p != "PROPIETARIO":
            abort(400, description="Uno de los usuarios elegidos no es propietario. Recargue la página")
    db.session.execute(text("UPDATE contador_propietario SET activo = FALSE WHERE id_contador = :c"),
                       {"c": id_contador})
    for id_p in ids:
        db.session.execute(
            text("""INSERT INTO contador_propietario (id_contador, id_propietario, activo)
                    VALUES (:c, :p, TRUE)
                    ON CONFLICT (id_contador, id_propietario) DO UPDATE SET activo = TRUE"""),
            {"c": id_contador, "p": id_p},
        )
    registrar("USUARIOS", "ACTUALIZAR", "contador_propietario", id_contador,
              f"propietarios={ids}")
    db.session.commit()
    return jsonify(mensaje="Asignación guardada")

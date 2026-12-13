"""API-01 Acceso: iniciar y cerrar sesión (RF-01, RNF-02, RNF-11)."""
from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required, login_user, logout_user

from ..servicios.bitacora import registrar
from ..servicios.extensiones import bcrypt, db
from ..servicios.usuario import UsuarioSesion, buscar_por_nombre

bp = Blueprint("acceso", __name__)


@bp.post("/login")
def login():
    datos = request.get_json(silent=True) or {}
    nombre = str(datos.get("usuario", "")).strip()
    contrasena = str(datos.get("contrasena", ""))

    fila = buscar_por_nombre(nombre) if nombre else None
    # Mismo mensaje si el usuario no existe o la contraseña es mala:
    # así no se revela qué usuarios existen.
    if fila is None or not bcrypt.check_password_hash(fila["password_hash"], contrasena):
        return jsonify(error="Usuario o contraseña incorrectos"), 401
    if not fila["activo"]:
        return jsonify(error="La cuenta está desactivada. Consulte al administrador"), 403

    usuario = UsuarioSesion(fila)
    login_user(usuario)
    registrar("ACCESO", "INICIAR_SESION", "usuario_sistema", usuario.id, id_usuario=usuario.id)
    db.session.commit()
    return jsonify(usuario.como_dict())


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    return jsonify(mensaje="Sesión cerrada")


@bp.get("/yo")
@login_required
def yo():
    return jsonify(current_user.como_dict())

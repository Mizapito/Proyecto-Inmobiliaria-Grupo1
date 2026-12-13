"""Usuario con sesión iniciada (Flask-Login)."""
from flask_login import UserMixin
from sqlalchemy import text

from .extensiones import db, login_manager


class UsuarioSesion(UserMixin):
    def __init__(self, fila):
        self.id = fila["id_usuario"]
        self.nombre_usuario = fila["nombre_usuario"]
        self.rol = fila["rol"]            # ADMIN, PROPIETARIO o CONTADOR
        self.nombres = fila["nombres"]
        self.apellidos = fila["apellidos"]
        self.activo = fila["activo"]

    @property
    def is_active(self):
        return self.activo

    def como_dict(self):
        return {
            "id": self.id,
            "nombre_usuario": self.nombre_usuario,
            "rol": self.rol,
            "nombres": self.nombres,
            "apellidos": self.apellidos,
        }


SQL_USUARIO = """
    SELECT u.id_usuario, u.nombre_usuario, u.password_hash, u.rol, u.activo,
           p.nombres, p.apellidos
    FROM usuario_sistema u
    JOIN persona p ON p.id_persona = u.id_persona
"""


def buscar_por_id(id_usuario):
    fila = db.session.execute(
        text(SQL_USUARIO + " WHERE u.id_usuario = :id"), {"id": id_usuario}
    ).mappings().first()
    return fila


def buscar_por_nombre(nombre_usuario):
    return db.session.execute(
        text(SQL_USUARIO + " WHERE u.nombre_usuario = :n"), {"n": nombre_usuario}
    ).mappings().first()


@login_manager.user_loader
def cargar_usuario(id_usuario):
    fila = buscar_por_id(int(id_usuario))
    if fila is None or not fila["activo"]:
        return None
    return UsuarioSesion(fila)

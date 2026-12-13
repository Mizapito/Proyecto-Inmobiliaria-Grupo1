"""COMP-B10 Bitácora de auditoría (RNF-11).

Se llama desde cada módulo DENTRO de la misma transacción que la operación,
así no queda una operación sin su registro.
"""
from flask_login import current_user
from sqlalchemy import text

from .extensiones import db


def registrar(modulo, accion, tabla=None, id_registro=None, detalle=None, id_usuario=None):
    """accion: INICIAR_SESION, CREAR, ACTUALIZAR o ELIMINAR."""
    if id_usuario is None:
        id_usuario = current_user.id
    db.session.execute(
        text("""INSERT INTO bitacora_auditoria
                (id_usuario, modulo, accion, tabla_afectada, id_registro, detalle)
                VALUES (:u, :m, :a, :t, :r, :d)"""),
        {"u": id_usuario, "m": modulo, "a": accion, "t": tabla, "r": id_registro, "d": detalle},
    )

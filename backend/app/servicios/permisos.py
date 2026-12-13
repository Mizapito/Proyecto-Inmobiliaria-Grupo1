"""COMP-B09 Seguridad y roles (RF-02, RNF-01).

Regla principal (DADS §10): los dueños de un inmueble salen SIEMPRE de la
tabla inmueble_propietario (copropietarios, CR-05). La columna
inmueble.id_propietario solo dice quién lo registró.

  - ADMIN:       ve todos los inmuebles.
  - PROPIETARIO: ve los inmuebles donde aparece en inmueble_propietario.
  - CONTADOR:    ve los inmuebles de los propietarios que el administrador
                 le asignó en contador_propietario (CR-04).
"""
from functools import wraps

from flask import abort
from flask_login import current_user, login_required
from sqlalchemy import text

from .extensiones import db


def requiere_rol(*roles):
    """Decorador: exige sesión y uno de los roles indicados; si no, 403."""
    def decorador(funcion):
        @wraps(funcion)
        @login_required
        def envoltura(*args, **kwargs):
            if current_user.rol not in roles:
                abort(403)
            return funcion(*args, **kwargs)
        return envoltura
    return decorador


def filtro_inmuebles_visibles():
    """Devuelve (condición SQL, parámetros) para filtrar inmueble i."""
    if current_user.rol == "ADMIN":
        return "TRUE", {}
    if current_user.rol == "PROPIETARIO":
        return (
            "i.id_inmueble IN (SELECT ip.id_inmueble FROM inmueble_propietario ip "
            "WHERE ip.id_propietario = :yo)",
            {"yo": current_user.id},
        )
    if current_user.rol == "CONTADOR":
        return (
            "i.id_inmueble IN (SELECT ip.id_inmueble FROM inmueble_propietario ip "
            "JOIN contador_propietario cp ON cp.id_propietario = ip.id_propietario "
            "AND cp.activo WHERE cp.id_contador = :yo)",
            {"yo": current_user.id},
        )
    return "FALSE", {}


def puede_ver_inmueble(id_inmueble):
    condicion, params = filtro_inmuebles_visibles()
    params = dict(params, id=id_inmueble)
    fila = db.session.execute(
        text(f"SELECT 1 FROM inmueble i WHERE i.id_inmueble = :id AND {condicion}"), params
    ).first()
    return fila is not None


def es_dueno(id_inmueble):
    fila = db.session.execute(
        text("SELECT 1 FROM inmueble_propietario WHERE id_inmueble = :i AND id_propietario = :u"),
        {"i": id_inmueble, "u": current_user.id},
    ).first()
    return fila is not None


def puede_editar_inmueble(id_inmueble):
    """Edita el administrador o un dueño. El contador solo consulta (RF-02).
    En el I2 la edición del administrador pasará por aprobación del dueño (RF-07)."""
    if current_user.rol == "ADMIN":
        return True
    if current_user.rol == "PROPIETARIO":
        return es_dueno(id_inmueble)
    return False


# ---------------------------------------------------------------------------
# Incremento 1, parte 2: inquilinos y administradores externos pertenecen a
# un propietario (columna id_propietario). Estas funciones dicen qué
# propietarios puede atender el usuario con sesión.
# ---------------------------------------------------------------------------

def filtro_propietarios_visibles(columna):
    """(condición SQL, parámetros) sobre una columna que guarda un id de propietario."""
    if current_user.rol == "ADMIN":
        return "TRUE", {}
    if current_user.rol == "PROPIETARIO":
        return f"{columna} = :yo", {"yo": current_user.id}
    if current_user.rol == "CONTADOR":
        return (
            f"{columna} IN (SELECT cp.id_propietario FROM contador_propietario cp "
            "WHERE cp.id_contador = :yo AND cp.activo)",
            {"yo": current_user.id},
        )
    return "FALSE", {}


def puede_atender_propietario(id_propietario):
    condicion, params = filtro_propietarios_visibles("u.id_usuario")
    fila = db.session.execute(
        text(f"SELECT 1 FROM usuario_sistema u WHERE u.id_usuario = :p "
             f"AND u.rol = 'PROPIETARIO' AND {condicion}"),
        dict(params, p=id_propietario),
    ).first()
    return fila is not None


def propietario_es_dueno(id_propietario, id_inmueble):
    fila = db.session.execute(
        text("SELECT 1 FROM inmueble_propietario WHERE id_inmueble = :i AND id_propietario = :p"),
        {"i": id_inmueble, "p": id_propietario},
    ).first()
    return fila is not None


def dueno_que_atiende(id_inmueble):
    """Dueño del inmueble para quien se registra un inquilino o administrador externo.
    Con copropietarios (CR-05) el contador puede atender solo a uno de ellos: se elige uno que
    sí atienda, primero el que registró el inmueble. None si no atiende a ninguno."""
    condicion, params = filtro_propietarios_visibles("ip.id_propietario")
    return db.session.execute(
        text(f"""SELECT ip.id_propietario FROM inmueble_propietario ip
                 JOIN inmueble i ON i.id_inmueble = ip.id_inmueble
                 WHERE ip.id_inmueble = :i AND {condicion}
                 ORDER BY (ip.id_propietario = i.id_propietario) DESC, ip.id_propietario LIMIT 1"""),
        dict(params, i=id_inmueble),
    ).scalar()


def puede_registrar_en_inmueble(id_inmueble):
    """RF-02: contratos, cobros y egresos los registran el administrador, un dueño
    o el contador asignado (el contador NO edita el inmueble ni lo elimina)."""
    if not puede_ver_inmueble(id_inmueble):
        return False
    if current_user.rol in ("ADMIN", "CONTADOR"):
        return True
    return es_dueno(id_inmueble)

"""Datos de personas EXTERNAS: inquilinos (RF-06) y administradores externos (RF-14).

Los dos comparten la tabla persona (CR-06) con tipo_usuario = 'EXTERNO'.
Pueden ser persona NATURAL (cédula o pasaporte, con apellidos) o EMPRESA (RUC).
Cada inquilino o administrador externo pertenece a un propietario
(columna id_propietario), así un propietario no ve los de otro (RNF-01).
"""
from flask import abort
from sqlalchemy import text

from .extensiones import db
from .validar import (correo as leer_correo, error_campo, identificacion as validar_identificacion, opcion,
                      telefono, texto)

TIPOS_PERSONA = ("NATURAL", "EMPRESA")
TIPOS_IDENTIFICACION = ("CEDULA", "RUC", "PASAPORTE")

# Columnas de persona que se devuelven junto al inquilino o administrador
COLUMNAS_PERSONA = """p.tipo_persona, p.tipo_identificacion, p.identificacion, p.nombres,
    p.apellidos, p.correo, p.telefono, p.direccion,
    TRIM(p.nombres || ' ' || COALESCE(p.apellidos, '')) AS nombre_completo"""


def leer_persona(d):
    """Valida los datos de la ficha y los devuelve listos para guardar."""
    tipo_persona = opcion(d, "tipo_persona", TIPOS_PERSONA, "NATURAL")
    tipo_ident = opcion(d, "tipo_identificacion", TIPOS_IDENTIFICACION,
                        "RUC" if tipo_persona == "EMPRESA" else "CEDULA")
    identificacion = texto(d, "identificacion", maximo=20)
    if tipo_persona == "EMPRESA" and tipo_ident != "RUC":
        error_campo("tipo_identificacion", "Una empresa se registra con RUC. Elija RUC en «Documento»")
    validar_identificacion(tipo_ident, identificacion)
    apellidos = texto(d, "apellidos", obligatorio=(tipo_persona == "NATURAL"), maximo=100)
    correo = leer_correo(d)
    return {
        "tp": tipo_persona,
        "ti": tipo_ident,
        "ident": identificacion,
        "nom": texto(d, "nombres", maximo=100),  # para una empresa: la razón social
        "ape": apellidos if tipo_persona == "NATURAL" else None,
        "correo": correo,
        "tel": telefono(d),
        "dir": texto(d, "direccion", obligatorio=False),
    }


def obtener_o_crear_persona(datos):
    """Si ya existe una persona externa con esa identificación (por ejemplo, el
    mismo inquilino de dos propietarios), se reutiliza; si no, se crea."""
    fila = db.session.execute(
        text("SELECT id_persona, tipo_usuario FROM persona WHERE identificacion = :i"),
        {"i": datos["ident"]},
    ).first()
    if fila is not None:
        if fila.tipo_usuario != "EXTERNO":
            error_campo("identificacion", "Ese número de documento ya es de un usuario del sistema "
                                          "(propietario, contador o administrador). Revise que esté bien escrito")
        return fila.id_persona
    return db.session.execute(
        text("""INSERT INTO persona (tipo_usuario, tipo_persona, tipo_identificacion,
                    identificacion, nombres, apellidos, correo, telefono, direccion)
                VALUES ('EXTERNO', :tp, :ti, :ident, :nom, :ape, :correo, :tel, :dir)
                RETURNING id_persona"""),
        datos,
    ).scalar_one()


def actualizar_persona(id_persona, datos):
    db.session.execute(
        text("""UPDATE persona SET tipo_persona = :tp, tipo_identificacion = :ti,
                    identificacion = :ident, nombres = :nom, apellidos = :ape,
                    correo = :correo, telefono = :tel, direccion = :dir
                WHERE id_persona = :id AND tipo_usuario = 'EXTERNO'"""),
        dict(datos, id=id_persona),
    )

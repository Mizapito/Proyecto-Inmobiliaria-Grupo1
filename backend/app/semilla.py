"""Datos de ejemplo (sintéticos) para probar en local.

    docker compose exec backend flask --app wsgi crear-datos-demo

NO usar en el servidor de producción. Las credenciales son las del
prototipo de Figma.
"""
import click
from sqlalchemy import text

from .servicios.extensiones import bcrypt, db

USUARIOS_DEMO = [
    # nombre_usuario, contraseña, rol, nombres, apellidos, cédula, correo
    ("admin.sistema", "Admin#2026", "ADMIN", "Paola", "Ríos", "0900000001", "admin@ejemplo.test"),
    ("carlos.perez", "Prop#2026", "PROPIETARIO", "Carlos", "Pérez", "0900000002", "carlos@ejemplo.test"),
    ("maria.perez", "Prop#2026", "PROPIETARIO", "María", "Pérez", "0900000003", "maria@ejemplo.test"),
    ("jorge.vera", "Prop#2026", "PROPIETARIO", "Jorge", "Vera", "0900000004", "jorge@ejemplo.test"),
    ("ana.torres", "Cont#2026", "CONTADOR", "Ana", "Torres", "0900000005", "ana@ejemplo.test"),
]

INMUEBLES_DEMO = [
    # nombre, ubicación, m2, precio, año, amoblado, modalidad, dueños
    ("Casa Quito Norte", "Quito, La Carolina", "120.50", "85000.00", 2019, True, "TEMPORAL",
     ["carlos.perez", "maria.perez"]),
    ("Departamento Cumbayá", "Quito, Cumbayá", "75.00", "62000.00", 2021, False, "TRADICIONAL",
     ["carlos.perez"]),
    ("Suite Guayaquil", "Guayaquil, Urdesa", "48.00", "45000.00", 2022, True, "TEMPORAL",
     ["jorge.vera"]),
]


def cargar_demo():
    ids = {}
    for nombre, clave, rol, nombres, apellidos, cedula, correo in USUARIOS_DEMO:
        existe = db.session.execute(
            text("SELECT id_usuario FROM usuario_sistema WHERE nombre_usuario = :n"), {"n": nombre}
        ).scalar()
        if existe:
            ids[nombre] = existe
            continue
        id_persona = db.session.execute(
            text("""INSERT INTO persona (tipo_usuario, identificacion, nombres, apellidos, correo)
                    VALUES ('SISTEMA', :c, :n, :a, :e) RETURNING id_persona"""),
            {"c": cedula, "n": nombres, "a": apellidos, "e": correo},
        ).scalar_one()
        ids[nombre] = db.session.execute(
            text("""INSERT INTO usuario_sistema (nombre_usuario, password_hash, rol, id_persona)
                    VALUES (:n, :h, :r, :p) RETURNING id_usuario"""),
            {"n": nombre, "h": bcrypt.generate_password_hash(clave).decode(), "r": rol, "p": id_persona},
        ).scalar_one()

    # La contadora Ana atiende solo a Carlos (CR-04)
    db.session.execute(
        text("""INSERT INTO contador_propietario (id_contador, id_propietario)
                VALUES (:c, :p) ON CONFLICT DO NOTHING"""),
        {"c": ids["ana.torres"], "p": ids["carlos.perez"]},
    )

    for nombre, ubic, m2, precio, anio, amob, modalidad, duenos in INMUEBLES_DEMO:
        if db.session.execute(text("SELECT 1 FROM inmueble WHERE nombre = :n"), {"n": nombre}).first():
            continue
        id_i = db.session.execute(
            text("""INSERT INTO inmueble (id_propietario, nombre, ubicacion, metros_cuadrados, precio,
                        anio_adquisicion, es_amoblado, modalidad_actual)
                    VALUES (:d, :n, :u, :m2, :p, :a, :am, :mod) RETURNING id_inmueble"""),
            {"d": ids[duenos[0]], "n": nombre, "u": ubic, "m2": m2, "p": precio, "a": anio,
             "am": amob, "mod": modalidad},
        ).scalar_one()
        for dueno in duenos:
            db.session.execute(
                text("INSERT INTO inmueble_propietario (id_inmueble, id_propietario) VALUES (:i, :p)"),
                {"i": id_i, "p": ids[dueno]},
            )
        db.session.execute(
            text("""INSERT INTO historial_modalidad (id_inmueble, modalidad, fecha_inicio, observacion)
                    VALUES (:i, :m, CURRENT_DATE, 'Modalidad inicial')"""),
            {"i": id_i, "m": modalidad},
        )
    db.session.commit()
    return ids


def registrar_comandos(app):
    @app.cli.command("crear-datos-demo")
    def crear_datos_demo():
        """Crea usuarios e inmuebles de ejemplo (solo para pruebas locales)."""
        cargar_demo()
        click.echo("Datos de ejemplo listos. Usuarios: admin.sistema, carlos.perez, "
                   "maria.perez, jorge.vera, ana.torres")

"""Prepara una base de datos SOLO para pruebas (inmobiliaria_pruebas).

Se borra y se vuelve a crear en cada corrida con los 4 scripts de db/,
así las pruebas no tocan los datos de desarrollo ni el servidor de producción.

Variables:
  PRUEBAS_DB_ADMIN  conexión con permiso para crear bases
                    (por defecto la del contenedor db del docker-compose)
  SQL_DIR           carpeta con los scripts .sql (por defecto ../db o /db)
"""
import os
import tempfile
from pathlib import Path

import psycopg2
import pytest

from app import crear_app
from app.servicios.extensiones import db
from app.semilla import cargar_demo

ADMIN_URL = os.environ.get(
    "PRUEBAS_DB_ADMIN", "postgresql://inmobiliaria:inmobiliaria@db:5432/postgres")
NOMBRE_BD = "inmobiliaria_pruebas"
SCRIPTS = [
    "schema.sql",
    "schema_cambios_2026-12-02.sql",
    "schema_cambio_copropietarios_2026-12-03.sql",
    "schema_cambio_persona_2026-12-04.sql",
    "schema_cambio_validaciones_2026-12-10.sql",
]


def _carpeta_sql():
    candidatos = [os.environ.get("SQL_DIR"), Path(__file__).resolve().parents[2] / "db", "/db"]
    for c in candidatos:
        if c and (Path(c) / "schema.sql").exists():
            return Path(c)
    raise RuntimeError("No encuentro la carpeta db/ con schema.sql; use la variable SQL_DIR")


def _url_bd_pruebas():
    base, _ = ADMIN_URL.rsplit("/", 1)
    return f"{base}/{NOMBRE_BD}"


@pytest.fixture(scope="session")
def app():
    con = psycopg2.connect(ADMIN_URL)
    con.autocommit = True
    with con.cursor() as cur:
        cur.execute(f"DROP DATABASE IF EXISTS {NOMBRE_BD} WITH (FORCE)")
        cur.execute(f"CREATE DATABASE {NOMBRE_BD}")
    con.close()

    carpeta = _carpeta_sql()
    con = psycopg2.connect(_url_bd_pruebas())
    with con, con.cursor() as cur:
        for nombre in SCRIPTS:
            cur.execute((carpeta / nombre).read_text(encoding="utf-8"))
    con.close()

    aplicacion = crear_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": _url_bd_pruebas(),
                            # los PDF de prueba van a una carpeta temporal
                            "CARPETA_DOCUMENTOS": tempfile.mkdtemp(prefix="docs_pruebas_")})
    with aplicacion.app_context():
        aplicacion.config["IDS_DEMO"] = cargar_demo()
    yield aplicacion
    with aplicacion.app_context():
        db.engine.dispose()


@pytest.fixture
def ids(app):
    return app.config["IDS_DEMO"]


def _cliente(app, usuario=None, clave=None):
    c = app.test_client()
    if usuario:
        r = c.post("/api/v1/auth/login", json={"usuario": usuario, "contrasena": clave})
        assert r.status_code == 200, r.get_json()
    return c


@pytest.fixture
def anonimo(app):
    return _cliente(app)


@pytest.fixture
def admin(app):
    return _cliente(app, "admin.sistema", "Admin#2026")


@pytest.fixture
def carlos(app):
    return _cliente(app, "carlos.perez", "Prop#2026")


@pytest.fixture
def maria(app):
    return _cliente(app, "maria.perez", "Prop#2026")


@pytest.fixture
def jorge(app):
    return _cliente(app, "jorge.vera", "Prop#2026")


@pytest.fixture
def ana(app):
    return _cliente(app, "ana.torres", "Cont#2026")


def id_de(cliente, nombre):
    """Busca el id de un inmueble por nombre en la lista que ve ese cliente."""
    for i in cliente.get("/api/v1/inmuebles").get_json():
        if i["nombre"] == nombre:
            return i["id"]
    return None

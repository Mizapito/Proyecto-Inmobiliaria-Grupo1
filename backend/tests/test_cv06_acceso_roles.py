"""CV-06 · Inicio de sesión, roles y contraseñas (RF-01, RF-02, RF-03, RNF-02, RNF-11)."""
from sqlalchemy import text

from app.servicios.extensiones import db


def test_sin_sesion_responde_401(anonimo):
    assert anonimo.get("/api/v1/inmuebles").status_code == 401
    assert anonimo.get("/api/v1/usuarios").status_code == 401


def test_login_correcto_devuelve_rol(app):
    c = app.test_client()
    r = c.post("/api/v1/auth/login", json={"usuario": "carlos.perez", "contrasena": "Prop#2026"})
    assert r.status_code == 200
    assert r.get_json()["rol"] == "PROPIETARIO"


def test_login_con_clave_mala_responde_401(app):
    c = app.test_client()
    r = c.post("/api/v1/auth/login", json={"usuario": "carlos.perez", "contrasena": "otra"})
    assert r.status_code == 401
    r = c.post("/api/v1/auth/login", json={"usuario": "no.existe", "contrasena": "x"})
    assert r.status_code == 401


def test_contrasenas_guardadas_con_bcrypt(app):
    with app.app_context():
        hashes = db.session.execute(text("SELECT password_hash FROM usuario_sistema")).scalars().all()
    assert hashes
    for h in hashes:
        assert h.startswith("$2"), "la contraseña debe guardarse como hash bcrypt"
        assert "#2026" not in h


def test_solo_el_admin_gestiona_usuarios(admin, carlos, ana):
    assert admin.get("/api/v1/usuarios").status_code == 200
    assert carlos.get("/api/v1/usuarios").status_code == 403
    assert ana.get("/api/v1/usuarios").status_code == 403


def test_admin_crea_y_desactiva_contador(app, admin):
    nuevo = {"rol": "CONTADOR", "nombre_usuario": "luis.mora", "contrasena": "Clave#2026",
             "nombres": "Luis", "apellidos": "Mora", "identificacion": "0900000099",
             "correo": "luis@ejemplo.test"}
    r = admin.post("/api/v1/usuarios", json=nuevo)
    assert r.status_code == 201
    id_nuevo = r.get_json()["id"]

    c = app.test_client()
    assert c.post("/api/v1/auth/login",
                  json={"usuario": "luis.mora", "contrasena": "Clave#2026"}).status_code == 200

    datos = dict(nuevo, activo=False)
    assert admin.put(f"/api/v1/usuarios/{id_nuevo}", json=datos).status_code == 200
    c2 = app.test_client()
    r = c2.post("/api/v1/auth/login", json={"usuario": "luis.mora", "contrasena": "Clave#2026"})
    assert r.status_code == 403  # cuenta desactivada


def test_identificacion_repetida_responde_409(admin):
    r = admin.post("/api/v1/usuarios", json={
        "rol": "PROPIETARIO", "nombre_usuario": "otro.carlos", "contrasena": "Clave#2026",
        "nombres": "Otro", "apellidos": "Carlos", "identificacion": "0900000002",
        "correo": "otro@ejemplo.test"})
    assert r.status_code == 409


def test_login_queda_en_bitacora(app, carlos):
    with app.app_context():
        n = db.session.execute(text(
            "SELECT count(*) FROM bitacora_auditoria b JOIN usuario_sistema u "
            "ON u.id_usuario = b.id_usuario WHERE u.nombre_usuario = 'carlos.perez' "
            "AND b.accion = 'INICIAR_SESION'")).scalar()
    assert n >= 1

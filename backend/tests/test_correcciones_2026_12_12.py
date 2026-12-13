"""Correcciones del 12/12/2026 (revisión del equipo).

  - El contador o asistente registra inquilinos, también desde Contratos y con copropietarios.
  - Los errores dicen en qué campo está el problema y con palabras que entienda cualquier persona.
  - Los números no aceptan la letra «e»; cédula y RUC solo números; pasaporte letras y números.
"""
import pytest

from conftest import _cliente, id_de


def _ficha(identificacion, **extra):
    return dict({"tipo_persona": "NATURAL", "tipo_identificacion": "CEDULA", "identificacion": identificacion,
                 "nombres": "Rosa", "apellidos": "Mena", "correo": "rosa@ejemplo.ec"}, **extra)


def _contador(app, admin, usuario, cedula, propietarios):
    r = admin.post("/api/v1/usuarios", json={
        "rol": "CONTADOR", "nombre_usuario": usuario, "contrasena": "Clave#2026", "nombres": "Conta",
        "apellidos": "Prueba", "identificacion": cedula, "correo": f"{usuario}@ejemplo.test"})
    assert r.status_code == 201, r.get_json()
    r = admin.put(f"/api/v1/usuarios/{r.get_json()['id']}/propietarios", json={"propietarios": propietarios})
    assert r.status_code == 200
    return _cliente(app, usuario, "Clave#2026")


def test_contador_registra_inquilino_de_su_propietario(ana, ids):
    r = ana.post("/api/v1/inquilinos", json=_ficha("1750000001", id_propietario=ids["carlos.perez"]))
    assert r.status_code == 201, r.get_json()
    assert "1750000001" in [i["identificacion"] for i in ana.get("/api/v1/inquilinos").get_json()]


def test_contador_registra_inquilino_desde_el_contrato_con_copropietarios(app, admin, ids):
    """Casa Quito Norte la registró Carlos, pero este contador atiende solo a María (copropietaria)."""
    conta = _contador(app, admin, "conta.maria", "1750000010", [ids["maria.perez"]])
    r = conta.post("/api/v1/inquilinos", json=_ficha("1750000011", id_inmueble=id_de(conta, "Casa Quito Norte")))
    assert r.status_code == 201, r.get_json()
    ficha = conta.get(f"/api/v1/inquilinos/{r.get_json()['id']}").get_json()
    assert ficha["id_propietario"] == ids["maria.perez"]


def test_contador_no_registra_para_un_propietario_ajeno(ana, jorge, ids):
    assert ana.post("/api/v1/inquilinos", json=_ficha(
        "1750000012", id_propietario=ids["jorge.vera"])).status_code == 403
    assert ana.post("/api/v1/inquilinos", json=_ficha(
        "1750000012", id_inmueble=id_de(jorge, "Suite Guayaquil"))).status_code == 403


def test_contador_sin_propietarios_recibe_la_explicacion(app, admin):
    conta = _contador(app, admin, "conta.nuevo", "1750000020", [])
    r = conta.post("/api/v1/inquilinos", json=_ficha("1750000021", id_propietario=0))
    assert r.status_code == 400
    assert "propietarios asignados" in r.get_json()["error"]


def test_inquilino_eliminado_se_puede_volver_a_registrar(carlos):
    id_inq = carlos.post("/api/v1/inquilinos", json=_ficha("1750000030")).get_json()["id"]
    r = carlos.post("/api/v1/inquilinos", json=_ficha("1750000030"))
    assert r.status_code == 409 and r.get_json()["campo"] == "identificacion"
    assert carlos.delete(f"/api/v1/inquilinos/{id_inq}").status_code == 200
    r = carlos.post("/api/v1/inquilinos", json=_ficha("1750000030", nombres="Rosa María"))
    assert r.status_code == 201 and r.get_json()["id"] == id_inq
    assert carlos.get(f"/api/v1/inquilinos/{id_inq}").get_json()["nombres"] == "Rosa María"


@pytest.mark.parametrize("cambio, campo", [
    ({"identificacion": "17500ABC01"}, "identificacion"),
    ({"tipo_identificacion": "RUC", "identificacion": "17500000010AB"}, "identificacion"),
    ({"tipo_identificacion": "PASAPORTE", "identificacion": "AB-123"}, "identificacion"),
    ({"correo": "sin-arroba"}, "correo"), ({"telefono": "12"}, "telefono"), ({"nombres": ""}, "nombres"),
])
def test_el_error_dice_el_campo(carlos, cambio, campo):
    r = carlos.post("/api/v1/inquilinos", json=dict(_ficha("1750000040"), **cambio))
    assert r.status_code == 400 and r.get_json()["campo"] == campo


def test_pasaporte_con_letras_y_numeros(carlos):
    assert carlos.post("/api/v1/inquilinos", json=_ficha(
        "AB123456", tipo_identificacion="PASAPORTE")).status_code == 201


@pytest.mark.parametrize("valor", ["1e5", "NaN", "Infinity", "abc", "", "99999999999999"])
def test_numeros_sin_letra_e(admin, ids, valor):
    r = admin.post("/api/v1/inmuebles", json={
        "nombre": "X", "ubicacion": "Quito", "metros_cuadrados": "30", "precio": valor, "anio_adquisicion": 2020,
        "es_amoblado": False, "modalidad_actual": "TRADICIONAL", "id_propietario": ids["carlos.perez"]})
    assert r.status_code == 400, r.get_json()
    assert r.get_json()["campo"] == "precio"
    assert "«precio»" not in r.get_json()["error"]      # se muestra el nombre de la pantalla


def test_monto_que_empieza_con_punto(carlos):
    r = carlos.post("/api/v1/egresos", data={"id_inmueble": id_de(carlos, "Departamento Cumbayá"),
                                             "categoria": "AGUA", "fecha_egreso": "2026-12-01", "monto": ".5"})
    assert r.status_code == 201, r.get_json()


def test_usuario_repetido_dice_cual_dato(admin):
    base = {"rol": "PROPIETARIO", "nombre_usuario": "carlos.perez", "contrasena": "Clave#2026", "nombres": "O",
            "apellidos": "C", "identificacion": "1750000050", "correo": "nuevo50@ejemplo.test"}
    for cambio, campo in (({}, "nombre_usuario"), ({"correo": "carlos@ejemplo.test"}, "correo"),
                          ({"identificacion": "0900000002"}, "identificacion")):
        r = admin.post("/api/v1/usuarios", json=dict(base, **cambio))
        assert r.status_code == 409 and r.get_json()["campo"] == campo

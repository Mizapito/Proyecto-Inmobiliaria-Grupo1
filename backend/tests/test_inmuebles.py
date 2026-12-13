"""Pruebas del módulo de inmuebles (RF-04, RF-05, RNF-04)."""
from conftest import id_de

NUEVO = {"nombre": "Local Centro", "ubicacion": "Quito, Centro", "metros_cuadrados": "33.25",
         "precio": "41000.10", "anio_adquisicion": 2018, "es_amoblado": False,
         "modalidad_actual": "TRADICIONAL"}


def test_propietario_registra_inmueble(jorge):
    r = jorge.post("/api/v1/inmuebles", json=NUEVO)
    assert r.status_code == 201
    i = jorge.get(f"/api/v1/inmuebles/{r.get_json()['id']}").get_json()
    assert i["precio"] == "41000.10"          # RNF-04: sin redondeos
    assert i["metros_cuadrados"] == "33.25"


def test_datos_invalidos_responden_400(jorge):
    malo = dict(NUEVO, metros_cuadrados="0")
    assert jorge.post("/api/v1/inmuebles", json=malo).status_code == 400
    malo = dict(NUEVO, nombre="")
    assert jorge.post("/api/v1/inmuebles", json=malo).status_code == 400
    malo = dict(NUEVO, modalidad_actual="OTRA")
    assert jorge.post("/api/v1/inmuebles", json=malo).status_code == 400


def test_contadora_no_registra_inmuebles(ana):
    assert ana.post("/api/v1/inmuebles", json=NUEVO).status_code == 403


def test_cambio_de_modalidad_guarda_historial(carlos, admin):
    id_dep = id_de(admin, "Departamento Cumbayá")
    r = carlos.put(f"/api/v1/inmuebles/{id_dep}/modalidad",
                   json={"modalidad": "TEMPORAL", "observacion": "Pasa a Airbnb"})
    assert r.status_code == 200
    hist = carlos.get(f"/api/v1/inmuebles/{id_dep}/historial").get_json()
    assert [h["modalidad"] for h in hist][:2] == ["TEMPORAL", "TRADICIONAL"]
    assert hist[1]["fecha_fin"] is not None   # la anterior queda cerrada, no se borra


def test_admin_agrega_copropietario(admin, jorge, ids):
    id_suite = id_de(admin, "Suite Guayaquil")
    r = admin.post(f"/api/v1/inmuebles/{id_suite}/propietarios",
                   json={"id_propietario": ids["maria.perez"]})
    assert r.status_code == 201
    assert "María" in jorge.get(f"/api/v1/inmuebles/{id_suite}").get_json()["propietarios"]

"""Corregir ingresos y egresos ya guardados (12/12/2026).

Los tres roles que registran (administrador, propietario y contador asignado) pueden corregirlos.
Quien no atiende el inmueble no puede. Cada corrección queda en la bitácora.
"""
from datetime import date

import pytest

from conftest import id_de
from test_i1_parte2 import _contrato_trad, _inquilino

_hechos = {}
_rondas = [0]   # cada ronda crea su propio inquilino y contrato (otra cédula y otro año)


def _primer(cliente, ruta):
    """Un cobro o un egreso de Carlos creado para estas pruebas (no depende del orden de los archivos)."""
    if not _hechos:
        _rondas[0] += 1
        n = _rondas[0]
        cumbaya = id_de(cliente, "Departamento Cumbayá")
        id_inq = _inquilino(cliente, f"170000090{n}").get_json()["id"]
        id_c = _contrato_trad(cliente, cumbaya, id_inq, f"{2035 + n}-01-01", f"{2035 + n}-12-31").get_json()["id"]
        r = cliente.post("/api/v1/cobros", json={"id_contrato_trad": id_c, "concepto": "RENTA_MENSUAL",
                                                  "anio": 2026, "mes": 1, "monto": "450", "fecha_pago": "2026-01-05"})
        assert r.status_code == 201, r.get_json()
        _hechos["cobros"] = r.get_json()["id"]
        r = cliente.post("/api/v1/egresos", data={"id_inmueble": str(cumbaya), "categoria": "AGUA",
                                                   "monto": "10", "fecha_egreso": "2026-02-10"})
        assert r.status_code == 201, r.get_json()
        _hechos["egresos"] = r.get_json()["id"]
    return next(x for x in cliente.get(f"/api/v1/{ruta}").get_json() if x["id"] == _hechos[ruta])


@pytest.mark.parametrize("quien", ["admin", "carlos", "ana"])
def test_corrige_un_egreso(request, carlos, quien):
    cliente = request.getfixturevalue(quien)
    e = _primer(carlos, "egresos")
    r = cliente.put(f"/api/v1/egresos/{e['id']}", data={
        "id_inmueble": e["id_inmueble"], "categoria": "MANTENIMIENTO", "fecha_egreso": e["fecha_egreso"],
        "monto": "77.70", "numero_factura": "001-009", "descripcion": "corregido"})
    assert r.status_code == 200, r.get_json()
    assert r.get_json()["asumido_por"] == "PROPIETARIO"          # RF-22 se vuelve a calcular
    nuevo = next(x for x in carlos.get("/api/v1/egresos").get_json() if x["id"] == e["id"])
    assert float(nuevo["monto"]) == 77.70 and nuevo["descripcion"] == "corregido"
    assert nuevo["tiene_comprobante"] == e["tiene_comprobante"]  # sin archivo nuevo se conserva


@pytest.mark.parametrize("quien", ["admin", "carlos", "ana"])
def test_corrige_un_ingreso(request, carlos, quien):
    cliente = request.getfixturevalue(quien)
    c = _primer(carlos, "cobros")
    r = cliente.put(f"/api/v1/cobros/{c['id']}", json={
        "concepto": c["concepto"], "anio": c["anio"], "mes": c["mes"], "monto": "123.45",
        "fecha_pago": c["fecha_pago"], "observacion": "corregido"})
    assert r.status_code == 200, r.get_json()
    nuevo = next(x for x in carlos.get("/api/v1/cobros").get_json() if x["id"] == c["id"])
    assert float(nuevo["monto"]) == 123.45 and nuevo["observacion"] == "corregido"


def test_quien_no_atiende_el_inmueble_no_corrige(carlos, jorge):
    e = _primer(carlos, "egresos")
    c = _primer(carlos, "cobros")
    assert jorge.put(f"/api/v1/egresos/{e['id']}", data={
        "id_inmueble": e["id_inmueble"], "categoria": "AGUA", "fecha_egreso": e["fecha_egreso"],
        "monto": "1"}).status_code == 403
    assert jorge.put(f"/api/v1/cobros/{c['id']}", json={
        "concepto": "GARANTIA", "monto": "1", "fecha_pago": c["fecha_pago"]}).status_code == 403


def test_la_correccion_valida_igual_que_el_registro(carlos):
    e = _primer(carlos, "egresos")
    r = carlos.put(f"/api/v1/egresos/{e['id']}", data={
        "id_inmueble": e["id_inmueble"], "categoria": "AGUA", "fecha_egreso": "2999-01-01", "monto": "1e5"})
    assert r.status_code == 400 and r.get_json()["campo"] in ("fecha_egreso", "monto")
    c = _primer(carlos, "cobros")
    r = carlos.put(f"/api/v1/cobros/{c['id']}", json={
        "concepto": "RENTA_MENSUAL", "anio": date.today().year, "mes": 13, "monto": "5", "fecha_pago": c["fecha_pago"]})
    assert r.status_code == 400 and r.get_json()["campo"] == "mes"


def test_no_existe(carlos):
    assert carlos.put("/api/v1/cobros/999999", json={}).status_code == 404
    assert carlos.put("/api/v1/egresos/999999", data={}).status_code == 404


def test_eliminar_ingreso_y_egreso(carlos, ana, jorge):
    """El contador asignado y el propietario eliminan; un propietario ajeno no."""
    _hechos.clear()
    c = _primer(carlos, "cobros")
    e = _primer(carlos, "egresos")
    assert jorge.delete(f"/api/v1/cobros/{c['id']}").status_code == 403
    assert jorge.delete(f"/api/v1/egresos/{e['id']}").status_code == 403
    assert ana.delete(f"/api/v1/cobros/{c['id']}").status_code == 200
    assert carlos.delete(f"/api/v1/egresos/{e['id']}").status_code == 200
    assert c["id"] not in [x["id"] for x in carlos.get("/api/v1/cobros").get_json()]
    assert e["id"] not in [x["id"] for x in carlos.get("/api/v1/egresos").get_json()]
    assert carlos.delete(f"/api/v1/cobros/{c['id']}").status_code == 404

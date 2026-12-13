"""Correcciones de la sesión de validación con la Ing. (10/12/2026, RVAL v0.3).

  INC-12  El teléfono aceptaba 11 ceros: ahora solo números, 9 o 10 dígitos (API y base de datos).
  INC-13  Fecha de fin anterior a la de inicio: se rechaza (ya lo hacía el servidor; se vuelve a probar).
  INC-15  Egresos en varias filas con un solo «Guardar» (/egresos/lote): todas o ninguna.
"""
import io
import json

import pytest
from sqlalchemy import text

from conftest import id_de
from app.servicios.extensiones import db

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def _inmueble(cliente, nombre, modalidad):
    """Inmueble propio de estas pruebas (otras pruebas cambian la modalidad de los de la semilla)."""
    r = cliente.post("/api/v1/inmuebles", json={
        "nombre": nombre, "ubicacion": "Quito", "metros_cuadrados": "30", "precio": "60000",
        "anio_adquisicion": 2020, "es_amoblado": False, "modalidad_actual": modalidad})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["id"]


def _inquilino(cliente, cedula, telefono):
    return cliente.post("/api/v1/inquilinos", json={
        "tipo_persona": "NATURAL", "identificacion": cedula, "nombres": "Eliana",
        "apellidos": "Jerez", "correo": f"eliana{cedula}@gmail.com", "telefono": telefono,
        "direccion": "Calle Guayas"})


@pytest.mark.parametrize("telefono", ["00000000000", "099-123-4567", "12345", "abcdefghij"])
def test_inc12_telefono_mal_escrito_se_rechaza(carlos, telefono):
    r = _inquilino(carlos, "1717000001", telefono)
    assert r.status_code == 400
    assert "teléfono" in r.get_json()["error"].lower()


def test_inc12_telefono_valido_10_o_9_digitos(carlos):
    assert _inquilino(carlos, "1717000002", "0991234567").status_code == 201
    assert _inquilino(carlos, "1717000003", "022345678").status_code == 201


def test_inc12_la_base_tambien_rechaza_el_telefono(app):
    """Aunque alguien salte la API, la regla chk_persona_telefono de la base lo impide."""
    with app.app_context():
        with pytest.raises(Exception) as e:
            db.session.execute(text(
                """INSERT INTO persona (tipo_usuario, identificacion, nombres, apellidos, correo, telefono)
                   VALUES ('EXTERNO', '1717000009', 'X', 'Y', 'x@y.ec', '00000000000')"""))
            db.session.commit()
        db.session.rollback()
        assert "telefono" in str(e.value).lower() or "character varying(10)" in str(e.value)


def test_inc13_fecha_fin_menor_a_inicio(carlos):
    id_inq = _inquilino(carlos, "1717000004", "0991234567").get_json()["id"]
    r = carlos.post("/api/v1/contratos/tradicionales", json={
        "id_inmueble": _inmueble(carlos, "Departamento 302 (prueba INC-13)", "TRADICIONAL"), "id_inquilino": id_inq,
        "fecha_inicio": "2026-12-10", "fecha_fin": "2025-01-01", "valor_mensual": "400",
        "monto_garantia": "900", "dias_aviso_vencimiento": 15})
    assert r.status_code == 400
    assert "posterior" in r.get_json()["error"]


def _lote(cliente, filas, archivos=None):
    datos = {"filas": json.dumps(filas)}
    datos.update(archivos or {})
    return cliente.post("/api/v1/egresos/lote", data=datos, content_type="multipart/form-data")


def test_inc15_varios_egresos_con_un_solo_guardar(carlos):
    cumbaya = _inmueble(carlos, "Depto. tradicional (prueba INC-15)", "TRADICIONAL")
    casa = _inmueble(carlos, "Depto. temporal (prueba INC-15)", "TEMPORAL")
    antes = len(carlos.get("/api/v1/egresos").get_json())
    r = _lote(carlos, [
        {"id_inmueble": cumbaya, "categoria": "AGUA", "numero_factura": "5", "fecha_egreso": "2026-12-01", "monto": "5"},
        {"id_inmueble": cumbaya, "categoria": "LUZ", "fecha_egreso": "2026-12-01", "monto": "18.40"},
        {"id_inmueble": casa, "categoria": "INTERNET", "fecha_egreso": "2026-12-02", "monto": "30"},
    ], {"comprobante_1": (io.BytesIO(PDF), "luz.pdf")})
    assert r.status_code == 201, r.get_json()
    cuerpo = r.get_json()
    assert cuerpo["guardados"] == 3
    # RF-22 se aplica a cada fila: tradicional -> inquilino; temporal -> propietario
    assert [e["asumido_por"] for e in cuerpo["egresos"]] == ["INQUILINO", "INQUILINO", "PROPIETARIO"]
    assert len(carlos.get("/api/v1/egresos").get_json()) == antes + 3


def test_inc15_si_una_fila_esta_mal_no_se_guarda_ninguna(carlos):
    cumbaya = id_de(carlos, "Departamento Cumbayá")
    antes = len(carlos.get("/api/v1/egresos").get_json())
    r = _lote(carlos, [
        {"id_inmueble": cumbaya, "categoria": "AGUA", "fecha_egreso": "2026-12-01", "monto": "5"},
        {"id_inmueble": cumbaya, "categoria": "AGUA", "fecha_egreso": "2026-12-01", "monto": "-3"},
    ])
    assert r.status_code == 400
    assert r.get_json()["error"].startswith("Fila 2")
    assert len(carlos.get("/api/v1/egresos").get_json()) == antes


def test_inc15_lote_respeta_permisos(jorge, carlos):
    r = _lote(jorge, [{"id_inmueble": id_de(carlos, "Departamento Cumbayá"), "categoria": "AGUA",
                       "fecha_egreso": "2026-12-01", "monto": "5"}])
    assert r.status_code == 403

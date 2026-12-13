"""Pruebas del Incremento 1, parte 2 (una por cada verificación del SRS v1.1).

Datos de ejemplo (semilla):
  - Departamento Cumbayá: renta TRADICIONAL, no amoblado, dueño Carlos.
  - Casa Quito Norte:     renta TEMPORAL, amoblada, dueños Carlos y María.
  - Suite Guayaquil:      renta TEMPORAL, amoblada, dueño Jorge.
  - Ana es la contadora asignada solo a Carlos.
"""
import io

from conftest import id_de

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20


def _inquilino(cliente, cedula, **extra):
    datos = {"tipo_persona": "NATURAL", "identificacion": cedula, "nombres": "Luis",
             "apellidos": "Mora", "correo": f"luis{cedula}@ejemplo.test", "telefono": "0991112233"}
    datos.update(extra)
    return cliente.post("/api/v1/inquilinos", json=datos)


def _contrato_trad(cliente, id_inmueble, id_inquilino, inicio="2026-01-01", fin="2026-12-31"):
    return cliente.post("/api/v1/contratos/tradicionales", json={
        "id_inmueble": id_inmueble, "id_inquilino": id_inquilino, "fecha_inicio": inicio,
        "fecha_fin": fin, "valor_mensual": "450.00", "monto_garantia": "900.00",
        "dias_aviso_vencimiento": 30})


# ------------------------------- RF-06 Inquilinos -------------------------------

def test_rf06_ficha_inquilino_natural_y_empresa(carlos, jorge):
    r = _inquilino(carlos, "1700000001")
    assert r.status_code == 201, r.get_json()
    id_natural = r.get_json()["id"]
    r = carlos.post("/api/v1/inquilinos", json={
        "tipo_persona": "EMPRESA", "identificacion": "1790000000001",
        "nombres": "Comercial Andina S.A.", "correo": "info@andina.test"})
    assert r.status_code == 201, r.get_json()

    lista = carlos.get("/api/v1/inquilinos").get_json()
    tipos = {i["identificacion"]: i["tipo_persona"] for i in lista}
    assert tipos["1700000001"] == "NATURAL" and tipos["1790000000001"] == "EMPRESA"
    # Otro propietario no la ve (RNF-01)
    assert jorge.get(f"/api/v1/inquilinos/{id_natural}").status_code == 403
    assert "1700000001" not in [i["identificacion"] for i in jorge.get("/api/v1/inquilinos").get_json()]


def test_rf06_validaciones(carlos):
    assert _inquilino(carlos, "123").status_code == 400                     # cédula corta
    r = carlos.post("/api/v1/inquilinos", json={
        "tipo_persona": "EMPRESA", "tipo_identificacion": "CEDULA", "identificacion": "1700000009",
        "nombres": "Empresa X", "correo": "x@x.test"})
    assert r.status_code == 400                                             # empresa sin RUC
    assert _inquilino(carlos, "1700000002", correo="sin-arroba").status_code == 400


# ------------------------- RF-14 Administradores externos -------------------------

def test_rf14_cuatro_operaciones(carlos, jorge, ana):
    r = carlos.post("/api/v1/administradores-externos", json={
        "tipo_persona": "NATURAL", "identificacion": "1700000101", "nombres": "Sofía",
        "apellidos": "León", "correo": "sofia@ejemplo.test", "direccion": "Quito"})
    assert r.status_code == 201, r.get_json()
    id_nat = r.get_json()["id"]
    r = carlos.post("/api/v1/administradores-externos", json={
        "tipo_persona": "EMPRESA", "identificacion": "1790000000101",
        "nombres": "Estancias Ecuador Cía. Ltda.", "correo": "ops@estancias.test"})
    assert r.status_code == 201
    id_emp = r.get_json()["id"]

    assert carlos.get(f"/api/v1/administradores-externos/{id_nat}").get_json()["nombres"] == "Sofía"
    r = carlos.put(f"/api/v1/administradores-externos/{id_emp}", json={
        "tipo_persona": "EMPRESA", "identificacion": "1790000000101",
        "nombres": "Estancias Ecuador S.A.", "correo": "ops@estancias.test"})
    assert r.status_code == 200
    assert jorge.get(f"/api/v1/administradores-externos/{id_emp}").status_code == 403
    assert ana.delete(f"/api/v1/administradores-externos/{id_emp}").status_code == 403
    assert carlos.delete(f"/api/v1/administradores-externos/{id_emp}").status_code == 200
    ids = [a["id"] for a in carlos.get("/api/v1/administradores-externos").get_json()]
    assert id_emp not in ids and id_nat in ids


# ------------------------ RF-08 Contrato de renta tradicional ------------------------

def test_rf08_registro_y_consulta_contrato(carlos, jorge, ana):
    cumbaya = id_de(carlos, "Departamento Cumbayá")
    casa = id_de(carlos, "Casa Quito Norte")
    id_inq = _inquilino(carlos, "1700000201").get_json()["id"]

    r = _contrato_trad(carlos, cumbaya, id_inq)
    assert r.status_code == 201, r.get_json()
    id_c = r.get_json()["id"]
    c = carlos.get(f"/api/v1/contratos/tradicionales/{id_c}").get_json()
    assert c["valor_mensual"] == "450.00" and c["monto_garantia"] == "900.00"
    assert c["dias_aviso_vencimiento"] == 30 and c["estado"] == "VIGENTE"

    assert _contrato_trad(carlos, casa, id_inq).status_code == 400          # inmueble temporal
    assert _contrato_trad(carlos, cumbaya, id_inq, "2026-06-01", "2027-05-31").status_code == 409
    assert _contrato_trad(jorge, cumbaya, id_inq).status_code == 403
    assert jorge.get(f"/api/v1/contratos/tradicionales/{id_c}").status_code == 403
    # el contador consulta pero NO elimina contratos (RF-02)
    assert ana.get(f"/api/v1/contratos/tradicionales/{id_c}").status_code == 200
    assert ana.put(f"/api/v1/contratos/tradicionales/{id_c}/anular").status_code == 403


def test_rf08_fechas_y_aviso_invalidos(carlos):
    cumbaya = id_de(carlos, "Departamento Cumbayá")
    id_inq = _inquilino(carlos, "1700000202").get_json()["id"]
    assert _contrato_trad(carlos, cumbaya, id_inq, "2030-05-01", "2030-01-01").status_code == 400
    r = carlos.post("/api/v1/contratos/tradicionales", json={
        "id_inmueble": cumbaya, "id_inquilino": id_inq, "fecha_inicio": "2031-01-01",
        "fecha_fin": "2031-12-31", "valor_mensual": "450", "monto_garantia": "0",
        "dias_aviso_vencimiento": 20})
    assert r.status_code == 400


def test_rf08_inquilino_de_otro_propietario(carlos, jorge):
    cumbaya = id_de(carlos, "Departamento Cumbayá")
    id_inq_jorge = _inquilino(jorge, "1700000203").get_json()["id"]
    assert _contrato_trad(carlos, cumbaya, id_inq_jorge, "2032-01-01", "2032-12-31").status_code == 400


# ------------------------------ RF-09 PDF del contrato ------------------------------

def test_rf09_pdf_carga_rechazo_y_descarga(carlos, maria, ana):
    cumbaya = id_de(carlos, "Departamento Cumbayá")
    id_inq = _inquilino(carlos, "1700000301").get_json()["id"]
    id_c = _contrato_trad(carlos, cumbaya, id_inq, "2033-01-01", "2033-12-31").get_json()["id"]
    url = f"/api/v1/contratos/tradicionales/{id_c}/pdf"

    r = carlos.post(url, data={"archivo": (io.BytesIO(b"hola"), "contrato.txt")},
                    content_type="multipart/form-data")
    assert r.status_code == 400                                             # otro formato
    r = carlos.post(url, data={"archivo": (io.BytesIO(b"no soy pdf"), "falso.pdf")},
                    content_type="multipart/form-data")
    assert r.status_code == 400                                             # renombrado
    r = carlos.post(url, data={"archivo": (io.BytesIO(PDF), "contrato_cumbaya.pdf")},
                    content_type="multipart/form-data")
    assert r.status_code == 201, r.get_json()

    descarga = ana.get(url)                                                 # usuario autorizado
    assert descarga.status_code == 200 and descarga.data == PDF
    assert maria.get(url).status_code == 403                                # no es dueña de Cumbayá


# ------------------- RF-15 Contrato con administrador externo -------------------

def test_rf15_porcentajes_y_administrador_nuevo(carlos):
    casa = id_de(carlos, "Casa Quito Norte")
    cumbaya = id_de(carlos, "Departamento Cumbayá")
    id_adm = carlos.post("/api/v1/administradores-externos", json={
        "identificacion": "1700000401", "nombres": "Pedro", "apellidos": "Cano",
        "correo": "pedro@ejemplo.test"}).get_json()["id"]

    def contrato(porcentaje, anio, **extra):
        datos = {"id_inmueble": casa, "plataforma": "AIRBNB", "porcentaje_comision": porcentaje,
                 "fecha_inicio": f"{anio}-01-01", "fecha_fin": f"{anio}-12-31",
                 "dias_aviso_vencimiento": 15, "id_admin_externo": id_adm}
        datos.update(extra)
        return carlos.post("/api/v1/contratos/temporales", json=datos)

    assert contrato("20", 2040).status_code == 201
    assert contrato("25", 2041).status_code == 201
    assert contrato("30", 2042).status_code == 201
    assert contrato("19.99", 2043).status_code == 400
    assert contrato("30.01", 2043).status_code == 400
    assert contrato("25", 2044, id_inmueble=cumbaya).status_code == 400     # no es temporal

    # administrador registrado desde el mismo formulario
    r = contrato("22.5", 2045, id_admin_externo=None, plataforma="BOOKING", nuevo_administrador={
        "tipo_persona": "EMPRESA", "identificacion": "1790000000401",
        "nombres": "Rentas Sierra S.A.", "correo": "rentas@sierra.test"})
    assert r.status_code == 201, r.get_json()
    nombres = [a["nombres"] for a in carlos.get("/api/v1/administradores-externos").get_json()]
    assert "Rentas Sierra S.A." in nombres
    lista = carlos.get(f"/api/v1/contratos/temporales?id_inmueble={casa}").get_json()
    assert {c["porcentaje_comision"] for c in lista} >= {"20.00", "25.00", "30.00", "22.50"}


# ------------------------ RF-11 y RF-12 Inventario valorizado ------------------------

def test_rf11_rf12_inventario_historial_y_totales(carlos, ana):
    casa = id_de(carlos, "Casa Quito Norte")          # precio 85000.00
    cumbaya = id_de(carlos, "Departamento Cumbayá")   # no amoblado
    url = f"/api/v1/inmuebles/{casa}/inventario"

    assert carlos.post(f"/api/v1/inmuebles/{cumbaya}/inventario", json={
        "descripcion": "Silla", "cantidad": 1, "estado_fisico": "NUEVO",
        "valor_unitario": "10"}).status_code == 400
    sillas = carlos.post(url, json={"descripcion": "Silla de comedor", "cantidad": 4,
                                    "estado_fisico": "NUEVO", "valor_unitario": "45.25"})
    assert sillas.status_code == 201
    id_sillas = sillas.get_json()["id"]
    id_tv = carlos.post(url, json={"descripcion": "Televisor 50 pulgadas", "cantidad": 1,
                                   "estado_fisico": "BUENO", "valor_unitario": "520.00"}).get_json()["id"]
    assert ana.post(url, json={"descripcion": "X", "cantidad": 1, "estado_fisico": "NUEVO",
                               "valor_unitario": "1"}).status_code == 403   # el contador solo consulta

    inv = carlos.get(url).get_json()
    assert inv["valor_inventario"] == "701.00"        # 4 × 45.25 + 520.00
    assert inv["inversion_total"] == "85701.00"       # 85000.00 + 701.00

    # cambio de estado y baja
    assert carlos.put(f"/api/v1/inventario/{id_sillas}", json={
        "descripcion": "Silla de comedor", "cantidad": 4, "estado_fisico": "DANADO",
        "valor_unitario": "45.25", "observacion": "Se rompió una pata"}).status_code == 200
    assert carlos.put(f"/api/v1/inventario/{id_tv}/baja", json={"observacion": "Robado"}).status_code == 200
    inv = ana.get(url).get_json()
    assert inv["valor_inventario"] == "181.00" and inv["inversion_total"] == "85181.00"
    assert id_tv not in [b["id"] for b in inv["bienes"]]
    assert id_tv in [b["id"] for b in carlos.get(url + "?todos=1").get_json()["bienes"]]  # no se borró

    historial = carlos.get(f"/api/v1/inventario/{id_sillas}/historial").get_json()
    assert [h["accion"] for h in historial] == ["ACTUALIZACION", "CREACION"]
    assert historial[0]["estado_anterior"] == "NUEVO" and historial[0]["estado_nuevo"] == "DANADO"


# ------------------------------- RF-19 Cobros -------------------------------

def test_rf19_cobro_renta_y_garantia(carlos, jorge, ana):
    cumbaya = id_de(carlos, "Departamento Cumbayá")
    id_inq = _inquilino(carlos, "1700000501").get_json()["id"]
    id_c = _contrato_trad(carlos, cumbaya, id_inq, "2034-01-01", "2034-12-31").get_json()["id"]

    def cobro(cliente, concepto, mes=1):
        return cliente.post("/api/v1/cobros", json={
            "id_contrato_trad": id_c, "concepto": concepto, "anio": 2026, "mes": mes,
            "monto": "450.00", "fecha_pago": "2026-01-05"})

    assert cobro(carlos, "RENTA_MENSUAL").status_code == 201
    assert cobro(carlos, "RENTA_MENSUAL").status_code == 409             # mismo mes dos veces
    assert cobro(ana, "RENTA_MENSUAL", mes=2).status_code == 201          # el contador registra
    assert cobro(carlos, "GARANTIA").status_code == 201
    assert cobro(carlos, "GARANTIA").status_code == 409                   # la garantía es una sola
    assert cobro(jorge, "RENTA_MENSUAL", mes=3).status_code == 403
    lista = carlos.get(f"/api/v1/cobros?id_inmueble={cumbaya}&anio=2026").get_json()
    assert len([c for c in lista if c["id_contrato_trad"] == id_c]) == 3
    assert all(c["id_inmueble"] != cumbaya for c in jorge.get("/api/v1/cobros").get_json())


# -------------------------- RF-21 y RF-22 Egresos --------------------------

def test_rf21_rf22_egresos_y_quien_asume(carlos, jorge):
    cumbaya = id_de(carlos, "Departamento Cumbayá")   # tradicional
    casa = id_de(carlos, "Casa Quito Norte")          # temporal

    def egreso(cliente, inmueble, categoria, archivo=None):
        datos = {"id_inmueble": str(inmueble), "categoria": categoria, "monto": "32.40",
                 "fecha_egreso": "2026-02-10", "numero_factura": "001-001-000123"}
        if archivo:
            datos["comprobante"] = archivo
        return cliente.post("/api/v1/egresos", data=datos, content_type="multipart/form-data")

    r = egreso(carlos, cumbaya, "AGUA", (io.BytesIO(PNG), "factura_agua.png"))
    assert r.status_code == 201 and r.get_json()["asumido_por"] == "INQUILINO"
    assert egreso(carlos, casa, "LUZ").get_json()["asumido_por"] == "PROPIETARIO"
    assert egreso(carlos, cumbaya, "MANTENIMIENTO").get_json()["asumido_por"] == "PROPIETARIO"
    assert egreso(carlos, cumbaya, "GAS").status_code == 400
    assert egreso(carlos, cumbaya, "AGUA", (io.BytesIO(b"MZ"), "virus.exe")).status_code == 400
    assert egreso(jorge, cumbaya, "AGUA").status_code == 403

    id_egreso = r.get_json()["id"]
    descarga = carlos.get(f"/api/v1/egresos/{id_egreso}/comprobante")
    assert descarga.status_code == 200 and descarga.data == PNG
    assert jorge.get(f"/api/v1/egresos/{id_egreso}/comprobante").status_code == 403

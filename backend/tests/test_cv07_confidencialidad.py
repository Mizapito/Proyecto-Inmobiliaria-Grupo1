"""CV-07 · Confidencialidad entre propietarios (RNF-01, RF-02, CR-04, CR-05).

Datos de ejemplo:
  - «Casa Quito Norte»: dueños Carlos y María (hermanos, copropietarios).
  - «Departamento Cumbayá»: dueño Carlos.
  - «Suite Guayaquil»: dueño Jorge.
  - Ana (contadora) solo tiene asignado a Carlos.
"""
from conftest import id_de


def _nombres(cliente):
    return sorted(i["nombre"] for i in cliente.get("/api/v1/inmuebles").get_json())


def test_cada_propietario_ve_solo_lo_suyo(carlos, jorge):
    assert _nombres(carlos) == ["Casa Quito Norte", "Departamento Cumbayá"]
    assert _nombres(jorge) == ["Suite Guayaquil"]


def test_copropietaria_ve_el_inmueble_compartido(maria):
    # María no lo registró (inmueble.id_propietario es Carlos), pero es dueña
    assert _nombres(maria) == ["Casa Quito Norte"]


def test_contadora_ve_solo_propietarios_asignados(ana):
    assert _nombres(ana) == ["Casa Quito Norte", "Departamento Cumbayá"]


def test_admin_ve_todo(admin):
    assert len(_nombres(admin)) >= 3


def test_url_directa_a_inmueble_ajeno_responde_403(admin, jorge, carlos, ana, maria):
    id_suite = id_de(admin, "Suite Guayaquil")
    id_cumbaya = id_de(admin, "Departamento Cumbayá")
    assert jorge.get(f"/api/v1/inmuebles/{id_suite}").status_code == 200
    assert carlos.get(f"/api/v1/inmuebles/{id_suite}").status_code == 403
    assert ana.get(f"/api/v1/inmuebles/{id_suite}").status_code == 403
    assert maria.get(f"/api/v1/inmuebles/{id_cumbaya}").status_code == 403
    assert carlos.get(f"/api/v1/inmuebles/{id_suite}/historial").status_code == 403


def test_no_puede_modificar_inmueble_ajeno(admin, carlos, ana):
    id_suite = id_de(admin, "Suite Guayaquil")
    datos = {"nombre": "Hackeado", "ubicacion": "X", "metros_cuadrados": "10", "precio": "1",
             "anio_adquisicion": 2020}
    assert carlos.put(f"/api/v1/inmuebles/{id_suite}", json=datos).status_code == 403
    assert carlos.put(f"/api/v1/inmuebles/{id_suite}/modalidad",
                      json={"modalidad": "TRADICIONAL"}).status_code == 403
    # La contadora solo consulta inmuebles (RF-02)
    id_casa = id_de(admin, "Casa Quito Norte")
    assert ana.put(f"/api/v1/inmuebles/{id_casa}", json=datos).status_code == 403
    assert admin.get(f"/api/v1/inmuebles/{id_suite}").get_json()["nombre"] == "Suite Guayaquil"

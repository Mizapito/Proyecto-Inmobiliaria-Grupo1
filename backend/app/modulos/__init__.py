"""Módulos de negocio del backend (DCOMP-01 / DD-01, capa 3): un Blueprint de
Flask por módulo, todos bajo /api/v1 (capa 2 · comunicación, API REST).

  acceso.py            COMP-B01 Acceso y plataforma   /api/v1/auth
  usuarios.py          COMP-B01 Acceso y plataforma   /api/v1/usuarios
  inmuebles.py         COMP-B02 Inmuebles y renta     /api/v1/inmuebles
  externos.py          COMP-B02/B03 Inquilinos y adm. externos
                                                      /api/v1/inquilinos, /administradores-externos
  contratos.py         COMP-B04 Gestión de contratos PDF  /api/v1/contratos
  inventario.py        COMP-B05 Inventario valorizado /api/v1/inmuebles/<id>/inventario
  ingresos_egresos.py  COMP-B06 Ingresos y egresos    /api/v1/cobros, /api/v1/egresos
"""

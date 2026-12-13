"""Servicios transversales del backend (DCOMP-01 / DD-01, capa 3):
los usan varios módulos de negocio.

  extensiones.py       COMP-B08 Acceso a datos (Flask-SQLAlchemy + psycopg2)
  permisos.py          COMP-B09 Seguridad y roles (quién ve qué)
  usuario.py           COMP-B09 Usuario de la sesión (Flask-Login)
  bitacora.py          COMP-B10 Bitácora de auditoría
  documentos.py        COMP-B11 Gestor de archivos (PDF en /data/documentos)
  validar.py           Validación de los datos que llegan por la API
  personas_externas.py Ficha común de inquilinos y administradores externos
"""

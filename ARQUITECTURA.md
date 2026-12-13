# Dónde está cada parte de la arquitectura en el código

Las carpetas siguen las **4 capas** del diagrama de componentes (DCOMP-01 v4) y del diagrama de
despliegue (DD-01 v3). Cada contenedor de `docker-compose.yml` es un nodo del despliegue.

```
Proyecto-Inmobiliaria-Grupo1/
├── frontend/                 1 · FRONTEND (lo que usa la persona)          contenedor «frontend»
│   ├── nginx/default.conf        Servidor web Nginx (COMP-F09), puerto 8080
│   └── html/                     Pantallas por módulo (COMP-F01 a F07)
│       ├── bootstrap/            Bootstrap 5 (formularios, tablas, ventanas, responsivo)
│       ├── css/estilos.css       Colores y estilos del prototipo de Figma
│       └── js/
│           ├── cliente_http/api.js   Cliente HTTP con Fetch API (COMP-F08): enlace con la API
│           ├── menu.js               Menú según el rol (RF-02)
│           ├── validacion.js         Validación al momento de cada campo
│           └── personas.js           Pantalla común de inquilinos y administradores externos
├── comunicacion/             2 · COMUNICACIÓN: HTTP + API REST /api/v1 (ver su README)
├── backend/                  3 · BACKEND (lógica de negocio)               contenedor «backend»
│   ├── Dockerfile                Apache 2.4 + mod_wsgi (COMP-B00) con Python 3.12
│   ├── wsgi.py                   Punto de entrada que ejecuta Apache
│   ├── app/modulos/              Módulos de negocio, un Blueprint por módulo (COMP-B01 a B06)
│   ├── app/servicios/            Servicios transversales (COMP-B08 a B11)
│   └── tests/                    Pruebas pytest (CV-06, CV-07 y verificaciones del SRS)
└── db/                       4 · DATOS Y PERSISTENCIA                      contenedor «db»
    ├── schema*.sql               PostgreSQL 17 (se corren en orden; ver db/README.md)
    ├── Grupo1_modelo.dbm         Modelo lógico en pgModeler
    └── pruebas/                  Prueba de restricciones (CV-03)
    (volumen «documentos»)        Repositorio de PDF en /data/documentos (no va en la base)
```

| Nodo / componente del diagrama | En el código |
|---|---|
| Navegador: HTML5, CSS3, JavaScript, Bootstrap 5 | `frontend/html/*.html`, `css/`, `js/`, `bootstrap/` |
| Acceso y plataforma (UI) | `index.html`, `inicio.html`, `usuarios.html` |
| Inmuebles y renta (UI) | `inmuebles.html`, `inquilinos.html` |
| Liquidaciones y comisiones (UI) | `administradores.html` (informe y factura: I2) |
| Gestión de contratos PDF (UI) | `contratos.html` |
| Inventario valorizado (UI) | `inventario.html` |
| Ingresos y egresos (UI) | `ingresos_egresos.html` |
| Cliente HTTP (Fetch API) | `frontend/html/js/cliente_http/api.js` |
| Servidor web Nginx | `frontend/nginx/default.conf` + servicio `frontend` |
| Protocolo HTTP + API REST, cookie de sesión | `comunicacion/README.md` |
| Servidor Apache + mod_wsgi | `backend/Dockerfile` (`mod_wsgi-express`) |
| Acceso y plataforma | `backend/app/modulos/acceso.py`, `usuarios.py` |
| Inmuebles y renta | `backend/app/modulos/inmuebles.py`, `externos.py` |
| Gestión de contratos PDF | `backend/app/modulos/contratos.py` |
| Inventario valorizado | `backend/app/modulos/inventario.py` |
| Ingresos y egresos | `backend/app/modulos/ingresos_egresos.py` |
| Acceso a datos (Flask-SQLAlchemy + psycopg2) | `backend/app/servicios/extensiones.py` |
| Seguridad y roles (Flask-Login + Bcrypt) | `backend/app/servicios/permisos.py`, `usuario.py` |
| Bitácora | `backend/app/servicios/bitacora.py` |
| Gestor de archivos | `backend/app/servicios/documentos.py` |
| PostgreSQL 17 | `db/` + servicio `db` |
| Almacenamiento de PDF `/data/documentos` | volumen `documentos` en `docker-compose.yml` |
| Liquidaciones, reportes, notificaciones, Postfix, lector de PDF | Incremento 2 (aún no hay carpeta) |

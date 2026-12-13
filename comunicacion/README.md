# 2 · Comunicación (DCOMP-01 y DD-01, capa del medio)

Es **solo el canal** entre el frontend y el backend: **HTTP + API REST `/api/v1`**, con la
**cookie de sesión** de Flask-Login. Sin sesión responde **401**; sin permiso, **403**.
El JSON no se crea aquí: lo arma el cliente HTTP en el navegador y lo lee Flask en el backend.

## Dónde está en el código

| Pieza del diagrama | Archivo |
|---|---|
| Cliente HTTP (COMP-F08, Fetch API) que arma el JSON y lo envía con la cookie | `frontend/html/js/cliente_http/api.js` |
| Nginx reenvía `/api/` al backend (proxy inverso). Solo se publica el puerto 8080 | `frontend/nginx/default.conf` (bloque `location /api/`) |
| Red interna de Docker: el backend no se publica, solo lo ve Nginx | `docker-compose.yml` (servicio `backend` sin `ports`) |
| Cada ruta llega a su Blueprint (`url_prefix="/api/v1"`) | `backend/app/__init__.py` |

```
Navegador ──HTTP :8080──► Nginx (frontend) ──/api/v1──► Apache + mod_wsgi + Flask (backend) ──SQL──► PostgreSQL
   api.js (Fetch)          default.conf                    app/modulos/*.py                         db/*.sql
```

## Interfaces de la API REST `/api/v1`

Cada interfaz une una pantalla del frontend con su módulo del backend (misma fila que en DCOMP-01).

| Interfaz | Rutas | Pantalla (frontend/html) | Módulo (backend/app/modulos) |
|---|---|---|---|
| `/auth` · `/usuarios` | `POST /auth/login`, `POST /auth/logout`, `GET /auth/yo`, `GET·POST /usuarios`, `GET·PUT /usuarios/<id>`, `GET·PUT /usuarios/<id>/propietarios` | `index.html`, `usuarios.html` | `acceso.py`, `usuarios.py` (COMP-B01) |
| `/inmuebles` | `GET·POST /inmuebles`, `GET·PUT /inmuebles/<id>`, `PUT /inmuebles/<id>/modalidad`, `GET /inmuebles/<id>/historial`, `POST /inmuebles/<id>/propietarios` | `inmuebles.html` | `inmuebles.py` (COMP-B02) |
| `/inquilinos` · `/administradores-externos` | `GET·POST`, `GET·PUT·DELETE /<id>`, `GET /propietarios` | `inquilinos.html`, `administradores.html` | `externos.py` (COMP-B02 / B03) |
| `/contratos` | `GET·POST /contratos/tradicionales`, `GET·POST /contratos/temporales`, `PUT /<id>/anular`, `GET·POST /<id>/pdf` | `contratos.html` | `contratos.py` (COMP-B04) |
| `/inventario` | `GET·POST /inmuebles/<id>/inventario`, `PUT /inventario/<id>`, `PUT /inventario/<id>/baja`, `GET /inventario/<id>/historial` | `inventario.html` | `inventario.py` (COMP-B05) |
| `/cobros` · `/egresos` | `GET·POST /cobros` (ingresos), `GET·POST /egresos`, `POST /egresos/lote` (varias filas con un solo Guardar), `GET /egresos/<id>/comprobante` | `ingresos_egresos.html` | `ingresos_egresos.py` (COMP-B06) |
| `/avisos` · `/liquidaciones` · `/reportes` | Incremento 2 | — | — |

Los archivos (PDF de contratos y comprobantes) viajan como `multipart/form-data` (FormData);
todo lo demás, como JSON.

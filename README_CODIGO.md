# Código del Incremento 1 (Grupo 1)

Sistema Web de Gestión Inmobiliaria. Esta parte incluye **inicio de sesión, roles, usuarios e inmuebles**.
Sigue el DADS v1.2: Nginx (frontend) + Apache/mod_wsgi + Flask (backend) + PostgreSQL 17, con Docker Compose.

## Qué hace ya

| Requisito | Qué se puede hacer |
|---|---|
| RF-01 | Iniciar y cerrar sesión con usuario y contraseña |
| RF-02, RNF-01 | Menú y datos según el rol. El propietario ve solo sus inmuebles, el contador solo los de sus propietarios asignados y el administrador todo |
| RF-03, CR-06 | El administrador crea, edita y desactiva cuentas con datos de persona (nombres, apellidos, cédula, correo, teléfono) |
| CR-04 | El administrador asigna propietarios a cada contador |
| RF-04 | Registrar y editar inmuebles (el contador solo consulta) |
| RF-05 | Cambiar la modalidad y ver el historial (no se borra nada) |
| CR-05 | Copropietarios: el administrador agrega otro dueño a un inmueble |
| RNF-02 | Contraseñas guardadas con bcrypt |
| RNF-11 | Bitácora de inicio de sesión, creación y actualización |
| RNF-12 | Solo se publica el puerto 8080 |

### Parte 2 (05/12/2026)

| Requisito | Qué se puede hacer | Pantalla |
|---|---|---|
| RF-06 | Ficha de inquilino como persona natural (cédula) o empresa (RUC) | Inquilinos |
| RF-14 | Registrar, consultar, actualizar y eliminar administradores externos. Eliminar lo desactiva para conservar sus contratos | Administradores externos |
| RF-08 | Contrato de renta tradicional: inquilino, fechas, renta, garantía y aviso de 15 o 30 días. No deja dos contratos vigentes con fechas cruzadas | Contratos |
| RF-15 | Asociar un administrador externo (ya registrado o nuevo desde el mismo formulario) a un inmueble temporal, con plataforma y comisión entre 20 % y 30 % | Contratos |
| RF-09 | Subir el PDF del contrato (solo PDF: se revisa la extensión y el contenido) y descargarlo | Contratos |
| RF-02 | El contador registra contratos pero no puede anularlos | Contratos |
| RF-11 | Bienes del inventario de un inmueble amoblado, con historial de cada cambio. La baja no borra el bien | Inmuebles › Inventario |
| RF-12 | Valor total del inventario y la inversión total (precio + inventario), calculados en la base | Inmuebles › Inventario |
| RF-19 | Cobro de renta mensual y de garantía. No deja cobrar dos veces el mismo mes ni la garantía | Ingresos y egresos |
| RF-21 | Egreso con categoría, monto, fecha, factura y comprobante (PDF, JPG o PNG) | Ingresos y egresos |
| RF-22 | El sistema decide quién asume el egreso: mantenimiento siempre el propietario; servicios y alícuota, el propietario en renta temporal y el inquilino en tradicional | Ingresos y egresos |

Archivos nuevos del backend: `app/modulos/externos.py`, `contratos.py`, `inventario.py`, `ingresos_egresos.py` (antes `rutas/finanzas.py`),
`app/documentos.py` (guarda los PDF en el volumen `/data/documentos`) y `app/personas_externas.py`.
Pruebas nuevas: `tests/test_i1_parte2.py` (11 pruebas, una por cada verificación del SRS).

Queda para el I2: alertas por correo (RF-10), acta de inventario en PDF (RF-13), informe mensual,
comisión y factura del administrador externo (RF-16 a RF-18), recibo en PDF (RF-20) y reportes.

### Correcciones de la sesión de validación con la Ing. (10/12/2026)

Registradas en el RVAL v0.3 (INC-12 a INC-20). Lo que cambió:

| Incidencia | Qué se corrigió | Dónde |
|---|---|---|
| INC-12 | Teléfono: solo números, 10 dígitos (celular) o 9 (fijo). Cédula 10, RUC 13, correo con dominio. Se valida en la pantalla, en la API y en la base | `js/validacion.js`, `servicios/validar.py`, `db/schema_cambio_validaciones_2026-12-10.sql` |
| INC-13 | Fecha de fin anterior a la de inicio: el aviso en rojo sale en el momento, no al guardar | `js/validacion.js` (`data-despues-de`) |
| INC-14 | Todos los formularios marcan en rojo cada campo mal escrito con su mensaje, mientras se escribe | `js/validacion.js` |
| INC-16 | Registrar inquilino sin salir del contrato (ventana), pasos del contrato y botones de «¿qué sigue?» | `contratos.html`, `js/personas.js` |
| INC-18 | «Cobros» pasa a «Ingresos»; la pantalla es «Ingresos y egresos» | `ingresos_egresos.html`, `js/menu.js` |
| INC-15 | Egresos en varias filas: ✓ agrega, ✎ corrige, ✕ quita y un solo «Guardar egresos» (todas o ninguna) | `ingresos_egresos.html`, `POST /api/v1/egresos/lote` |
| INC-17 | Sin «recarga» visible al cambiar de menú: el menú se pinta al instante y el cambio de página es suave | `js/menu.js`, `css/estilos.css`, `nginx/default.conf` |
| INC-19 | Carpetas iguales a la arquitectura (frontend · comunicación · backend · datos) | `ARQUITECTURA.md`, `comunicacion/README.md` |

**Base que ya estaba levantada:** aplicar una vez el cambio del modelo lógico (no borra datos):

```bash
docker compose exec -T db psql -U inmobiliaria -d inmobiliaria < db/schema_cambio_validaciones_2026-12-10.sql
docker compose up -d --build
```

## Dónde va cada cosa en el repositorio

Copie el contenido de esta carpeta en la **raíz** del repositorio:

```
docker-compose.yml        .env.example        .gitignore        ARQUITECTURA.md
frontend/                 (html/ con las pantallas, bootstrap/, js/cliente_http/ y nginx/default.conf)
comunicacion/             (README de la API REST /api/v1)
backend/                  (Flask: app/modulos, app/servicios, tests/, Dockerfile, requirements.txt, wsgi.py)
db/                       (ya existe: los 4 scripts .sql + pruebas/CV-03_restricciones.sql)
evidencias/               (capturas de la prueba de ensayo)
```

La carpeta `db/` del repositorio ya tiene los 4 scripts. Solo hay que agregar `db/pruebas/`.
**No suban el archivo `.env`.**

## Cómo levantarlo (en su computadora o en la VM Ubuntu, nunca en producción)

Necesitan Docker Desktop (Windows o Mac) o Docker Engine (Ubuntu).

```bash
cp .env.example .env              # y cambien las claves
docker compose up -d --build      # la primera vez tarda unos minutos
docker compose exec backend flask --app wsgi crear-datos-demo
```

Abran **http://localhost:8080**. Estos son los usuarios de ejemplo, los mismos del prototipo de Figma:

| Usuario | Contraseña | Rol |
|---|---|---|
| admin.sistema | Admin#2026 | Administrador del sistema |
| carlos.perez | Prop#2026 | Propietario (Casa Quito Norte y Departamento Cumbayá) |
| maria.perez | Prop#2026 | Propietaria, hermana de Carlos (copropietaria de Casa Quito Norte) |
| jorge.vera | Prop#2026 | Propietario (Suite Guayaquil) |
| ana.torres | Cont#2026 | Contadora asignada solo a Carlos |

Para empezar desde cero (borra los datos de prueba): `docker compose down -v` y luego `up` otra vez.

## Pruebas automáticas (evidencia para el RV)

```bash
docker compose exec backend python -m pytest -v          # CV-06 y CV-07 (usa una base aparte)
docker compose exec -T db psql -U inmobiliaria -d inmobiliaria -f - < db/pruebas/CV-03_restricciones.sql
docker stats --no-stream                                  # CV-05: memoria (RNF-07)
```

Guarden la salida de cada comando como texto o captura en `docs/vyv/evidencias/` y anoten el commit (SHA).

## Lo que ya se probó y lo que no (04/12/2026)

- En un entorno de nube se levantaron los 3 contenedores. La base fue **PostgreSQL 17.12**, con 21 tablas creadas por los 4 scripts. Pasaron las **19 pruebas** de la parte 1 y las **13 de CV-03**. Las capturas están en `evidencias/`.
- **No se probó** construir la imagen del backend con Apache en esa nube, porque bloqueaba los paquetes de Debian. Para la prueba se usó el servidor de Flask. En su computadora sí se construye con Apache + mod_wsgi. Esa es la prueba CV-05 que le toca al equipo.
- Estas corridas fueron de ensayo. Las que cuentan para el RV son las que ejecuten ustedes sobre el commit que suban.

## Para el equipo de base de datos

El código toma a los dueños de un inmueble **siempre** de `inmueble_propietario`. La columna `inmueble.id_propietario` solo guarda quién lo registró.
Si deciden otra cosa, el cambio está en un solo archivo: `backend/app/permisos.py`.

## Prueba local de la parte 2 (05/12/2026, Windows 10 + Docker Desktop)

- Se construyó la imagen del backend **con Apache + mod_wsgi** sin problemas.
- Pasaron las **30 pruebas** (`docker compose exec backend python -m pytest -v`).
- Se probaron en el navegador las pantallas de inquilinos, contratos (con carga y descarga de PDF),
  inventario y cobros y egresos con el usuario carlos.perez.

## Pantallas con el diseño del Figma (05/12/2026)

Todas las pantallas del frontend siguen el prototipo de Figma «Prototipo por rol»: menú lateral verde azulado con el rol en ámbar, barra superior con el usuario, tarjetas de resumen, tablas con etiquetas de color y formularios dentro de la misma pantalla.

- Los colores están en `frontend/html/css/estilos.css`, arriba del todo, para cambiarlos en un solo lugar.
- El menú de cada rol está en `frontend/html/js/menu.js`.
- Lo que es del Incremento 2 (Reportes, Avisos, Facturas y liquidaciones, recibo PDF, acta de entrega) se ve en gris y no se puede usar.
- Se revisó en el navegador con los tres roles (administrador, propietario y contador) y las 30 pruebas siguen pasando.

## Correcciones del 12/12/2026

- **Contador o asistente:** ya registra inquilinos también desde Contratos cuando el inmueble tiene copropietarios. Si no tiene propietarios asignados, la pantalla explica qué hacer, y al crear un contador el administrador pasa directo a asignárselos.
- **Errores:** en palabras sencillas y arriba del campo. La API responde `{"error": "...", "campo": "..."}`.
- **Campos:** los números no aceptan la letra «e»; cédula y RUC solo números; pasaporte letras y números; teléfono con «Ej: ».
- **Registrar egresos:** formulario amplio (el inmueble se lee completo) y botón «+ Agregar a la lista». En Inventario, «+ Agregar bien».
- **Guía:** se abre con el botón del menú izquierdo y está cerrada por defecto.
- Pruebas nuevas en `backend/tests/test_correcciones_2026_12_12.py`.

### Ajustes del 12/12/2026 (segunda revisión)

- **Botones cuadrados** (`botonIcono()` e `ICONO` en `js/cliente_http/api.js`, estilo `.btn-cuadro`): + agregar, lápiz editar, ✓ listo (guardar la corrección), tacho eliminar y reloj historial. Se usan en «Registrar egresos» y en los bienes del inventario.
- **Ayuda en ventana emergente**: el botón «Ayuda de esta pantalla» del menú izquierdo abre una ventana con la explicación de la pantalla actual, escrita para cada rol (`AYUDA` y `abrirAyuda()` en `js/proceso.js`).
- **Barra de pasos siempre visible** arriba de cada pantalla, para ir al paso anterior o siguiente sin usar el menú.
- **Campos al mismo nivel**: cuando un campo muestra su aviso de error arriba, los demás campos de la misma línea bajan lo mismo (`alinear()` en `js/validacion.js`).
- **Corregir ingresos y egresos ya guardados**: `PUT /api/v1/cobros/<id>` y `PUT /api/v1/egresos/<id>` (multipart; si no llega un comprobante nuevo se conserva el anterior y quién asume el gasto se vuelve a calcular). Pueden hacerlo el administrador, el propietario y el contador asignado, porque el contador «registra ingresos y egresos» (RN-04, RF-02). No se eliminan; cada corrección queda en la bitácora. En la pantalla, el lápiz de cada fila abre el formulario de corrección. Pruebas en `backend/tests/test_corregir_ingresos_egresos.py`.
- **Alineación**: las casillas de una misma línea quedan parejas y los títulos también; el espacio del aviso se agrega entre el título y la casilla de los demás campos.
- **Eliminar ingresos y egresos** (tacho en cada fila): `DELETE /api/v1/cobros/<id>` y `DELETE /api/v1/egresos/<id>`, los pueden usar el administrador, el propietario y el contador asignado (el contador solo no puede eliminar contratos, RF-02). La bitácora guarda los datos del registro eliminado.
- **Ventana para confirmar** (`confirmar()` en `js/cliente_http/api.js`): antes de cualquier tacho o de desactivar una cuenta, se abre una ventana «¿Está seguro?» con **No** y **Sí**. Reemplaza los `confirm()` y `prompt()` del navegador (al dar de baja un bien pide el motivo en la misma ventana). Los botones «Eliminar» de inquilinos, administradores externos y contratos ahora también son tachos.
- El botón del menú dice **¿Ayuda?**.

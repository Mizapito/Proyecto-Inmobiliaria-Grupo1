# Base de datos (PostgreSQL 17)

Se ejecutan **en este orden** (nunca se edita un script ya subido; un cambio nuevo = un script nuevo):

1. `schema.sql` — 17 tablas del modelo del equipo con sus restricciones e índices.
2. `schema_cambios_2026-12-02.sql` — agrega `contador_propietario` (CR-04) y `aviso` (CR-02).
3. `schema_cambio_copropietarios_2026-12-03.sql` — agrega `inmueble_propietario` (un inmueble con varios propietarios, N:N).
4. `schema_cambio_persona_2026-12-04.sql` — tabla `persona` común para usuarios, inquilinos y administradores externos (CR-06).
5. `schema_cambio_validaciones_2026-12-10.sql` — sesión de validación con la Ing. (10/12/2026): `persona.telefono` pasa a `VARCHAR(10)` solo con números (9 o 10 dígitos) y se agregan las reglas `chk_persona_telefono`, `chk_persona_identificacion` y `chk_persona_correo`.

Modelo lógico en pgModeler: `Grupo1_modelo.dbm` (actualizado el 10/12/2026 con el cambio 5).

**Base que ya existe** (Docker ya levantado antes): los scripts de `docker-entrypoint-initdb.d` solo corren con la base vacía, así que el cambio 5 se aplica una vez a mano, sin borrar datos:

```bash
docker compose exec -T db psql -U inmobiliaria -d inmobiliaria < db/schema_cambio_validaciones_2026-12-10.sql
```

```bash
createdb inmobiliaria
psql -d inmobiliaria -f schema.sql
psql -d inmobiliaria -f schema_cambios_2026-12-02.sql
psql -d inmobiliaria -f schema_cambio_copropietarios_2026-12-03.sql
psql -d inmobiliaria -f schema_cambio_persona_2026-12-04.sql
psql -d inmobiliaria -f schema_cambio_validaciones_2026-12-10.sql
```

Modelos: conceptual MER-02 v3 (Chen) y lógico MER-01 v3 en `docs/diseno/diagramas/base_de_datos/`.

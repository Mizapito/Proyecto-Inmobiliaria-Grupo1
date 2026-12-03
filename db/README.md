# Base de datos (PostgreSQL 17)

Se ejecutan **en este orden** (nunca se edita un script ya subido; un cambio nuevo = un script nuevo):

1. `schema.sql` — 17 tablas del modelo del equipo con sus restricciones e índices.
2. `schema_cambios_2026-12-02.sql` — agrega `contador_propietario` (CR-04) y `aviso` (CR-02).
3. `schema_cambio_copropietarios_2026-12-03.sql` — agrega `inmueble_propietario` (un inmueble con varios propietarios, N:N).

Total: 20 tablas. Probado en PostgreSQL sin errores el 03/12/2026.

```bash
createdb inmobiliaria
psql -d inmobiliaria -f schema.sql
psql -d inmobiliaria -f schema_cambios_2026-12-02.sql
psql -d inmobiliaria -f schema_cambio_copropietarios_2026-12-03.sql
```

Modelos: conceptual MER-02 v3 (Chen) y lógico MER-01 v3 en `docs/diseno/diagramas/base_de_datos/`.

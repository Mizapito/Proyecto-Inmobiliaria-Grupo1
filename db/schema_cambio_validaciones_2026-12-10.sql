-- =====================================================================
-- Cambio al modelo lógico · 10/12/2026
-- Origen: sesión de validación con la Ing. (RVAL v0.3, INC-12)
--   "El teléfono deja poner 11 ceros; solo son 10 dígitos."
-- Qué cambia en la tabla persona (no se borra ni se rehace nada):
--   1. telefono pasa de VARCHAR(30) a VARCHAR(10): solo números,
--      9 dígitos (fijo con código de provincia) o 10 (celular).
--   2. chk_persona_telefono: la base rechaza un teléfono mal escrito.
--   3. chk_persona_identificacion: cédula 10 dígitos, RUC 13 dígitos,
--      pasaporte de 5 a 20 letras o números.
--   4. chk_persona_correo: correo con forma nombre@dominio.ext
-- Las reglas 3 y 4 se crean NOT VALID: se exigen a los datos nuevos y
-- no fallan si ya hay registros viejos de prueba en la base.
-- Se corre DESPUÉS de schema_cambio_persona_2026-12-04.sql
-- =====================================================================
BEGIN;

-- Teléfonos de prueba mal escritos (por ejemplo 00000000000) se dejan vacíos
UPDATE persona SET telefono = NULL
 WHERE telefono IS NOT NULL AND telefono !~ '^[0-9]{9,10}$';

ALTER TABLE persona ALTER COLUMN telefono TYPE VARCHAR(10);

ALTER TABLE persona ADD CONSTRAINT chk_persona_telefono
    CHECK (telefono IS NULL OR telefono ~ '^[0-9]{9,10}$');

ALTER TABLE persona ADD CONSTRAINT chk_persona_identificacion CHECK (
       (tipo_identificacion = 'CEDULA'    AND identificacion ~ '^[0-9]{10}$')
    OR (tipo_identificacion = 'RUC'       AND identificacion ~ '^[0-9]{13}$')
    OR (tipo_identificacion = 'PASAPORTE' AND identificacion ~ '^[A-Za-z0-9]{5,20}$')
) NOT VALID;

ALTER TABLE persona ADD CONSTRAINT chk_persona_correo
    CHECK (correo ~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$') NOT VALID;

COMMIT;

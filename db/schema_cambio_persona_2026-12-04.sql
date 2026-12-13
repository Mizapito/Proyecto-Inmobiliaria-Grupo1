-- =====================================================================
-- Cambio al esquema del 04/12/2026 (se ejecuta DESPUÉS de
-- schema_cambio_copropietarios_2026-12-03.sql)
-- Sistema Web de Gestión Inmobiliaria · PRY-INM-2026-01 · Grupo 1
--
-- [CAMBIO 10] Entidad PERSONA con generalización (sugerencia de la Inge,
-- revisión del 03/12/2026).
--   Antes: la tabla usuario solo guardaba el "nombre", que en realidad era
--   el nombre de usuario (p. ej. "pepito"), y no había apellido ni cédula.
--   El inquilino y el administrador externo repetían sus datos personales
--   en su propia tabla.
--   Ahora: todos los datos personales (nombres, apellidos, cédula, correo,
--   teléfono, dirección) se guardan UNA sola vez en PERSONA, y PERSONA se
--   especializa en:
--     * Usuario del sistema (tipo_usuario = 'SISTEMA'): propietario,
--       administrador del sistema y contador -> tabla usuario_sistema
--       (antes "usuario"; guarda nombre de usuario, contraseña y rol).
--     * Usuario externo (tipo_usuario = 'EXTERNO'): inquilino y
--       administrador externo -> tablas inquilino y administrador_externo.
--   No se rehace el modelo: las demás tablas siguen igual. PostgreSQL
--   actualiza solo las claves foráneas que apuntaban a "usuario" cuando se
--   renombra la tabla.
--
-- Nombres más lógicos:
--   usuario         -> usuario_sistema
--   usuario.nombre  -> usuario_sistema.nombre_usuario
--
-- IMPORTANTE: se aplica antes de cargar datos (en el incremento 1 la base
-- todavía está vacía). Si ya hay datos, el script se detiene sin cambiar nada.
-- =====================================================================

BEGIN;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM usuario)
       OR EXISTS (SELECT 1 FROM inquilino)
       OR EXISTS (SELECT 1 FROM administrador_externo) THEN
        RAISE EXCEPTION 'Hay datos cargados: pase primero los datos personales a PERSONA.';
    END IF;
END $$;

-- 1. PERSONA: datos de todas las personas del sistema (generalización)
CREATE TABLE persona (
    id_persona          SERIAL          NOT NULL,
    tipo_usuario        VARCHAR(10)     NOT NULL,   -- SISTEMA o EXTERNO
    tipo_persona        VARCHAR(20)     NOT NULL DEFAULT 'NATURAL',
    tipo_identificacion VARCHAR(10)     NOT NULL DEFAULT 'CEDULA',
    identificacion      VARCHAR(20)     NOT NULL,   -- número de cédula, RUC o pasaporte
    nombres             VARCHAR(100)    NOT NULL,   -- si es empresa: razón social
    apellidos           VARCHAR(100),               -- vacío solo si es empresa
    correo              VARCHAR(150)    NOT NULL,
    telefono            VARCHAR(30),
    direccion           VARCHAR(255),
    fecha_registro      TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_persona PRIMARY KEY (id_persona),
    CONSTRAINT uq_persona_identificacion UNIQUE (identificacion),
    CONSTRAINT uq_persona_tipo UNIQUE (id_persona, tipo_usuario),   -- para las FK de abajo
    CONSTRAINT chk_persona_tipo_usuario CHECK (tipo_usuario IN ('SISTEMA', 'EXTERNO')),
    CONSTRAINT chk_persona_tipo CHECK (tipo_persona IN ('NATURAL', 'EMPRESA')),
    CONSTRAINT chk_persona_tipo_ident CHECK (tipo_identificacion IN ('CEDULA', 'RUC', 'PASAPORTE')),
    CONSTRAINT chk_persona_apellidos CHECK (tipo_persona = 'EMPRESA' OR apellidos IS NOT NULL)
);
-- El correo sirve para iniciar sesión, así que no se repite entre usuarios del sistema.
CREATE UNIQUE INDEX uq_persona_correo_sistema ON persona (correo) WHERE tipo_usuario = 'SISTEMA';

-- 2. USUARIO DEL SISTEMA (propietario, administrador del sistema, contador)
ALTER TABLE usuario RENAME TO usuario_sistema;
ALTER TABLE usuario_sistema RENAME COLUMN nombre TO nombre_usuario;
ALTER TABLE usuario_sistema DROP COLUMN correo;               -- ahora está en persona
ALTER TABLE usuario_sistema
    ADD COLUMN id_persona   INTEGER     NOT NULL,
    ADD COLUMN tipo_usuario VARCHAR(10) NOT NULL DEFAULT 'SISTEMA',
    ADD CONSTRAINT uq_usuario_persona UNIQUE (id_persona),     -- una persona = un usuario
    ADD CONSTRAINT uq_usuario_nombre_usuario UNIQUE (nombre_usuario),
    ADD CONSTRAINT chk_usuario_tipo CHECK (tipo_usuario = 'SISTEMA'),
    ADD CONSTRAINT fk_usuario_persona FOREIGN KEY (id_persona, tipo_usuario)
        REFERENCES persona (id_persona, tipo_usuario);

-- 3. USUARIOS EXTERNOS: inquilino (renta tradicional)
ALTER TABLE inquilino
    DROP COLUMN tipo_persona,
    DROP COLUMN nombre,
    DROP COLUMN identificacion,      -- también quita uq_inquilino_ident
    DROP COLUMN correo,
    DROP COLUMN telefono,
    DROP COLUMN direccion;
ALTER TABLE inquilino
    ADD COLUMN id_persona   INTEGER     NOT NULL,
    ADD COLUMN tipo_usuario VARCHAR(10) NOT NULL DEFAULT 'EXTERNO',
    ADD CONSTRAINT chk_inquilino_tipo_usuario CHECK (tipo_usuario = 'EXTERNO'),
    ADD CONSTRAINT fk_inquilino_persona FOREIGN KEY (id_persona, tipo_usuario)
        REFERENCES persona (id_persona, tipo_usuario),
    -- la misma persona puede ser inquilina de dos propietarios, pero no dos veces del mismo
    ADD CONSTRAINT uq_inquilino_persona UNIQUE (id_propietario, id_persona);

-- 4. USUARIOS EXTERNOS: administrador externo (renta temporal)
ALTER TABLE administrador_externo
    DROP COLUMN tipo_persona,
    DROP COLUMN nombre,
    DROP COLUMN identificacion,      -- también quita uq_admin_ext_ident
    DROP COLUMN direccion,
    DROP COLUMN correo,
    DROP COLUMN telefono;
ALTER TABLE administrador_externo
    ADD COLUMN id_persona   INTEGER     NOT NULL,
    ADD COLUMN tipo_usuario VARCHAR(10) NOT NULL DEFAULT 'EXTERNO',
    ADD CONSTRAINT chk_admin_ext_tipo_usuario CHECK (tipo_usuario = 'EXTERNO'),
    ADD CONSTRAINT fk_admin_ext_persona FOREIGN KEY (id_persona, tipo_usuario)
        REFERENCES persona (id_persona, tipo_usuario),
    ADD CONSTRAINT uq_admin_ext_persona UNIQUE (id_propietario, id_persona);

CREATE INDEX ix_inquilino_persona ON inquilino (id_persona);
CREATE INDEX ix_admin_ext_persona ON administrador_externo (id_persona);

COMMIT;

-- ---------------------------------------------------------------------
-- Ejemplo (pregunta de la Inge): "soy propietaria, ¿puedo encontrar mis
-- datos?" -> nombre, apellido, cédula y correo de un usuario del sistema:
--
--   SELECT u.nombre_usuario, u.rol, p.nombres, p.apellidos,
--          p.identificacion AS cedula, p.correo, p.telefono
--   FROM usuario_sistema u
--   JOIN persona p ON p.id_persona = u.id_persona
--   WHERE u.nombre_usuario = 'pepito';
-- ---------------------------------------------------------------------

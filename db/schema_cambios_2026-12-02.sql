-- =====================================================================
-- Cambios al esquema del 02/12/2026 (se ejecuta DESPUÉS de schema.sql)
-- Sistema Web de Gestión Inmobiliaria · PRY-INM-2026-01 · Grupo 1
-- No modifica ninguna tabla del equipo: solo agrega dos tablas nuevas.
--   [CAMBIO 8]  contador_propietario: el contador o asistente solo ve a los
--               propietarios que le asigna el administrador (PD-02, CR-04).
--   [CAMBIO 9]  aviso: avisos dentro del sistema (RF-07 y CR-02: contratos
--               por vencer, cambios por aprobar). Guarda si ya se envió el correo.
-- =====================================================================

-- [CAMBIO 8] Asignación contador o asistente -> propietario
CREATE TABLE contador_propietario (
    id_contador         INTEGER     NOT NULL,   -- usuario con rol contador
    id_propietario      INTEGER     NOT NULL,   -- usuario con rol propietario
    fecha_asignacion    TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    activo              BOOLEAN     NOT NULL DEFAULT TRUE,
    CONSTRAINT pk_contador_propietario PRIMARY KEY (id_contador, id_propietario),
    CONSTRAINT fk_cp_contador    FOREIGN KEY (id_contador)    REFERENCES usuario (id_usuario),
    CONSTRAINT fk_cp_propietario FOREIGN KEY (id_propietario) REFERENCES usuario (id_usuario),
    CONSTRAINT chk_cp_distintos  CHECK (id_contador <> id_propietario)
);
-- Que los roles sean los correctos se valida en el backend (COMP-B09 Seguridad y roles).
CREATE INDEX idx_cp_propietario ON contador_propietario (id_propietario);

-- [CAMBIO 9] Avisos dentro del sistema
CREATE TABLE aviso (
    id_aviso            SERIAL          NOT NULL,
    id_usuario_destino  INTEGER         NOT NULL,
    tipo                VARCHAR(30)     NOT NULL,
    mensaje             VARCHAR(500)    NOT NULL,
    id_contrato_trad    INTEGER,
    id_contrato_admin   INTEGER,
    id_solicitud        INTEGER,
    leido               BOOLEAN         NOT NULL DEFAULT FALSE,
    fecha_creacion      TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_envio_correo  TIMESTAMP,      -- NULL = el correo aún no sale (se reintenta)
    CONSTRAINT pk_aviso PRIMARY KEY (id_aviso),
    CONSTRAINT fk_aviso_usuario   FOREIGN KEY (id_usuario_destino) REFERENCES usuario (id_usuario),
    CONSTRAINT fk_aviso_ctrad     FOREIGN KEY (id_contrato_trad)   REFERENCES contrato_tradicional (id_contrato_trad),
    CONSTRAINT fk_aviso_cadmin    FOREIGN KEY (id_contrato_admin)  REFERENCES contrato_admin_externo (id_contrato_admin),
    CONSTRAINT fk_aviso_solicitud FOREIGN KEY (id_solicitud)       REFERENCES solicitud_cambio_inmueble (id_solicitud),
    CONSTRAINT chk_aviso_tipo CHECK (tipo IN ('VENCIMIENTO_CONTRATO', 'CAMBIO_INMUEBLE')),
    -- un aviso apunta a una sola cosa: un contrato o una solicitud
    CONSTRAINT chk_aviso_origen CHECK (
        (CASE WHEN id_contrato_trad  IS NOT NULL THEN 1 ELSE 0 END) +
        (CASE WHEN id_contrato_admin IS NOT NULL THEN 1 ELSE 0 END) +
        (CASE WHEN id_solicitud      IS NOT NULL THEN 1 ELSE 0 END) = 1)
);
CREATE INDEX idx_aviso_destino_leido ON aviso (id_usuario_destino, leido);

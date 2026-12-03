-- ============================================================================
-- PROYECTO: PRY-INM-2026-01 - Sistema Web de Gestion Inmobiliaria (Grupo 1)
-- MOTOR: PostgreSQL 17 (Compatible con Reverse Engineering en PowerDesigner)
-- ============================================================================
-- VERSION CORREGIDA (02/12/2026) del script del equipo de BD.
-- El original esta en db/schema_original_equipo.sql. Cada cambio lleva la marca
-- [CAMBIO n] para encontrarlo rapido:
--   [CAMBIO 1] No se puede cobrar dos veces la renta del mismo mes (DA-03)
--              ni la garantia dos veces en el mismo contrato.
--   [CAMBIO 2] Indices en las claves foraneas y en (anio, mes) (RNF-08).
--   [CAMBIO 3] Montos mayores que 0 (DA-02, DA-03, RNF-04).
--   [CAMBIO 4] Dias de aviso solo 15 o 30 (RF-08, RN-16).
--   [CAMBIO 5] El mantenimiento lo asume siempre el propietario (RF-22);
--              en renta temporal el administrador externo solo lo gestiona.
--   [CAMBIO 6] Datos repetidos (id_inmueble, id_inquilino) deben coincidir con
--              su contrato: se agrega una FK compuesta.
--   [CAMBIO 7] Detalles: secuencia del numero de recibo, identificacion unica
--              por propietario y firmantes del acta segun la modalidad.
-- Pendiente (no se agrega todavia): tabla que une contador con propietarios,
-- solo si la docente lo pide en PD-02.
-- ============================================================================

-- 1. USUARIOS Y ROLES (RF-01, RF-02, RF-03, RNF-01, RNF-02)
CREATE TABLE usuario (
    id_usuario          SERIAL          NOT NULL,
    nombre              VARCHAR(120)    NOT NULL,
    correo              VARCHAR(150)    NOT NULL,
    password_hash       VARCHAR(255)    NOT NULL,
    rol                 VARCHAR(20)     NOT NULL,
    activo              BOOLEAN         NOT NULL DEFAULT TRUE,
    fecha_creacion      TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_usuario PRIMARY KEY (id_usuario),
    CONSTRAINT uq_usuario_correo UNIQUE (correo),
    CONSTRAINT chk_usuario_rol CHECK (rol IN ('ADMIN', 'PROPIETARIO', 'CONTADOR'))
);

-- 2. INMUEBLES (RF-04, RF-12, RN-01, RN-07, RN-18)
CREATE TABLE inmueble (
    id_inmueble                 SERIAL          NOT NULL,
    id_propietario              INTEGER         NOT NULL,
    nombre                      VARCHAR(150)    NOT NULL,
    ubicacion                   VARCHAR(255)    NOT NULL,
    metros_cuadrados            NUMERIC(10,2)   NOT NULL,
    caracteristicas_infra       TEXT,
    precio                      NUMERIC(12,2)   NOT NULL,
    anio_adquisicion            SMALLINT        NOT NULL,
    es_amoblado                 BOOLEAN         NOT NULL DEFAULT FALSE,
    modalidad_actual            VARCHAR(20)     NOT NULL,
    activo                      BOOLEAN         NOT NULL DEFAULT TRUE,
    fecha_registro              TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_inmueble PRIMARY KEY (id_inmueble),
    CONSTRAINT fk_inmueble_propietario FOREIGN KEY (id_propietario) REFERENCES usuario (id_usuario),
    CONSTRAINT chk_inmueble_modalidad CHECK (modalidad_actual IN ('TRADICIONAL', 'TEMPORAL')),
    CONSTRAINT chk_inmueble_precio CHECK (precio >= 0),
    CONSTRAINT chk_inmueble_m2 CHECK (metros_cuadrados > 0)
);

-- 3. HISTORIAL DE MODALIDADES (RF-05, RN-13)
CREATE TABLE historial_modalidad (
    id_historial        SERIAL          NOT NULL,
    id_inmueble         INTEGER         NOT NULL,
    modalidad           VARCHAR(20)     NOT NULL,
    fecha_inicio        DATE            NOT NULL,
    fecha_fin           DATE,
    observacion         VARCHAR(255),
    CONSTRAINT pk_historial_modalidad PRIMARY KEY (id_historial),
    CONSTRAINT fk_hist_mod_inmueble FOREIGN KEY (id_inmueble) REFERENCES inmueble (id_inmueble),
    CONSTRAINT chk_hist_modalidad CHECK (modalidad IN ('TRADICIONAL', 'TEMPORAL'))
);

-- 4. SOLICITUDES DE CAMBIO POR ADMIN PARA APROBACION DEL PROPIETARIO (RF-07, RN-14)
CREATE TABLE solicitud_cambio_inmueble (
    id_solicitud            SERIAL          NOT NULL,
    id_inmueble             INTEGER         NOT NULL,
    id_admin_solicitante    INTEGER         NOT NULL,
    datos_propuestos        TEXT            NOT NULL,
    estado                  VARCHAR(20)     NOT NULL DEFAULT 'PENDIENTE',
    fecha_solicitud         TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_respuesta         TIMESTAMP,
    observacion_propietario VARCHAR(255),
    CONSTRAINT pk_solicitud_cambio PRIMARY KEY (id_solicitud),
    CONSTRAINT fk_sol_cambio_inmueble FOREIGN KEY (id_inmueble) REFERENCES inmueble (id_inmueble),
    CONSTRAINT fk_sol_cambio_admin FOREIGN KEY (id_admin_solicitante) REFERENCES usuario (id_usuario),
    CONSTRAINT chk_sol_cambio_estado CHECK (estado IN ('PENDIENTE', 'APROBADO', 'RECHAZADO'))
);

-- 5. INQUILINOS DE RENTA TRADICIONAL (RF-06, RN-05)
CREATE TABLE inquilino (
    id_inquilino        SERIAL          NOT NULL,
    id_propietario      INTEGER         NOT NULL,
    tipo_persona        VARCHAR(20)     NOT NULL,
    nombre              VARCHAR(150)    NOT NULL,
    identificacion      VARCHAR(20)     NOT NULL,
    correo              VARCHAR(150)    NOT NULL,
    telefono            VARCHAR(30),
    direccion           VARCHAR(255),
    activo              BOOLEAN         NOT NULL DEFAULT TRUE,
    CONSTRAINT pk_inquilino PRIMARY KEY (id_inquilino),
    CONSTRAINT fk_inquilino_propietario FOREIGN KEY (id_propietario) REFERENCES usuario (id_usuario),
    CONSTRAINT chk_inquilino_tipo CHECK (tipo_persona IN ('NATURAL', 'EMPRESA')),
    CONSTRAINT uq_inquilino_ident UNIQUE (id_propietario, identificacion)          -- [CAMBIO 7]
);

-- 6. CONTRATOS DE RENTA TRADICIONAL (RF-08, RF-09, RF-10, RN-08, RN-16)
CREATE TABLE contrato_tradicional (
    id_contrato_trad        SERIAL          NOT NULL,
    id_inmueble             INTEGER         NOT NULL,
    id_inquilino            INTEGER         NOT NULL,
    fecha_inicio            DATE            NOT NULL,
    fecha_fin               DATE            NOT NULL,
    valor_mensual           NUMERIC(12,2)   NOT NULL,
    monto_garantia          NUMERIC(12,2)   NOT NULL DEFAULT 0,
    dias_aviso_vencimiento  SMALLINT        NOT NULL DEFAULT 30,
    ruta_pdf                VARCHAR(500),
    nombre_archivo_pdf      VARCHAR(255),
    alerta_enviada          BOOLEAN         NOT NULL DEFAULT FALSE,
    estado                  VARCHAR(20)     NOT NULL DEFAULT 'VIGENTE',
    fecha_registro          TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_contrato_trad PRIMARY KEY (id_contrato_trad),
    CONSTRAINT fk_ctrad_inmueble FOREIGN KEY (id_inmueble) REFERENCES inmueble (id_inmueble),
    CONSTRAINT fk_ctrad_inquilino FOREIGN KEY (id_inquilino) REFERENCES inquilino (id_inquilino),
    CONSTRAINT chk_ctrad_fechas CHECK (fecha_fin > fecha_inicio),
    CONSTRAINT chk_ctrad_aviso CHECK (dias_aviso_vencimiento IN (15, 30)),          -- [CAMBIO 4]
    CONSTRAINT chk_ctrad_montos CHECK (valor_mensual > 0 AND monto_garantia >= 0),   -- [CAMBIO 3]
    CONSTRAINT uq_ctrad_inm_inq UNIQUE (id_contrato_trad, id_inmueble, id_inquilino), -- [CAMBIO 6] para la FK compuesta de cobro
    CONSTRAINT chk_ctrad_estado CHECK (estado IN ('VIGENTE', 'FINALIZADO', 'ANULADO'))
);

-- 7. ADMINISTRADORES EXTERNOS DE RENTA TEMPORAL (RF-14, RN-05)
CREATE TABLE administrador_externo (
    id_admin_externo    SERIAL          NOT NULL,
    id_propietario      INTEGER         NOT NULL,
    tipo_persona        VARCHAR(20)     NOT NULL,
    nombre              VARCHAR(150)    NOT NULL,
    identificacion      VARCHAR(20)     NOT NULL,
    direccion           VARCHAR(255),
    correo              VARCHAR(150)    NOT NULL,
    telefono            VARCHAR(30),
    activo              BOOLEAN         NOT NULL DEFAULT TRUE,
    CONSTRAINT pk_admin_externo PRIMARY KEY (id_admin_externo),
    CONSTRAINT fk_admin_ext_propietario FOREIGN KEY (id_propietario) REFERENCES usuario (id_usuario),
    CONSTRAINT chk_admin_ext_tipo CHECK (tipo_persona IN ('NATURAL', 'EMPRESA')),
    CONSTRAINT uq_admin_ext_ident UNIQUE (id_propietario, identificacion)          -- [CAMBIO 7]
);

-- 8. CONTRATO / ASIGNACION DE ADMINISTRADOR EXTERNO (RF-09, RF-10, RF-15, RN-02, RN-06)
CREATE TABLE contrato_admin_externo (
    id_contrato_admin       SERIAL          NOT NULL,
    id_inmueble             INTEGER         NOT NULL,
    id_admin_externo        INTEGER         NOT NULL,
    plataforma              VARCHAR(50)     NOT NULL,
    porcentaje_comision     NUMERIC(5,2)    NOT NULL,
    fecha_inicio            DATE            NOT NULL,
    fecha_fin               DATE            NOT NULL,
    dias_aviso_vencimiento  SMALLINT        NOT NULL DEFAULT 30,
    ruta_pdf                VARCHAR(500),
    nombre_archivo_pdf      VARCHAR(255),
    alerta_enviada          BOOLEAN         NOT NULL DEFAULT FALSE,
    estado                  VARCHAR(20)     NOT NULL DEFAULT 'VIGENTE',
    fecha_registro          TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_contrato_admin PRIMARY KEY (id_contrato_admin),
    CONSTRAINT fk_cadmin_inmueble FOREIGN KEY (id_inmueble) REFERENCES inmueble (id_inmueble),
    CONSTRAINT fk_cadmin_externo FOREIGN KEY (id_admin_externo) REFERENCES administrador_externo (id_admin_externo),
    CONSTRAINT chk_cadmin_comision CHECK (porcentaje_comision >= 20.00 AND porcentaje_comision <= 30.00),
    CONSTRAINT chk_cadmin_fechas CHECK (fecha_fin > fecha_inicio),
    CONSTRAINT chk_cadmin_aviso CHECK (dias_aviso_vencimiento IN (15, 30)),          -- [CAMBIO 4]
    CONSTRAINT uq_cadmin_inmueble UNIQUE (id_contrato_admin, id_inmueble),          -- [CAMBIO 6] para la FK compuesta de liquidacion
    CONSTRAINT chk_cadmin_estado CHECK (estado IN ('VIGENTE', 'FINALIZADO', 'ANULADO'))
);

-- 9. INVENTARIO DE BIENES AMOBLADOS (RF-11, RF-12, RN-07, RN-15)
CREATE TABLE bien_inventario (
    id_bien             SERIAL          NOT NULL,
    id_inmueble         INTEGER         NOT NULL,
    descripcion         VARCHAR(200)    NOT NULL,
    cantidad            INTEGER         NOT NULL DEFAULT 1,
    estado_fisico       VARCHAR(20)     NOT NULL,
    valor_unitario      NUMERIC(12,2)   NOT NULL,
    activo              BOOLEAN         NOT NULL DEFAULT TRUE,
    fecha_registro      TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_bien_inventario PRIMARY KEY (id_bien),
    CONSTRAINT fk_bien_inmueble FOREIGN KEY (id_inmueble) REFERENCES inmueble (id_inmueble),
    CONSTRAINT chk_bien_estado CHECK (estado_fisico IN ('NUEVO', 'BUENO', 'REGULAR', 'DANADO', 'FALTANTE')),
    CONSTRAINT chk_bien_cantidad CHECK (cantidad >= 0),
    CONSTRAINT chk_bien_valor CHECK (valor_unitario >= 0)
);

-- 10. HISTORIAL DE CAMBIOS DE INVENTARIO (RF-11, RN-15)
CREATE TABLE historial_inventario (
    id_historial_inv    SERIAL          NOT NULL,
    id_bien             INTEGER         NOT NULL,
    id_usuario          INTEGER         NOT NULL,
    accion              VARCHAR(20)     NOT NULL,
    cantidad_anterior   INTEGER,
    cantidad_nueva      INTEGER,
    estado_anterior     VARCHAR(20),
    estado_nuevo        VARCHAR(20),
    valor_anterior      NUMERIC(12,2),
    valor_nuevo         NUMERIC(12,2),
    observacion         VARCHAR(255),
    fecha_cambio        TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_historial_inv PRIMARY KEY (id_historial_inv),
    CONSTRAINT fk_hist_inv_bien FOREIGN KEY (id_bien) REFERENCES bien_inventario (id_bien),
    CONSTRAINT fk_hist_inv_usuario FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario),
    CONSTRAINT chk_hist_inv_accion CHECK (accion IN ('CREACION', 'ACTUALIZACION', 'BAJA'))
);

-- 11. ACTA DE ENTREGA DE INVENTARIO EN PDF (RF-13, RN-15)
CREATE TABLE acta_entrega_inventario (
    id_acta                 SERIAL          NOT NULL,
    id_inmueble             INTEGER         NOT NULL,
    modalidad               VARCHAR(20)     NOT NULL,
    id_inquilino            INTEGER,
    id_admin_externo        INTEGER,
    valor_total_inventario  NUMERIC(12,2)   NOT NULL,
    fecha_emision           TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ruta_pdf                VARCHAR(500)    NOT NULL,
    CONSTRAINT pk_acta_entrega PRIMARY KEY (id_acta),
    CONSTRAINT fk_acta_inmueble FOREIGN KEY (id_inmueble) REFERENCES inmueble (id_inmueble),
    CONSTRAINT fk_acta_inquilino FOREIGN KEY (id_inquilino) REFERENCES inquilino (id_inquilino),
    CONSTRAINT fk_acta_admin_ext FOREIGN KEY (id_admin_externo) REFERENCES administrador_externo (id_admin_externo),
    CONSTRAINT chk_acta_modalidad CHECK (modalidad IN ('TRADICIONAL', 'TEMPORAL')),
    -- [CAMBIO 7] Firma el inquilino en renta tradicional o el administrador externo en temporal (RN-15)
    CONSTRAINT chk_acta_firmante CHECK (
        (modalidad = 'TRADICIONAL' AND id_inquilino IS NOT NULL AND id_admin_externo IS NULL) OR
        (modalidad = 'TEMPORAL' AND id_admin_externo IS NOT NULL AND id_inquilino IS NULL))
);

-- 12. LIQUIDACION MENSUAL DE RENTA TEMPORAL (RF-16, RF-17, RN-02, RN-03)
CREATE TABLE liquidacion_temporal (
    id_liquidacion          SERIAL          NOT NULL,
    id_contrato_admin       INTEGER         NOT NULL,
    id_inmueble             INTEGER         NOT NULL,
    anio                    SMALLINT        NOT NULL,
    mes                     SMALLINT        NOT NULL,
    ingreso_bruto           NUMERIC(12,2)   NOT NULL,
    porcentaje_aplicado     NUMERIC(5,2)    NOT NULL,
    monto_comision          NUMERIC(12,2)   NOT NULL,
    ruta_pdf_plataforma     VARCHAR(500)    NOT NULL,
    ruta_excel_detalle      VARCHAR(500),
    fecha_registro          TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_liquidacion_temp PRIMARY KEY (id_liquidacion),
    CONSTRAINT fk_liq_contrato_admin FOREIGN KEY (id_contrato_admin) REFERENCES contrato_admin_externo (id_contrato_admin),
    -- [CAMBIO 6] El inmueble de la liquidacion debe ser el mismo del contrato
    CONSTRAINT fk_liq_contrato_inmueble FOREIGN KEY (id_contrato_admin, id_inmueble) REFERENCES contrato_admin_externo (id_contrato_admin, id_inmueble),
    CONSTRAINT fk_liq_inmueble FOREIGN KEY (id_inmueble) REFERENCES inmueble (id_inmueble),
    CONSTRAINT uq_liq_inmueble_periodo UNIQUE (id_inmueble, anio, mes),
    CONSTRAINT chk_liq_mes CHECK (mes BETWEEN 1 AND 12),
    CONSTRAINT chk_liq_comision CHECK (porcentaje_aplicado >= 20.00 AND porcentaje_aplicado <= 30.00),
    CONSTRAINT chk_liq_montos CHECK (ingreso_bruto > 0 AND monto_comision >= 0)    -- [CAMBIO 3]
);

-- 13. FACTURA DIGITAL DEL ADMINISTRADOR EXTERNO (RF-18, RN-03)
CREATE TABLE factura_admin_externo (
    id_factura_admin    SERIAL          NOT NULL,
    id_liquidacion      INTEGER         NOT NULL,
    numero_factura      VARCHAR(50)     NOT NULL,
    fecha_emision       DATE            NOT NULL,
    monto               NUMERIC(12,2)   NOT NULL,
    ruta_pdf            VARCHAR(500)    NOT NULL,
    fecha_registro      TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_factura_admin PRIMARY KEY (id_factura_admin),
    CONSTRAINT fk_fact_liquidacion FOREIGN KEY (id_liquidacion) REFERENCES liquidacion_temporal (id_liquidacion),
    CONSTRAINT uq_fact_liquidacion UNIQUE (id_liquidacion),
    CONSTRAINT chk_fact_monto CHECK (monto > 0)                                    -- [CAMBIO 3]
);

-- 14. COBROS DE RENTA TRADICIONAL Y GARANTIA (RF-19, RN-08)
CREATE TABLE cobro_tradicional (
    id_cobro            SERIAL          NOT NULL,
    id_contrato_trad    INTEGER         NOT NULL,
    id_inmueble         INTEGER         NOT NULL,
    id_inquilino        INTEGER         NOT NULL,
    concepto            VARCHAR(20)     NOT NULL,
    anio                SMALLINT        NOT NULL,
    mes                 SMALLINT        NOT NULL,
    monto               NUMERIC(12,2)   NOT NULL,
    fecha_pago          DATE            NOT NULL,
    observacion         VARCHAR(255),
    CONSTRAINT pk_cobro_trad PRIMARY KEY (id_cobro),
    CONSTRAINT fk_cobro_contrato FOREIGN KEY (id_contrato_trad) REFERENCES contrato_tradicional (id_contrato_trad),
    CONSTRAINT fk_cobro_inmueble FOREIGN KEY (id_inmueble) REFERENCES inmueble (id_inmueble),
    CONSTRAINT fk_cobro_inquilino FOREIGN KEY (id_inquilino) REFERENCES inquilino (id_inquilino),
    -- [CAMBIO 6] Inmueble e inquilino del cobro deben ser los mismos del contrato
    CONSTRAINT fk_cobro_contrato_datos FOREIGN KEY (id_contrato_trad, id_inmueble, id_inquilino)
        REFERENCES contrato_tradicional (id_contrato_trad, id_inmueble, id_inquilino),
    CONSTRAINT chk_cobro_monto CHECK (monto > 0),                                  -- [CAMBIO 3]
    CONSTRAINT chk_cobro_concepto CHECK (concepto IN ('RENTA_MENSUAL', 'GARANTIA')),
    CONSTRAINT chk_cobro_mes CHECK (mes BETWEEN 1 AND 12)
);

-- 15. RECIBOS NUMERADOS EN PDF (RF-20, RN-08)
-- [CAMBIO 7] La secuencia da numeros consecutivos sin que el backend los calcule
CREATE SEQUENCE seq_numero_recibo START WITH 1 INCREMENT BY 1;

CREATE TABLE recibo_cobro (
    id_recibo           SERIAL          NOT NULL,
    id_cobro            INTEGER         NOT NULL,
    numero_recibo       INTEGER         NOT NULL DEFAULT nextval('seq_numero_recibo'),  -- [CAMBIO 7]
    fecha_emision       TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ruta_pdf            VARCHAR(500)    NOT NULL,
    CONSTRAINT pk_recibo_cobro PRIMARY KEY (id_recibo),
    CONSTRAINT fk_recibo_cobro FOREIGN KEY (id_cobro) REFERENCES cobro_tradicional (id_cobro),
    CONSTRAINT uq_recibo_cobro UNIQUE (id_cobro),
    CONSTRAINT uq_recibo_numero UNIQUE (numero_recibo)
);

-- 16. EGRESOS: SERVICIOS BASICOS, ALICUOTAS Y MANTENIMIENTO (RF-21, RF-22, RN-09)
CREATE TABLE egreso (
    id_egreso           SERIAL          NOT NULL,
    id_inmueble         INTEGER         NOT NULL,
    id_usuario_registro INTEGER         NOT NULL,
    categoria           VARCHAR(20)     NOT NULL,
    asumido_por         VARCHAR(20)     NOT NULL,
    monto               NUMERIC(12,2)   NOT NULL,
    fecha_egreso        DATE            NOT NULL,
    numero_factura      VARCHAR(50),
    ruta_comprobante    VARCHAR(500),
    descripcion         VARCHAR(255),
    fecha_registro      TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_egreso PRIMARY KEY (id_egreso),
    CONSTRAINT fk_egreso_inmueble FOREIGN KEY (id_inmueble) REFERENCES inmueble (id_inmueble),
    CONSTRAINT fk_egreso_usuario FOREIGN KEY (id_usuario_registro) REFERENCES usuario (id_usuario),
    CONSTRAINT chk_egreso_categoria CHECK (categoria IN ('AGUA', 'LUZ', 'TELEFONO', 'INTERNET', 'ALICUOTA', 'MANTENIMIENTO')),
    CONSTRAINT chk_egreso_asumido CHECK (asumido_por IN ('PROPIETARIO', 'INQUILINO')),
    CONSTRAINT chk_egreso_monto CHECK (monto > 0),                                 -- [CAMBIO 3] antes >= 0
    -- [CAMBIO 5] RF-22: el mantenimiento lo paga siempre el propietario
    CONSTRAINT chk_egreso_mantenimiento CHECK (categoria <> 'MANTENIMIENTO' OR asumido_por = 'PROPIETARIO')
);

-- 17. BITACORA DE AUDITORIA (RNF-11)
CREATE TABLE bitacora_auditoria (
    id_bitacora         SERIAL          NOT NULL,
    id_usuario          INTEGER         NOT NULL,
    fecha_hora          TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    modulo              VARCHAR(50)     NOT NULL,
    accion              VARCHAR(20)     NOT NULL,
    tabla_afectada      VARCHAR(50),
    id_registro         INTEGER,
    detalle             TEXT,
    CONSTRAINT pk_bitacora PRIMARY KEY (id_bitacora),
    CONSTRAINT fk_bitacora_usuario FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario),
    CONSTRAINT chk_bitacora_accion CHECK (accion IN ('INICIAR_SESION', 'CREAR', 'ACTUALIZAR', 'ELIMINAR'))
);

-- ============================================================================
-- [CAMBIO 1] Cobros que no se pueden repetir (indices unicos parciales)
-- ============================================================================
-- Una sola renta mensual por contrato y por mes (DA-03)
CREATE UNIQUE INDEX uq_cobro_renta_mes ON cobro_tradicional (id_contrato_trad, anio, mes)
    WHERE concepto = 'RENTA_MENSUAL';
-- Una sola garantia por contrato (se cobra una vez al inicio, RN-08)
CREATE UNIQUE INDEX uq_cobro_garantia ON cobro_tradicional (id_contrato_trad)
    WHERE concepto = 'GARANTIA';

-- ============================================================================
-- [CAMBIO 2] Indices para que las consultas y reportes sean rapidos (RNF-08)
-- PostgreSQL no crea indices solos en las claves foraneas.
-- ============================================================================
CREATE INDEX ix_inmueble_propietario      ON inmueble (id_propietario);
CREATE INDEX ix_hist_mod_inmueble         ON historial_modalidad (id_inmueble);
CREATE INDEX ix_sol_cambio_inmueble       ON solicitud_cambio_inmueble (id_inmueble);
CREATE INDEX ix_ctrad_inmueble            ON contrato_tradicional (id_inmueble);
CREATE INDEX ix_ctrad_inquilino           ON contrato_tradicional (id_inquilino);
CREATE INDEX ix_ctrad_fin                 ON contrato_tradicional (fecha_fin);      -- revision diaria de vencimientos
CREATE INDEX ix_cadmin_inmueble           ON contrato_admin_externo (id_inmueble);
CREATE INDEX ix_cadmin_externo            ON contrato_admin_externo (id_admin_externo);
CREATE INDEX ix_cadmin_fin                ON contrato_admin_externo (fecha_fin);    -- revision diaria de vencimientos
CREATE INDEX ix_bien_inmueble             ON bien_inventario (id_inmueble);
CREATE INDEX ix_hist_inv_bien             ON historial_inventario (id_bien);
CREATE INDEX ix_acta_inmueble             ON acta_entrega_inventario (id_inmueble);
CREATE INDEX ix_liq_contrato_admin        ON liquidacion_temporal (id_contrato_admin);
CREATE INDEX ix_cobro_inmueble_periodo    ON cobro_tradicional (id_inmueble, anio, mes);
CREATE INDEX ix_egreso_inmueble_fecha     ON egreso (id_inmueble, fecha_egreso);
CREATE INDEX ix_bitacora_usuario_fecha    ON bitacora_auditoria (id_usuario, fecha_hora);
-- liquidacion_temporal (id_inmueble, anio, mes) ya tiene indice por su UNIQUE.

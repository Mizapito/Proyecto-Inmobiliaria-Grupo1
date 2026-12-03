-- Cambio 2026-12-03: un inmueble puede tener varios propietarios (p. ej. hermanos).
-- Pedido por la docente: relacion Ingresa PROPIETARIOS N:N INMUEBLES.
-- inmueble.id_propietario se conserva como el propietario que lo registro (no se borra nada).
CREATE TABLE inmueble_propietario (
    id_inmueble     INTEGER     NOT NULL,
    id_propietario  INTEGER     NOT NULL,   -- usuario con rol PROPIETARIO
    fecha_registro  TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_inmueble_propietario PRIMARY KEY (id_inmueble, id_propietario),
    CONSTRAINT fk_ip_inmueble    FOREIGN KEY (id_inmueble)    REFERENCES inmueble (id_inmueble),
    CONSTRAINT fk_ip_propietario FOREIGN KEY (id_propietario) REFERENCES usuario (id_usuario)
);
CREATE INDEX ix_ip_propietario ON inmueble_propietario (id_propietario);
-- Copia los dueños actuales a la tabla nueva.
INSERT INTO inmueble_propietario (id_inmueble, id_propietario)
SELECT id_inmueble, id_propietario FROM inmueble;

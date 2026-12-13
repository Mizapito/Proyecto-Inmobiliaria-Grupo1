-- =====================================================================
-- CV-03 · Verificación del modelo de datos MER-01 v4 (RV Grupo 1)
-- Se ejecuta DESPUÉS de los 4 scripts de db/ sobre una base vacía.
-- Todo corre dentro de una transacción que termina en ROLLBACK:
-- no deja datos guardados.
-- Uso:  psql -U inmobiliaria -d inmobiliaria -f db/pruebas/CV-03_restricciones.sql
-- Cada prueba imprime "PASA" o "FALLA". Copie la salida como evidencia.
-- =====================================================================
\set ON_ERROR_STOP on
BEGIN;

-- Datos sintéticos válidos (no son personas reales)
INSERT INTO persona (id_persona, tipo_usuario, identificacion, nombres, apellidos, correo)
VALUES (9001,'SISTEMA','1799999001','Carlos','Pérez','cv03.carlos@ejemplo.test'),
       (9002,'SISTEMA','1799999002','María','Pérez','cv03.maria@ejemplo.test'),
       (9003,'SISTEMA','1799999003','Ana','Torres','cv03.ana@ejemplo.test'),
       (9004,'EXTERNO','1799999004','Luis','Mora','cv03.luis@ejemplo.test');
INSERT INTO usuario_sistema (id_usuario, nombre_usuario, password_hash, rol, id_persona)
VALUES (9001,'cv03.carlos','hash','PROPIETARIO',9001),
       (9002,'cv03.maria','hash','PROPIETARIO',9002),
       (9003,'cv03.ana','hash','CONTADOR',9003);
INSERT INTO inmueble (id_inmueble, id_propietario, nombre, ubicacion, metros_cuadrados, precio, anio_adquisicion, modalidad_actual)
VALUES (9001, 9001, 'Casa Quito Norte', 'Quito', 120.50, 85000.00, 2019, 'TEMPORAL');
INSERT INTO inmueble_propietario (id_inmueble, id_propietario) VALUES (9001,9001),(9001,9002);
INSERT INTO administrador_externo (id_admin_externo, id_propietario, id_persona) VALUES (9001, 9001, 9004);

CREATE TEMP TABLE resultado (prueba text, esperado text, obtenido text);

-- Función de ayuda: intenta un INSERT y anota si fue rechazado
CREATE FUNCTION pg_temp.probar(nombre text, sentencia text, debe_fallar boolean) RETURNS void AS $$
BEGIN
  BEGIN
    EXECUTE sentencia;
    INSERT INTO resultado VALUES (nombre, CASE WHEN debe_fallar THEN 'rechazado' ELSE 'aceptado' END, 'aceptado');
  EXCEPTION WHEN others THEN
    INSERT INTO resultado VALUES (nombre, CASE WHEN debe_fallar THEN 'rechazado' ELSE 'aceptado' END, 'rechazado: ' || SQLERRM);
  END;
END $$ LANGUAGE plpgsql;

SELECT pg_temp.probar('P1 RF-15 comisión 20 %',
  $q$INSERT INTO contrato_admin_externo (id_inmueble,id_admin_externo,plataforma,porcentaje_comision,fecha_inicio,fecha_fin) VALUES (9001,9001,'Airbnb',20.00,'2026-01-01','2026-12-31')$q$, false);
SELECT pg_temp.probar('P2 RF-15 comisión 30 %',
  $q$INSERT INTO contrato_admin_externo (id_inmueble,id_admin_externo,plataforma,porcentaje_comision,fecha_inicio,fecha_fin) VALUES (9001,9001,'Booking',30.00,'2026-01-01','2026-12-31')$q$, false);
SELECT pg_temp.probar('P3 RF-15 comisión 35 % (fuera de 20–30 %)',
  $q$INSERT INTO contrato_admin_externo (id_inmueble,id_admin_externo,plataforma,porcentaje_comision,fecha_inicio,fecha_fin) VALUES (9001,9001,'Airbnb',35.00,'2026-01-01','2026-12-31')$q$, true);
SELECT pg_temp.probar('P4 RF-08 aviso de 20 días (solo 15 o 30)',
  $q$INSERT INTO contrato_admin_externo (id_inmueble,id_admin_externo,plataforma,porcentaje_comision,fecha_inicio,fecha_fin,dias_aviso_vencimiento) VALUES (9001,9001,'Airbnb',25.00,'2026-01-01','2026-12-31',20)$q$, true);
SELECT pg_temp.probar('P5 RF-22 mantenimiento asumido por el inquilino',
  $q$INSERT INTO egreso (id_inmueble,id_usuario_registro,categoria,asumido_por,monto,fecha_egreso) VALUES (9001,9003,'MANTENIMIENTO','INQUILINO',50.00,'2026-12-01')$q$, true);
SELECT pg_temp.probar('P6 RF-22 mantenimiento asumido por el propietario',
  $q$INSERT INTO egreso (id_inmueble,id_usuario_registro,categoria,asumido_por,monto,fecha_egreso) VALUES (9001,9003,'MANTENIMIENTO','PROPIETARIO',50.00,'2026-12-01')$q$, false);
SELECT pg_temp.probar('P7 RF-04 inmueble con 0 m²',
  $q$INSERT INTO inmueble (id_propietario,nombre,ubicacion,metros_cuadrados,precio,anio_adquisicion,modalidad_actual) VALUES (9001,'X','Quito',0,1000,2020,'TRADICIONAL')$q$, true);
SELECT pg_temp.probar('P8 RF-02 rol que no existe (INQUILINO)',
  $q$INSERT INTO usuario_sistema (nombre_usuario,password_hash,rol,id_persona) VALUES ('x','hash','INQUILINO',9004)$q$, true);
SELECT pg_temp.probar('P9 CR-06 persona EXTERNA como usuario del sistema',
  $q$INSERT INTO usuario_sistema (nombre_usuario,password_hash,rol,id_persona) VALUES ('luis','hash','PROPIETARIO',9004)$q$, true);
SELECT pg_temp.probar('P10 CR-04 contador asignado a sí mismo',
  $q$INSERT INTO contador_propietario (id_contador,id_propietario) VALUES (9003,9003)$q$, true);
SELECT pg_temp.probar('P11 CR-05 mismo dueño dos veces en un inmueble',
  $q$INSERT INTO inmueble_propietario (id_inmueble,id_propietario) VALUES (9001,9001)$q$, true);

-- P12 RNF-04: comisión exacta con NUMERIC (1000,00 × 25 % = 250,00)
INSERT INTO resultado
SELECT 'P12 RNF-04 1000,00 × 25 % con NUMERIC', '250.00',
       (ROUND(1000.00::numeric(12,2) * 25.00::numeric(5,2) / 100, 2))::text;

-- P13 CR-05: los dos copropietarios ven el inmueble por inmueble_propietario
INSERT INTO resultado
SELECT 'P13 CR-05 copropietarios del inmueble 9001', '2', count(*)::text
FROM inmueble_propietario WHERE id_inmueble = 9001;

SELECT prueba,
       esperado,
       obtenido,
       CASE WHEN obtenido = esperado OR (esperado = 'rechazado' AND obtenido LIKE 'rechazado%') THEN 'PASA' ELSE 'FALLA' END AS estado
FROM resultado ORDER BY 1;

SELECT version();
ROLLBACK;

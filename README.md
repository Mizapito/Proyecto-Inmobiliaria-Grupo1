# Sistema Web de Gestión Inmobiliaria · Grupo 1

Proyecto PRY-INM-2026-01 de Ingeniería de Software (Modelos de procesos de desarrollo).
Aplicación web para que los propietarios gestionen sus inmuebles, contratos, inventario,
liquidaciones, cobros, egresos y reportes. Modelo incremental (I1 e I2).

**Equipo:**

Luis Andrés Calderón Ramos (líder) ·

Edwin Lenin Andrango Sosapanta (programador) ·

Victor Alexander Núñez Largo (diseñador) ·

David Francisco Sigsi Brito (analista).


## Enlaces del proyecto

| Qué | Enlace |
|---|---|
| Repositorio | https://github.com/Mizapito/Proyecto-Inmobiliaria-Grupo1 |
| Jira (tablero SCRUM: épicas, requisitos y cambios) | https://id.atlassian.com/invite/p/jira-software?id=DyynNiUdQ72YpsqlvS0dKA |
| Pantallas PANT-01 a PANT-06 (Figma) | https://www.figma.com/design/mhSaQyayaerJ2UDiCxxRRV |
| Diagrama de despliegue DD-01 (Canva) | https://www.canva.com/design/DAHcnFmNtCQ/view |
| Todos los diagramas (.drawio y .png) | [docs/diseno/diagramas](docs/diseno/diagramas) |
| Prototipos en HTML | [docs/diseno/ui](docs/diseno/ui) |

## Documentos

| Documento | Versión | Archivo |
|---|---|---|
| Acta de inicio (firmada) | v1.1 | [docs/acta/Grupo1_Acta_Inicio_v1.1_Firmada.pdf](docs/acta/Grupo1_Acta_Inicio_v1.1_Firmada.pdf) |
| SRS (requisitos, ISO/IEC/IEEE 29148) | v1.1 | [docs/srs/Grupo1_SRS_v1.1.pdf](docs/srs/Grupo1_SRS_v1.1.pdf) |
| DAS (análisis del sistema) | v1 | [docs/DAS_Grupo1.pdf](docs/DAS_Grupo1.pdf) |
| DADS (arquitectura y diseño) | v1 | [docs/diseno/DADS_Grupo1.pdf](docs/diseno/DADS_Grupo1.pdf) |
| RV (verificación, ISO/IEC 12207 §6.4.9) | v0.5 | [docs/vyv/Grupo1_RV_v0.5.docx](docs/vyv/Grupo1_RV_v0.5.docx) |
| RVAL (validación, ISO/IEC 12207 §6.4.11) | v0.5 | [docs/vyv/Grupo1_RVAL_v0.5.docx](docs/vyv/Grupo1_RVAL_v0.5.docx) |

## Diagramas

| ID | Diagrama | Carpeta |
|---|---|---|
| DAS-01 | Contexto | [contexto](docs/diseno/diagramas/contexto) |
| DA-01 a DA-07, DA-03B | Actividades UML | [actividades](docs/diseno/diagramas/actividades) |
| UC-01 a UC-07 | Casos de uso UML | [casos_de_uso](docs/diseno/diagramas/casos_de_uso) |
| MER-02 | Entidad-relación conceptual | [base_de_datos](docs/diseno/diagramas/base_de_datos) |
| MER-01 | Modelo lógico | [base_de_datos](docs/diseno/diagramas/base_de_datos) |
| DCOMP-01 | Componentes UML | [componentes](docs/diseno/diagramas/componentes) |
| DD-01 | Despliegue | [despliegue](docs/diseno/diagramas/despliegue) · [Canva](https://www.canva.com/design/DAHcnFmNtCQ/view) |
| DS-01 a DS-05 | Secuencia UML (una por rol: administrador, propietario, contador, inquilino, administrador externo) | [secuencia](docs/diseno/diagramas/secuencia) |
| PANT-01 a PANT-06 | Pantallas principales | [ui](docs/diseno/ui) · [Figma](https://www.figma.com/design/mhSaQyayaerJ2UDiCxxRRV) |
| Prototipo navegable | Todas las pantallas del sistema por rol | [Figma · Prototipo por rol](https://www.figma.com/design/mhSaQyayaerJ2UDiCxxRRV?node-id=57-2) |

Los archivos .drawio se abren en https://app.diagrams.net (Archivo → Abrir desde → Dispositivo).

## Tecnología

Nginx (frontend, puerto 8080) · Apache + mod_wsgi + Flask (backend) · PostgreSQL 17 · Postfix (correo) ·
Docker Compose. Los PDF se guardan en el volumen /data/documentos; la base guarda solo la ruta.

## Cómo ejecutar

Guía completa en [README_CODIGO.md](README_CODIGO.md) y arquitectura de carpetas en [ARQUITECTURA.md](ARQUITECTURA.md).
En resumen: copiar `.env.example` a `.env`, ajustar las claves y levantar con `docker compose up`.
La base se crea corriendo los scripts de `db/` en orden (ver [db/README.md](db/README.md)).

## Estructura del repositorio

```
backend/             Aplicación Flask (módulos, servicios, pruebas y Dockerfile)
frontend/            Pantallas HTML + CSS + JS y configuración de Nginx
db/                  schema.sql, scripts de cambios en orden, modelo pgModeler (.dbm) y pruebas SQL
comunicacion/        Notas de comunicación entre componentes (API REST)
docker-compose.yml   Orquestación de los contenedores
README_CODIGO.md     Cómo instalar y ejecutar el aplicativo
ARQUITECTURA.md      Mapa de carpetas y arquitectura
docs/
  acta/              Acta de inicio
  srs/               Especificación de requisitos
  DAS_Grupo1.pdf     Análisis del sistema
  diseno/
    DADS_Grupo1.pdf  Arquitectura y diseño
    diagramas/       .drawio y .png por tipo
    ui/              Prototipos de pantallas
  vyv/               Verificación y validación (RV, RVAL) con evidencias
```

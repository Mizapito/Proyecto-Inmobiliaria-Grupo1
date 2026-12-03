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
| Jira (tablero SCRUM: épicas, requisitos y cambios) | https://proyecto-inmobiliaria-grupo1.atlassian.net/jira/software/projects/SCRUM/boards |
| Pantallas PANT-01 a PANT-06 (Figma, editable) | https://www.figma.com/design/mhSaQyayaerJ2UDiCxxRRV |
| Diagrama de despliegue DD-01 (Canva, editable) | https://www.canva.com/design/DAHcnFmNtCQ/edit |
| Todos los diagramas (.drawio y .png) | [docs/diseno/diagramas](docs/diseno/diagramas) |
| Prototipos en HTML | [docs/diseno/ui](docs/diseno/ui) |

## Documentos

| Documento | Versión | Archivo |
|---|---|---|
| Acta de inicio (firmada) | v1.1 | [docs/acta/Grupo1_Acta_Inicio_v1.1_Firmada.pdf](docs/acta/Grupo1_Acta_Inicio_v1.1_Firmada.pdf) |
| SRS (requisitos, ISO/IEC/IEEE 29148) | v1.1 | [docs/srs/Grupo1_SRS_v1.1.pdf](docs/srs/Grupo1_SRS_v1.1.pdf) |
| DAS (análisis del sistema) | v1 | [docs/DAS_Grupo1.pdf](docs/DAS_Grupo1.pdf) |
| DADS (arquitectura y diseño) | v1 | [docs/diseno/Grupo1_DADS.pdf](docs/diseno/Grupo1_DADS.pdf) |

## Diagramas

| ID | Diagrama | Carpeta |
|---|---|---|
| DAS-01 | Contexto | [contexto](docs/diseno/diagramas/contexto) |
| DA-01 a DA-07, DA-03B | Actividades UML | [actividades](docs/diseno/diagramas/actividades) |
| UC-01 a UC-07 | Casos de uso UML | [casos_de_uso](docs/diseno/diagramas/casos_de_uso) |
| MER-02 | Entidad-relación conceptual| [base_de_datos](docs/diseno/diagramas/base_de_datos) |
| MER-01 | Modelo lógico  | [base_de_datos](docs/diseno/diagramas/base_de_datos) |
| DCOMP-01 | Componentes UML | [componentes](docs/diseno/diagramas/componentes) |
| DD-01 | Despliegue | [despliegue](docs/diseno/diagramas/despliegue) · [Canva](https://www.canva.com/design/DAHcnFmNtCQ/edit) |
| DS-01 | Secuencia (informe mensual y comisión) | [secuencia](docs/diseno/diagramas/secuencia) |
| PANT-01 a PANT-06 | Pantallas | [ui](docs/diseno/ui) · [Figma](https://www.figma.com/design/mhSaQyayaerJ2UDiCxxRRV) |

Los archivos .drawio se abren en https://app.diagrams.net (Archivo → Abrir desde → Dispositivo).

## Tecnología

Nginx (frontend, puerto 8080) · Apache + mod_wsgi + Flask (backend) · PostgreSQL 17 · Postfix (correo) ·
Docker Compose. Los PDF se guardan en el volumen /data/documentos; la base guarda solo la ruta.

## Estructura del repositorio

```
docs/
  acta/              Acta de inicio
  srs/               Especificación de requisitos
  DAS_Grupo1.docx    Análisis del sistema 
  diseno/
    Grupo1_DADS.docx Arquitectura y diseño 
    diagramas/       .drawio y .png por tipo
    ui/              Prototipos de pantallas
db/                  
```

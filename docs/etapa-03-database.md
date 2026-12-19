# NexoAI Hub — Etapa 3

## Base de datos y persistencia

Versión: 0.3.0

## Objetivo

Implementar una infraestructura de persistencia de datos que permita almacenar, consultar, actualizar y eliminar información de manera permanente.

## Tecnologías utilizadas

- Python 3.13.5
- FastAPI
- SQLAlchemy
- SQLite
- Alembic
- Pydantic
- Pytest
- Ruff

## Funcionalidades implementadas

- Configuración centralizada de la base de datos.
- Administración de conexiones y sesiones.
- Modelo de datos de proyectos.
- Patrón repositorio.
- Capa de servicios.
- Migraciones mediante Alembic.
- Operaciones CRUD de proyectos.
- Identificadores únicos UUID.
- Fechas de creación y actualización.
- Diagnóstico del estado de la base de datos.
- Pruebas automatizadas con una base de datos independiente.
- Exclusión de archivos privados mediante Git.

## Arquitectura

API REST → Servicios → Repositorios → SQLAlchemy → SQLite.

## Base de datos

Archivo local: data/nexoai.db

Tablas:

- projects
- alembic_version

## Comandos principales

Aplicar migraciones:

`python -m alembic upgrade head`

Consultar migración actual:

`python -m alembic current`

Verificar cambios pendientes:

`python -m alembic check`

Iniciar servidor:

`bash scripts/iniciar.sh`

Ejecutar pruebas:

`bash scripts/test.sh`

## Resultados

- 25 pruebas automatizadas aprobadas.
- 0 pruebas fallidas.
- Ruff sin errores.
- Dependencias sin conflictos.
- Persistencia de datos en disco comprobada.

## Limitaciones actuales

- Base de datos SQLite para desarrollo local.
- Autenticación y autorización pendientes.
- Aislamiento de proyectos pendiente.
- Se permiten nombres de proyectos duplicados.
- Advertencia de compatibilidad entre Starlette y HTTPX pendiente de revisión.
- El servidor no debe exponerse públicamente sin implementar las medidas de seguridad correspondientes.

## Próxima etapa

Etapa 4: Autenticación y seguridad.


## Base de datos

NexoAI Hub utiliza SQLAlchemy y SQLite para la persistencia de datos, con Alembic para la administración de migraciones.

Antes de iniciar el servidor por primera vez, ejecutar:

```bash
python -m alembic upgrade head
```

La base de datos local se almacena en `data/nexoai.db` y está excluida del repositorio.

## Estado del desarrollo

- [x] Etapa 1: Preparación del entorno.
- [x] Etapa 2: Backend principal.
- [x] Etapa 3: Base de datos y persistencia.
- [ ] Etapa 4: Autenticación y seguridad.

Versión: 0.3.0

Pruebas automatizadas: 25.
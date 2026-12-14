# Etapa 2 - Backend principal

## Version objetivo

0.2.0

## Objetivo

Desarrollar el nucleo modular de NexoAI Hub.

## Funcionalidades

- Configuracion centralizada.
- Sistema de logs con rotacion.
- Manejo centralizado de excepciones.
- Middleware de solicitudes HTTP.
- API versionada.
- Registro de modulos.
- CRUD de proyectos.
- Respuestas JSON estandarizadas.

## Pruebas

- 5 pruebas originales.
- 4 pruebas de modulos.
- 7 pruebas de proyectos.
- 3 pruebas de middleware.

Total esperado: 19 pruebas.

## Limitaciones

- Los proyectos se almacenan en memoria.
- No existe autenticacion de usuarios.
- No existe aislamiento entre proyectos.
- Las integraciones externas estan pendientes.
- El servidor es exclusivamente de desarrollo local.
- Advertencia de compatibilidad HTTPX pendiente.

## Proxima etapa

Base de datos y persistencia.
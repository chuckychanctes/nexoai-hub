# Estado del proyecto — NexoAI Hub

## Resumen de avance

| Etapa | Descripción | Estado |
| :--- | :--- | :--- |
| 1 | Preparación del entorno (`v0.1.0`) | Completada |
| 2 | Backend principal y API REST (`v0.2.0`) | Completada |
| 3 | Base de datos SQLite y Alembic (`v0.3.0`) | Completada |
| 4 | Seguridad, Auth JWT, RBAC, API Keys y Hardening (`v0.4.0`) | Completada (pendiente merge/tag) |
| 5 | Servidor MCP base (`stdio`, tools, resources, prompts) | Base operativa |
| 6 | Panel de administración web (`/admin`) | Base operativa |
| 7 | Módulo de correo electrónico | Pendiente |
| 8 | Módulo de WhatsApp | Pendiente |
| 9 | Módulo de Instagram y Facebook | Pendiente |
| 10 | Módulo de YouTube y TikTok | Pendiente |
| 11 | Módulo de inteligencia artificial y agentes | Pendiente |
| 12 | Módulo de voz, audio y multimedia | Pendiente |
| 13 | Webhooks y tareas programadas | Pendiente |
| 14 | Integración con n8n y Archivo Enigma | Pendiente |
| 15 | Auditoría integral, pruebas y optimización | Pendiente |
| 16 | Despliegue en producción (`v1.0.0`) | Pendiente |

## Verificación de archivos sensibles en Git

Asegurar siempre antes de hacer commit que `.env`, `data/*.db`, `data/backups/*` y `logs/*.log` permanezcan ignorados por `.gitignore` y sin seguimiento en Git.

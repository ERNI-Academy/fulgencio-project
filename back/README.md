# Backend de foto y dibujo

FastAPI con módulos `database`, `images`, `photo_service`, `robot_service` y
`robot_protocol`. Consulta el README de la raíz para configuración, endpoints,
contrato Firebase y despliegue. Los tests no usan servicios reales.


La Raspberry consulta `GET /robot/users/{id}` por HTTPS con `Authorization: Bearer <ROBOT_API_KEY>`. Configura una clave aleatoria de al menos 32 caracteres en el secret de GitHub `ROBOT_API_KEY` y la misma clave en `azure.env` de la Raspberry; el backend conserva `DATABASE_URL`. El endpoint devuelve 401 sin clave válida y 404 para IDs inexistentes. `GET /robot/access-check` comprueba la autenticación. No publiques esta clave en el frontend.

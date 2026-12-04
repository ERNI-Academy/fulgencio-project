# GitHub Secrets

La configuración vigente de PostgreSQL, Firebase, imágenes, Docker y GitHub
Actions se describe en el [README principal](../README.md).

El despliegue consta de frontend Next.js y backend FastAPI. La generación de
imágenes utiliza el gateway externo indicado en `LITELLM_IMAGE_API_BASE`.

El workflow `images.yml` (imágenes para el clúster de ERNI) reutiliza los
secrets públicos de Firebase (`FIREBASE_API_KEY`, `FIREBASE_AUTH_DOMAIN`,
`FIREBASE_DATABASE_URL`, `FIREBASE_PROJECT_ID`, `FIREBASE_APP_ID`) y la
variable opcional `CLUSTER_API_URL`, por defecto
`https://fulgencio.apps.ernidev.com/api`.


La Raspberry consulta `GET /robot/users/{id}` por HTTPS con `Authorization: Bearer <ROBOT_API_KEY>`. Configura una clave aleatoria de al menos 32 caracteres en el secret de GitHub `ROBOT_API_KEY` y la misma clave en `azure.env` de la Raspberry; el backend conserva `DATABASE_URL`. El endpoint devuelve 401 sin clave válida y 404 para IDs inexistentes. `GET /robot/access-check` comprueba la autenticación. No publiques esta clave en el frontend.

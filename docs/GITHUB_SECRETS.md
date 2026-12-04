# GitHub Secrets

La configuración vigente de PostgreSQL, Firebase, imágenes, Docker y GitHub
Actions se describe en el [README principal](../README.md).

El despliegue consta de frontend Next.js y backend FastAPI. La generación de
imágenes utiliza el gateway externo indicado en `LITELLM_IMAGE_API_BASE`.

El único workflow, `images.yml` (imágenes para el clúster de ERNI), no usa
secrets ni variables: las imágenes no llevan configuración. Toda la
configuración (la pública del frontend y las claves del backend: base de datos,
Firebase Admin, LiteLLM, robot) la da el clúster al ejecutar, desde el
repositorio `infra` (`workloads/fulgencio`).


La Raspberry consulta `GET /robot/users/{id}` por HTTPS con `Authorization: Bearer <ROBOT_API_KEY>`. La clave (`ROBOT_API_KEY`, al menos 32 caracteres) está en los secretos del clúster, y la misma clave va en `azure.env` de la Raspberry. El endpoint devuelve 401 sin clave válida y 404 para IDs inexistentes. `GET /robot/access-check` comprueba la autenticación. No publiques esta clave en el frontend.

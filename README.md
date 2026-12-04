# Fulgencio · foto y dibujo

La web registra datos, obtiene una foto de cámara o galería, genera una caricatura
con `gpt-image-2` y la guarda en la tabla PostgreSQL `users`. El ID se muestra
solamente después del commit. «Draw now!» publica una orden que consume la
Raspberry con `poc-ai-robot-backend`.

## Configuración

Copia `back/.env.example` a `back/.env`. Configura `DATABASE_URL` con la base
PostgreSQL existente y `sslmode=require`. La Raspberry utiliza esa misma URL.
El backend mantiene la tabla existente y el índice único de `request_id`.

Configura `LITELLM_IMAGE_API_BASE`, `LITELLM_IMAGE_API_KEY` y
`LITELLM_IMAGE_MODEL=gpt-image-2` para el gateway externo de imágenes.
La petición es `POST /v1/images/edits` y utiliza una foto como referencia.

Configura `FIREBASE_DATABASE_URL` y una credencial Admin mediante
`FIREBASE_SERVICE_ACCOUNT_JSON` o `FIREBASE_SERVICE_ACCOUNT_FILE`.
El frontend lee su configuración pública del entorno al ejecutarse, no al
compilar: `API_URL` (la URL de la API vista desde el navegador) y `FIREBASE_API_KEY`,
`FIREBASE_AUTH_DOMAIN`, `FIREBASE_DATABASE_URL`, `FIREBASE_PROJECT_ID` y
`FIREBASE_APP_ID`. El servidor las publica en cada página, así que la misma imagen
sirve para cualquier despliegue. En desarrollo van en `front/.env.local`.
`FIREBASE_DATABASE_URL` debe apuntar al mismo Firebase que el backend y la
Raspberry. Autoriza la lectura de `status` para los clientes web y conserva los
permisos operativos necesarios para `/refill`.

Esas variables llegan al navegador: nunca pongas en ellas `DATABASE_URL` ni claves privadas.

## Ejecución y despliegue

Backend: `cd back && pip install -r requirements.txt` y
`uvicorn main:app --host 0.0.0.0 --port 8000 --reload`.
Frontend: `cd front && npm ci && npm run dev`.

Docker Compose: configura también las variables públicas del frontend en el
entorno o en el `.env` de la raíz y ejecuta `docker compose up --build`.
`API_URL` debe ser accesible desde el navegador del usuario,
por ejemplo `http://IP_DEL_SERVIDOR:8000` para móviles de la misma red.
Si se omite, el frontend deduce la dirección de la API de la de la página.

Este repositorio no despliega en Azure: GitHub Actions solo construye las
imágenes del clúster de ERNI, que las despliega desde el repositorio `infra`
(`workloads/fulgencio`). `terraform/` describe el despliegue anterior en Azure
Container Apps.

Imágenes para el clúster de ERNI: `.github/workflows/images.yml` construye y
analiza (Trivy) `ghcr.io/<propietario>/fulgencio-backend` y `fulgencio-frontend`.
En `main` las publica con el SHA del commit como etiqueta; las pull requests
solo las construyen. Las imágenes no llevan configuración: el clúster la da al
ejecutar. Ambas se ejecutan sin root y el frontend usa la salida `standalone`
de Next.js.

## Páginas y API

- `/` redirige a `/photo`.
- `/photo/form`, `/photo/capture`, `/photo/code` conservan el registro, la foto y el ID.
- `/refill` restablece `status=idle` y borra `robot_action` atómicamente.
- `POST /photo/register` devuelve `orderNumber` como texto y admite `requestId` idempotente.
- `POST /photo/generate-caricature` guarda la caricatura antes de devolver el ID.
  Los reintentos conservan el ID y reutilizan una caricatura ya guardada.
- `POST /robot/submit-number` recibe `user_id` y un `request_id` UUID opcional.
  Devuelve `ok`, `userId`, `requestId` y `status`; no devuelve la imagen.
- `GET /health` permite comprobar el proceso y la configuración de imágenes.

## Coordinación Firebase

`status` usa `idle`, `thinking`, `drawing`, `error` y `offline`; la web también
interpreta el estado heredado `painting` como ocupado. El botón se suscribe a
`status` y `.info/connected` y solo permite enviar cuando el robot está libre.

Una transacción en la raíz verifica `idle` y publica `thinking`, `current_user`
y `robot_action` conjuntamente. La orden contiene `type=draw_caricature`,
`userId`, `fullName`, `caricatureImage`, `timestamp` y `actionId` UUID.
`robot_requests/{actionId}` conserva recibos mínimos (ID y fecha, sin foto)
para evitar duplicados por reintentos, incluso después de usar `/refill`.
Estos recibos no constituyen una cola. El robot consume cada orden una vez.

Si dos emisores compiten, solo uno reserva el robot; el otro recibe HTTP 409.
Una solicitud nueva después de volver a `idle` permite repetir el dibujo.
`/refill` es una herramienta manual: no detiene físicamente el brazo. El robot
rechaza órdenes mientras su ejecución local siga ocupada y el operador dispone
además de STOP en la Raspberry.

## Validación

`python -m unittest discover -s back/tests -v`

`cd front && npm test && npm run lint && npm run build`

Las pruebas simulan PostgreSQL, Firebase y el modelo. El contrato de
`back/robot_protocol.py` debe permanecer idéntico al de
`FulgencioApp/include/RobotProtocol.py` en el repositorio del robot.


La Raspberry consulta `GET /robot/users/{id}` por HTTPS con `Authorization: Bearer <ROBOT_API_KEY>`. Configura una clave aleatoria de al menos 32 caracteres en el secret de GitHub `ROBOT_API_KEY` y la misma clave en `azure.env` de la Raspberry; el backend conserva `DATABASE_URL`. El endpoint devuelve 401 sin clave válida y 404 para IDs inexistentes. `GET /robot/access-check` comprueba la autenticación. No publiques esta clave en el frontend.

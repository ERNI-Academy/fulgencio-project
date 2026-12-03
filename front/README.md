# Frontend de foto y dibujo

Next.js y React. `/photo` contiene el consentimiento, formulario, captura o
selección de foto y pantalla del ID con «Draw now!». `/refill` permite la
recuperación manual del estado. `/` redirige a `/photo`.

`photoApi.ts` centraliza las llamadas HTTP y `useRobotStatus` escucha Firebase.
Consulta el README de la raíz y `.env.local.example` para la configuración.

Comprobaciones: `npm test`, `npm run lint`, `npm run build`.

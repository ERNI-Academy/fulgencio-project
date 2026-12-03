"""Generate and persist a caricature before acknowledging its order number."""

import datetime
from database import get_postgres_connection
from images import call_image_generation_sync
from robot_protocol import numeric_user_id


def generate_and_store(order_number: str, photo_base64: str) -> dict:
    user_id = numeric_user_id(order_number)
    with get_postgres_connection() as connection:
        with connection.cursor() as cursor:
            # Keep one generation per row across workers and retries.
            cursor.execute(
                "SELECT caricature FROM users WHERE id = %s FOR UPDATE;", (user_id,)
            )
            row = cursor.fetchone()
            if row is None:
                raise LookupError("Usuario no encontrado")
            if not row[0]:
                generated = call_image_generation_sync(photo_base64)
                if not generated:
                    raise RuntimeError("No se generó ninguna imagen")
                cursor.execute(
                    "UPDATE users SET caricature = %s, caricature_timestamp = %s WHERE id = %s;",
                    (
                        generated[0],
                        datetime.datetime.now(datetime.timezone.utc).isoformat(),
                        user_id,
                    ),
                )
                if cursor.rowcount != 1:
                    raise RuntimeError("No se pudo guardar la caricatura")
    return {
        "ok": True,
        "orderNumber": str(user_id),
        "storedInSql": True,
        "generatedCount": 1,
    }

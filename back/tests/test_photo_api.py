import base64
import io
import sys
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from PIL import Image
import database
import images
import main
import photo_service
import robot_service
from robot_protocol import RobotBusyError


def transaction(row=None):
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = row
    cursor.rowcount = 1

    @contextmanager
    def connect():
        yield connection
        connection.commit()

    return connect, connection, cursor


class PhotoApiTests(unittest.TestCase):
    def setUp(self):
        # No lifespan: every test dependency is simulated, never cloud services.
        self.client = TestClient(main.app)

    def test_robot_user_api_requires_key_and_validates_id(self):
        with patch.object(main, "ROBOT_API_KEY", "shared-secret"), patch.object(database, "get_user", return_value={"id": 5, "full_name": "User", "caricature": "abc"}) as lookup:
            self.assertEqual(self.client.get("/robot/users/5").status_code, 401)
            self.assertEqual(self.client.get("/robot/users/5", headers={"Authorization": "Bearer wrong"}).status_code, 401)
            self.assertEqual(self.client.get("/robot/users/0", headers={"Authorization": "Bearer shared-secret"}).status_code, 400)
            result = self.client.get("/robot/users/5", headers={"Authorization": "Bearer shared-secret"})
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.json()["caricature"], "abc")
            self.assertEqual(result.headers["cache-control"], "no-store")
            lookup.assert_called_once_with(5)

    def test_robot_user_missing_and_unconfigured_key(self):
        with patch.object(main, "ROBOT_API_KEY", ""):
            self.assertEqual(self.client.get("/robot/access-check").status_code, 503)
        with patch.object(main, "ROBOT_API_KEY", "secret"), patch.object(database, "get_user", return_value=None):
            self.assertEqual(self.client.get("/robot/users/99", headers={"Authorization": "Bearer secret"}).status_code, 404)

    def test_registration_preserves_bigint_as_string(self):
        with patch.object(
            database, "insert_user_postgres", return_value=9007199254740993
        ):
            response = self.client.post(
                "/photo/register",
                json={
                    "fullName": "User",
                    "email": "test@example.com",
                    "requestId": "repeat",
                },
            )
        self.assertEqual(response.json(), {"orderNumber": "9007199254740993"})

    def test_registration_rejects_empty_name(self):
        with patch.object(database, "insert_user_postgres") as insert:
            self.assertEqual(
                self.client.post(
                    "/photo/register",
                    json={"fullName": " ", "email": "test@example.com"},
                ).status_code,
                400,
            )
        insert.assert_not_called()

    def test_registration_uses_atomic_conflict_clause(self):
        connect, connection, cursor = transaction((123,))
        with patch.object(database, "get_postgres_connection", connect):
            self.assertEqual(
                database.insert_user_postgres(
                    "User", "test@example.com", request_id="same"
                ),
                123,
            )
        self.assertIn("ON CONFLICT (request_id)", cursor.execute.call_args.args[0])
        self.assertEqual(cursor.execute.call_args.args[1][-1], "same")
        connection.commit.assert_called_once()

    def test_generation_only_returns_after_saving(self):
        connect, connection, cursor = transaction((None,))
        with (
            patch.object(photo_service, "get_postgres_connection", connect),
            patch.object(
                photo_service, "call_image_generation_sync", return_value=["generated"]
            ),
        ):
            response = self.client.post(
                "/photo/generate-caricature",
                json={"orderNumber": "5", "photoBase64": "photo"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["storedInSql"])
        self.assertIn("FOR UPDATE", cursor.execute.call_args_list[0].args[0])
        self.assertEqual(cursor.execute.call_args.args[1][0], "generated")
        connection.commit.assert_called_once()

    def test_generation_retry_reuses_stored_image(self):
        connect, _, cursor = transaction(("already stored",))
        with (
            patch.object(photo_service, "get_postgres_connection", connect),
            patch.object(photo_service, "call_image_generation_sync") as generate,
        ):
            result = photo_service.generate_and_store("5", "photo")
        self.assertEqual(result["orderNumber"], "5")
        generate.assert_not_called()
        self.assertEqual(cursor.execute.call_count, 1)

    def test_generation_missing_user_never_calls_model(self):
        connect, _, _ = transaction(None)
        with (
            patch.object(photo_service, "get_postgres_connection", connect),
            patch.object(photo_service, "call_image_generation_sync") as generate,
        ):
            self.assertEqual(
                self.client.post(
                    "/photo/generate-caricature",
                    json={"orderNumber": "5", "photoBase64": "photo"},
                ).status_code,
                404,
            )
        generate.assert_not_called()

    def test_model_and_save_failures_do_not_return_success(self):
        for failure in (RuntimeError("model"), database.psycopg.OperationalError("db")):
            with patch.object(photo_service, "generate_and_store", side_effect=failure):
                response = self.client.post(
                    "/photo/generate-caricature",
                    json={"orderNumber": "5", "photoBase64": "photo"},
                )
            self.assertEqual(response.status_code, 503)
            self.assertNotIn("storedInSql", response.json())

    def test_robot_submission_busy_is_conflict(self):
        with patch.object(
            robot_service,
            "submit_user_number_to_firebase",
            side_effect=RobotBusyError(),
        ):
            self.assertEqual(
                self.client.post(
                    "/robot/submit-number", json={"user_id": "5"}
                ).status_code,
                409,
            )

    def test_robot_preserves_retry_identifier(self):
        request_id = str(uuid4())
        with patch.object(
            robot_service, "submit_user_number_to_firebase", return_value={"ok": True}
        ) as submit:
            self.assertEqual(
                self.client.post(
                    "/robot/submit-number",
                    json={"user_id": "5", "request_id": request_id},
                ).status_code,
                200,
            )
        submit.assert_called_once_with("5", request_id)

    def test_missing_caricature_never_publishes(self):
        with (
            patch.object(robot_service, "firebase_app", object()),
            patch.object(robot_service, "get_user", return_value={"id": 5}),
            patch.object(robot_service, "reserve_drawing") as publish,
        ):
            with self.assertRaises(ValueError):
                robot_service.submit_user_number_to_firebase("5")
        publish.assert_not_called()

    def test_save_failure_rolls_back_and_closes_transaction(self):
        connection = MagicMock()
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = (None,)
        cursor.execute.side_effect = [None, database.psycopg.OperationalError("save failed")]
        with patch.object(database, "DATABASE_URL", "postgresql://test"), \
             patch.object(database.psycopg, "connect", return_value=connection), \
             patch.object(photo_service, "call_image_generation_sync", return_value=["generated"]):
            with self.assertRaises(database.psycopg.OperationalError):
                photo_service.generate_and_store("5", "photo")
        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
        connection.close.assert_called_once()

    def test_removed_voice_endpoints(self):
        self.assertEqual(
            self.client.post("/transcriptions/summarize", json={}).status_code, 404
        )
        self.assertFalse(
            any(getattr(route, "path", None) == "/ws" for route in main.app.routes)
        )

    def test_actual_png_uses_external_gateway_and_virtual_key(self):
        output = io.BytesIO()
        Image.new("RGB", (32, 32), "white").save(output, format="PNG")
        response = MagicMock()
        response.json.return_value = {"data": [{"b64_json": "generated"}]}
        with (
            patch.object(images, "LITELLM_IMAGE_API_BASE", "https://example.test"),
            patch.object(images, "LITELLM_IMAGE_API_KEY", "virtual-key"),
            patch.object(images.httpx, "Client") as client,
        ):
            client.return_value.__enter__.return_value.post.return_value = response
            result = images.call_image_generation_sync(
                base64.b64encode(output.getvalue()).decode()
            )
            args, kwargs = client.return_value.__enter__.return_value.post.call_args
        self.assertEqual(result, ["generated"])
        self.assertEqual(args[0], "https://example.test/v1/images/edits")
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer virtual-key")
        with Image.open(io.BytesIO(kwargs["files"]["image"][1])) as sent:
            self.assertEqual(sent.format, "JPEG")

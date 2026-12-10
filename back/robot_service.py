"""Firebase initialization and atomic submission of PostgreSQL drawing data."""

import json
from uuid import uuid4
import firebase_admin
from firebase_admin import credentials, db
from settings import (
    FIREBASE_DATABASE_URL,
    FIREBASE_SERVICE_ACCOUNT_JSON,
    FIREBASE_SERVICE_ACCOUNT_FILE,
)
from database import get_user
from robot_protocol import numeric_user_id, build_firebase_payloads, reserve_drawing

firebase_app = None


def initialize_firebase_admin() -> None:
    global firebase_app
    if firebase_app is not None:
        return
    if not FIREBASE_DATABASE_URL or not (
        FIREBASE_SERVICE_ACCOUNT_JSON or FIREBASE_SERVICE_ACCOUNT_FILE
    ):
        raise RuntimeError("Falta la configuración de Firebase")
    if FIREBASE_SERVICE_ACCOUNT_FILE:
        with open(FIREBASE_SERVICE_ACCOUNT_FILE, encoding="utf-8") as file:
            info = json.load(file)
    else:
        info = json.loads(FIREBASE_SERVICE_ACCOUNT_JSON.strip().strip("\"'"))
    if isinstance(info.get("private_key"), str):
        info["private_key"] = info["private_key"].replace("\\n", "\n")
    firebase_app = firebase_admin.initialize_app(
        credentials.Certificate(info), {"databaseURL": FIREBASE_DATABASE_URL}
    )


def submit_user_number_to_firebase(user_id: str, request_id: str | None = None) -> dict:
    numeric_id = numeric_user_id(user_id)
    if firebase_app is None:
        raise RuntimeError("Firebase no disponible")
    user = get_user(numeric_id)
    if user is None:
        raise LookupError("Usuario no encontrado")
    current_user, action = build_firebase_payloads(
        user, action_id=request_id or str(uuid4())
    )
    return reserve_drawing(db.reference("/", app=firebase_app), current_user, action)


def get_robot_status() -> str | None:
    """Read the robot status with Admin credentials for the public web UI."""
    if firebase_app is None:
        raise RuntimeError("Firebase no disponible")
    status = db.reference("status", app=firebase_app).get()
    return status if isinstance(status, str) else None

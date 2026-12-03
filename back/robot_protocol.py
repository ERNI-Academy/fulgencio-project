"""Firebase drawing contract. Keep identical in the web and robot repositories."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any
import time
import uuid


class RobotBusyError(RuntimeError):
    """The shared robot cannot accept a new drawing."""


def numeric_user_id(value: str | int) -> int:
    text = str(value).strip()
    if (
        not text.isascii()
        or not text.isdigit()
        or not 0 < int(text) <= 9223372036854775807
    ):
        raise ValueError("Introduce un ID válido")
    return int(text)


def firebase_value(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8")
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def build_firebase_payloads(
    user: dict[str, Any],
    *,
    action_timestamp: int | None = None,
    action_id: str | None = None,
) -> tuple[dict, dict]:
    user_id = numeric_user_id(user["id"])
    caricature = firebase_value(user.get("caricature"))
    if not isinstance(caricature, str) or not caricature.strip():
        raise ValueError(f"No existe caricatura para el ID {user_id}")
    fields = (
        "id",
        "full_name",
        "email",
        "timestamp",
        "real_name",
        "work_name",
        "request_id",
        "caricature",
        "caricature_timestamp",
    )
    current_user = {key: firebase_value(user.get(key)) for key in fields}
    current_user["id"] = user_id
    action = {
        "type": "draw_caricature",
        "userId": user_id,
        "fullName": current_user["full_name"],
        "caricatureImage": caricature,
        "timestamp": action_timestamp
        if action_timestamp is not None
        else int(time.time() * 1000),
        "actionId": action_id or str(uuid.uuid4()),
    }
    return current_user, action


def reserve_drawing(root_ref: Any, current_user: dict, action: dict) -> dict:
    """Reserve idle and publish all drawing data in one retryable transaction.

    Small receipts survive completion/refill so an HTTP retry cannot draw twice.
    They contain no image and do not form a drawing queue.
    """
    action_id = str(uuid.UUID(action["actionId"]))
    action = dict(action, actionId=action_id)

    def reserve(value: Any) -> dict:
        state = dict(value or {})
        receipts = dict(state.get("robot_requests") or {})
        previous = receipts.get(action_id)
        if previous is not None:
            if previous["userId"] != action["userId"]:
                raise ValueError("La solicitud pertenece a otro usuario")
            return state
        if state.get("status") != "idle":
            raise RobotBusyError("Robot ocupado o no disponible")
        receipts[action_id] = {
            "userId": action["userId"],
            "timestamp": action["timestamp"],
        }
        state.update(
            status="thinking",
            current_user=current_user,
            robot_action=action,
            robot_requests=receipts,
        )
        return state

    committed = root_ref.transaction(reserve)
    return {
        "ok": True,
        "userId": action["userId"],
        "requestId": action_id,
        "status": committed.get("status", "thinking"),
    }


def update_owned_status(root_ref: Any, status: str, action_id: str) -> bool:
    """Do not let completion of an old drawing overwrite a newer request."""

    def update(value: Any) -> dict:
        state = dict(value or {})
        if (state.get("robot_action") or {}).get("actionId") == action_id:
            state["status"] = status
        return state

    result = root_ref.transaction(update)
    return (result.get("robot_action") or {}).get("actionId") == action_id

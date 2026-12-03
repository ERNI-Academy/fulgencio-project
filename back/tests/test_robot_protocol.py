import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import copy
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from robot_protocol import (
    build_firebase_payloads,
    reserve_drawing,
    RobotBusyError,
    update_owned_status,
    numeric_user_id,
)


class MemoryRoot:
    def __init__(self, value=None):
        self.value = value or {}
        self.lock = threading.Lock()

    def transaction(self, callback):
        with self.lock:
            self.value = callback(copy.deepcopy(self.value))
            return copy.deepcopy(self.value)


class RobotProtocolTests(unittest.TestCase):
    def payload(self, user_id=1, action_id=None):
        return build_firebase_payloads(
            {"id": user_id, "full_name": "Test", "caricature": "png"},
            action_id=action_id,
        )

    def test_only_one_concurrent_sender_wins(self):
        root = MemoryRoot({"status": "idle", "unrelated": "preserved"})

        def submit(i):
            try:
                reserve_drawing(root, *self.payload(i))
                return True
            except RobotBusyError:
                return False

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(submit, range(1, 9)))
        self.assertEqual(sum(results), 1)
        self.assertEqual(root.value["status"], "thinking")
        self.assertEqual(root.value["unrelated"], "preserved")
        self.assertEqual(
            root.value["current_user"]["id"], root.value["robot_action"]["userId"]
        )

    def test_busy_or_offline_never_overwrites(self):
        for status in (None, "drawing", "thinking", "painting", "offline", "error"):
            root = MemoryRoot({"status": status, "robot_action": {"active": True}})
            before = copy.deepcopy(root.value)
            with self.assertRaises(RobotBusyError):
                reserve_drawing(root, *self.payload())
            self.assertEqual(root.value, before)

    def test_retry_after_refill_does_not_draw_again(self):
        root = MemoryRoot({"status": "idle"})
        current, action = self.payload()
        reserve_drawing(root, current, action)
        root.value.update(status="idle", robot_action=None)
        reserve_drawing(root, current, action)
        self.assertIsNone(root.value["robot_action"])
        self.assertEqual(root.value["status"], "idle")
        reserve_drawing(root, *self.payload())
        self.assertEqual(root.value["status"], "thinking")

    def test_late_completion_does_not_overwrite_new_command(self):
        root = MemoryRoot({"status": "idle"})
        current, first = self.payload()
        reserve_drawing(root, current, first)
        root.value["status"] = "idle"
        reserve_drawing(root, *self.payload(2))
        self.assertFalse(update_owned_status(root, "idle", first["actionId"]))
        self.assertEqual(root.value["status"], "thinking")

    def test_missing_image_rejected_before_publication(self):
        for image in (None, "", "  "):
            with self.assertRaises(ValueError):
                build_firebase_payloads({"id": 1, "caricature": image})

    def test_validates_ids_without_float_conversion(self):
        self.assertEqual(numeric_user_id("9007199254740993"), 9007199254740993)
        for invalid in ("1.5", "1e3", -1, 0, "", "１２", "9223372036854775808"):
            with self.assertRaises(ValueError):
                numeric_user_id(invalid)

    def test_request_id_cannot_be_reused_for_another_user(self):
        root = MemoryRoot({"status": "idle"})
        request_id = str(uuid4())
        reserve_drawing(root, *self.payload(1, request_id))
        with self.assertRaises(ValueError):
            reserve_drawing(root, *self.payload(2, request_id))

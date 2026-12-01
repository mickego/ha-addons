"""Tests for the unsecured-car and notifier helpers."""

import importlib
from pathlib import Path
import sys
import types
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components"))

import _stubs  # noqa: E402,F401

if "volvo_plus" not in sys.modules:
    pkg = types.ModuleType("volvo_plus")
    pkg.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components" / "volvo_plus")]
    sys.modules["volvo_plus"] = pkg

# extra HA modules only needed by these two files
sys.modules["homeassistant.core"].CALLBACK_TYPE = object
sys.modules.setdefault("homeassistant.helpers.event", types.SimpleNamespace(async_call_later=lambda *a, **k: None))
sys.modules["homeassistant.helpers.event"] = types.ModuleType("homeassistant.helpers.event")
sys.modules["homeassistant.helpers.event"].async_call_later = lambda *a, **k: None

api = importlib.import_module("volvo_plus.api")
alerts = importlib.import_module("volvo_plus.alerts")
notifier = importlib.import_module("volvo_plus.notifier")


def V(v):
    return api.ApiValue(value=v)


class AlertTests(unittest.TestCase):
    def test_all_secure(self):
        data = {"centralLock": V("LOCKED"), "frontLeftDoor": V("CLOSED"), "sunroof": V("CLOSED")}
        self.assertEqual(alerts.unsecured_reasons(data), [])

    def test_unlocked_and_open(self):
        data = {"centralLock": V("UNLOCKED"), "tailgate": V("OPEN"), "frontLeftWindow": V("AJAR"), "hood": V("CLOSED")}
        self.assertEqual(alerts.unsecured_reasons(data), ["unlocked", "tailgate", "frontLeftWindow"])

    def test_engine_running_means_in_use(self):
        data = {"centralLock": V("UNLOCKED"), "engineStatus": V("RUNNING")}
        self.assertEqual(alerts.unsecured_reasons(data), [])
        self.assertEqual(alerts.unsecured_reasons(None), [])

    def test_notify_targets(self):
        entry = types.SimpleNamespace(options={"notify_targets": "notify.mobile_app_a, mobile_app_b;persistent_notification.create"})
        self.assertEqual(
            notifier._targets(entry),
            [("notify", "mobile_app_a"), ("notify", "mobile_app_b"), ("persistent_notification", "create")],
        )
        self.assertEqual(notifier._targets(types.SimpleNamespace(options={})), [])


if __name__ == "__main__":
    unittest.main()

"""Tests for the coordinator logic: stale values, 429 back-off, adaptive polling."""

import importlib
from pathlib import Path
import sys
import types
import unittest
from datetime import timedelta

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components"))

import _stubs  # noqa: E402,F401

if "volvo_plus" not in sys.modules:
    pkg = types.ModuleType("volvo_plus")
    pkg.__path__ = [
        str(Path(__file__).resolve().parents[1] / "custom_components" / "volvo_plus")
    ]
    sys.modules["volvo_plus"] = pkg

api = importlib.import_module("volvo_plus.api")
coord = importlib.import_module("volvo_plus.coordinator")
from _stubs import ConfigEntryAuthFailed, UpdateFailed  # noqa: E402


def V(value, **kw):
    return api.ApiValue(value=value, **kw)


class FakeEntry:
    def __init__(self, options=None):
        self.options = options or {}
        self.runtime_data = types.SimpleNamespace(
            slow_coordinator=types.SimpleNamespace(
                located=0,
                async_schedule_location_update=lambda: None,
            )
        )
        self.location_requests = 0
        self.runtime_data.slow_coordinator.async_schedule_location_update = self._loc

    def _loc(self):
        self.location_requests += 1

    def async_create_background_task(self, hass, target, name):
        target.close()


class FakeApi:
    """Returns canned responses; an Exception instance is raised instead."""

    def __init__(self, **responses):
        self.r = responses

    def _get(self, name):
        async def call():
            value = self.r[name]
            if isinstance(value, Exception):
                raise value
            return value

        return call

    def __getattr__(self, attr):
        if attr.startswith("async_get_"):
            return self._get(attr.removeprefix("async_get_"))
        raise AttributeError(attr)


def make_context(api_obj, fuel="ELECTRIC"):
    vehicle = api.Vehicle(vin="V", model="EX40", model_year=2024, fuel_type=fuel, battery_capacity_kwh=78)
    return coord.VolvoContext(api_obj, vehicle, ["LOCK"], api.RequestCounter())


def energy_caps():
    return {
        "isSupported": True,
        "batteryChargeLevel": {"isSupported": True},
        "chargingSystemStatus": {"isSupported": True},
    }


class FastCoordinatorTests(unittest.IsolatedAsyncioTestCase):
    def build(self, **responses):
        responses.setdefault("doors", {"centralLock": V("LOCKED")})
        responses.setdefault("windows", {"frontLeftWindow": V("CLOSED")})
        entry = FakeEntry()
        c = coord.VolvoFastCoordinator(None, entry, make_context(FakeApi(**responses)))
        return c, entry

    async def test_first_refresh_merges_calls(self):
        c, _ = self.build()
        await c.async_config_entry_first_refresh()
        self.assertEqual(set(c.data), {"centralLock", "frontLeftWindow"})
        self.assertEqual(c.update_interval, timedelta(minutes=1))

    async def test_error_values_are_dropped(self):
        c, _ = self.build(doors={"centralLock": V("LOCKED"), "hood": V("OPEN", status="ERROR")})
        await c.async_config_entry_first_refresh()
        self.assertNotIn("hood", c.data)

    async def test_one_failing_endpoint_keeps_last_values_then_drops_them(self):
        c, _ = self.build()
        await c.async_config_entry_first_refresh()
        c.context.api.r["windows"] = api.VolvoApiError("boom", "windows", status=500)
        for _ in range(coord.MAX_STALE_FAILURES):
            c.data = await c._async_update_data()
            self.assertIn("frontLeftWindow", c.data)  # stale but kept
        c.data = await c._async_update_data()
        self.assertNotIn("frontLeftWindow", c.data)  # gave up
        self.assertIn("centralLock", c.data)

    async def test_everything_failing_raises_update_failed(self):
        c, _ = self.build()
        await c.async_config_entry_first_refresh()
        err = api.VolvoApiError("down", "x", status=500)
        c.context.api.r.update(doors=err, windows=err)
        with self.assertRaises(UpdateFailed):
            await c._async_update_data()

    async def test_auth_error_starts_reauth(self):
        c, _ = self.build()
        await c.async_config_entry_first_refresh()
        c.context.api.r["doors"] = api.VolvoAuthError("expired", "doors", status=401)
        with self.assertRaises(ConfigEntryAuthFailed):
            await c._async_update_data()

    async def test_rate_limit_backs_off_and_recovers(self):
        c, _ = self.build()
        await c.async_config_entry_first_refresh()
        limited = api.VolvoRateLimitError("slow down", "doors", status=429)
        c.context.api.r["doors"] = limited  # windows still succeeds
        seen = []
        for _ in range(5):
            c.data = await c._async_update_data()
            seen.append(c.update_interval)
        self.assertEqual(
            seen,
            [timedelta(minutes=m) for m in (15, 30, 60, 60, 60)],
        )
        c.context.api.r["doors"] = {"centralLock": V("LOCKED")}
        c.data = await c._async_update_data()
        self.assertEqual(c.update_interval, timedelta(minutes=1))  # back to normal

    async def test_lock_transition_requests_location(self):
        c, entry = self.build(doors={"centralLock": V("UNLOCKED")})
        await c.async_config_entry_first_refresh()
        self.assertEqual(entry.location_requests, 0)
        c.context.api.r["doors"] = {"centralLock": V("LOCKED")}
        c.data = await c._async_update_data()
        self.assertEqual(entry.location_requests, 1)
        c.data = await c._async_update_data()  # still locked: no new request
        self.assertEqual(entry.location_requests, 1)


class MediumCoordinatorTests(unittest.IsolatedAsyncioTestCase):
    def build(self, options=None, **responses):
        responses.setdefault("engine_status", {"engineStatus": V("STOPPED")})
        responses.setdefault("statistics", {"tripMeterManual": V(10)})
        responses.setdefault("energy_capabilities", energy_caps())
        responses.setdefault(
            "energy_state",
            {
                "batteryChargeLevel": V(80, status="OK"),
                "chargingStatus": V("IDLE", status="OK"),
                "electricRange": V(300, status="OK"),  # not in capabilities
                "chargerConnectionStatus": V(None, status="ERROR"),
            },
        )
        entry = FakeEntry(options)
        c = coord.VolvoMediumCoordinator(None, entry, make_context(FakeApi(**responses)))
        return c, entry

    async def test_only_supported_energy_fields_with_values_are_used(self):
        c, _ = self.build()
        await c.async_config_entry_first_refresh()
        self.assertIn("batteryChargeLevel", c.data)
        self.assertIn("chargingStatus", c.data)  # chargingSystemStatus mapped
        self.assertNotIn("electricRange", c.data)
        self.assertEqual(c.update_interval, timedelta(minutes=2))

    async def test_adaptive_polling_speeds_up_while_charging(self):
        c, _ = self.build(
            energy_state={
                "batteryChargeLevel": V(50, status="OK"),
                "chargingStatus": V("CHARGING", status="OK"),
            },
            options={"medium_interval": 5, "active_interval": 1},
        )
        await c.async_config_entry_first_refresh()
        self.assertEqual(c.update_interval, timedelta(minutes=1))

    async def test_adaptive_can_be_switched_off(self):
        c, _ = self.build(
            engine_status={"engineStatus": V("RUNNING")},
            options={"medium_interval": 5, "adaptive_polling": False},
        )
        await c.async_config_entry_first_refresh()
        self.assertEqual(c.update_interval, timedelta(minutes=5))

    async def test_engine_stop_requests_location(self):
        c, entry = self.build(engine_status={"engineStatus": V("RUNNING")})
        await c.async_config_entry_first_refresh()
        c.context.api.r["engine_status"] = {"engineStatus": V("STOPPED")}
        c.data = await c._async_update_data()
        self.assertEqual(entry.location_requests, 1)

    async def test_combustion_car_polls_fuel_not_energy(self):
        responses = dict(
            engine_status={"engineStatus": V("STOPPED")},
            statistics={},
            fuel={"fuelAmount": V(40)},
        )
        entry = FakeEntry()
        c = coord.VolvoMediumCoordinator(None, entry, make_context(FakeApi(**responses), fuel="PETROL"))
        await c.async_config_entry_first_refresh()
        self.assertEqual(set(c._calls), {"engine-status", "statistics", "fuel"})
        self.assertIn("fuelAmount", c.data)


class SlowCoordinatorTests(unittest.IsolatedAsyncioTestCase):
    async def test_location_forbidden_means_no_location_but_still_works(self):
        responses = dict(
            brakes={"brakeFluidLevelWarning": V("NO_WARNING")},
            engine={},
            odometer={"odometer": V(1234)},
            location=api.VolvoAuthError("forbidden", "location", status=403),
        )
        c = coord.VolvoSlowCoordinator(None, FakeEntry(), make_context(FakeApi(**responses)))
        await c.async_config_entry_first_refresh()
        self.assertNotIn("location", c._calls)
        self.assertIn("odometer", c.data)

    async def test_location_supported_adds_call(self):
        loc = api.ApiLocation(latitude=60.1, longitude=15.4)
        responses = dict(brakes={}, engine={}, odometer={"odometer": V(1)}, location=loc)
        c = coord.VolvoSlowCoordinator(None, FakeEntry(), make_context(FakeApi(**responses)))
        await c.async_config_entry_first_refresh()
        self.assertEqual(c.data["location"], loc)


class VerySlowCoordinatorTests(unittest.IsolatedAsyncioTestCase):
    async def test_static_battery_capacity_is_added(self):
        responses = dict(command_accessibility={"availabilityStatus": V("AVAILABLE")}, diagnostics={}, tyres={}, warnings={})
        c = coord.VolvoVerySlowCoordinator(None, FakeEntry(), make_context(FakeApi(**responses)))
        await c.async_config_entry_first_refresh()
        self.assertEqual(c.data[coord.DATA_BATTERY_CAPACITY].value, 78)


if __name__ == "__main__":
    unittest.main()

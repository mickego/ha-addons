"""Tests for the HA-independent parts: the API client and the request budget.

Run:  python -m unittest discover -s tests -v
Needs only aiohttp. A tiny fake of the Volvo API runs on localhost.
"""

import importlib
import sys
import types
import unittest
from pathlib import Path

from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components"))

import _stubs  # noqa: F401  (installs tiny Home Assistant stand-ins)

# Import api.py / const.py without running the package __init__ (needs HA).
pkg = types.ModuleType("volvo_plus")
pkg.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components" / "volvo_plus")]
sys.modules["volvo_plus"] = pkg
api_mod = importlib.import_module("volvo_plus.api")
const_mod = importlib.import_module("volvo_plus.const")

VIN = "YV1TESTVIN0000001"
SEEN: list[dict] = []


def _json(data, status=200):
    return web.json_response(data, status=status)


async def vehicles(request):
    SEEN.append(dict(request.headers))
    return _json({"data": [{"vin": VIN}]})


async def vehicle(request):
    return _json(
        {
            "data": {
                "vin": VIN,
                "modelYear": 2024,
                "gearbox": "AUTOMATIC",
                "fuelType": "ELECTRIC",
                "externalColour": "Onyx Black",
                "batteryCapacityKWH": 78,
                "images": {"exteriorImageUrl": "https://x/e.png", "internalImageUrl": "https://x/i.png"},
                "descriptions": {"model": "EX40", "upholstery": "R000", "steering": "LEFT"},
            }
        }
    )


async def doors(request):
    SEEN.append(dict(request.headers))
    return _json(
        {
            "data": {
                "centralLock": {"value": "LOCKED", "timestamp": "2026-12-01T10:00:00.000Z"},
                "frontLeftDoor": {"value": "CLOSED", "timestamp": "2026-12-01T10:00:00.000Z"},
                "tailgate": {"value": "OPEN", "timestamp": "2026-12-01T10:00:00.000Z"},
            }
        }
    )


async def energy_caps(request):
    return _json(
        {
            "getEnergyState": {
                "isSupported": True,
                "batteryChargeLevel": {"isSupported": True},
                "chargingSystemStatus": {"isSupported": True},
                "electricRange": {"isSupported": False},
            }
        }
    )


async def energy_state(request):
    return _json(
        {
            "batteryChargeLevel": {"status": "OK", "value": 81.5, "unit": "percentage", "updatedAt": "2026-12-01T09:59:00Z"},
            "chargingStatus": {"status": "OK", "value": "IDLE", "updatedAt": "2026-12-01T09:59:00Z"},
        }
    )


async def location(request):
    return _json(
        {
            "data": {
                "type": "Feature",
                "properties": {"timestamp": "2026-12-01T09:00:00.000Z", "heading": "272"},
                "geometry": {"type": "Point", "coordinates": [15.4, 60.14, 150.0]},
            }
        }
    )


async def commands(request):
    return _json({"data": [{"command": "LOCK", "href": "/x"}, {"command": "HONK_AND_FLASH", "href": "/y"}]})


post_state = {"calls": 0, "bodies": []}


async def command_lock(request):
    post_state["calls"] += 1
    raw = await request.read()
    post_state["bodies"].append(raw)
    # First body-less POST is refused with 415, `{}` is accepted.
    if not raw:
        return _json({"error": {"message": "Unsupported"}}, 415)
    return _json({"data": {"vin": VIN, "invokeStatus": "COMPLETED", "message": "done"}})


async def command_honk(request):
    return _json({"error": {"message": "Rejected", "description": "no"}}, 422)


async def forbidden(request):
    return _json({"error": {"message": "Forbidden", "description": "scope missing"}}, 403)


async def limited(request):
    return _json({"error": {"message": "Too many"}}, 429)


async def html_500(request):
    return web.Response(status=502, text="<html>bad gateway</html>", content_type="text/html")


async def missing(request):
    return web.Response(status=404)


def make_app() -> web.Application:
    app = web.Application()
    base = "/connected-vehicle/v2/vehicles"
    app.router.add_get(base, vehicles)
    app.router.add_get(f"{base}/{VIN}", vehicle)
    app.router.add_get(f"{base}/{VIN}/doors", doors)
    app.router.add_get(f"{base}/{VIN}/commands", commands)
    app.router.add_get(f"{base}/{VIN}/tyres", forbidden)
    app.router.add_get(f"{base}/{VIN}/brakes", limited)
    app.router.add_get(f"{base}/{VIN}/windows", html_500)
    app.router.add_get(f"{base}/{VIN}/odometer", missing)
    app.router.add_post(f"{base}/{VIN}/commands/lock", command_lock)
    app.router.add_post(f"{base}/{VIN}/commands/honk-flash", command_honk)
    app.router.add_get(f"/energy/v2/vehicles/{VIN}/capabilities", energy_caps)
    app.router.add_get(f"/energy/v2/vehicles/{VIN}/state", energy_state)
    app.router.add_get(f"/location/v1/vehicles/{VIN}/location", location)
    return app


class ApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = TestServer(make_app())
        await self.server.start_server()
        self.session = ClientSession()
        self._orig = api_mod.API_URL
        api_mod.API_URL = str(self.server.make_url("")).rstrip("/")

        async def token():
            return "tok123"

        self.api = api_mod.VolvoApi(self.session, token, "KEY456", VIN)
        SEEN.clear()
        post_state.update(calls=0, bodies=[])

    async def asyncTearDown(self):
        api_mod.API_URL = self._orig
        await self.session.close()
        await self.server.close()

    async def test_vehicle_details(self):
        self.assertEqual(await self.api.async_get_vehicles(), [VIN])
        v = await self.api.async_get_vehicle()
        self.assertEqual(v.model, "EX40")
        self.assertEqual(v.battery_capacity_kwh, 78)
        self.assertTrue(v.has_battery_engine())
        self.assertFalse(v.has_combustion_engine())
        self.assertEqual(v.exterior_image_url, "https://x/e.png")

    async def test_headers_and_value_parsing(self):
        doors_ = await self.api.async_get_doors()
        self.assertEqual(SEEN[-1]["vcc-api-key"], "KEY456")
        self.assertEqual(SEEN[-1]["Authorization"], "Bearer tok123")
        self.assertEqual(doors_["centralLock"].value, "LOCKED")
        self.assertEqual(doors_["tailgate"].value, "OPEN")
        self.assertEqual(doors_["centralLock"].timestamp.year, 2026)

    async def test_energy(self):
        caps = await self.api.async_get_energy_capabilities()
        self.assertTrue(caps["isSupported"])
        self.assertFalse(caps["electricRange"]["isSupported"])
        state = await self.api.async_get_energy_state()
        self.assertEqual(state["batteryChargeLevel"].value, 81.5)
        self.assertEqual(state["batteryChargeLevel"].unit, "percentage")
        self.assertIsNotNone(state["batteryChargeLevel"].timestamp)  # from updatedAt

    async def test_location_is_lat_lon_not_lon_lat(self):
        loc = await self.api.async_get_location()
        self.assertEqual(loc.latitude, 60.14)
        self.assertEqual(loc.longitude, 15.4)
        self.assertEqual(loc.altitude, 150.0)
        self.assertEqual(loc.heading, 272.0)

    async def test_commands_list(self):
        self.assertEqual(await self.api.async_get_commands(), ["LOCK", "HONK_AND_FLASH"])

    async def test_error_mapping(self):
        with self.assertRaises(api_mod.VolvoAuthError) as cm:
            await self.api.async_get_tyres()
        self.assertIn("scope missing", cm.exception.message)
        with self.assertRaises(api_mod.VolvoRateLimitError):
            await self.api.async_get_brakes()
        with self.assertRaises(api_mod.VolvoApiError) as cm:
            await self.api.async_get_windows()  # HTML body must not crash parsing
        self.assertEqual(cm.exception.status, 502)
        self.assertEqual(await self.api.async_get_odometer(), {})  # 404 -> empty

    async def test_bodyless_post_falls_back_to_empty_json_and_remembers(self):
        result = await self.api.async_execute_command("lock")
        self.assertTrue(result.ok)
        self.assertEqual(result.invoke_status, "COMPLETED")
        self.assertEqual(post_state["calls"], 2)  # 415, then `{}`
        await self.api.async_execute_command("lock")
        self.assertEqual(post_state["calls"], 3)  # remembered: no extra 415

    async def test_command_422_is_unknown_not_exception(self):
        result = await self.api.async_execute_command("honk-flash")
        self.assertEqual(result.invoke_status, "UNKNOWN")
        self.assertFalse(result.ok)

    async def test_request_counter(self):
        await self.api.async_get_doors()
        await self.api.async_get_doors()
        await self.api.async_get_commands()
        c = self.api.counter
        self.assertEqual(c.total_today, 3)
        self.assertEqual(c.by_operation["doors"], 2)
        fresh = api_mod.RequestCounter()
        fresh.restore(c.as_dict())
        self.assertEqual(fresh.total_today, 3)
        stale = api_mod.RequestCounter()
        stale.restore({"day": "1999-01-01", "total": 99, "by_operation": {}})
        self.assertEqual(stale.total_today, 0)


class BudgetTests(unittest.TestCase):
    def test_defaults_are_well_inside_the_limit(self):
        est = const_mod.estimate_daily_requests(
            const_mod.DEFAULT_FAST_INTERVAL,
            const_mod.DEFAULT_MEDIUM_INTERVAL,
            const_mod.DEFAULT_SLOW_INTERVAL,
            const_mod.DEFAULT_VERY_SLOW_INTERVAL,
        )
        self.assertEqual(est, 6336)
        self.assertLess(est, const_mod.BUDGET_LIMIT)

    def test_aggressive_settings_are_flagged(self):
        self.assertGreater(const_mod.estimate_daily_requests(1, 1, 1, 1), const_mod.BUDGET_LIMIT)


if __name__ == "__main__":
    unittest.main()

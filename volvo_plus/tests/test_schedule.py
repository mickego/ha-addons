"""Tests for the scheduling rules (pure logic)."""
import importlib, sys, types, unittest
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

pkg = types.ModuleType("volvo_plus")
pkg.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components" / "volvo_plus")]
sys.modules.setdefault("volvo_plus", pkg)
sl = importlib.import_module("volvo_plus.schedule_logic")
TZ = ZoneInfo("Europe/Stockholm")
NOW = datetime(2026, 12, 1, 17, 0, tzinfo=timezone.utc)  # 18:00 local, Tuesday


class PlanTests(unittest.TestCase):
    def p(self, **kw):
        return sl.plan(now=NOW, tz=TZ, action=kw.pop("action", "climatization-start"), **kw)

    def test_countdown(self):
        run, local = self.p(in_minutes=20)
        self.assertEqual(run, NOW + timedelta(minutes=20)); self.assertIsNone(local)

    def test_clock_today_or_tomorrow(self):
        run, _ = self.p(at="19:30")
        self.assertEqual(run.astimezone(TZ).strftime("%d %H:%M"), "01 19:30")
        run, _ = self.p(at="06:45")  # already passed today -> tomorrow
        self.assertEqual(run.astimezone(TZ).strftime("%d %H:%M"), "02 06:45")

    def test_weekdays_skip_weekend(self):
        fri_evening = datetime(2026, 12, 4, 20, 0, tzinfo=timezone.utc)
        run, local = sl.plan(now=fri_evening, tz=TZ, action="engine-start", at="06:45", repeat="weekdays")
        self.assertEqual(run.astimezone(TZ).strftime("%a %H:%M"), "Mon 06:45"); self.assertEqual(local, "06:45")

    def test_full_datetime_and_past(self):
        run, _ = self.p(at="2026-12-02 06:45")
        self.assertEqual(run.astimezone(TZ).strftime("%d %H:%M"), "02 06:45")
        with self.assertRaises(sl.ScheduleError): self.p(at="2026-11-30 06:45")

    def test_validation(self):
        for kw in ({}, {"in_minutes": 5, "at": "07:00"}, {"in_minutes": 0}, {"in_minutes": 5, "repeat": "daily"},
                   {"in_minutes": 999999}, {"at": "25:99"}):
            with self.assertRaises(sl.ScheduleError, msg=str(kw)): self.p(**kw)
        with self.assertRaises(sl.ScheduleError): self.p(action="unlock", in_minutes=5)  # unlock is never schedulable

    def test_repeat_job_moves_on_and_oneoff_ends(self):
        job = sl.Job("x", "lock", NOW, "daily", "22:00")
        self.assertIsNotNone(sl.reschedule(job, NOW, TZ)); self.assertGreater(job.run_at, NOW)
        self.assertIsNone(sl.reschedule(sl.Job("y", "lock", NOW), NOW, TZ))
        self.assertEqual(sl.Job.from_dict(job.as_dict()), job)



class ReadyByTests(unittest.TestCase):
    def test_ready_by_starts_earlier(self):
        run, local = sl.plan(now=NOW, tz=TZ, action="climatization-start", at="06:45", repeat="daily", lead_minutes=25)
        self.assertEqual(run.astimezone(TZ).strftime("%d %H:%M"), "02 06:20"); self.assertEqual(local, "06:45")

    def test_ready_by_today_if_lead_still_fits(self):
        run, _ = sl.plan(now=NOW, tz=TZ, action="engine-start", at="18:30", lead_minutes=20)
        self.assertEqual(run.astimezone(TZ).strftime("%d %H:%M"), "01 18:10")

    def test_ready_by_already_too_late_goes_to_tomorrow(self):
        # ready 18:10 but start would have been 17:50 (past) -> tomorrow
        run, _ = sl.plan(now=NOW, tz=TZ, action="engine-start", at="18:10", lead_minutes=20)
        self.assertEqual(run.astimezone(TZ).strftime("%d %H:%M"), "02 17:50")

    def test_datetime_with_lead_and_errors(self):
        run, _ = sl.plan(now=NOW, tz=TZ, action="climatization-start", at="2026-12-02 06:45", lead_minutes=30)
        self.assertEqual(run.astimezone(TZ).strftime("%d %H:%M"), "02 06:15")
        with self.assertRaises(sl.ScheduleError): sl.plan(now=NOW, tz=TZ, action="lock", in_minutes=5, lead_minutes=5)
        with self.assertRaises(sl.ScheduleError): sl.plan(now=NOW, tz=TZ, action="lock", at="19:00", lead_minutes=999)

    def test_repeat_keeps_lead_and_serializes(self):
        run, local = sl.plan(now=NOW, tz=TZ, action="climatization-start", at="06:45", repeat="weekdays", lead_minutes=25)
        job = sl.Job("z", "climatization-start", run.astimezone(timezone.utc), "weekdays", local, 25)
        d = job.as_dict(); self.assertEqual(sl.Job.from_dict(d), job)
        self.assertEqual(datetime.fromisoformat(d["ready_at"]).astimezone(TZ).strftime("%H:%M"), "06:45")
        sl.reschedule(job, job.run_at, TZ)
        self.assertEqual((job.run_at + timedelta(minutes=25)).astimezone(TZ).strftime("%H:%M"), "06:45")
        self.assertGreater(job.run_at, run.astimezone(timezone.utc))



class AutoLeadTests(unittest.TestCase):
    def test_table(self):
        f = sl.auto_lead_minutes
        self.assertEqual([f(t) for t in (15, 7, 2, -3, -8, -12, -18, -30)], [10, 15, 20, 25, 30, 40, 50, 60])
        self.assertEqual(f(None), 25); self.assertEqual(f(None, 15), 15)

    def test_plan_auto_wakes_an_hour_before(self):
        run, ready, local = sl.plan_auto(now=NOW, tz=TZ, action="climatization-start", at="06:45", repeat="daily")
        self.assertEqual(ready.astimezone(TZ).strftime("%d %H:%M"), "02 06:45")
        self.assertEqual(run.astimezone(TZ).strftime("%d %H:%M"), "02 04:45"); self.assertEqual(local, "06:45")

    def test_plan_auto_close_to_ready_runs_now(self):
        run, ready, _ = sl.plan_auto(now=NOW, tz=TZ, action="engine-start", at="18:30")
        self.assertEqual(run, NOW); self.assertEqual(ready.astimezone(TZ).strftime("%H:%M"), "18:30")

    def test_auto_reschedule_and_roundtrip(self):
        run, ready, local = sl.plan_auto(now=NOW, tz=TZ, action="climatization-start", at="06:45", repeat="weekdays")
        job = sl.Job("a", "climatization-start", run, "weekdays", local, 0, True, ready)
        self.assertEqual(sl.Job.from_dict(job.as_dict()), job)
        fired_at = ready - timedelta(minutes=30)
        sl.reschedule(job, fired_at, TZ)
        self.assertEqual(job.ready.astimezone(TZ).strftime("%a %H:%M"), "Thu 06:45")
        self.assertEqual(job.run_at, job.ready - timedelta(minutes=120))



class TooWarmTests(unittest.TestCase):
    def test_too_warm(self):
        self.assertTrue(sl.too_warm(9, 8)); self.assertFalse(sl.too_warm(8, 8)); self.assertFalse(sl.too_warm(-3, 8))
        self.assertFalse(sl.too_warm(None, 8)); self.assertFalse(sl.too_warm(20, None))


class LeadTableTests(unittest.TestCase):
    def test_parse_and_lookup(self):
        table = sl.parse_lead_table("0:30; -10:50\n10:15, 20:5")
        self.assertEqual(table, [(-10, 50), (0, 30), (10, 15), (20, 5)])
        f = lambda t: sl.auto_lead_minutes(t, table=table)
        self.assertEqual([f(-20), f(-10), f(-9), f(0), f(3), f(10), f(25)], [50, 50, 30, 30, 15, 15, 5])
        self.assertEqual(sl.auto_lead_minutes(None, 33, table), 33)

    def test_default_table(self):
        self.assertEqual(sl.parse_lead_table(None)[0], (-20, 60))
        self.assertEqual(sl.parse_lead_table("")[-1], (15, 10))

    def test_invalid(self):
        for bad in ("abc", "5", "5:0", "5:999", "99:10", ",,"):
            with self.assertRaises(sl.ScheduleError, msg=bad): sl.parse_lead_table(bad)


if __name__ == "__main__":
    unittest.main()

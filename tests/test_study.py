"""Study warm-up, missing reference and persistent report boundaries."""

from contextlib import closing
from datetime import datetime
import sqlite3
from zoneinfo import ZoneInfo
import json
from unittest.mock import patch
import unittest
import test_application
import test_regional
from energy_cost_monitor.accounting import AccountingEngine
from energy_cost_monitor.application import ApplicationStore, render_report
from energy_cost_monitor.sources import parse_config
from energy_cost_monitor.study import Study, add_months, quality, validate_study


def settings():
    return {
        "timezone": "Europe/Ljubljana",
        "months": 3,
        "warmup_hours": 48,
        "minimum_coverage": 0.99,
        "require_daily_check": True,
        "daily_absolute_kwh": 0.1,
        "daily_relative": 0.01,
        "reference_age_seconds": 180,
    }


class StudyTests(unittest.TestCase):
    setUp = test_application.ApplicationTests.setUp

    def test_quality_requires_real_reference_and_start_waits(self):
        study = Study(self.store)
        study.configure(settings())
        status = study.advance(self.engine, 1767225600)
        self.assertEqual(status["state"], "warmup")
        self.assertEqual(status["quality"]["daily"]["status"], "insufficient")
        self.assertFalse(status["quality"]["ready"])
        with self.assertRaises(ValueError):
            study.configure(settings())
        study.cancel()
        self.assertEqual(Study(self.store).status()["state"], "cancelled")

    def test_calendar_clamping_and_dst(self):
        zone = ZoneInfo("Europe/Ljubljana")
        start = datetime(2026, 1, 31, tzinfo=zone)
        self.assertEqual(add_months(start, 1).day, 28)
        self.assertEqual(add_months(start, 2).day, 31)
        self.assertEqual(add_months(start, 3).utcoffset().total_seconds(), 7200)

    def test_reports_are_created_once_and_resume_from_private_state(self):
        study = Study(self.store)
        study.configure(settings())
        now = datetime(2026, 1, 30, 12, tzinfo=ZoneInfo("Europe/Ljubljana")).timestamp()
        with patch(
            "energy_cost_monitor.study.quality",
            return_value={"ready": True, "coverage": 1},
        ):
            state = study.advance(self.engine, now)
        self.assertEqual(state["state"], "running")
        self.assertEqual(
            datetime.fromtimestamp(
                state["windows"][0], ZoneInfo("Europe/Ljubljana")
            ).day,
            31,
        )
        with patch.object(
            self.store, "freeze", side_effect=["one", "two", "three", "final"]
        ) as freeze:
            state = study.advance(self.engine, state["windows"][-1] + 1)
            self.assertEqual(freeze.call_count, 4)
            self.assertEqual(state["state"], "complete")
            study.advance(self.engine, state["windows"][-1] + 2)
            self.assertEqual(freeze.call_count, 4)
        self.assertEqual(Study(self.store).status()["reports"]["final"], "final")

    def test_daily_crosscheck_is_derived_from_stored_measurements(self):
        zone = ZoneInfo("Europe/Ljubljana")
        end = int(datetime(2026, 3, 30, tzinfo=zone).timestamp())
        start = int(datetime(2026, 3, 29, tzinfo=zone).timestamp())
        with self.engine._db(write=True) as db:
            for t in range(end - 48 * 3600, end, 900):
                for role in self.engine.roles:
                    db.execute(
                        "INSERT OR REPLACE INTO intervals VALUES(?,?,?,?)",
                        (t, role, 0.1, 900),
                    )
            reference = {
                "house_daily_reference": {
                    "quality": "estimated",
                    "value": (end - start) / 900 * 0.1,
                }
            }
            db.execute(
                "INSERT OR REPLACE INTO samples VALUES(?,?)",
                (end - 60, json.dumps(reference)),
            )
        result = quality(self.engine, settings(), end)
        self.assertEqual(result["daily"]["status"], "ok")
        self.assertAlmostEqual(result["daily"]["measured_kwh"], 9.2)

    def test_limits_refuse_invalid_configuration(self):
        value = settings()
        value["minimum_coverage"] = float("nan")
        with self.assertRaises(ValueError):
            validate_study(value)

    def test_calendar_year_boundary_in_frozen_study_after_restoring_both_stores(self):
        zone = ZoneInfo("Europe/Ljubljana")
        boundaries = [
            int(datetime(year, month, 14, tzinfo=zone).timestamp())
            for year, month in [(2026, 10), (2026, 11), (2026, 12), (2027, 1)]
        ]
        config = parse_config(test_application.configuration("optional-capabilities"))
        engine = AccountingEngine(self.root / "study-ledger.sqlite3", config, max_gap_seconds=300)
        profile = test_application.profile()
        profile["regional"] = test_regional.config()
        profile["regional"][0]["excise_basis"] = "net_import"
        self.store.save_profile(profile)
        with engine._db(write=True) as db:
            db.executemany(
                "INSERT INTO intervals VALUES(?,?,?,?)",
                ((timestamp, role, 0.1, 900)
                 for timestamp in range(boundaries[0], boundaries[-1], 900)
                 for role in engine.roles),
            )
        study = Study(self.store)
        study.save({"state": "running", "settings": settings(), "windows": boundaries, "reports": {}})
        december = study.advance(engine, boundaries[-2])
        self.assertEqual(set(december["reports"]), {"month-1", "month-2"})
        december_id = december["reports"]["month-2"]
        december_report = self.store.report(december_id)
        december_bill, = december_report["regional_bills"].values()
        self.assertIn("excise_partial_period", december_bill["missing"])
        self.assertNotIn("regional_validity", december_bill["missing"])

        ledger_copy = self.root / "restored-ledger.sqlite3"
        application_copy = self.root / "restored-application.sqlite3"
        for original, copy in [(engine.path, ledger_copy), (self.store.path, application_copy)]:
            with closing(sqlite3.connect(original)) as source, closing(sqlite3.connect(copy)) as target:
                source.backup(target)
                self.assertEqual(target.execute("PRAGMA integrity_check").fetchone(), ("ok",))

        restored_engine = AccountingEngine(ledger_copy, config, max_gap_seconds=300)
        restored_store = ApplicationStore(application_copy)
        restored_study = Study(restored_store)
        complete = restored_study.advance(restored_engine, boundaries[-1])
        self.assertEqual(complete["state"], "complete")
        self.assertEqual(set(complete["reports"]), {"month-1", "month-2", "month-3", "final"})
        self.assertEqual(restored_store.report(december_id), december_report)
        for key in ["month-3", "final"]:
            report = restored_store.report(complete["reports"][key])
            self.assertEqual(report["comparison"]["common_coverage"], 1)
            bill, = report["regional_bills"].values()
            self.assertIsNone(bill["total_gross"])
            self.assertIsNotNone(bill["known_reference_gross"])
            self.assertIn("regional_validity", bill["missing"])
            self.assertIn("regional_validity", render_report(report, "html"))
            self.assertIn("supply,", render_report(report, "csv"))
        self.assertEqual(restored_study.advance(restored_engine, boundaries[-1] + 900), complete)
        self.assertEqual(len(restored_store.reports()), 4)

    def test_real_monthly_and_final_reports_survive_restart_without_duplicates(self):
        """Exercise real quality, freeze and SQLite persistence, without mocks."""
        zone = ZoneInfo("Europe/Ljubljana")
        now = int(datetime(2026, 1, 30, 12, tzinfo=zone).timestamp())
        options = settings()
        options.update(months=1, warmup_hours=1, require_daily_check=False)
        with self.engine._db(write=True) as db:
            db.execute("INSERT INTO samples VALUES(?,?)", (now - 7200, "{}"))
            for timestamp in range(now - 3600, now, 900):
                for role in self.engine.roles:
                    db.execute(
                        "INSERT OR REPLACE INTO intervals VALUES(?,?,?,?)",
                        (timestamp, role, 0.1, 900),
                    )
        study = Study(self.store)
        study.configure(options)
        running = study.advance(self.engine, now)
        self.assertEqual(running["state"], "running")
        self.assertTrue(running["quality"]["ready"])
        start, end = running["windows"]
        with self.engine._db(write=True) as db:
            for timestamp in range(start, end, 900):
                for role in self.engine.roles:
                    db.execute(
                        "INSERT OR REPLACE INTO intervals VALUES(?,?,?,?)",
                        (timestamp, role, 0.1, 900),
                    )
        complete = Study(ApplicationStore(self.store.path)).advance(self.engine, end)
        self.assertEqual(complete["state"], "complete")
        self.assertEqual(set(complete["reports"]), {"month-1", "final"})
        bodies = {key: self.store.report(ident) for key, ident in complete["reports"].items()}
        with self.store.db() as db:
            count = db.execute("SELECT COUNT(*) FROM reports").fetchone()[0]
        reopened = ApplicationStore(self.store.path)
        self.assertEqual(Study(reopened).advance(self.engine, end + 3600), complete)
        for key, ident in complete["reports"].items():
            self.assertEqual(reopened.report(ident), bodies[key])
        with reopened.db() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM reports").fetchone()[0], count)

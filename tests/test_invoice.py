"""Synthetic December/January invoices and frozen comparison behavior."""

import csv
from io import StringIO
from pathlib import Path
import sqlite3
import tempfile
import unittest
from contextlib import closing

from energy_cost_monitor.accounting import AccountingEngine
from energy_cost_monitor.application import ApplicationStore, render_report
from energy_cost_monitor.invoice import invoice_amounts, month_bounds
from energy_cost_monitor.sources import parse_config
from test_accounting import configuration
from test_application import profile
from test_regional import config


class InvoiceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.engine = AccountingEngine(
            self.root / "meter.sqlite3", parse_config(configuration("optional-capabilities")), max_gap_seconds=300,
        )
        self.store = ApplicationStore(self.root / "application.sqlite3")
        self.profile = profile()
        scenario, = self.profile["scenarios"]
        self.offer = scenario["id"]
        scenario["timezone"] = "Europe/Ljubljana"
        version, = scenario["versions"]
        for quote in [*version["import"], *version["export"], version["subscription"]]:
            quote["status"] = "confirmed"
        self.profile["offer_names"] = {self.offer: "Invented <offer>"}
        old, = config()
        self.profile["regional"] = [
            old,
            {**old, "from": "2027-01-01", "until": "2028-01-01", "calendar": "si_2027",
             "energy": dict.fromkeys("12345", "0.018"), "power": dict.fromkeys("12345", "1.5")},
        ]
        self.profile_id = self.store.save_profile(self.profile)
        start, _ = month_bounds("2026-12")
        _, self.now = month_bounds("2027-01")
        with self.engine._db(write=True) as db:
            db.executemany("INSERT INTO intervals(start,role,kwh,seconds) VALUES(?,?,?,900)", (
                (ts, role, energy)
                for ts in range(start, self.now, 900)
                for role, energy in (("import", 0.125), ("export", 0.025))
            ))

    def invoice(self, month, amounts, **options):
        return self.store.invoice(self.engine, **{
            "month": month, "profile_id": self.profile_id, "offer_id": self.offer,
            "amounts": amounts, "now": self.now, **options,
        })

    @staticmethod
    def rows(result):
        return {row["key"]: row for row in result["report"]["rows"]}

    def test_december_and_january_use_their_own_rates_and_invoice_amounts(self):
        for month, calendar, energy_fee, power_fee, vat in (
            ("2026-12", "si_2026", "3.72", "8.00", "18.69"),
            ("2027-01", "si_2027", "6.70", "12.00", "20.09"),
        ):
            with self.subTest(month=month):
                result = self.invoice(month, {
                    "import_kwh": "372,025", "export_kwh": "74.400", "supply_net": "74.81",
                    "export_net": "3.72", "subscription_net": "3.10", "network_energy_net": energy_fee,
                    "network_power_net": power_fee, "excess_power_net": "0", "levies_net": "3.12",
                    "excise_net": "1.12", "vat_import": vat, "vat_export": "0",
                })
                rows = self.rows(result)
                self.assertEqual(list(rows)[:2], ["import_kwh", "export_kwh"])
                self.assertEqual(result["report"]["calendars"], [calendar])
                self.assertEqual((rows["import_kwh"]["estimate"], rows["import_kwh"]["difference"]), ("372.000", "0.025"))
                self.assertEqual((rows["supply_net"]["estimate"], rows["supply_net"]["difference"]), ("74.40", "0.41"))
                for key in set(rows) - {"import_kwh", "supply_net"}:
                    self.assertEqual(rows[key]["status"], "complete")
                    self.assertEqual(rows[key]["difference"], "0.000" if key.endswith("_kwh") else "0.00")

    def test_missing_reads_prices_and_rates_only_block_affected_comparisons(self):
        january, _ = month_bounds("2027-01")
        with self.engine._db(write=True) as db:
            db.execute("UPDATE intervals SET kwh=0.0625, seconds=450 WHERE start=? AND role='import'", (january,))
        self.profile["regional"][1]["until"] = "2027-01-20"
        scenario, = self.profile["scenarios"]
        scenario["versions"][0]["import"][0]["until"] = "2027-01-25T00:00:00+01:00"
        revised = self.store.save_profile(self.profile)
        rows = self.rows(self.invoice("2027-01", {
            "import_kwh": "372", "export_kwh": "74.4", "supply_net": "74.4",
            "subscription_net": "3.10", "network_power_net": "12", "vat_import": "20.09",
        }, profile_id=revised))
        self.assertEqual(rows["import_kwh"]["estimate"], "371.875")
        self.assertLess(rows["import_kwh"]["coverage"], 1)
        self.assertIn("missing_import_price", rows["supply_net"]["reasons"])
        self.assertIn("regional_validity", rows["network_power_net"]["reasons"])
        self.assertIn("incomplete_supply", rows["vat_import"]["reasons"])
        for key in ("import_kwh", "supply_net", "network_power_net", "vat_import"):
            self.assertEqual(rows[key]["status"], "partial")
            self.assertIsNone(rows[key]["difference"])
        self.assertEqual(rows["export_kwh"]["difference"], "0.000")
        self.assertEqual(rows["subscription_net"]["difference"], "0.00")

    def test_save_is_repeatable_and_keeps_the_preview_after_profile_changes_and_restore(self):
        entered = {"import_kwh": "372", "supply_net": "74.40"}
        first = self.invoice("2026-12", entered)
        self.assertEqual(self.store.invoices(), [])
        self.store.freeze(self.engine, *month_bounds("2026-12"), now=self.now)
        self.profile["offer_names"][self.offer] = "New name"
        self.store.save_profile(self.profile)
        with self.assertRaisesRegex(ValueError, "invoice_preview_changed"):
            self.invoice("2026-12", {**entered, "supply_net": "74.50"}, expected=first["id"])
        self.assertEqual(self.store.invoices(), [])
        for _ in range(2):
            self.assertEqual(self.invoice("2026-12", entered, expected=first["id"]), first)
        self.assertEqual(len(self.store.invoices()), 1)
        self.assertEqual(len(self.store.reports()), 1)
        copy = self.root / "restored.sqlite3"
        with self.store.db() as source, closing(sqlite3.connect(copy)) as destination:
            source.backup(destination)
        report = ApplicationStore(copy).report(first["id"])
        self.assertEqual(report, first["report"])
        html = render_report(report, "html")
        self.assertIn("Invented &lt;offer&gt;", html)
        record = next(csv.DictReader(StringIO(render_report(report, "csv"))))
        self.assertEqual((record["Profile version"], record["Estimate"], record["Invoice minus estimate"]),
                         (self.profile_id, "372.000", "0.000"))

    def test_rejects_open_periods_invalid_values_and_unknown_offers(self):
        for amounts in ({}, {"supply_net": "NaN"}, {"import_kwh": "-1"}, {"supply_net": "0.001"},
                        {"export_kwh": True}, {"extra": "2"}):
            with self.subTest(amounts=amounts), self.assertRaises(ValueError):
                invoice_amounts(amounts)
        with self.assertRaisesRegex(ValueError, "window_not_closed"):
            self.invoice("2027-02", {"import_kwh": "0"})
        with self.assertRaisesRegex(ValueError, "unknown_offer"):
            self.invoice("2026-12", {"import_kwh": "0"}, offer_id="unknown")
        march_start, march_end = month_bounds("2027-03")
        self.assertEqual(march_end - march_start, (31 * 24 - 1) * 3600)

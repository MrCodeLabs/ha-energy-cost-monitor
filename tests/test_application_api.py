"""API authorization, recovery and backup lifecycle with HA doubles."""

import asyncio
import importlib
import json
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from aiohttp import web
from ha_contract import DOMAIN, Entry, Hass, install_doubles
from test_accounting import START
from test_application import profile, market


class Request(dict):
    def __init__(self, admin, method="GET"):
        super().__init__()
        if admin is not None:
            self["hass_user"] = SimpleNamespace(is_admin=admin)
        self.method = method


class ApplicationApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        patcher, self.adapter, _, sensor = install_doubles(lambda: START)
        self.addCleanup(patcher.stop)
        self.hass = Hass(self.temp.name, self.adapter, sensor)
        self.entry = Entry()
        self.hass.entries.append(self.entry)
        self.hass.report("10")
        await self.adapter.async_setup_entry(self.hass, self.entry)
        self.runtime = self.hass.data[DOMAIN]
        self.api_module = importlib.import_module("custom_components.energy_cost_monitor.api")
        self.view = self.hass.views[0]
        self.addAsyncCleanup(self.adapter.async_unload_entry, self.hass, self.entry)

    async def test_non_admin_and_unauthenticated_cannot_read_or_write(self):
        for admin in (False, None):
            for action in ("view", "profiles", "reports", "report", "study", "history", "invoices"):
                with self.assertRaises(web.HTTPForbidden):
                    await self.view.dispatch(Request(admin, "POST"), action, {})
        self.assertEqual(self.runtime.application.store.profiles()["versions"], [])

    async def test_study_settings_persist_and_background_error_is_visible(self):
        from test_study import settings

        response = await self.view.dispatch(Request(True, "POST"), "study", settings())
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(response.text)["state"], "warmup")
        self.runtime.application.study_error = "study_unavailable"
        response = await self.view.dispatch(Request(True), "study", {})
        self.assertEqual(json.loads(response.text)["error"], "study_unavailable")
        await self.adapter.async_unload_entry(self.hass, self.entry)
        await self.adapter.async_setup_entry(self.hass, self.entry)
        response = await self.view.dispatch(Request(True), "study", {})
        self.assertEqual(json.loads(response.text)["state"], "warmup")
        response = await self.view.dispatch(Request(True, "POST"), "study", {"cancel": True})
        self.assertEqual(json.loads(response.text)["state"], "cancelled")

    async def _freeze_report(self):
        response = await self.view.dispatch(Request(True, "POST"), "profiles", profile())
        self.assertEqual(response.status, 200)
        with patch("custom_components.energy_cost_monitor._core.application.time.time", return_value=START+900):
            response = await self.view.dispatch(Request(True, "POST"), "reports", {"start": START-900, "end": START})
        self.assertEqual(response.status, 200, response.text)
        return json.loads(response.text)["id"]

    async def test_concurrent_downloads_render_each_report_before_reading_the_next(self):
        ident = await self._freeze_report()
        store = self.runtime.application.store
        read = store.report
        render = self.api_module.render_report
        events = []

        def record_read(report_id):
            report = read(report_id)
            events.append("read")
            return report

        def record_render(report, format):
            body = render(report, format)
            events.append("render")
            return body

        with (
            patch.object(store, "report", record_read),
            patch.object(self.api_module, "render_report", record_render),
        ):
            responses = await asyncio.gather(*(
                self.view.dispatch(Request(True), "report", {"id": ident, "format": fmt})
                for fmt in ("csv", "html", "csv", "html")
            ))
        self.assertEqual([response.status for response in responses], [200] * 4)
        self.assertEqual(events, ["read", "render"] * 4)

    async def test_backup_waits_for_an_in_progress_report_download(self):
        ident = await self._freeze_report()
        app = self.runtime.application
        backup = importlib.import_module("custom_components.energy_cost_monitor.backup")
        read = app.store.report
        pause = app.pause
        reading = asyncio.Event()
        resume_read = threading.Event()
        loop = asyncio.get_running_loop()

        def read_during_backup(report_id):
            report = read(report_id)
            loop.call_soon_threadsafe(reading.set)
            if not resume_read.wait(5):
                raise TimeoutError("Backup did not reach the application lock")
            return report

        async def wait_for_download():
            self.assertTrue(app.lock.locked())
            resume_read.set()
            await pause()

        with (
            patch.object(app.store, "report", read_during_backup),
            patch.object(app, "pause", wait_for_download),
        ):
            async with asyncio.TaskGroup() as tasks:
                download = tasks.create_task(self.view.dispatch(Request(True), "report", {"id": ident}))
                try:
                    await asyncio.wait_for(reading.wait(), timeout=5)
                    await backup.async_pre_backup(self.hass)
                finally:
                    resume_read.set()
        try:
            response = download.result()
            self.assertEqual(response.status, 200)
            self.assertEqual(json.loads(response.text), read(ident))
            blocked = await self.view.dispatch(Request(True), "report", {"id": ident})
            self.assertEqual(blocked.status, 400)
        finally:
            await backup.async_post_backup(self.hass)

    async def test_admin_profile_report_and_download_survive_reload(self):
        ident = await self._freeze_report()
        await self.adapter.async_unload_entry(self.hass, self.entry)
        await self.adapter.async_setup_entry(self.hass, self.entry)
        app = self.hass.data[DOMAIN].application
        report = await app.call(app.store.report, ident)
        event_loop_thread = threading.get_ident()
        render_report = self.api_module.render_report

        def render_in_worker(data, format):
            self.assertNotEqual(threading.get_ident(), event_loop_thread)
            return render_report(data, format)

        def serialize_in_worker(data):
            self.assertNotEqual(threading.get_ident(), event_loop_thread)
            return json.dumps(data)

        with (
            patch.object(self.api_module, "render_report", side_effect=render_in_worker) as render,
            patch.object(self.api_module, "json", wraps=json) as serializer,
        ):
            serializer.dumps.side_effect = serialize_in_worker
            response = await self.view.dispatch(Request(True), "report", {"id": ident})
            self.assertEqual(response.status, 200)
            self.assertEqual(response.content_type, "application/json")
            self.assertEqual(response.charset, "utf-8")
            self.assertEqual(response.headers["Cache-Control"], "no-store")
            self.assertEqual(json.loads(response.text), report)
            serializer.dumps.assert_called_once_with(report)
            for format in ("html", "csv"):
                with self.subTest(format=format):
                    data = {"id": ident, "format": format}
                    response = await self.view.dispatch(Request(True), "report", data)
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.content_type, f"text/{format}")
                    self.assertEqual(response.charset, "utf-8")
                    self.assertEqual(response.headers["Cache-Control"], "no-store")
                    self.assertEqual(response.headers["Content-Disposition"], f'attachment; filename="energy-report.{format}"')
                    self.assertIn("sandbox", response.headers["Content-Security-Policy"])
                    self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
                    self.assertEqual(response.text, render_report(report, format))
                    render.assert_called_with(report, format)
        unsupported = await self.view.dispatch(Request(True), "report", {"id": ident, "format": "unsupported"})
        self.assertEqual(unsupported.status, 400)
        self.assertEqual(len(self.hass.views), 2)

    async def test_admin_can_preview_save_reopen_and_download_invoice_only(self):
        baseline = profile()
        response = await self.view.dispatch(Request(True, "POST"), "profiles", baseline)
        data = {"month": "2026-12", "profile_id": json.loads(response.text)["active"],
                "offer_id": baseline["scenarios"][0]["id"], "amounts": {"import_kwh": "42"}}

        async def submit(payload, admin=True):
            request = Request(admin, "POST")
            body = json.dumps(payload).encode()
            request.content_length = len(body)

            async def chunks(_size):
                yield body

            request.content = SimpleNamespace(iter_chunked=chunks)
            return await self.view.post(request, "invoices")

        with patch("custom_components.energy_cost_monitor._core.application.time.time", return_value=START):
            with self.assertRaises(web.HTTPForbidden):
                await submit(data, admin=False)
            preview = await submit(data)
            self.assertEqual(preview.status, 200, preview.text)
            self.assertEqual(preview.headers["Cache-Control"], "no-store")
            saved = json.loads(preview.text)
            self.assertEqual(saved["report"]["rows"][0]["status"], "unknown")
            self.assertEqual((await submit({**data, "expected": None})).status, 400)
            response = await submit({**data, "expected": saved["id"]})
            self.assertEqual(json.loads(response.text), saved)
        response = await self.view.dispatch(Request(True), "invoices", {})
        self.assertEqual([row["id"] for row in json.loads(response.text)], [saved["id"]])
        response = await self.view.dispatch(Request(True), "reports", {})
        self.assertEqual(json.loads(response.text), [])
        response = await self.view.dispatch(Request(True), "report", {"id": saved["id"], "format": "csv"})
        self.assertIn("42.000", response.text)
        self.assertIn("attachment", response.headers["Content-Disposition"])

    async def test_admin_renames_an_offer_in_the_active_version(self):
        baseline = profile()
        response = await self.view.dispatch(Request(True, "POST"), "profiles", baseline)
        base = json.loads(response.text)["active"]
        ident = baseline["scenarios"][0]["id"]
        request = {"offer": {"base": base, "offer_id": ident, "name": "Renamed example"}}
        response = await self.view.dispatch(Request(True, "POST"), "profiles", request)
        self.assertEqual(response.status, 200)
        current = json.loads(response.text)["versions"][0]["profile"]
        self.assertEqual(current["offer_names"], {ident: "Renamed example"})
        self.assertEqual(current["scenarios"], baseline["scenarios"])
        response = await self.view.dispatch(Request(True, "POST"), "profiles", request)
        self.assertEqual(response.status, 400)

    async def test_backup_drains_application_writer_and_rejects_new_writes(self):
        app = self.runtime.application
        entered, release = threading.Event(), threading.Event()
        self.addCleanup(release.set)
        def slow():
            entered.set()
            release.wait(5)
            return app.store.save_profile(profile())
        job = asyncio.create_task(app.call(slow))
        await asyncio.to_thread(entered.wait, 2)
        backup = importlib.import_module("custom_components.energy_cost_monitor.backup")
        task = asyncio.create_task(backup.async_pre_backup(self.hass))
        await asyncio.sleep(.02)
        self.assertFalse(task.done())
        release.set()
        await job
        await task
        with self.assertRaisesRegex(ValueError, "temporarily"):
            await app.call(app.store.save_profile, profile())
        await backup.async_post_backup(self.hass)
        await app.call(app.store.save_profile, profile())

    async def test_backup_waiting_for_import_keeps_collection_paused(self):
        history = importlib.import_module("custom_components.energy_cost_monitor.history")
        backup = importlib.import_module("custom_components.energy_cost_monitor.backup")
        entered, release = threading.Event(), threading.Event()
        self.addCleanup(release.set)
        def slow(*args, **kwargs):
            entered.set()
            release.wait(5)
            return {"imported": True}
        data = {"confirm": True, "id": "synthetic", "sha256": "synthetic",
                "mapping": {}, "horizon": "2027-01-01", "profile": "synthetic"}
        with patch.object(history, "staged_path", return_value=Path(self.temp.name) / "synthetic"), patch.object(history, "import_history", side_effect=slow):
            task = asyncio.create_task(history.apply_import(self.runtime, data))
            await asyncio.to_thread(entered.wait, 2)
            saving = asyncio.create_task(backup.async_pre_backup(self.hass))
            await asyncio.sleep(.02)
            self.assertFalse(saving.done())
            release.set()
            await task
            await saving
            self.assertTrue(self.runtime.collector.paused)
            self.assertIsNone(self.runtime.collector.request())
            await backup.async_post_backup(self.hass)

    async def test_price_failure_does_not_stop_collection_and_later_recovers(self):
        app = self.runtime.application
        p = profile()
        p["indexed_import"] = {"offer-a": {"zone": "SI", "markup_eur_kwh": "0"}}
        await app.call(app.store.save_profile, p)
        module = importlib.import_module("custom_components.energy_cost_monitor.application")
        with patch.object(module, "fetch_market", side_effect=OSError("synthetic")):
            await app.refresh_prices()
        self.assertIsNotNone(app.price_error)
        await self.runtime.collector.request()
        self.assertFalse(self.runtime.collector.failed)
        with patch.object(module, "fetch_market", return_value=market()):
            await app.refresh_prices()
        self.assertIsNone(app.price_error)
        self.assertTrue(app.store.market_status())

    async def test_card_resource_has_code_but_no_private_state(self):
        response = await self.hass.views[1].get(Request(None))
        self.assertEqual(response.content_type, "application/javascript")
        self.assertNotIn(str(Path(self.temp.name)), response.text)
        self.assertNotIn("sensor.example_import_energy", response.text)

    async def test_cancel_backup_while_application_busy_resumes_collector(self):
        app = self.runtime.application
        await app.lock.acquire()
        backup = importlib.import_module("custom_components.energy_cost_monitor.backup")
        task = asyncio.create_task(backup.async_pre_backup(self.hass))
        try:
            for _ in range(100):
                if self.runtime.collector.paused:
                    break
                await asyncio.sleep(.001)
            self.assertTrue(self.runtime.collector.paused)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            self.assertFalse(self.runtime.collector.paused)
            self.assertNotIn(f"{DOMAIN}_backup_in_progress", self.hass.data)
        finally:
            app.lock.release()

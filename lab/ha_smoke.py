"""Run inside the pinned HA container; only synthetic states, no HA doubles."""

import asyncio
from contextlib import closing, nullcontext
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import sys
import time
from unittest.mock import patch

from homeassistant import bootstrap, loader
from homeassistant.core import HomeAssistant, HassJob
from sqlite_crash import interrupt_write

DOMAIN = "energy_cost_monitor"
CONFIG = Path("/config")


def verify_upgrade():
    """Compare the live stores with the snapshots taken on the released package."""
    for db_file, snapshot, tables in (
        ("energy_cost_monitor.sqlite3", "backup-create.sqlite3", ("samples", "intervals")),
        ("energy_cost_monitor_application.sqlite3", "application-backup-create.sqlite3", ("profiles", "reports")),
    ):
        live = CONFIG / ".storage" / db_file
        with closing(sqlite3.connect(live.as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("ATTACH DATABASE ? AS baseline", ((CONFIG / snapshot).as_uri() + "?mode=ro",))
            assert db.execute("PRAGMA quick_check").fetchall() == [("ok",)]
            for table in tables:
                # Intervals may be extended by new samples. Compare closed intervals only.
                closed = "WHERE start + 900 <= (SELECT max(ts) FROM baseline.samples)" if table == "intervals" else ""
                missing = db.execute(
                    f"SELECT * FROM baseline.{table} {closed} EXCEPT SELECT * FROM main.{table} LIMIT 1"
                ).fetchone()
                assert missing is None, table
            if "samples" in tables:
                assert db.execute("SELECT max(ts) FROM main.samples").fetchone()[0] > db.execute(
                    "SELECT max(ts) FROM baseline.samples"
                ).fetchone()[0]
            else:
                active = "SELECT value FROM {}.settings WHERE key='active_profile'"
                original = db.execute(active.format("baseline")).fetchone()
                assert original and original == db.execute(active.format("main")).fetchone()
    print("Marketplace upgrade preserved prior samples, closed intervals, the active profile and frozen reports.", flush=True)


async def wait_for_mobile_browser(hass, admin_group):
    """Let the runner test the real HTTP API with a disposable lab admin."""
    admin = await hass.auth.async_create_system_user("Synthetic mobile browser", group_ids=[admin_group])
    refresh = await hass.auth.async_create_refresh_token(admin)
    ticket = CONFIG / "browser-ticket.json"
    temporary = ticket.with_suffix(".tmp")
    try:
        # The runner reads the token from the private scratch mount.
        with os.fdopen(os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as file:
            json.dump({"token": hass.auth.async_create_access_token(refresh),
                       "report": (CONFIG / "report-id").read_text()}, file)
        temporary.replace(ticket)
        async with asyncio.timeout(100):
            while not (CONFIG / "browser-complete").exists():
                await asyncio.sleep(.2)
    finally:
        ticket.unlink(missing_ok=True)
        temporary.unlink(missing_ok=True)
        hass.auth.async_remove_refresh_token(refresh)
        await hass.auth.async_remove_user(admin)


def prepare_migration(fixture_only=False):
    """Invent one closed interval; never load any operator data into this lab."""
    from custom_components.energy_cost_monitor._core.migration import TABLES, migrate_legacy
    from custom_components.energy_cost_monitor._core.sources import parse_config
    from custom_components.energy_cost_monitor._core.application_migration import migrate_application
    from custom_components.energy_cost_monitor._core.study import add_months
    config = parse_config(json.loads(Path("/repo/examples/minimal.json").read_text()))
    start = int(time.time() // 900) * 900 - 3600
    with sqlite3.connect(CONFIG / "synthetic-legacy.sqlite3") as old:
        for table, definition in TABLES.items():
            old.execute(f'CREATE TABLE "{table}"({definition})')
        old.execute("INSERT INTO samples VALUES(?, '{}')", (start + 800,))
        old.execute("INSERT INTO intervals VALUES(?,?)", (start, json.dumps({
            "energy": {"invented": 0.5}, "seconds": {"invented": 900}})))
        profile = {"schema_version": 1, "timezone": "UTC", "market": {"basis": "quarter_hour"},
                   "suppliers": {"invented": [{"from": "2020-01-01", "until": "2030-01-01",
                       "import_net": .2, "export_net": .05, "monthly_net": 3, "discount_net": 0,
                       "source": "Synthetic laboratory"}]}}
        old.execute("INSERT INTO profiles VALUES('synthetic',?,?)", (start, json.dumps(profile)))
        month = datetime.fromtimestamp(start, timezone.utc).replace(day=1, hour=0, minute=0)
        windows = [int(add_months(month, n).timestamp()) for n in range(4)]
        old.execute("INSERT INTO meta VALUES('study',?)", (json.dumps({
            "start": windows[0], "end": windows[-1], "windows": windows,
            "validated_at": windows[0] - 3600,
        }),))
        old.execute("INSERT INTO reports VALUES('synthetic',?,?,?,?)",
                    (start, start+900, start+900, json.dumps({"csv": "a,b\n1,2", "note": "<script>invented</script>"})))
    if fixture_only:
        return
    migrate_legacy(CONFIG / "synthetic-legacy.sqlite3", CONFIG / ".storage/energy_cost_monitor.sqlite3",
                   config, role_mapping={"house": "invented", "import": "invented"}, cutover=start + 900)
    (CONFIG / "historical-start").write_text(str(start))
    evidence = migrate_application(CONFIG / "synthetic-legacy.sqlite3",
                                   CONFIG / ".storage/energy_cost_monitor_application.sqlite3",
                        horizon="2030-01-01", active_profile="synthetic", resume_study=True)
    (CONFIG / "legacy-report-id").write_text(evidence["reports"]["synthetic"])


def rows():
    with sqlite3.connect(CONFIG / ".storage/energy_cost_monitor.sqlite3") as db:
        assert db.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        return db.execute("SELECT count(*) FROM samples").fetchone()[0]


def crash_stores():
    storage = CONFIG / ".storage"
    interrupted = []
    for name, table, key in [("energy_cost_monitor.sqlite3", "samples", "ts"),
                             ("energy_cost_monitor_application.sqlite3", "profiles", "id")]:
        path = storage / name
        query = f"SELECT {key}, body FROM {table} ORDER BY {key}"
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            committed = set(db.execute(query))
            assert committed
        journal = interrupt_write(path, f"UPDATE {table} SET body='interrupted test'")
        interrupted.append((path, journal, query, committed))
    return interrupted


def verify_recovered_stores(interrupted):
    for path, journal, query, committed in interrupted:
        assert not journal.exists()
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
            assert committed <= set(db.execute(query))
            assert not db.execute("SELECT 1 FROM sqlite_schema WHERE name='uncommitted_crash_probe'").fetchone()


async def main():
    phase = sys.argv[1]
    migrated = os.environ.get("ECM_LAB_MIGRATE") == "1"
    interrupted = crash_stores() if phase == "crash" else []
    hass = HomeAssistant(str(CONFIG))
    hass.config.skip_pip = True
    loader.async_setup(hass)
    assert await bootstrap.async_from_config_dict(
        {"http": {"server_host": "127.0.0.1", "server_port": 8123},
         "homeassistant": {"name": "Synthetic lab", "time_zone": "Europe/Ljubljana",
                           "latitude": 0, "longitude": 0, "elevation": 0,
                           "unit_system": "metric"}}, hass
    ) is hass
    await hass.async_start()
    try:
        if phase == "create" and os.environ.get("ECM_LAB_MIGRATE") == "1":
            # Bootstrap has registered the custom package; migration stays offline
            # before creating the config entry/starting its writer.
            sys.path.insert(0, str(CONFIG))
            await hass.async_add_executor_job(prepare_migration)
        hass.states.async_set("sensor.example_import_energy", "10", {"unit_of_measurement": "kWh"})
        if phase == "create":
            sources = json.loads(Path("/repo/examples/minimal.json").read_text())
            result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
            assert result["type"] == "form", result
            result = await hass.config_entries.flow.async_configure(result["flow_id"], {
                "setup_mode": "guided",
            })
            assert result["step_id"] == "sources"
            result = await hass.config_entries.flow.async_configure(result["flow_id"], {"roles": [], "max_gap_seconds": 300})
            for role in ("house", "import"):
                assert result["step_id"] == "source"
                source = sources["sources"][role]
                result = await hass.config_entries.flow.async_configure(result["flow_id"], {
                    "entity_id": source["entity_id"], "measurement": "cumulative_energy_kwh",
                    "max_age_seconds": source["max_age_seconds"], "max_power_kw": source["max_power_kw"],
                })
            assert result["step_id"] == "review", result
            before_cutover = nullcontext()
            if migrated:
                from custom_components.energy_cost_monitor import Runtime
                cutover = int((CONFIG / "historical-start").read_text()) + 900
                read_snapshot = Runtime.read_snapshot
                before_cutover = patch.object(
                    Runtime, "read_snapshot", lambda self: (cutover - 1, read_snapshot(self)[1])
                )
            with before_cutover:
                result = await hass.config_entries.flow.async_configure(result["flow_id"], {"action": "save"})
                assert result["type"] == "create_entry", result
                await hass.async_block_till_done()
        await hass.async_block_till_done()
        entries = hass.config_entries.async_entries(DOMAIN)
        assert len(entries) == 1
        entry = entries[0]
        assert entry.state.value == "loaded", entry.state
        if interrupted:
            await hass.async_add_executor_job(verify_recovered_stores, interrupted)
        runtime = hass.data[DOMAIN]
        if os.environ.get("ECM_LAB_MIGRATE") == "1":
            start = int((CONFIG / "historical-start").read_text())
            historical = await hass.async_add_executor_job(runtime.collector.engine.summary, start, start + 900)
            assert historical.energy_kwh["import"] == 0.5
            if phase == "create":
                assert runtime.collector.latest is None and not runtime.collector.failed
                # The collector holds the bound method it received during setup.
                runtime.collector.read_snapshot = runtime.read_snapshot
        await runtime.collector.request()
        assert runtime.collector.latest is not None
        await hass.async_block_till_done()
        # Exercise actual reconfigure flows, including schema defaults. Merely
        # opening/reviewing them must not mutate the live entry or stored history.
        previous_data = dict(entry.data)
        async def reconfigure_sources(replacement=None):
            result = await hass.config_entries.flow.async_init(
                DOMAIN, context={"source": "reconfigure", "entry_id": entry.entry_id})
            assert result["step_id"] == "reconfigure", result
            result = await hass.config_entries.flow.async_configure(result["flow_id"], {"setup_mode": "guided"})
            result = await hass.config_entries.flow.async_configure(result["flow_id"], result["data_schema"]({}))
            for _role in ("house", "import"):
                assert result["step_id"] == "source", result
                row = result["data_schema"]({})
                if replacement:
                    row["entity_id"] = replacement
                result = await hass.config_entries.flow.async_configure(result["flow_id"], row)
            assert result["step_id"] == "review", result
            assert dict(entry.data) == previous_data
            return await hass.config_entries.flow.async_configure(result["flow_id"], {"action": "save"})

        result = await reconfigure_sources()
        assert result["type"] == "abort" and result["reason"] == "reconfigure_successful", result
        assert hass.data[DOMAIN] is runtime  # Unchanged settings do not reload.
        result = await reconfigure_sources("sensor.example_other_counter")
        assert result["errors"] == {"base": "incompatible_history"}, result
        assert dict(entry.data) == previous_data and hass.data[DOMAIN] is runtime
        hass.config_entries.flow.async_abort(result["flow_id"])
        sensor = hass.states.get("sensor.energy_cost_monitor_collection")
        assert sensor and sensor.state == "collecting", sensor
        from custom_components.energy_cost_monitor.api import ApplicationView
        from types import SimpleNamespace
        app_view = ApplicationView(hass)
        class Request(dict):
            method = "GET"
        admin_request = Request(hass_user=SimpleNamespace(is_admin=True))
        app = runtime.application
        mobile = os.environ.get("ECM_LAB_BROWSER") == "1"
        if mobile:
            await hass.async_add_executor_job(verify_upgrade)
        assert DOMAIN in hass.data.get("frontend_panels", {}), "admin sidebar panel missing"
        # The real HA scheduler must keep this callback on the event loop.
        # A plain sync function is sent to an executor, where create_task fails.
        scheduled = hass.async_run_hass_job(HassJob(app.tick))
        if scheduled is not None:
            await scheduled
        assert app.market_task is not None
        await app.market_task
        assert app.price_error is None
        await app.study_task
        assert app.study_error is None
        profile = json.loads(Path("/repo/examples/application-profile.json").read_text())
        if phase == "create":
            await app.call(app.store.save_profile, profile)
            end = int(time.time() // 900) * 900
            report_id = await app.call(app.store.freeze, runtime.collector.engine, end-900, end)
            await hass.async_add_executor_job((CONFIG / "report-id").write_text, report_id)
        report_id = (CONFIG / "report-id").read_text()
        response = await app_view.dispatch(admin_request, "report", {"id": report_id, "format": "html"})
        assert response.status == 200 and "sandbox" in response.headers["Content-Security-Policy"]
        if os.environ.get("ECM_LAB_MIGRATE") == "1":
            archived_id = (CONFIG / "legacy-report-id").read_text()
            archived = await app_view.dispatch(admin_request, "report", {"id": archived_id, "format": "csv"})
            assert archived.status == 200 and archived.text == "a,b\n1,2"
            archived = await app_view.dispatch(admin_request, "report", {"id": archived_id, "format": "html"})
            assert "&lt;script&gt;invented" in archived.text and "<script>invented" not in archived.text
        assert (await app.call(app.store.profiles))["active"]
        from aiohttp import ClientSession
        from homeassistant.auth.const import GROUP_ID_ADMIN
        admin = await hass.auth.async_create_system_user("Synthetic admin", group_ids=[GROUP_ID_ADMIN])
        member = await hass.auth.async_create_system_user("Synthetic member")
        admin_refresh = await hass.auth.async_create_refresh_token(admin)
        member_refresh = await hass.auth.async_create_refresh_token(member)
        headers = {"Authorization": "Bearer " + hass.auth.async_create_access_token(admin_refresh)}
        member_headers = {"Authorization": "Bearer " + hass.auth.async_create_access_token(member_refresh)}
        base = "http://127.0.0.1:8123"
        async with ClientSession() as client:
            async with client.get(base + "/api/energy_cost_monitor/profiles") as response:
                assert response.status == 401, response.status
            async with client.get(base + "/api/energy_cost_monitor/profiles", headers=member_headers) as response:
                assert response.status == 403, response.status
            async with client.post(base + "/api/energy_cost_monitor/profiles", json=profile, headers=headers) as response:
                assert response.status == 200, await response.text()
                base_id = (await response.json())["active"]
            if os.environ.get("ECM_LAB_BASELINE") != "1":
                offer_id = profile["scenarios"][0]["id"]
                rename = {"offer": {"base": base_id, "offer_id": offer_id, "name": "Invented offer label"}}
                async with client.post(base + "/api/energy_cost_monitor/profiles", json=rename, headers=headers) as response:
                    assert response.status == 200, await response.text()
                    versioned = await response.json()
                    current = next(item["profile"] for item in versioned["versions"] if item["id"] == versioned["active"])
                    assert current["offer_names"] == {offer_id: "Invented offer label"}
                    assert current["scenarios"] == profile["scenarios"]
            if phase == "crash":
                end = int(time.time() // 900) * 900
                async with client.post(base + "/api/energy_cost_monitor/reports", json={"start": end - 900, "end": end},
                                       headers=headers) as response:
                    assert response.status == 200, await response.text()
                    named_report = (await response.json())["id"]
                await hass.async_add_executor_job((CONFIG / "named-report-id").write_text, named_report)
            async with client.get(base + "/api/energy_cost_monitor/view", headers=headers) as response:
                assert response.status == 200, await response.text()
            study_settings = {"timezone": "Europe/Ljubljana", "months": 3,
                              "warmup_hours": 48, "minimum_coverage": 0.99,
                              "require_daily_check": True, "daily_absolute_kwh": 0.1,
                              "daily_relative": 0.01, "reference_age_seconds": 180}
            async with client.post(base + "/api/energy_cost_monitor/study", json=study_settings, headers=member_headers) as response:
                assert response.status == 403
            if phase == "create" and not migrated:
                async with client.post(base + "/api/energy_cost_monitor/study", json=study_settings, headers=headers) as response:
                    assert response.status == 200, await response.text()
            async with client.get(base + "/api/energy_cost_monitor/study", headers=headers) as response:
                assert response.status == 200
                status = await response.json()
                assert status["state"] == ("running" if migrated else "warmup")
                if migrated:
                    assert status["origin"] == "legacy" and len(status["windows"]) == 4
            if phase == "create" and os.environ.get("ECM_LAB_MIGRATE") != "1":
                from aiohttp import FormData
                await hass.async_add_executor_job(prepare_migration, True)
                body = FormData()
                raw = await hass.async_add_executor_job((CONFIG / "synthetic-legacy.sqlite3").read_bytes)
                body.add_field("file", raw, filename="synthetic.sqlite3", content_type="application/octet-stream")
                async with client.post(base + "/api/file_upload", data=body, headers=headers) as response:
                    assert response.status == 200, await response.text()
                    uploaded = await response.json()
                async with client.post(base + "/api/energy_cost_monitor/history", json={"command": "preview", **uploaded}, headers=headers) as response:
                    assert response.status == 200, await response.text()
                    preview = await response.json()
                    assert preview["study_available"] is True
                request = {"command": "import", "id": preview["id"], "sha256": preview["sha256"],
                           "mapping": {"house": "invented", "import": "invented"},
                           "horizon": "2030-01-01", "profile": "synthetic", "confirm": True}
                async with client.post(base + "/api/energy_cost_monitor/history", json=request, headers=headers) as response:
                    assert response.status == 200, await response.text()
                    assert (await response.json())["imported"] is True
            async with client.get(base + "/energy_cost_monitor/energy-cost-monitor-card.js") as response:
                assert response.status == 200 and "EnergyCostMonitorCard" in await response.text()
        hass.auth.async_remove_refresh_token(admin_refresh)
        hass.auth.async_remove_refresh_token(member_refresh)
        await hass.auth.async_remove_user(admin)
        await hass.auth.async_remove_user(member)
        from custom_components.energy_cost_monitor.backup import async_post_backup, async_pre_backup
        from custom_components.energy_cost_monitor._core.migration import snapshot
        await async_pre_backup(hass)
        assert runtime.collector.paused and runtime.collector.request() is None
        await hass.async_add_executor_job(
            snapshot, CONFIG / ".storage/energy_cost_monitor.sqlite3", CONFIG / f"backup-{phase}.sqlite3"
        )
        def application_snapshot():
            with sqlite3.connect(CONFIG / ".storage/energy_cost_monitor_application.sqlite3") as source:
                with sqlite3.connect(CONFIG / f"application-backup-{phase}.sqlite3") as target:
                    source.backup(target)
        await hass.async_add_executor_job(application_snapshot)
        await async_post_backup(hass)
        await runtime.collector.task
        before = await hass.async_add_executor_job(rows)
        if phase != "create":
            previous = int((CONFIG / "previous-count").read_text())
            assert before > previous, (before, previous)
        hass.states.async_set("sensor.example_import_energy", "unavailable", {"unit_of_measurement": "kWh"})
        await runtime.collector.request()
        await hass.async_block_till_done()
        assert hass.states.get(sensor.entity_id).state == "incomplete"
        hass.states.async_set("sensor.example_import_energy", "10.001", {"unit_of_measurement": "kWh"})
        await runtime.collector.request()
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert hass.data[DOMAIN] is not runtime
        count = await hass.async_add_executor_job(rows)
        assert count > before
        await hass.async_add_executor_job((CONFIG / "previous-count").write_text, str(count))
        if mobile:
            await wait_for_mobile_browser(hass, GROUP_ID_ADMIN)
        print(json.dumps({"phase": phase, "migrated": os.environ.get("ECM_LAB_MIGRATE") == "1",
                          "samples": count, "result": "PASS"}), flush=True)
    finally:
        await hass.async_stop()


if sys.argv[1] == "restore":
    # The previous HA process has stopped. Keep its synthetic database and
    # recover into the now-vacant lab path before booting a third HA process.
    sys.path.insert(0, "/repo")
    from energy_cost_monitor.migration import recovery_bundle, restore_bundle
    from energy_cost_monitor.sources import parse_config
    source_config = parse_config(json.loads(Path("/repo/examples/minimal.json").read_text()))
    ledger = CONFIG / ".storage/energy_cost_monitor.sqlite3"
    bundle = CONFIG / "recovery.zip"
    recovery_bundle(ledger, bundle, source_config)
    ledger.rename(CONFIG / "pre-restore.sqlite3")
    restore_bundle(bundle, ledger, source_config)
    application = CONFIG / ".storage/energy_cost_monitor_application.sqlite3"
    application.rename(CONFIG / "application-pre-restore.sqlite3")
    import shutil
    shutil.copyfile(CONFIG / "application-backup-restart.sqlite3", application)

asyncio.run(main())

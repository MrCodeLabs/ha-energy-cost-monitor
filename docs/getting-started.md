# New user guide

Updated 15 December 2026 · [Slovenščina](getting-started.sl.md) · [Project overview](../README.md)

## 1. Before you install

You need a Home Assistant administrator account and existing energy sensors.
Home Assistant 2026.11 and later include Marketplace. On
2026.10.2, use [HACS](https://www.hacs.dev/docs/use/).

Prepare cumulative household-consumption and grid-import counters, their actual
units and plausible power/freshness limits. Optional capabilities need their own
appropriate counters/signals. Power in kW is not cumulative energy in kWh.
You can start with sources only and add prices later. Prepare contract validity,
import/export prices, subscription and, if needed, agreed block powers and regional
rates privately. Blank prices mean unknown; zero means an actual zero charge.

Back up Home Assistant before installing or updating. If you already installed the
integration through Marketplace or HACS, use the normal update path. Migrate a legacy
`energy_cost_monitor` prototype separately
before replacing its component directory. Only one ECM entry is supported.

## 2. Install Energy Cost Monitor

1. In **Settings → Marketplace**, choose **Add from link**. Connect GitHub if
   prompted and add `https://github.com/MrCodeLabs/ha-energy-cost-monitor` as an
   **Integration**.
2. Open **Energy Cost Monitor** and install the [latest stable release](https://github.com/MrCodeLabs/ha-energy-cost-monitor/releases/latest). Follow the restart prompt.
3. Open **Settings → Devices & services → Add integration → Energy Cost Monitor**.

On HA 2026.10.2, add the same URL under **HACS → Custom repositories**. Download
the latest stable release and restart HA.
[Home Assistant Marketplace instructions](https://www.home-assistant.io/integrations/marketplace/#custom-repositories)

## 3. Select sources and open the panel

Choose **Guided sensor setup** (Slovenian: **Voden izbor senzorjev**), select only
capabilities you have, and choose each source entity, unit, measurement type,
maximum report age and plausible power. Companion freshness signals are optional;
use one only if it reliably establishes the counter's freshness. Review and save.

For a minimal setup without solar, battery or export, the same counter may serve
house/import with identical settings. Otherwise provide appropriate separate
counters. An unavailable sensor does not validate its units.

The **Energy Cost Monitor** sidebar panel appears automatically for admins.
No dashboard resource or manual card YAML is required. Its default language is English; choosing Slovenian in your HA user profile
selects Slovenian labels. Unsupported languages fall back to English. JSON and manual Lovelace
setup are optional advanced paths, not prerequisites.

## 4. Configure the functions you need

| Tab | What to do |
| --- | --- |
| **Prices** | Select **Add offer** or open an existing offer. Enter its display name and rates, pick the first and last valid days, then review and save. For multiple rate periods or nonstandard units, open **Advanced price editor**. |
| **Settings → Price versions** | Inspect saved versions or activate a previous one. Changes create a version; frozen reports retain their original assumptions. The advanced JSON editor is optional. |
| **Settings → Billing and EV** | Optionally enable counter-level EV calculation and enter gap/power/tolerance thresholds. Under regional settings, add effective dates, block rates, agreed powers, levies, VAT and excess-power mode. Save with **Save EV and billing**. |
| **Reports → Study settings** | Choose months and warm-up. Set time zone, coverage and daily-check settings under **Advanced settings**, then select **Start study warm-up**. Select the required daily household reference in source settings. |
| **Reports** | Choose a view window, then **Freeze displayed period**. Open/download the frozen HTML or CSV report. |

The guided editor includes the last selected day and uses the offer's time zone.
Advanced price timestamps still include an offset, for example
`2026-01-01T00:00:00+01:00`, and use an exclusive end. Regional dates are
entered as dates. Use the agreed billing power from your contract for tariff blocks.

For self-consumption, choose **Net imported energy over the billing period** under
**Excise basis** if your invoice applies excise to import minus export. The estimate
needs complete import and export readings for each calendar month, limited to the
dates of the relevant rate period. Choose **Imported energy** for gross-import excise.

For an invented practice offer, use EUR/kWh, import `0.15` and subscription `2`
EUR/month excluding VAT, with explicit validity dates. Label the source
“Synthetic example” and leave confirmation unchecked. These are not tariffs or
recommended household settings; replace them before interpreting real results.

The optional **Energy-Charts reference index + markup** price mode replaces
entered import prices within contract validity. Select the zone and markup in the
form. It sends only zone/date requests, not measurements or profiles; the provider
sees the requesting network address. Fetching/backfill is gradual and not an
instant supplier feed. Index results remain reference values.

EV modes are observed, not commanded. Study warm-up ends only after its quality
gates pass; a required missing daily reference keeps it waiting. Live testing
verified warm-up and persistence; monthly/final reporting was tested with simulated
time. Regional references cover Slovenia **2026–2027**. See the [2027 network-rate setup](slovenia-2027.md).
Credit, payouts and a final
amount payable are unfinished. HTML retains regional evidence; CSV currently
exports energy/supply rows, not an equivalent full regional bill.

### Monthly invoice comparison

Open **Reports → Invoice comparison**. Choose a
closed Slovenian calendar month, the price version with terms for that month,
and the offer that appears on your invoice. Copy the energy quantities in kWh
and comparable net charges in EUR. Enter VAT on its own lines and use a positive
amount for an export credit paid to you. You can leave unavailable fields blank.

Select **Compare invoice**. Start with the kWh rows, then review the charges.
The difference is the entered invoice amount minus the estimate. A partial
estimate shows the known amount and its gaps. The difference is available for
comparable amounts, including clearly marked reference estimates.

Select **Save comparison** to keep the figures, offer and price version in your
Home Assistant application database. Open it again from **Saved invoice
comparisons** or download HTML or CSV. Back up the application database to
preserve the comparisons. The comparison covers individual lines from one
calendar month. Payment balances, document imports, credit carry-forward and
payouts remain outside this workflow.

## 5. Optional legacy history import

Skip this for a new installation. **Settings → History import** accepts a supported legacy
Energy Cost Monitor SQLite copy, not an arbitrary HA recorder database or CSV.
Use a consistent backup, never a live database file copied during writes.

1. Back up both current ECM stores and HA configuration.
2. Select the legacy SQLite copy in the import form and review its preview.
3. Map every requested role, select the source profile and the exclusive end date
   for comparing old prices. Decide whether to activate the converted profile.
4. Confirm the reviewed mapping, then choose **Import reviewed history**.
5. Check the imported counts, backup identifier, profiles and archived reports.

The upload goes to your HA. Original rows are retained; overlap with native
collection, unsupported or already-imported history is refused. Both stores get a
pre-import backup. A staged upload can be resumed/discarded without changing your
original file. If the preview offers **Continue the legacy study with its
original report dates**, select it and activate the converted supply profile to
keep the schedule and existing reports. The import refuses to overwrite a
configured study. Review price coverage for future reports and configure regional
settings separately. This is not full HA recovery. See
[migration details and limits](application-migration.md).

## 6. Check the result

- Check the collection-quality sensor and the panel's latest sample time.
- Allow the counters to report and a quarter-hour interval to finish. Initial,
  stale or incomplete measurements may correctly show **unknown**.
- Reopen saved settings and check active profile, periods, units and confirmation.
- Freeze a test report and verify it remains available after a test restart.
- Distinguish a known subtotal from a complete total. Neither establishes the
  supplier's payable amount. Do not mark unverified inputs confirmed to hide gaps.

## 7. Updates, backups and removal

[Replacing a meter with the same Home Assistant source](meter-replacement.md)
describes the cutover and how to verify the retained history.

Before updating, record the installed version and take a consistent HA backup with
configuration and **both** private files: `.storage/energy_cost_monitor.sqlite3`
and `.storage/energy_cost_monitor_application.sqlite3`. For filesystem copies,
stop the integration/HA first. The old meter-only recovery ZIP omits the application
store. Export useful reports too; exports are not a complete backup.

Update through Marketplace or HACS, restart HA, then repeat the checks above and
verify that previous measurements, profiles and reports remain. To roll back,
stop collection, retain the current stores
including new measurements, and restore a compatible code/configuration/paired
store backup. An older code version may not read a newer schema. Never delete a
database to bypass that check; full HAOS restore has not been established here.

To stop using ECM, disable its entry in Devices & services. For removal, preserve
the backup, remove the entry, then remove the package in Marketplace or HACS and restart.
Removing the entry retains stored history; removing code is not a data purge or a
migration back to a legacy app. Source identity changes after collection require
a migration that is not provided by the reconfiguration form.

## Troubleshooting and feedback

| Symptom | Check |
| --- | --- |
| Integration/panel missing | Confirm the Marketplace or HACS download, restart, add the integration, use an admin account and reload the browser. |
| Unknown totals | Sensor freshness/units, completed intervals, coverage, price dates and missing/unconfirmed rates. |
| Study stays in warm-up | Coverage and required daily-reference quality; waiting can be the correct result. |
| Reconfiguration/import refused | Read identity/overlap restrictions; retain data and correct the mapping instead of deleting stores. |
| Form rejected | Check numbers, units, timestamp offsets, validity and overlapping periods. |

Report a [sanitized issue](https://github.com/MrCodeLabs/ha-energy-cost-monitor/issues)
with the Home Assistant and Energy Cost Monitor versions, steps and expected/actual behavior. Use invented
examples; omit personal data, tokens, private logs, invoices and databases.
[Acceptance evidence](acceptance-2026-11-02.md) and [roadmap](../ROADMAP.md) define
the current limits. Historical technical notes are not the first-install guide.

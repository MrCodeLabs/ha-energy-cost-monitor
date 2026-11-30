# Billing periods and year boundary

30 November 2026. Development follow-up to 0.1.0.

## What the tests cover

- The synthetic study closes on 14 November, 14 December and 14 January in
  Europe/Ljubljana. On the December boundary it has two monthly reports.
  The net excise estimate requires a complete calendar billing period and is
  partial for the tested window between the 14th of two months.
- The test makes consistent copies of the meter and application SQLite stores,
  checks both with SQLite `integrity_check`, and reopens fresh instances from
  the copies. The study generates the third monthly report and final report
  once. The existing December snapshot is identical after restore.
- With the synthetic supply prices continuing through January, supply coverage
  remains 100%. Regional validity ends on 1 January in this fixture. The
  January and final reports have a known subtotal and an unknown full regional
  total, with an explicit missing-rate reason in the frozen evidence.
  CSV retains the energy and supply interval rows.
- The browser run uses the real card with a synthetic API. It checks month
  selection, a 25-hour calendar day, a failed report-list request and layout
  at desktop and mobile widths. Full HAOS restore and a first-time user's
  installation on their own instance are open.

[Desktop preview using invented data](images/billing-overview.png) ·
[Mobile preview using invented data](images/billing-mobile.png)

The period selector uses the Home Assistant time zone and the last closed
quarter-hour. Custom ranges have an inclusive last day and a limit of 31
calendar days. With very frequent sampling, the existing per-request limit on
samples can require a shorter range.

## Independent setup and restore rehearsal

Give the participant the [English](getting-started.md) or
[Slovenian](getting-started.sl.md) guide and a disposable HA instance with
synthetic cumulative import and export sensors. Ask them to install by
repository URL, select the sensors and their units, and create two dated
offers with different prices. Have them compare the same intervals and save
and download a report on a phone. Record where they needed help, their HA
version and the expected and displayed totals. Use complete readings and
invented amounts from the [worked example](getting-started.sl.md#4-nastavitev-funkcij).

For the full restore rehearsal, use a test HAOS backup containing its
configuration and both stores. Restore into a clean instance, compare the
profile, report IDs and interval data with the pre-backup snapshot, then
advance a synthetic counter and verify that the next sample is collected.

## Next accounting changes

Prepare a dated 2027 regional configuration from the adopted calendar,
methodology and published tariff table. Compare synthetic line items and
totals for complete calendar months, the 2026/2027 boundary and incomplete
import/export coverage. Keep the known subtotal and missing-rate reason visible
until the selected period is covered by verified settings.
[Agencija za energijo](https://www.agen-rs.si/web/portal/gospodinjski/elektrika/cena-elektricne-energije/tarifne-postavke-omreznine) ·
[Official methodology](https://pisrs.si/pregledPredpisa?id=AKT_1266&tab=analiticni)

For a meter replacement, preview the old and new source, unit, last trusted
sample and switch time. Start a new counter baseline at the switch and keep
the old intervals and frozen reports. Exercise restart before and after the
switch, gaps, resets and duplicate submissions before exposing the action in
the source settings.

## Marketplace catalog

The GitHub repository has a description, topics, enabled Issues and a full
`0.1.0` release. The repository has yet to join the default catalog.
The workflow requests HACS validation with all checks enabled. The packaged
icon is at `custom_components/energy_cost_monitor/brand/icon.png`, which
matches the current HACS Brands validator's local asset path. The validator
runs in a Linux Docker action. Before submitting to the catalog, run GitHub CI
for this revision and attach the successful HACS and hassfest runs and a link
to the published release. [Official catalog process](https://contributors.home-assistant.io/marketplace/guides/catalog/) ·
[HACS Brands validator](https://github.com/hacs/integration/blob/79c9f2a436a03dc38e5ed91defa1b8421bacd396/custom_components/hacs/validate/brands.py)

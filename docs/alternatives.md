# Existing solutions and project rationale

## Saved report downloads, 15 December 2026

[Dynamic Energy Cost](https://github.com/martinarva/dynamic_energy_cost) and
[Powercalc](https://docs.powercalc.nl/sensor-types/cost-sensor/) provide cost
sensors. The related [reserve frontend](https://github.com/martinarva/MFFR-Profit-Tracker)
and [Powercalc library](https://github.com/bramstroker/powercalc-library-ui)
serve reserve analytics and device profiles. This fix concerns downloads of
Energy Cost Monitor's own frozen reports. The existing renderer and Home
Assistant executor handle the saved data and all three output formats.
Energy Cost Monitor also coordinates concurrent exports with its own backup
hook. Reading and encoding each report under one application lock lets that
hook wait for the export and limits the number of decoded reports in memory.
[HACS review](https://github.com/hacs/default/pull/15623) ·
[Home Assistant documentation](https://developers.home-assistant.io/docs/asyncio_blocking_operations/)

## Monthly invoice comparison, 5 December 2026

[Dynamic Energy Cost](https://github.com/martinarva/dynamic_energy_cost) and
[Powercalc](https://docs.powercalc.nl/sensor-types/cost-sensor/) maintain
running cost sensors and publish updates
([Dynamic Energy Cost releases](https://github.com/martinarva/dynamic_energy_cost/releases),
[Powercalc releases](https://github.com/bramstroker/homeassistant-powercalc/releases)).
Their pricing discussions concern
[import/export sensor pricing](https://github.com/martinarva/dynamic_energy_cost/issues/243)
and [Powercalc price configuration](https://github.com/bramstroker/homeassistant-powercalc/pull/4262).
The related [reserve-revenue frontend](https://github.com/martinarva/MFFR-Profit-Tracker)
tracks reserve revenue, and the [Powercalc library UI](https://github.com/bramstroker/powercalc-library-ui)
browses device profiles. An invoice comparison needs the same month, measured
energy, individual Slovenian estimate components, user-entered invoice amounts
and the exact profile version in one saved record. This uses Energy Cost
Monitor's existing ledger and frozen reports.

## Slovenian network estimates for 2027, 4 December 2026

[Dynamic Energy Cost](https://github.com/martinarva/dynamic_energy_cost)
and [Powercalc cost sensors](https://docs.powercalc.nl/sensor-types/cost-sensor/)
provide cost sensors. The reviewed [Dynamic Energy Cost import/export request](https://github.com/martinarva/dynamic_energy_cost/issues/243)
and [Powercalc price work](https://github.com/bramstroker/homeassistant-powercalc/pull/4262)
concern sensor pricing. Their related [reserve-revenue frontend](https://github.com/martinarva/MFFR-Profit-Tracker)
and [device library](https://github.com/bramstroker/powercalc-library-ui) serve
different workflows. Energy Cost Monitor needs effective-dated Slovenian
network estimates within its versioned profiles and frozen study reports.
The calendar and preset derive from official public tariff data.
[Methodology](https://pisrs.si/api/datoteke/integracije/365395799#page=8) ·
[2027 tariff table](https://www.uro.si/documents/d/guest/tp_od_1_1_2027_do_31_12_2027)

## Billing periods and missing inputs, 30 November 2026

The [Home Assistant Energy date selector](https://www.home-assistant.io/dashboards/energy/)
already handles calendar ranges. Dynamic Energy Cost and Powercalc provide
cost sensors and exchange ideas about [import and export prices](https://github.com/martinarva/dynamic_energy_cost/issues/243)
and [price modifiers](https://github.com/bramstroker/homeassistant-powercalc/pull/4262).
The [Dynamic Energy Cost sensor](https://github.com/martinarva/dynamic_energy_cost/blob/main/custom_components/dynamic_energy_cost/sensor.py)
and [Powercalc cost sensor](https://github.com/bramstroker/homeassistant-powercalc/blob/master/custom_components/powercalc/sensors/cost.py)
remain useful for that scope. [MFFR Profit Tracker](https://github.com/martinarva/MFFR-Profit-Tracker)
and [Powercalc Library UI](https://github.com/bramstroker/powercalc-library-ui)
serve reserve-revenue and device-library workflows. The repositories and their
documentation are publicly available. GitHub web views may be cached.

Energy Cost Monitor needs the same selected range in its own offer comparison,
charging and frozen-report workflow, with reasons from its existing interval
and regional calculations. The implementation uses its own frontend and API.

## Recovery of interrupted SQLite writes

The [Dynamic Energy Cost sensor](https://github.com/martinarva/dynamic_energy_cost/blob/main/custom_components/dynamic_energy_cost/sensor.py)
and [Powercalc cost sensors](https://docs.powercalc.nl/sensor-types/cost-sensor/)
remain relevant for Home Assistant cost sensors. Their companion frontends
serve balancing-reserve analytics and device profiles, as reviewed below.
The observed failure is in the two SQLite stores owned by Energy Cost Monitor.
Startup lets SQLite replay those stores' [hot journals](https://sqlite.org/lockingv3.html#dealing_with_hot_journals)
and then runs the existing ledger and application validation.

## Guided price editing and dashboard navigation

Home Assistant configures energy sources and price sensors in its Energy
settings. Dynamic Energy Cost and Powercalc cover sensor calculation, including
their existing price configuration flows. The MFFR Profit Tracker and Powercalc
Library UI address balancing-reserve revenue and device profiles. See their
[configuration source](https://github.com/martinarva/dynamic_energy_cost/blob/main/custom_components/dynamic_energy_cost/config_flow.py),
[import/export discussion](https://github.com/martinarva/dynamic_energy_cost/issues/243),
[current cost sensor documentation](https://docs.powercalc.nl/sensor-types/cost-sensor/),
[MFFR frontend](https://github.com/martinarva/MFFR-Profit-Tracker) and
[Powercalc Library UI](https://github.com/bramstroker/powercalc-library-ui).

The panel has a separate need to guide users through effective-dated contract
offers, retain imported rates and show their labels consistently with existing
report snapshots. This work extends the existing authenticated profile and
report flow. The form and navigation use the project's own frontend.

## Cost overview redesign — 15 November 2026

[Home Assistant Energy cards](https://www.home-assistant.io/dashboards/energy/)
already cover energy balances, charts and date selection. Dynamic Energy Cost
and Powercalc remain sensor integrations. The review checked their current
[cost sensor implementation](https://github.com/martinarva/dynamic_energy_cost/blob/main/custom_components/dynamic_energy_cost/sensor.py),
[Powercalc cost implementation](https://github.com/bramstroker/homeassistant-powercalc/blob/master/custom_components/powercalc/sensors/cost.py),
[import/export issue](https://github.com/martinarva/dynamic_energy_cost/issues/243)
and [standalone cost flow PR](https://github.com/bramstroker/homeassistant-powercalc/pull/4265),
along with the separate [MFFR frontend](https://github.com/martinarva/MFFR-Profit-Tracker)
and [Powercalc library viewer](https://github.com/bramstroker/powercalc-library-ui).
Both primary repositories are listed as non-archived. The separate frontends
focus on balancing-reserve revenue and the Powercalc library, respectively.

The design change exposes this project's existing common-interval tariff
comparison and separate regional estimate on the same panel. It uses the
existing API and measurements, with no upstream code or UI dependency.

## Marketplace presentation — 12 November 2026

The [TNB Calculator README](https://github.com/salihinsaealal/home-assistant-tnb-calculator/blob/master/README.md)
is the reference for placing the logo above the title and grouping the badges.
Energy Cost Monitor uses its own icon, beta version and maintainer
support links. Its packaged brand assets follow the [Marketplace integration guide](https://contributors.home-assistant.io/marketplace/guides/integrations/#brand-images).

## Guided reconfiguration follow-up — 28 October 2026

The same-day repository, issue/PR and separate frontend review below remains the
baseline. Re-read Dynamic Energy Cost and Powercalc config-flow implementations
and official [HA reconfiguration guidance](https://contributors.home-assistant.io/core/integrations/reauth-reconfigure/).
The gap is editing this project's source mapping while preserving its immutable
ledger identity and existing entry lifecycle, not a generic cost-sensor feature.
No upstream implementation was copied. Browser/mobile verification and versioned
source migrations remain separate gates.

## Guided setup follow-up — 28 October 2026

Reopened Dynamic Energy Cost and Powercalc repository/docs, config-flow source,
issue/PR pages and the separate MFFR Profit Tracker frontend before this change.
These remain relevant maintained alternatives for cost sensors and balancing-reserve
reporting. Web issue/PR views have differing cache dates, so no fresh queue counts
are asserted. The concrete gap is a guided entity/unit/capability mapping into this
project's existing ledger, without required JSON. Existing sensor cost work still
belongs upstream; this flow imports no upstream code or frontend.
Reviewed the official [HA flow steps](https://contributors.home-assistant.io/core/integrations/flow-steps/)
and upstream [Dynamic Energy Cost config flow](https://github.com/martinarva/dynamic_energy_cost/blob/main/custom_components/dynamic_energy_cost/config_flow.py)
and [Powercalc config flow](https://github.com/bramstroker/homeassistant-powercalc/blob/master/custom_components/powercalc/config_flow.py).

## Legacy conversion follow-up — 26 October 2026

Reopened the Dynamic Energy Cost and Powercalc repositories, READMEs, sensor/cost
source, issue and PR lists, and the same author's MFFR Profit Tracker frontend.
Both cost integrations remain maintained sensor-oriented alternatives; the MFFR
frontend serves balancing-reserve reporting. Issue/PR web views may be cached, so
this is not proof of their live queue state. The 25 October review below remains
the detailed comparison baseline. The specific gap here is compatibility with
this project's owner-authorized legacy database/profile/report format and paired
recovery, not a new generic cost sensor. No upstream code is copied.

Sources: [Dynamic Energy Cost](https://github.com/martinarva/dynamic_energy_cost),
[Powercalc cost source](https://github.com/bramstroker/homeassistant-powercalc/blob/master/custom_components/powercalc/sensors/cost.py),
[MFFR frontend](https://github.com/martinarva/MFFR-Profit-Tracker).

Review date: 18 October 2026. This is a scoped comparison, not an exhaustive survey or a claim that no other solution exists. No third-party code has been copied into this repository.

## Dynamic Energy Cost

[Repository](https://github.com/martinarva/dynamic_energy_cost) · [sensor implementation](https://github.com/martinarva/dynamic_energy_cost/blob/main/custom_components/dynamic_energy_cost/sensor.py)

The reviewed manifest reports 1.2.4. GitHub metadata reports a non-archived MIT-licensed project. It supports cost sensors from price and energy/power inputs, configurable intervals, unit conversion and a manual-reset use case. Its README explicitly scopes full contract/billing logic, fixed charges, export deductions and alternative-contract comparisons outside the integration.

Relevant discussions include [separate import/export prices #243](https://github.com/martinarva/dynamic_energy_cost/issues/243), [session entity #235](https://github.com/martinarva/dynamic_energy_cost/issues/235), [network costs #223](https://github.com/martinarva/dynamic_energy_cost/issues/223), and [negative prices/energy delivery PR #31](https://github.com/martinarva/dynamic_energy_cost/pull/31). Their presence is not evidence that a feature is missing today; re-check current code and the discussion before implementing overlapping work. A search of the author's public repositories found no clearly dedicated companion cost dashboard; this is a limited search, not proof of absence.

Decision: use or contribute here for basic cost-sensor behavior. The proposed Energy Cost Monitor scope is broader contract comparison, quality evidence and report snapshots. Do not describe negative prices or interval sensors as novel features of this project.

## Powercalc

[Repository](https://github.com/bramstroker/homeassistant-powercalc) · [cost documentation](https://docs.powercalc.nl/sensor-types/cost-sensor/) · [cost implementation](https://github.com/bramstroker/homeassistant-powercalc/blob/master/custom_components/powercalc/sensors/cost.py)

GitHub metadata reports a non-archived MIT-licensed project. Cost sensors can use an existing energy sensor with fixed or sensor-based prices. The reviewed code includes unit conversion and price modifiers. This is a relevant existing solution for appliance and energy cost tracking.

The follow-up review on 18 October 2026 covered cost-related issues and PRs, including merged [price modifiers #4262](https://github.com/bramstroker/homeassistant-powercalc/pull/4262), [standalone cost flow #4265](https://github.com/bramstroker/homeassistant-powercalc/pull/4265) and [energy-unit conversion #4269](https://github.com/bramstroker/homeassistant-powercalc/pull/4269). These are existing capabilities, not gaps for this project. [Price-selector issue #4422](https://github.com/bramstroker/homeassistant-powercalc/issues/4422) is closed as completed; [PV/battery mixed-price request #4298](https://github.com/bramstroker/homeassistant-powercalc/issues/4298) is closed as not planned. Neither status alone proves present behavior. The discussion in [collaboration #2904](https://github.com/bramstroker/homeassistant-powercalc/issues/2904) now links Powercalc's own cost support, so the original request is not evidence of a missing basic cost sensor.

The author's [Powercalc Library Viewer](https://github.com/bramstroker/powercalc-library-ui) is a profile-library and analytics site. [Powercalc Measure](https://github.com/bramstroker/powercalc-measure-app) provides a UI for measuring device power profiles. Their READMEs do not describe the proposed contract-comparison/report-snapshot workflow.

## Follow-up evidence and implementation decision — 18 October 2026

GitHub repository metadata reports both primary projects as non-archived. Default-branch heads observed through the API were Dynamic Energy Cost [`53e2890`](https://github.com/martinarva/dynamic_energy_cost/commit/53e28904002960fe2f73c70b33dc58ac3cfed292) (6 September 2026) and Powercalc [`f9c6bbf`](https://github.com/bramstroker/homeassistant-powercalc/commit/f9c6bbf97ec20754591ed48b4d469964f0ede967) (18 October 2026). Activity and archive status do not guarantee future maintenance or compatibility.

Re-read Dynamic Energy Cost's README, manifest (1.2.4), config flow and sensor code, and Powercalc's cost documentation and `sensors/cost.py` (blob `acc80c44486e56e0f07c214ce8814349c390e16d`). Dynamic Energy Cost already validates consumption-source selection and converts units. Its README explicitly leaves full billing and alternative-contract comparisons outside its scope. Powercalc already accepts existing energy meters and dynamic or fixed prices. No code from either project is imported.

The scoped issue/PR search included current import/export discussion [#243](https://github.com/martinarva/dynamic_energy_cost/issues/243), calibration report [#246](https://github.com/martinarva/dynamic_energy_cost/issues/246), reset PR [#132](https://github.com/martinarva/dynamic_energy_cost/pull/132) and configuration PR [#194](https://github.com/martinarva/dynamic_energy_cost/pull/194). Reports and historical patches are inputs to review, not claims of an unresolved defect in the current source.

Searching the authors' public repository names/descriptions also found [MFFR Profit Tracker](https://github.com/martinarva/MFFR-Profit-Tracker): its README describes a React frontend and backend for balancing-reserve battery revenue, rather than a companion contract-cost dashboard. This qualifies the earlier limited frontend search. Searches covered `user:martinarva` and `user:bramstroker fork:false`, plus the linked frontend READMEs; they are not an exhaustive audit of every repository or frontend file.

Decision: proceed with a small, HA-independent source-configuration boundary for this project's planned quality-aware accounting and frozen scenario reports. Its concrete need is to describe independent meters, optional solar/battery/EV/heat-pump capabilities, freshness and plausibility thresholds without household defaults. Basic unit conversion and cost-sensor improvements still belong upstream where applicable. This step does not implement billing, a HA adapter or a card, and does not claim that the complete planned workflow is already available.

## Decision for this repository

### HA adapter follow-up — 23 October 2026

Refreshed the primary repositories, Dynamic Energy Cost's README and integration
setup/reload implementation, Powercalc's cost documentation and `sensors/cost.py`,
the import/export request [#243](https://github.com/martinarva/dynamic_energy_cost/issues/243)
(open), and the standalone cost flow [PR #4265](https://github.com/bramstroker/homeassistant-powercalc/pull/4265)
(merged). Both repositories remain non-archived. Observed default heads were
Dynamic Energy Cost [`53e2890`](https://github.com/martinarva/dynamic_energy_cost/commit/53e28904002960fe2f73c70b33dc58ac3cfed292)
and Powercalc [`d2d15cb`](https://github.com/bramstroker/homeassistant-powercalc/commit/d2d15cb9c5db285557369853ccf2ba7e669b67e6).
Re-read the related [MFFR Profit Tracker README](https://github.com/martinarva/MFFR-Profit-Tracker):
its React frontend remains described around balancing-reserve operation/revenue.
This refresh uses the earlier author/frontend survey and does not claim an
exhaustive new search of all projects.

Decision: retain upstream tools for ordinary energy-cost sensors. This adapter's
specific purpose is to feed the existing independent coverage ledger and detached
supply comparisons, preserve unknown intervals and storage identity, and manage
their single-writer lifecycle. Neither upstream implementation was copied. No
new dashboard is introduced. The distinction remains a development objective,
not a claim of complete billing or reporting support.

HA API review used [config-entry lifecycle documentation](https://developers.home-assistant.io/docs/config_entries_index/),
[options-flow documentation](https://developers.home-assistant.io/docs/config_entries_options_flow_handler/),
the [report timestamp announcement](https://developers.home-assistant.io/blog/2024/03/20/state_reported_timestamp/)
and [Core 2026.10.2 source](https://github.com/home-assistant/core/tree/2026.10.2).
The reviewed release uses `probatio` schemas. Report timestamps describe state
reports to HA, which cannot prove the physical measurement time of a cached or
rounded source. Actual HA execution and hassfest are still pending.

### Meter-accounting follow-up — 20 October 2026

Rechecked Dynamic Energy Cost's default head: it remains `53e28904002960fe2f73c70b33dc58ac3cfed292`. Re-read Powercalc's current cost accumulation, source-reset and missing-price handling (`sensors/cost.py`, blob `148d58d733862b821bdd74bec0d2782ef5744703`); its cost source has changed since the earlier review, while the reviewed basic-sensor boundary still applies. The [PV/battery request #4298](https://github.com/bramstroker/homeassistant-powercalc/issues/4298) remains closed, last updated 3 September 2026. The dated issue/PR/frontend review above remains the comparison baseline; no new frontend implementation is being proposed here.

The current extraction adds an independent ledger of cumulative energy, covered time and unallocated gaps. Collection does not depend on price availability. It does not duplicate a price-times-energy sensor, and does not yet implement the planned contract comparison. Basic cost-sensor changes should still go to the relevant upstream project.

### Supply-scenario follow-up — 20 October 2026

Using the same day's scoped upstream review above, the next local step implements detached, versioned supply-scenario comparison with explicit validity, monthly subscription allocation and comparisons on common covered intervals. This addresses the previously documented alternative-contract workflow. It adds no HA integration or frontend and imports no upstream implementation. Basic cost sensors remain an upstream use case; a full bill model and frozen reports remain unimplemented here.

Create a separate project home and document extraction of the existing privately developed accounting/reporting workflow. Do not fork or duplicate the basic cost-sensor implementations above. Code extraction will require another scoped comparison before integration/frontend changes.

The initial published baseline was documentation only. Current local development adds the source boundary and cumulative-meter ledger described above. The intended distinguishing combination remains versioned supply scenarios, import/export accounting, regional bill components, explicit coverage/uncertainty and frozen comparison reports. The first installable implementation must demonstrate that combination before advertising it as supported.

## HACS milestones

### History preservation follow-up — 23 October 2026

Default heads were rechecked: Dynamic Energy Cost remains `53e2890` and Powercalc
remains `d2d15cb9`. The same-day source/docs, issue/PR and related-frontend review
above remains the comparison baseline. Offline preservation of this project's
legacy records and its single-writer backup lifecycle are project-specific gaps;
no upstream implementation is imported. Backup hooks follow the
[official HA backup platform](https://developers.home-assistant.io/docs/core/platform/backup/).

Public GitHub hosting, custom-repository installation and default-catalog inclusion are separate milestones. Follow the current [general requirements](https://www.hacs.dev/docs/publish/start/), [integration requirements](https://www.hacs.dev/docs/publish/integration/) and [catalog process](https://www.hacs.dev/docs/publish/include/). No successful HACS/hassfest validation or catalog acceptance is claimed at project setup.

### Recovery verification follow-up — 23 October 2026

The same-day upstream source/docs, issue/PR and frontend comparison above remains the baseline. This offline-only change verifies preservation of this project's own legacy rows and mapped intervals; it does not add a cost sensor or frontend. No upstream code is imported. The official HA backup documentation was re-opened; the recovery ZIP does not replace HA backup/restore or claim full application rollback.

### Restore follow-up — 24 October 2026

Rechecked default source heads through GitHub: Dynamic Energy Cost remains `53e28904002960fe2f73c70b33dc58ac3cfed292`, Powercalc remains `d2d15cb9c5db285557369853ccf2ba7e669b67e6`. The previous source/docs and issue/PR/frontend review remains the scoped baseline, not a claim that no new issues exist. This offline restore step serves this project's own migration format; it adds no sensor or frontend and imports no upstream code.

Reconciliation follow-up, 24 October 2026: the same-day source-head check and existing source/docs, issue/PR/frontend comparison remain the scoped baseline. This change implements compatibility with the owner-authorized legacy format, not another general cost sensor. No upstream code or frontend is imported.


### Application/card follow-up — 25 October 2026

Rechecked public repositories, current source/docs and open issues before this
integration/frontend extension. Dynamic Energy Cost remains at `53e2890` (active);
recent issues #245–247 concern documentation, calibration and source attributes.
Powercalc is active at `948016c`; current `sensors/cost.py` still serves source
energy/cost accumulation and handles price units/surcharges. Recent #5064/#5065
are device-profile submissions. The previously reviewed PV/battery and standalone
cost requests remain part of the comparison, not newly verified capabilities.
Re-read the author's [MFFR Profit Tracker](https://github.com/martinarva/MFFR-Profit-Tracker)
README: its React UI concerns balancing-reserve profit, not this project's paired
ledger/profile snapshots and conservative EV-session coverage.

The concrete gap here is a UI/API over this project's existing independent ledger,
versioned alternative contracts, preserved missing coverage, source-price provenance
and immutable reports. This is a scoped comparison, not an exhaustive catalog
survey. Basic cost-sensor improvements still belong upstream. No upstream source
or frontend was copied. Reviewed official [HA custom-card documentation](https://developers.home-assistant.io/docs/frontend/custom-ui/custom-card/),
[REST view documentation](https://developers.home-assistant.io/docs/api/rest/),
Core 2026.10.2 authentication/HTTP APIs and the frontend authenticated fetch methods.
Price parsing follows the [Energy-Charts v2 OpenAPI schema](https://api.energy-charts.info/openapi.json);
its reference index is not asserted to equal a supplier billing index.


### HA scheduler correction — 26 October 2026

The 25 October upstream feature/source/frontend survey remains the scoped baseline.
This is a correction to our own scheduled callback, not a new integration/UI feature.
Reviewed [Core 2026.10.2 HassJob dispatch](https://github.com/home-assistant/core/blob/2026.10.2/homeassistant/core.py):
plain synchronous targets run in the executor; `@callback` marks event-loop work.
The real scheduler regression is now exercised by the isolated HA lab.

### Configuration-only continuation — 28 October 2026

The same-day review of Dynamic Energy Cost, Powercalc and the author's separate
MFFR Profit Tracker remains the scoped comparison for the initial wizard and this
continuation. The gap is configuration and migration over this project's paired
ledger/application stores, observed EV modes and immutable study reports. No
upstream implementation was copied. Reviewed Core 2026.10.2 frontend/panel_custom
registration and the official [file upload implementation](https://github.com/home-assistant/core/blob/2026.10.2/homeassistant/components/file_upload/__init__.py).
Uploads use HA's authenticated file-upload facility and admin-only import endpoints.

### Browser acceptance correction — 2 November 2026

Rechecked the official Dynamic Energy Cost README and Powercalc cost-sensor
documentation linked above. Their price/energy sensor scope remains useful; this
change fixes stale save results and timer replacement of our own profile/study
forms over paired stores. It adds no alternative integration or copied frontend.
The earlier source/frontend survey remains the baseline for the existing features.

### English-first UI — 2 November 2026

Reviewed the official [custom-card contract](https://contributors.home-assistant.io/frontend/custom-ui/card/)
and Dynamic Energy Cost's current README, component tree and issue/PR pages.
Some GitHub web results are cached, so they are not proof of current PR status.
The earlier survey of that author's separate frontend remains the baseline.
This scoped change localizes ECM's existing forms; a price-sensor integration
cannot provide translations for ECM's own paired-store/profile/study controls.
No new integration or copied upstream UI is introduced. HA supplies the user
language; English is the source/fallback language and Slovenian remains available.

### Regional excise basis — 12 November 2026

Rechecked [Dynamic Energy Cost's README](https://github.com/martinarva/dynamic_energy_cost),
[sensor source](https://github.com/martinarva/dynamic_energy_cost/blob/main/custom_components/dynamic_energy_cost/sensor.py),
[releases](https://github.com/martinarva/dynamic_energy_cost/releases),
[issues](https://github.com/martinarva/dynamic_energy_cost/issues) and
[PRs](https://github.com/martinarva/dynamic_energy_cost/pulls). Its price-sensor
model tracks cumulative costs. The author's separate
[MFFR Profit Tracker](https://github.com/martinarva/MFFR-Profit-Tracker) addresses
battery reserve revenue. Neither reviewed workflow supplies period-level netting
for the dated excise component in this integration's regional estimate.
The configurable basis follows the import/export distinction in
[ZTro-1, Article 90(6)](https://pisrs.si/pregledPredpisa?id=ZAKO7128).

### Legacy study continuity — 12 November 2026

Rechecked [Dynamic Energy Cost](https://github.com/martinarva/dynamic_energy_cost),
its [sensor source](https://github.com/martinarva/dynamic_energy_cost/blob/main/custom_components/dynamic_energy_cost/sensor.py),
[issues](https://github.com/martinarva/dynamic_energy_cost/issues) and
[PRs](https://github.com/martinarva/dynamic_energy_cost/pulls), along with the
author's separate [MFFR Profit Tracker](https://github.com/martinarva/MFFR-Profit-Tracker).
Their cost sensors and reserve revenue reports do not handle this integration's
legacy SQLite format, study dates or archived reports. The continuation uses the
existing history importer and study scheduler.

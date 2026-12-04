# Slovenian network charge estimates for 2027

4 December 2026.

The 2027 calendar uses Europe/Ljubljana, statutory work-free days, and the
hourly block table effective from 1 January 2027. Estimates spanning New
Year's Day apply the rate period and calendar separately to each interval.
A missing year, rate or required measurement leaves the full estimate unknown.

Under **Settings → Billing and EV → Network charges, levies and VAT**, the
2027 preset adds combined transmission and distribution rates for group 0
with 15-minute metering. It creates separate periods for January–February,
March–October, and November–December. The special block 1 rates are included
in the applicable periods.

Verify the group and metering arrangement from the operator's documents.
Enter the operator's agreed block powers, applicable levies, excise and tax
settings before relying on the estimate. The preset leaves those inputs
unknown and its periods unconfirmed. Keep earlier periods in the profile.
For other groups, enter the applicable rates manually with the 2027 calendar.
The billing estimate does not calculate credit, payouts or the amount to pay.

Use the 2026 profile version before returning to 0.1.1 if the new active
profile includes `si_2027`. Keep both SQLite stores and their profile history.
Full-calendar data remains a requirement for monthly net excise and the
monthly excess-power estimate.

The regional checks cover all 24 hours for the four season/day combinations,
the January holiday and Easter Monday, the complete January charge for a
synthetic 15-minute load, the lower-season power blocks and a period spanning
31 December and 1 January.

[Official block methodology](https://pisrs.si/api/datoteke/integracije/365395799#page=8) ·
[2027 tariff act](https://pisrs.si/pregledNpb?idPredpisa=ANJP349&idPredpisaChng=ANJP349) ·
[Combined tariff table](https://www.uro.si/documents/d/guest/tp_od_1_1_2027_do_31_12_2027) ·
[Work-free days](https://podatki.gov.si/dataset/seznam-praznikov-in-dela-prostih-dni-v-republiki-sloveniji)

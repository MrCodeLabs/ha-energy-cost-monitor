<div align="center">

<img src="custom_components/energy_cost_monitor/brand/icon.png" alt="Energy Cost Monitor" width="160" />

# Energy Cost Monitor za Home Assistant

[![Marketplace: repozitorij po meri](https://img.shields.io/badge/Marketplace-Custom-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/#custom-repositories)
[![0.2.2](https://img.shields.io/badge/izdaja-0.2.2-007ec6.svg)](https://github.com/MrCodeLabs/ha-energy-cost-monitor/releases/tag/0.2.2)
[![Licenca MIT](https://img.shields.io/badge/license-MIT-97CA00.svg)](LICENSE)
[![Podpri prek Revoluta](https://img.shields.io/badge/Revolut-podpri-007ec6.svg?logo=revolut&logoColor=white)](https://revolut.me/alesvucina)
[![Podpri prek PayPala](https://img.shields.io/badge/PayPal-podpri-007ec6.svg?logo=paypal&logoColor=white)](https://paypal.me/AlesVucina)
[![Odpri Energy Cost Monitor v Home Assistantu](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=MrCodeLabs&repository=ha-energy-cost-monitor&category=integration)

</div>

Primerjaj dobavne ponudbe elektrike, spremljaj meritve in EV seje ter shrani
ponovljiva poročila iz obstoječih senzorjev Home Assistanta. Integracija podatke
bere in ne krmili naprav.

Dodaj Energy Cost Monitor kot repozitorij po meri v Home Assistant Marketplaceu.
V Home Assistantu 2026.10.2 uporabi HACS.

**[Začni tukaj: namestitev in uporabniški vodič](docs/getting-started.sl.md)** ·
[English](README.md)

## Kaj je novega v različici 0.2.2

- Pri več hkratnih prenosih se poročila pripravijo zaporedno, kar zmanjša porabo pomnilnika.
- Že začeta priprava poročila se dokonča tudi ob začetku varnostnega kopiranja Home Assistanta.
- Posodobi prek Marketplacea ali HACS in znova zaženi Home Assistant.

[Opombe izdaje](https://github.com/MrCodeLabs/ha-energy-cost-monitor/releases/tag/0.2.2) ·
[Dnevnik sprememb](CHANGELOG.md)

Različica 0.2.0 je dodala [mesečno primerjavo z računom](docs/getting-started.sl.md#mesečna-primerjava-z-računom).
Prejšnje izdaje so zbrane v [GitHub Releases](https://github.com/MrCodeLabs/ha-energy-cost-monitor/releases).

## Kaj lahko nastaviš

- Voden izbor senzorjev; sončna elektrarna, hranilnik, EV in TČ so izbirni.
- Samodejno skrbniško ploščo z obrazci za cene, profile in poročila.
- Obdobja cen prevzema/oddaje, naročnino in izbirne referenčne cene.
- EV izračun iz števca, opažene načine, regionalne postavke za Slovenijo 2026–2027
  ter uvajanje študije z mesečnimi in končnimi poročili.
- Voden uvoz podprte kopije SQLite starega Energy Cost Monitorja.

Za podprti postopek ni treba dopisovati kode ali urejati JSON/YAML. Plošča je
privzeto angleška; slovenski jezik uporabnika HA vključi slovenski prevod.
Drugi jeziki uporabljajo angleščino. Potreben je skrbniški račun. Podprt je en vnos integracije
na namestitev HA.

## Kaj je preverjeno in kaj še manjka

V ločenem HA 2026.11 so s sintetičnimi podatki preizkušeni čista namestitev,
nadgradnja bete, obnova SQLite in povratek. Prejšnji preizkusi HACS v HA
2026.10.2 so opisani v [zapisniku preverjanja](docs/acceptance-2026-11-02.md).
Za obstoječo namestitev upoštevaj
[navodila za nadgradnjo in obnovo](docs/getting-started.sl.md#7-posodobitve-kopije-in-odstranitev).

Regionalne ocene temeljijo na pravilih za Slovenijo v letih 2026 in 2027.
Primerjava z računom uporablja ročni vnos in je preverjena z izmišljenimi
podatki. Prenos dobroimetja, izplačila in celotna obnova HAOS ostajajo odprti.

## Zasebnost in pomoč

Nastavitve, meritve in poročila ostanejo v tvojem HA. Izbirni zajem Energy-Charts
pošlje območje/datum ponudniku, ki vidi tudi omrežni naslov odjemalca. Javni repo
vsebuje splošno kodo in izmišljene primere.

Pri [prijavi težave](https://github.com/MrCodeLabs/ha-energy-cost-monitor/issues)
navedi različici HA/HACS, nameščeni commit in anonimizirane korake. Ne prilagaj
žetonov, zasebnih dnevnikov, računov, identifikatorjev merilnih mest ali hišnih baz.

Razvojne podrobnosti: [načrt](ROADMAP.md), [zgodovina preverjanj](docs/validation-status.md),
[spremembe](CHANGELOG.md), [arhitektura](docs/architecture.md),
[razvoj](docs/development.md) in [izvor kode](docs/provenance.md).
Licenca: [MIT](LICENSE). Datirani starejši zapisi so razvojna zgodovina;
za prvo namestitev uporabi zgornji uporabniški vodič.

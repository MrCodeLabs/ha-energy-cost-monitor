# Vodič za nove uporabnike

Posodobljeno 15. 12. 2026 · [English](getting-started.md) · [Pregled projekta](../README.sl.md)

## 1. Pred namestitvijo

Potrebuješ skrbniški račun v Home Assistantu in obstoječe senzorje energije.
Home Assistant od 2026.11 vključuje Marketplace. V različici
2026.10.2 uporabi [HACS](https://www.hacs.dev/docs/use/).

Pripravi kumulativna števca hišne porabe in prevzema iz omrežja, njuni dejanski
enoti ter smiselne meje moči in svežine. Izbirne zmožnosti potrebujejo ustrezne
števce/signale. Moč v kW ni kumulativna energija v kWh. Začneš lahko samo z viri,
cene pa dodaš pozneje. Zasebno pripravi veljavnost pogodbe, cene prevzema/oddaje,
naročnino ter po potrebi dogovorjene moči in regionalne postavke.
Prazno pomeni neznano; ničla pomeni dejansko ničelno postavko.

Pred namestitvijo ali posodobitvijo naredi varnostno kopijo Home Assistanta.
Obstoječo namestitev iz Marketplacea ali HACS posodobi po običajnem postopku. Stari prototip
`energy_cost_monitor` preseli pred zamenjavo imenika komponente. Podprt je en
vnos integracije na namestitev HA.

## 2. Namestitev Energy Cost Monitorja

1. V **Nastavitve → Marketplace** izberi **Add from link**. Po potrebi poveži
   GitHub in dodaj `https://github.com/MrCodeLabs/ha-energy-cost-monitor` kot
   **Integration**.
2. Odpri **Energy Cost Monitor** in namesti [zadnjo stabilno izdajo](https://github.com/MrCodeLabs/ha-energy-cost-monitor/releases/latest). Sledi pozivu za ponovni zagon.
3. Izberi **Nastavitve → Naprave in storitve → Dodaj integracijo → Energy Cost Monitor**.

V HA 2026.10.2 dodaj isti naslov pod **HACS → Custom repositories**. Prenesi
zadnjo stabilno izdajo in znova zaženi HA.
[Navodila za Home Assistant Marketplace](https://www.home-assistant.io/integrations/marketplace/#custom-repositories)

## 3. Izbor virov in odpiranje plošče

Izberi **Voden izbor senzorjev**, označi samo zmožnosti, za katere imaš podatke,
in za vsak vir izberi entiteto, enoto, vrsto meritve, največjo starost poročila in
smiselno moč. Spremljevalni signali svežine so izbirni; uporabi jih le, če zanesljivo
potrjujejo svežino števca. Preglej preslikavo in shrani.

Pri minimalni postavitvi brez sončne elektrarne, hranilnika in oddaje lahko isti
števec pokriva hišo/prevzem z enakimi nastavitvami. Sicer potrebuješ ustrezna ločena
števca. Nedosegljiv senzor ne potrjuje pravilnosti izbrane enote.

Skrbnikom se samodejno prikaže stranska plošča **Energy Cost Monitor**.
Ročen vpis vira kartice ali YAML ni potreben. Plošča je privzeto angleška. Za spodnje slovenske oznake izberi slovenščino
v svojem uporabniškem profilu HA; drugi nepodprti jeziki uporabijo angleščino.
JSON in ročna kartica Lovelace ostajata izbirni napredni možnosti.

## 4. Nastavitev funkcij

| Zavihek | Postopek |
| --- | --- |
| **Cene** | Izberi **Dodaj ponudbo** ali odpri obstoječo. Vpiši prikazno ime in cene, izberi prvi in zadnji dan veljavnosti ter preveri in shrani vnos. Za več cenovnih obdobij ali druge enote uporabi **Napredni urejevalnik cen**. |
| **Nastavitve → Različice cenikov** | Preglej različice ali aktiviraj prejšnjo. Spremembe ustvarijo novo različico, zamrznjena poročila ohranijo stare predpostavke. Napredni urejevalnik JSON je izbiren. |
| **Nastavitve → Obračun in EV** | Po potrebi vključi izračun EV iz števca ter nastavi razmike, moč in tolerance. Pri regionalnih nastavitvah dodaj datume, blokovne tarife, dogovorjene moči, dajatve, DDV in režim presežne moči. Izberi **Shrani EV in obračun**. |
| **Poročila → Nastavitve študije** | Nastavi mesece in uvajanje. Časovni pas, pokritost in dnevno kontrolo najdeš v **Naprednih nastavitvah**. Izberi **Začni uvajanje študije**. Zahtevano dnevno referenco hiše izberi med viri integracije. |
| **Poročila** | Izberi obdobje prikaza in **Zamrzni prikazano obdobje**. Odpri/prenesi zamrznjeno poročilo HTML ali CSV. |

Časi cen potrebujejo odmik, npr. `2026-01-01T00:00:00+01:00`; konec obdobja je
izključen. Uporabi pravi odmik za izbrani datum. Regionalna obdobja vnašaš kot
datume. Priključna moč **ni** dogovorjena obračunska moč po blokih.

Pri samooskrbi pod **Osnova za trošarino** izberi **Neto prevzeta energija v
obračunskem obdobju**, če račun trošarino obračuna od razlike prevzema in oddaje.
Ocena potrebuje popolne meritve prevzema in oddaje za koledarski mesec, omejen
na datume veljavnosti postavk. Za obračun od celotnega prevzema izberi
**Prevzeta energija**.

Za izmišljeno vajo lahko vneseš prevzem `0.15` EUR/kWh in naročnino `2` EUR/mesec
brez DDV z izrecnimi datumi veljavnosti. Vir označi »Izmišljeni primer« in pusti
potrditev izključeno. To niso dejanske tarife ali priporočene hišne nastavitve;
pred razlago resničnih rezultatov jih zamenjaj.

Izbirna cena **Referenčni indeks Energy-Charts + pribitek** nadomesti vnesene cene
prevzema znotraj veljavnosti pogodbe. Območje in pribitek izbereš v obrazcu.
Ponudniku se pošljeta območje/datum, ne meritve ali profili; vidi omrežni naslov
odjemalca. Zajem in dopolnjevanje zgodovine sta postopna. Indeks ostaja referenca,
ne potrjena dobaviteljeva formula.

EV načini se opazujejo, ne krmilijo. Uvajanje študije se zaključi šele po uspešni
kontroli kakovosti; manjkajoča zahtevana dnevna referenca ga zadrži. V živo sta
preverjena uvajanje in ohranitev stanja, mesečna/končna poročila s simuliranim časom.
Regionalni model pokriva Slovenijo za leti **2026–2027**.
[Nastavitev omrežnine za 2027](slovenia-2027.md).
Dobroimetje, izplačila in končni
znesek za plačilo še niso dokončani. HTML ohrani regionalne dokaze; CSV trenutno
izvozi energijske/dobavne vrstice, ne enakovrednega celotnega regionalnega obračuna.

### Mesečna primerjava z računom

Odpri **Poročila → Primerjava z računom**. Izberi
zaključen koledarski mesec v Sloveniji, takrat veljavno različico cenika
in ponudbo z računa. Prepiši količine v kWh in primerljive zneske brez DDV v
evrih. DDV vnesi v namenski vrstici, dobropis za oddano energijo pa kot pozitiven
znesek, kadar ga prejmeš. Neznane postavke lahko pustiš prazne.

Izberi **Primerjaj račun**. Najprej preveri kWh, nato zneske. Razlika je znesek
z računa minus ocena. Pri delni oceni vidiš znani znesek in razloge za vrzeli.
Razliko lahko vidiš pri primerljivih postavkah, tudi pri označenih referenčnih
ocenah.

Izberi **Shrani primerjavo**, da se vrednosti, ponudba in različica cenika
shranijo v podatkovno zbirko integracije v Home Assistantu. Primerjavo lahko
znova odpreš pod **Shranjene primerjave z računi** ali jo preneseš kot HTML ali
CSV. Za ohranitev primerjav varnostno kopiraj aplikacijsko zbirko. Funkcija
primerja posamezne postavke za en koledarski mesec. Znesek za plačilo, uvoz
dokumentov, prenos dobroimetja in izplačila ostajajo zunaj tega postopka.

## 5. Izbirni uvoz stare zgodovine

Pri novi namestitvi to preskoči. **Nastavitve → Uvoz zgodovine** sprejme podprto kopijo SQLite
starega Energy Cost Monitorja, ne poljubne zbirke HA recorder ali CSV.
Uporabi konsistentno kopijo; datoteke ne kopiraj med aktivnim pisanjem vanjo.

1. Pripravi kopijo obeh trenutnih shramb ECM in konfiguracije HA.
2. V obrazcu izberi staro kopijo SQLite in preglej predogled.
3. Preslikaj vse zahtevane vloge, izberi profil in izključni končni datum primerjave
   starih cen. Izberi, ali naj se pretvorjeni profil aktivira.
4. Potrdi pregled in izberi **Uvozi preverjeno zgodovino**.
5. Preveri število uvoženih zapisov, oznako kopije, profile in arhivirana poročila.

Datoteka se naloži v tvoj HA. Izvirne vrstice se ohranijo; prekrivanje z novimi
meritvami, nepodprta ali že uvožena zgodovina se zavrne. Pred uvozom se kopirata obe
shrambi. Naloženi osnutek lahko nadaljuješ ali zavržeš brez spremembe izvirne
lokalne datoteke. Če predogled ponudi **Nadaljuj staro študijo z izvirnimi datumi
poročil**, izberi to možnost in aktiviraj pretvorjeni dobavni profil. Uvoz
ohrani urnik in obstoječa poročila ter zavrne prepis že nastavljene študije.
Preveri pokritost cen za prihodnja poročila in ločeno nastavi regionalne postavke.
To ni obnova celotnega HA.
[Tehnične omejitve uvoza](application-migration.md).

## 6. Preverjanje delovanja

- Preveri senzor kakovosti zajema in čas zadnjega vzorca na plošči.
- Počakaj na poročila števcev in zaključen četrturni interval. Začetne, zastarele
  ali nepopolne meritve lahko pravilno pokažejo **neznano**.
- Ponovno odpri nastavitve ter preveri aktivni profil, obdobja, enote in potrditve.
- Zamrzni testno poročilo in preveri njegovo ohranitev po testnem ponovnem zagonu.
- Loči znani del od celote; nobeden sam po sebi ni znesek dobaviteljevega računa.
  Nepreverjenih postavk ne potrjuj samo zato, da izgine opozorilo.

## 7. Posodobitve, kopije in odstranitev

[Postopek zamenjave števca z istim virom HA](meter-replacement.md#kratek-postopek)
opisuje prehod in preverjanje ohranjene zgodovine.

Pred posodobitvijo zapiši nameščeno različico in naredi konsistentno kopijo HA s konfiguracijo
ter **obema** zasebnima datotekama: `.storage/energy_cost_monitor.sqlite3` in
`.storage/energy_cost_monitor_application.sqlite3`. Pred kopiranjem datotek ustavi
integracijo/HA. Stari obnovitveni ZIP samo meritev ne vsebuje aplikacijske shrambe.
Izvozi tudi pomembna poročila; izvozi ne nadomestijo celotne kopije.

Posodobi prek Marketplacea ali HACS, ponovno zaženi HA in ponovi zgornje
preverjanje ohranjenih meritev, profilov in poročil.
Pri povratku ustavi zajem, ohrani trenutni shrambi z novimi meritvami in obnovi
združljivo kopijo kode, konfiguracije ter obeh shramb. Starejša koda morda ne bere
nove sheme. Zbirke ne briši zaradi obhoda te zaščite. Obnova celotnega HAOS s tem
laboratorijem še ni potrjena.

Za prenehanje uporabe onemogoči vnos med napravami in storitvami. Za odstranitev
najprej ohrani kopijo, odstrani vnos, nato paket prek Marketplacea ali HACS in ponovno zaženi HA.
Odstranitev vnosa ohrani zgodovino; odstranitev kode ni izbris podatkov ali selitev
nazaj v staro aplikacijo. Sprememba identitete virov po začetku zajema zahteva
selitev, ki je obrazec za ponovno nastavitev še ne omogoča.

## Težave in povratne informacije

| Težava | Kaj preveriti |
| --- | --- |
| Integracija/plošča manjka | Prenos prek Marketplacea ali HACS, ponovni zagon, dodajanje integracije, skrbniški račun in osvežitev brskalnika. |
| Neznani zneski | Svežina/enote senzorjev, zaključeni intervali, pokritost, datumi cen in manjkajoče/nepotrjene postavke. |
| Študija ostane v uvajanju | Pokritost in zahtevana dnevna referenca; čakanje je lahko pravilno. |
| Ponovna nastavitev/uvoz zavrnjena | Omejitve identitete in prekrivanja; ohrani podatke ter popravi preslikavo, ne briši zbirk. |
| Obrazec zavrnjen | Številke, enote, odmiki datumov, veljavnost in prekrivajoča se obdobja. |

V [prijavi težave](https://github.com/MrCodeLabs/ha-energy-cost-monitor/issues)
navedi različici Home Assistanta in Energy Cost Monitorja, korake ter pričakovani in dejanski rezultat.
Uporabi izmišljene primere; izpusti osebne podatke, žetone, zasebne dnevnike,
račune in zbirke. [Dokazi](acceptance-2026-11-02.md) in [načrt](../ROADMAP.md)
opredeljujejo omejitve. Starejši tehnični zapisi niso vodič za prvo namestitev.

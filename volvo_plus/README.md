# Volvo Plus för Home Assistant

En inbyggd-liknande Volvo-integration (som [den officiella](https://www.home-assistant.io/integrations/volvo)) byggd direkt mot Volvos developer-API:er (Connected Vehicle v2, Energy v2, Location v1), med förbättringar för pålitlighet, kontroll över API-budgeten och svenskt språk.

> **Obs:** Detta är en *custom integration* (`custom_components/volvo_plus`), inte ett add-on. Add-ons är separata containrar och kan inte skapa enheter och entiteter i Home Assistant på det här sättet, så en integration är rätt format för det som Volvo-integrationen gör. Den ligger under eget namn (`volvo_plus`) så den inte krockar med den officiella.
>
> **Status:** Skriven mot Volvos publika API-dokumentation och Home Assistants källkod, och logiken (API-klient, pollning, back-off) är enhetstestad mot en låtsas-server. Den är **inte testad mot en riktig bil eller ett riktigt Volvo-konto** ännu. Skicka diagnostik (Inställningar → Enheter → Volvo Plus → Ladda ner diagnostik) om något beter sig konstigt.

## Förbättringar jämfört med den officiella integrationen

| Område | Volvo Plus |
|---|---|
| **API-budget** | Egna uppdateringsintervall per datagrupp (Alternativ), med live-uppskattning av anrop/dygn mot Volvos gräns på 10 000. Inställningar som skulle överskrida budgeten nekas. |
| **Adaptiv uppdatering** | Motor/statistik/batteri/bränsle uppdateras tätare medan bilen körs eller laddas, annars lugnare. |
| **Tåligt vid fel** | En flaksig endpoint gör inte entiteter `unavailable`: senaste värden behålls i upp till 3 misslyckade omgångar. HTTP 429 (för många anrop) ger automatisk back-off 15 → 60 min och återgår när det fungerar. |
| **Anropsräknare** | Sensor *API-anrop idag* (sparas över omstarter) med gräns, kvar och fördelning per endpoint. |
| **Färskhet** | Varje entitet har attributet `reported_by_car` (bilens egen tidsstämpel) så du ser hur gammal datan är. |
| **Bilder** | Volvos bilder på just din bil som `image`-entiteter (exteriör, interiör). |
| **Samlade sensorer** | *Någon dörr öppen*, *Något fönster öppet*, *Däcktrycksproblem* (med attributet `active` som listar vilka). Plus *Laddare ansluten* och *Laddar* som riktiga binära sensorer. |
| **Alla kommandon** | Tjänsten `volvo_plus.execute_command` skickar vilket kommando bilen stödjer (`/commands`), även sådana som saknar knapp. |
| **Efter kommando** | Bilen läses av automatiskt några sekunder efter lås/knapptryck så att statusen stämmer. `DELIVERED` räknas som lyckat (bilen har tagit emot kommandot). |
| **Okända värden** | Om Volvo inför ett nytt statusvärde visas `unknown` + en loggvarning, i stället för att entiteten kraschar. |
| **Volvo ID-migrering** | Stöder både nya och gamla Volvo ID och visar en reparationsnotis om din API-applikation fortfarande är den gamla (slutar fungera **2027-01-31**). |
| **Språk** | Svenska och engelska. |
| **Diagnostik** | Nedladdningsbar diagnostik med känsliga fält (token, API-nyckel, VIN, position) maskade. |

Det som Volvos publika API **inte** erbjuder (och därför inte finns här heller): liveuppdateringar, faktiskt däcktryck i bar/kPa (bara status), luftrenare, schemalagd klimatisering, klimatiseringsstatus och start/stopp av laddning.

## Dashboard (sidebar: "Volvo")

Integrationen lägger till en panel i sidomenyn med instrumentvy (batteri- och räckviddsmätare, bilbild), kontrollknappar (lås, lås upp, blinka, tuta, värmare, motorstart m.fl.), bilens status uppifrån (dörrar, fönster, däck), kort för batteri/laddning, räckvidd, körning, service, däck, varningar, plats och anslutning, samt en sökbar lista med **all** data. Lås upp och motorstart kräver bekräftelse.

**Automation för värmare och bilstart:** välj *Timer* (t.ex. 20 min) eller *Klockslag* (t.ex. 06:45, valfritt upprepat dagligen/vardagar/helger). Schemat sparas i Home Assistant och körs även med dashboarden stängd och efter omstart. Missade engångsjobb (HA nere vid tidpunkten) körs inte i efterhand. Samma sak via tjänsterna `volvo_plus.schedule_action` / `cancel_schedule`; eventet `volvo_plus_schedule_fired` skickas när det körts (lyckat eller ej) så du kan t.ex. få en push.

**Servicevarning:** under *Konfigurera* anger du varna-gränser i dagar och km (standard 30 dagar / 1500 km). Binärsensorn *Service snart* slår till när något underskrids eller bilen själv varnar, skapar en notis och skickar eventet `volvo_plus_service_soon`.

> Panelen hittar entiteterna via deras `translation_key`. Om kort står tomma: öppna *All data* längst ned, den visar allt oavsett.

## Egna kort på vilken dashboard som helst

Modulen laddas automatiskt på alla dashboards, så du behöver inte lägga till någon resurs. Välj *Lägg till kort → Anpassat* eller skriv YAML:

```yaml
type: custom:volvo-plus-hero-card
```

Tillgängliga kort: `volvo-plus-hero-card` (instrument + nyckeltal), `-controls-card`, `-scheduler-card` (värmare + bilstart + aktiva jobb), `-heater-card`, `-car-start-card`, `-jobs-card`, `-status-card`, `-battery-card`, `-range-card`, `-driving-card`, `-service-card`, `-tyres-card`, `-warnings-card`, `-location-card`, `-connection-card`, `-history-card`, `-simple-card`, `-all-data-card`.

Valfria inställningar på alla kort:

```yaml
type: custom:volvo-plus-controls-card
controls: [lock, unlock, flash, heat_on, eng_on]   # lock, unlock, flash, honk, honk_flash, heat_on, heat_off, eng_on, eng_off, reduced, refresh
device_id: <enhets-id>     # om du har flera bilar
language: sv               # sv / en (annars följer HA)
accent: "#ff9f1c"          # egen accentfärg
compact: true              # tätare layout
```

Egen kombination: `type: custom:volvo-plus-card` med `sections: [pills, hero, controls, service]`.

## Notiser, "klar kl"-värme, historik och larm (v0.4)

**Push-notiser:** under *Konfigurera* fyller du i `Notistjänster`, t.ex. `notify.mobile_app_telefon` (flera med komma). Då skickas en notis när en schemalagd värmare/start körts (eller misslyckats), när service närmar sig och när bilen lämnats olåst eller öppen.

**Larm för olåst/öppen bil:** `Varna när bilen lämnats olåst eller öppen i (min)`, standard 20, 0 stänger av. Larmet skickas en gång per tillfälle, ignoreras när motorn går, och skickar eventet `volvo_plus_left_unsecured` med `reasons`.

**Klar kl:** i schemakorten finns fliken *Klar kl*. Ange när bilen ska vara varm (t.ex. 06:45) och hur många minuter före den ska starta (t.ex. 25), valfritt upprepat. Samma sak i tjänsten: `volvo_plus.schedule_action` med `at: "06:45"` och `lead_minutes: 25`. Programmet vet inte utomhustemperaturen, så förstarten är den tid du själv väljer.

**Automatisk förstart efter utetemperatur (v0.5):** under *Konfigurera* väljer du en `Utetemperatur`-entitet (sensor eller väder). I fliken *Klar kl* kryssar du i *Auto*. Strax innan (upp till 2 timmar före) läser integrationen temperaturen och startar värmaren eller bilen med lagom förstart: +10 °C = 10 min, +5 = 15, 0 = 20, −5 = 25, −10 = 30, −15 = 40, −20 = 50, kallare = 60 min. Saknas temperaturen används 25 min. Samma i tjänsten: `schedule_action` med `at`, `auto_lead: true`. Kortet visar vad den räknar med just nu (t.ex. "Ute −8 °C → ~30 min").

**Max-temperatur (v0.6):** under *Konfigurera* finns `Auto värmare: starta inte om det är varmare än (°C)` och samma för *Auto bilstart*. Är det varmare ute än gränsen när det är dags hoppas starten över (ett upprepat schema fortsätter nästa dag). Det skickas en notis och eventet `volvo_plus_schedule_fired` med `skipped: true`. Tomt fält = starta alltid. Gäller jobb med *Auto* ikryssat.

**Bilstart-kortet** har exakt samma flikar och Auto-läge som värmaren, men visas bara om bilen stöder motorstart (knappen *Starta bilen* finns). Rena elbilar har ofta bara förvärmning.

**Egen förstartstabell (v0.7):** under *Konfigurera* kan du själv sätta hur lång förstart du vill ha vid olika temperaturer, separat för värmare och bilstart. Skriv par av `temperatur:minuter`, t.ex. `-20:60, -10:40, 0:25, 10:15`. Regeln är "vid denna temperatur eller kallare": den kallaste gränsen som passar vinner, och är det varmare än alla gränser används den varmaste raden. Tillåtet är 1–120 minuter. Fältet visar standardtabellen (`-20:60, -15:50, -10:40, -5:30, 0:25, 5:20, 10:15, 15:10`) tills du ändrar den. Kombinera med max-temperaturen för att slippa starta när det är varmt. Tabellen gäller jobb med *Auto*, och kortet visar vad den ger just nu. Obs: den ersätter den äldre fasta tabellen (som var några minuter annorlunda).

**Historik:** `volvo-plus-history-card` ritar batteri, räckvidd, bränsle, förbrukning och mätarställning (24 h / 7 d / 30 d, peka för värden). Kräver att entiteterna sparas av recordern (standard). Valfritt: `metric: odometer`, `range_hours: 168`.

**Enkelt kort för surfplatta/TV:** `volvo-plus-simple-card` med stor bil, batteri, lås/lås upp, värmare på/av och blinka.

## Förberedelser hos Volvo (en gång)

1. Skapa ett konto på [developer.volvocars.com](https://developer.volvocars.com/) och gå till **API applications**.
2. Skapa en applikation (en per bil, eftersom gränsen på 10 000 anrop/dygn gäller per applikation). **Publicera** den och **bocka i alla scopes**.
3. Lägg till redirect-URI: `https://my.home-assistant.io/redirect/oauth`
4. Notera **Client ID**, **Client secret** och **VCC API key** (primär eller sekundär nyckel).

> Ny applikation har ett Client ID som börjar med `vid-dc-` (nya Volvo ID). Börjar det med `dc-` är det den gamla, som slutar fungera 2027-01-31.

## Installera

**HACS:** Lägg till detta repo som *Custom repository* (kategori *Integration*), installera *Volvo Plus*, starta om Home Assistant.

**Manuellt:** Kopiera mappen `custom_components/volvo_plus` till `config/custom_components/` och starta om.

## Ställa in

1. **Inställningar → Enheter och tjänster → Lägg till integration → Volvo Plus.**
2. Första gången: Home Assistant ber om *Applikationsuppgifter*. Ange Client ID och Client secret från Volvo.
3. Logga in hos Volvo (bocka i *Kom ihåg mig* om den finns), ange **VCC API key** och välj bil.
4. Justera pollning under **Konfigurera** på integrationen vid behov.

Volvos behörighet (grant) går ut efter en tid. Då startar Home Assistant en ny inloggning automatiskt (notis under *Enheter och tjänster*) och datan uppdateras inte förrän du loggat in igen.

## Standardintervall och anrop per dygn

| Grupp | Innehåll | Standard | Anrop/omgång |
|---|---|---|---|
| Snabb | Dörrar, lås, fönster | 1 min | 2 |
| Medel | Motorstatus, statistik, batteri/energi, bränsle | 2 min | upp till 4 |
| Långsam | Bromsar, motorvarningar, vägmätare, position | 15 min | 4 |
| Mycket långsam | Diagnostik, däck, varningar, tillgänglighet | 30 min | 4 |

Det ger som mest ca **6 300 anrop/dygn** (gränsen är 10 000). Positionen hämtas dessutom direkt när bilen låses eller motorn stängs av.

## Tjänster

```yaml
# Skicka valfritt kommando (måste stödjas av bilen)
action: volvo_plus.execute_command
data:
  entry: <config entry>
  command: climatization-start

# Läs allt från bilen nu (~12 anrop)
action: volvo_plus.refresh
data:
  entry: <config entry>
```

Knappar finns för klimatisering, motorstart/-stopp (körs 15 min), blinka, tuta, tuta+blinka och lås med reducerat larm, men bara för kommandon din bil faktiskt stödjer.

> **Varning:** *Tuta/blinka* har tidigare orsakat urladdat 12 V-batteri hos vissa. Använd sparsamt.

## English summary

Volvo Plus is a custom integration (not an add-on) for Volvo cars, modelled on Home Assistant's official Volvo integration but with configurable polling and a daily request budget, adaptive polling while driving/charging, stale-value grace and 429 back-off, an API request counter, vehicle images, aggregate "any door/window open" sensors, a generic `execute_command` service, Volvo ID (new + legacy) support and Swedish/English translations. Setup: create and publish an API application on the Volvo developer portal with all scopes and the redirect URI `https://my.home-assistant.io/redirect/oauth`, add the client ID/secret under Application credentials, then add the integration and enter the VCC API key. Not yet tested against a real Volvo account.

## Utveckling

```
python -m unittest discover -s tests -v   # kräver bara aiohttp
```

Testerna täcker API-klienten (mot en låtsas-Volvo-server), anropsbudgeten och pollningslogiken. Själva Home Assistant-entiteterna och konfigurationsflödet är inte enhetstestade.

Inspirerad av Home Assistants officiella Volvo-integration (Apache-2.0).

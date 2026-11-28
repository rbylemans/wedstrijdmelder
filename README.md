# Wedstrijdmelder

Stuurt een pushmelding naar de telefoon zodra er iets verandert aan de wedstrijden van onze ploegen (U12A en U12B): datum, uur, locatie, status, nieuwe of verwijderde wedstrijden.

**Waarom?** De wedstrijden komen via RBFA automatisch in Twizzit, maar de locatie wordt daar niet mee overgenomen. Wijzigingen merken we dus niet op. Dit project vult dat gat.

## Hoe werkt het?

1. GitHub Actions start het script `check_matches.py` twee keer per dag.
2. Het script leest de iCal-feed van elke ploeg (aangeboden door foot24.be, op basis van RBFA-gegevens).
3. Het vergelijkt de wedstrijden met de vorige keer (opgeslagen in `state.json`).
4. Bij een verschil stuurt het een melding via [ntfy](https://ntfy.sh) naar de gsm's van de geabonneerden.
5. De nieuwe toestand wordt opgeslagen in `state.json`.

De eerste run stuurt geen melding. Hij slaat alleen de huidige stand op als vergelijkingsbasis.

## Bestanden

| Bestand | Doel |
|---|---|
| `check_matches.py` | Het script dat de feeds ophaalt, vergelijkt en meldt. Geen externe bibliotheken nodig. |
| `.github/workflows/check.yml` | De planning: wanneer het script draait. |
| `state.json` | De laatst gekende stand van alle wedstrijden. Wordt automatisch bijgewerkt. |

## Installatie

### 1. ntfy op de gsm
- Installeer de gratis app **ntfy** (iOS of Android).
- Abonneer je op een zelfbedacht, moeilijk te raden topic, bijvoorbeeld `clubnaam-u12-xxxxxx`.
- Iedereen die dezelfde topicnaam kent, kan meelezen. Trainers kunnen zich op hetzelfde topic abonneren. Deel de naam niet openbaar.

### 2. GitHub-repository
- Maak een **private** repository en zet deze bestanden erin.
- Het workflowbestand moet op het pad `.github/workflows/check.yml` staan.

### 3. Secrets
Ga naar **Settings → Secrets and variables → Actions → New repository secret** en maak aan:

| Naam | Inhoud |
|---|---|
| `NTFY_TOPIC` | De topicnaam uit stap 1. |
| `FEEDS` | Eén feed per regel, in de vorm `Naam\|link` (zie hieronder). |

Voorbeeld voor `FEEDS`:

```
U12A|https://www.foot24.be/nl/ical/<club>/<ploeg-a>.ics?key=<jouw-key>
U12B|https://www.foot24.be/nl/ical/<club>/<ploeg-b>.ics?key=<jouw-key>
```

- Elke feed staat op een eigen regel, zonder lege regels ertussen.
- De iCal-link vind je op de foot24-pagina van de ploeg.
- De `key` in de link is persoonlijk. Zet de volledige links **nooit** in de code, in een issue of in dit bestand. Alleen in het secret.

### 4. Eerste keer starten
Ga naar het tabblad **Actions → Controleer wedstrijden → Run workflow**. Dit bewaart de beginstand. Vanaf dan werkt de planning vanzelf.

### 5. Controleer de locatie
Open `state.json` na de eerste run. Staat er bij de wedstrijden een `LOCATION` met een adres, dan werkt de locatiecontrole. Is die leeg, dan geeft de feed de locatie niet mee en krijg je alleen meldingen over datum, uur en status.

## Planning aanpassen

In `.github/workflows/check.yml`:

```yaml
- cron: "0 5,18 * * *"
```

Dit draait elke dag om 05:00 en 18:00 UTC. In Belgische tijd is dat:

| | Zomer | Winter |
|---|---|---|
| Ochtend | 7:00 | 6:00 |
| Avond | 20:00 | 19:00 |

Enkele andere voorbeelden:

| Gewenst | Cron-regel |
|---|---|
| elk uur | `17 * * * *` |
| elke 6 uur | `17 */6 * * *` |
| 1x per dag rond 8u (zomer) | `17 6 * * *` |

Goed om te weten:
- GitHub rekent in **UTC**.
- Geplande runs kunnen enkele minuten tot een kwartier te laat starten.
- Vaker dan elke 5 minuten kan niet, en is ook niet nodig.
- Je kan altijd handmatig controleren via **Actions → Run workflow**.

## Wat meldt het script?

Voor elke wedstrijd wordt vergeleken:
- datum en uur
- locatie
- status (bijvoorbeeld geannuleerd)

Daarnaast meldt het:
- **nieuwe** wedstrijden
- **verwijderde** wedstrijden

Een melding ziet er zo uit:

```
U12A: Mol - Geel - Locatie gewijzigd
  was: Sportcentrum Mol, Molenstraat 1
  nu:  Sportcentrum Mol, Veldstraat 5
```

## Problemen oplossen

| Probleem | Oplossing |
|---|---|
| Run toont een rode fout | Open de run in het tabblad Actions en lees het bericht. Meestal is de feed tijdelijk onbereikbaar of veranderd. GitHub stuurt hierover ook een mail. |
| "Geen wedstrijden gevonden" | De feed is leeg of het formaat is gewijzigd. Controleer de link in je browser. |
| Geen meldingen op de gsm | Controleer of de topicnaam in de app exact overeenkomt met het secret `NTFY_TOPIC`. |
| Geen runs meer | GitHub pauzeert geplande runs na lange inactiviteit in een repository. Zet ze opnieuw aan via het tabblad Actions. |

## Opmerkingen

- Dit project leest alleen de feed die foot24 aanbiedt. Vraag foot24 voor de zekerheid of controle een paar keer per dag is toegestaan.
- Gegevens komen uit RBFA via foot24 en kunnen dus later bijgewerkt worden dan op de RBFA-site zelf.

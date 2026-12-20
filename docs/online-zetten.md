# Loopseintje online zetten (eerste testversie)

Dit is het stappenplan om de aanmeldpagina en de mails echt te laten werken, zodat een vriend kan
testen. Het eigen domein (loopseintje.nl) is daarvoor nog niet nodig. Dat komt in deel C.

## Hoe het in elkaar zit

Zie het als twee kasten en een postbode:

```
Aanmeldpagina (GitHub Pages, openbaar)
   |  aanmelden / bevestigen / afmelden
   v
Scaleway: functie "api"  ----------------->  Adresboek (Scaleway SQL-database, afgesloten)
                                                   ^
Scaleway: functie "verzend", elk kwartier ---------+
   |  leest loopjes.json (openbaar, van GitHub Pages)
   |  kijkt vlak voor elke mail nog één keer op de site van de organisator
   v
Postbode: in de testfase Gmail, later Scaleway Transactional Email
```

- **De openbare kast (GitHub):** loopjes, datums, code, de aanmeldpagina. Nooit e-mailadressen.
- **De afgesloten kast (Scaleway):** e-mailadressen en wie welk loopje volgt.
- **De naam en adressen** staan alleen in `merk.yaml`. Andere naam of domein: daar aanpassen.

## A. Eerst even op je eigen Mac proberen (5 minuten, geen accounts)

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m loopjespost.lokaal
```

Open http://localhost:8000, kies een loopje en meld je aan. Er wordt niets echt verstuurd: elke mail
komt als bestand in de map `lokaal/mails/` (dubbelklikken opent hem in Mail). Klik op de link in de
bevestigingsmail, en je ziet hoe het werkt.

Een verzendronde nadoen op een ander moment (bijvoorbeeld oudjaarsavond, de avond voor de Posbankloop):

```
.venv/bin/python -m loopjespost.verzend --nu 2026-12-31T19:05
```

De map `lokaal/` komt nooit in git.

## B. Testfase met vrienden (zonder eigen domein)

In de testfase bezorgt Gmail de mails. Dat kan zonder domein, en voor een paar testers is het
betrouwbaar. Scaleway Transactional Email kan pas als loopseintje.nl er is (deel C).

### B1. Een apart Gmail-adres (10 minuten)

Maak een nieuw Gmail-adres, bijvoorbeeld `loopseintje@gmail.com` (of iets wat nog vrij is). Dan staat je eigen
adres nergens openbaar, en lezen antwoorden van testers niet tussen je eigen mail.

1. Zet tweestapsverificatie aan.
2. Maak een app-wachtwoord: https://myaccount.google.com/apppasswords, naam `loopseintje`. Je krijgt 16 letters.
   Bewaar ze in je wachtwoordmanager. **Niet in de chat en niet in een bestand in de map.**
3. Zet het adres in `merk.yaml` bij `afzender_email` en `contact_email`, en zet bij `maildienst`:
   `Gmail (Google), alleen tijdens de testfase met bekenden`.

### B2. Scaleway-account (15 minuten)

1. Maak een account op https://console.scaleway.com en zet tweestapsverificatie aan.
2. **Bestedingslimiet:** Billing > Budget alerts, bijvoorbeeld een seintje bij € 10.
3. **Verwerkersovereenkomst:** download hem in de console (Account > Contracts) en bewaar hem bij je administratie.

### B3. Het adresboek (5 minuten)

1. Console > **Serverless SQL Databases** > Create. Regio **Paris**, naam `loopseintje`. De rest laten staan.
2. Maak een sleutel voor het script: **IAM > Applications** > Create application `loopseintje-script`.
   Geef de application een policy die mag lezen en schrijven in Serverless SQL Databases
   (bijvoorbeeld **ServerlessSQLDatabaseReadWrite**; in deel C komt er een voor Transactional Email bij).
   Maak dan bij de application een **API key**.
3. Je hebt nu een *Application ID* en een *Secret key*. Met de knop **Connect** bij de database zie je het adres.
   Samen wordt dat de geheime regel `DATABASE_URL`:
   `postgres://<application-id>:<secret-key>@<adres-van-de-database>:5432/loopseintje?sslmode=require`

### B4. De twee functies (20 minuten)

1. Maak het codepakket: `.venv/bin/python deploy/bouw_zip.py`. Je krijgt `deploy/functie.zip`.
2. Console > **Serverless Functions** > Create namespace, regio Paris, naam `loopseintje`.
   Zet bij de namespace deze waarden (bij *Secrets* de geheime, bij *Environment variables* de rest):

   | Naam | Waarde | Geheim? |
   |---|---|---|
   | `DATABASE_URL` | de regel uit B3 | ja |
   | `POSTBODE` | `smtp` | nee |
   | `SMTP_USER` | het Gmail-adres uit B1 | nee |
   | `SMTP_PASSWORD` | de 16 letters uit B1 | ja |
   | `LOOPJES_URL` | `https://dirkridhub.github.io/loopjespost/loopjes.json` | nee |

3. Maak in de namespace functie **api**: runtime Python 3.12, handler `handler.api`, upload `functie.zip`,
   privacy **public**, geheugen 256 MB.
4. Maak functie **verzend**: runtime Python 3.12, handler `handler.verzend`, dezelfde zip, privacy **private**.
   Voeg bij *Triggers* een **CRON** toe met schema `*/15 * * * *` (elk kwartier).
5. Kopieer het adres van functie **api** (eindigt op `.functions.fnc.fr-par.scw.cloud`) naar `api_url` in
   `merk.yaml`, en zet het ook bij de namespace als `API_URL` (en `SITE_URL` = het adres uit B5).

Later code bijwerken: voeg in GitHub de secrets `SCW_SECRET_KEY`, `SCW_FUNCTIE_API` en `SCW_FUNCTIE_VERZEND`
toe (de ID's staan bij elke functie onder Settings) en start op het tabblad Actions **Functie online zetten**.

### B5. De aanmeldpagina (5 minuten)

1. Zet de nieuwe bestanden in de repository en push.
2. Repository > Settings > **Pages** > Source: **GitHub Actions**.
3. Op het tabblad Actions draait **Site bouwen**. Daarna staat de pagina op
   https://dirkridhub.github.io/loopjespost/.

### B6. Plausible (5 minuten)

Maak een account op https://plausible.io (betaald, met een gratis proefperiode), voeg de site toe en plak
het stukje code uit *Site settings > General > Site installation* in `merk.yaml` bij `plausible_snippet`.
Maak in Plausible een doel (*Goal*) van het type *Custom event* met de naam `Aanmelding`: dan zie je hoeveel
bezoekers zich aanmelden. E-mailadressen gaan nooit naar Plausible.

### B7. Testen met een vriend

Wachten op een echte opening duurt lang. Maak daarom een testloopje, `events/testloop.yaml`:

```yaml
id: testloop
naam: "Testloop (niet echt)"
plaats: Oosterbeek
provincie: Gelderland
website: https://dirkridhub.github.io/loopjespost/
inschrijving:
  opent_datum: 2027-01-08     # zet hier overmorgen neer
  opent_tijd: "20:00"
```

Omdat jij de datum zelf invult, slaat de laatste controle de site-check over (jouw woord telt). Wat de vriend
dan krijgt: meteen een bevestigingsmail, de dag ervoor om 19:00 de eerste mail, en op de dag zelf om 19:00
(een uur voor 20:00) de tweede. Laat hem ook afmelden en "Jouw loopjes" uitproberen.
Haal het testloopje daarna weer weg.

Hoe je ziet wat er gebeurt:
- Scaleway > functie **verzend** > *Logs*: per kwartier een regel met aantallen (nooit adressen).
- Mail "Mail tegengehouden" of "De loopjeslijst is niet bijgewerkt" in je Gmail: het script twijfelt en vraagt jou te kijken.
- `DATABASE_URL=... .venv/bin/python -m loopjespost.beheer`: aantal abonnees per loopje.
  Met `beheer verwijder iemand@voorbeeld.nl` verwijder je één adres (privacyverzoek).

## Zo staat het nu ingericht (20 december 2026)

Deel B en C zijn gedaan, met deze afwijkingen van de stappen hierboven:

- Functie **aanmelden** (in plaats van `api`, Scaleway wil minstens 4 letters), handler `handler.api`, openbaar.
  Adres: `https://loopseintjeu0hy7hlf-aanmelden.functions.fnc.fr-par.scw.cloud`.
- Functie **verzend**, handler `handler.verzend`, privé, CRON `*/15 * * * *`.
- Namen die met `SCW_` beginnen mogen niet bij een functie, dus de namespace gebruikt:

  | Naam | Waarde | Geheim? |
  |---|---|---|
  | `POSTBODE` | `scaleway` | nee |
  | `SCALEWAY_PROJECT_ID` | ID van project Loopseintje | nee |
  | `SCALEWAY_APPLICATION_ID` | ID van application `loopseintje-script` | nee |
  | `SCALEWAY_SECRET_KEY` | secret key van die application | ja |
  | `DB_HOST` / `DB_NAME` | adres van de database / `loopseintje` | nee |
  | `SITE_URL`, `API_URL`, `LOOPJES_URL`, `AFZENDER_EMAIL` | zie merk.yaml | nee |

  `DATABASE_URL` is niet meer nodig: de code bouwt hem uit `DB_HOST` en de sleutel.
- De verzendklok kijkt eerst in de lijst en maakt de database alleen wakker als er iets te versturen is
  (en om 03:00 voor het opruimen). Zo blijft de database bijna altijd in slaap en kost hij bijna niets.

## C. Later: eigen domein en Scaleway als postbode

1. Registreer loopseintje.nl en loopseintje.com.
2. Scaleway > **Transactional Email** > domein `post.loopseintje.nl` toevoegen, en de SPF-, DKIM- en DMARC-regels
   die Scaleway toont bij je registrar invullen (zie [advies-bezorging.md](advies-bezorging.md)).
3. Bij de namespace: `POSTBODE` = `scaleway`, en `SCW_SECRET_KEY` (geheim) en `SCW_PROJECT_ID` toevoegen.
   `SMTP_USER` en `SMTP_PASSWORD` mogen weg.
4. In `merk.yaml`: `afzender_email: seintje@post.loopseintje.nl`, een contactadres op het domein,
   `maildienst: Scaleway Transactional Email (Frankrijk)`, en `site_url: https://loopseintje.nl`.
5. GitHub Pages > Custom domain: `loopseintje.nl`. Pas `LOOPJES_URL` en `SITE_URL` bij de namespace aan.
6. Code opnieuw online zetten (B4, laatste alinea) en de site opnieuw bouwen.

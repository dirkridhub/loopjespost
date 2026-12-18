# Advies: waar houden we het adresboek bij?

Peildatum: 18 december 2026. Hoort bij [advies-mailinfrastructuur.md](advies-mailinfrastructuur.md),
[advies-bezorging.md](advies-bezorging.md) en het privacyadvies
([Privacy en AVG voor Loopseintje](https://claude.ai/artifact/YVcwFLjMqvUmnDJkFGXNhQ)).

## Kort advies

**Zet het adresboek ook bij Scaleway**, in hun kleine database die alleen kost als hij gebruikt
wordt (Serverless SQL Database). Het aanmelden, bevestigen, afmelden en het versturen van de mails
draaien daar ook. Dan staat alles met e-mailadressen bij één Europees bedrijf, met één
verwerkersovereenkomst en één rekening.

Naar schatting **€ 1 tot 5 per maand** bij 10.000 abonnees (zie "Kosten" voor hoe zeker dat is).

Tweede keus: **Supabase** met servers in Frankfurt. Makkelijker in te zien en tot 500 MB gratis,
maar het is een Amerikaans bedrijf.

## Wat moet het adresboek kunnen?

Het adresboek is meer dan een lijstje. Er zijn vier momenten waarop iets ermee gebeurt:

1. **Aanmelden**: iemand vult op de site een adres en loopjes in. Dat komt erin als "onbevestigd",
   en er gaat een bevestigingsmail uit.
2. **Bevestigen**: iemand klikt op de link in die mail. Nu is de aanmelding echt.
3. **Versturen**: elk kwartier kijkt een script welke seintjes aan de beurt zijn, verstuurt ze en
   noteert dat ze weg zijn (zodat niemand iets dubbel krijgt).
4. **Afmelden en opruimen**: één klik in de mail, kapotte adressen, en de bewaartermijnen uit het
   privacyadvies.

De eisen uit het privacyadvies:
- **Nooit in de GitHub-repository**, want die is openbaar.
- **In de EU**, bij een dienst **met verwerkersovereenkomst**.
- Geen adressen in logbestanden van GitHub Actions.

Daarom kan de huidige opzet (alles in GitHub, bestanden in plaats van een database) hier niet
gebruikt worden. Voor de loopjes zelf blijft dat wel zo: dat zijn openbare feiten.

## Het beeld

Zie het als twee kasten:

- **De openbare kast (GitHub)**: de loopjes, hun datums en de code. Iedereen mag erin kijken.
- **De afgesloten kast (Scaleway)**: de e-mailadressen en wie welk loopje volgt. Alleen ons script
  heeft de sleutel.

Het verzendscript pakt uit de openbare kast "welke inschrijvingen openen morgen?" en uit de
afgesloten kast "wie wil daar een seintje van?". Er gaat nooit iets van de afgesloten kast naar
de openbare.

```
Website (GitHub Pages)
   |  aanmelden / bevestigen / afmelden
   v
Scaleway, klein script (Serverless Functions) ---> Adresboek (Serverless SQL Database)
                                                        ^
GitHub (monitor, openbare loopjesdata)                  |
   |  "deze inschrijvingen openen binnenkort"           |
   v                                                    |
Scaleway, verzendscript elk kwartier (Serverless Jobs) -+---> Scaleway Transactional Email ---> inbox
```

## De opties naast elkaar

| | Scaleway (alles bij één) | Supabase (EU-servers) | Nieuwsbriefdienst (Laposta, Brevo) |
|---|---|---|---|
| Bedrijf | Frans | Amerikaans, data in Frankfurt | Nederlands / Frans |
| Verwerkersovereenkomst | Dezelfde als voor de mail | Apart afsluiten | Apart afsluiten |
| Kosten bij 10.000 abonnees | ca. € 1 tot 5 per maand (schatting) | Gratis tot 500 MB, anders $ 25 per maand | Gratis tot een grens, dan € 15 tot 20 per maand |
| Past bij "per persoon eigen loopjes" | Ja, we bepalen zelf de opbouw | Ja | Matig, gemaakt voor één lijst |
| Lost het tijdprobleem op | Ja, met een eigen geplande taak | Deels | Nee |
| Zelf inzien | Via een klein beheerscript | Prettig dashboard, als een spreadsheet | Prettig dashboard |
| Nadeel | Meer bouwwerk voor mij, minder kijkplezier voor jou | Gratis versie pauzeert na een week zonder gebruik | Tweede systeem naast Scaleway |

**Waarom Scaleway wint:**
- **Eén plek voor alle persoonsgegevens.** De e-mailadressen gaan toch al naar Scaleway om te
  mailen. Een tweede bedrijf erbij betekent een tweede verwerkersovereenkomst, een extra regel
  in de privacyverklaring en een extra plek die kan lekken.
- **Het lost ook het tijdprobleem op.** GitHub Actions start nu zo'n 5 uur te laat. Scaleway heeft
  geplande taken (Serverless Jobs) die het verzendscript op een vaste tijd starten. Dan is de
  externe wekker uit het bezorgadvies niet meer nodig.
- **Betaal naar gebruik.** De database "slaapt" als niemand hem gebruikt, en dan betaal je alleen
  voor de opslag (ongeveer € 0,10 per maand). De kleine scripts vallen ruim binnen de gratis
  hoeveelheid die Scaleway elke maand geeft.

**Waarom niet Supabase?** Het is prettiger om in te kijken, maar het is een Amerikaans bedrijf, het
voegt een tweede verwerker toe, en de gratis versie gaat op pauze als hij een week weinig wordt
gebruikt. Wel een goede keus als je zelf graag in de lijst wilt bladeren.

**Waarom geen nieuwsbriefdienst als adresboek?** Die zijn gebouwd voor "één lijst, één brief".
Wij hebben per persoon een eigen lijstje loopjes en sturen losse seintjes. Dan zou je de lijst in
twee systemen bijhouden, en dat gaat vroeg of laat uit de pas lopen.

## Kosten

| Onderdeel | Gebruik bij 10.000 abonnees | Kosten |
|---|---|---|
| Database: opslag | Een paar MB (rekent vanaf 1 GB) | ca. € 0,10 per maand |
| Database: rekenkracht | Alleen als er iets gebeurt (aanmelding, verzendronde) | Schatting € 1 tot 5 per maand |
| Scripts (aanmelden, afmelden) | Ruim onder 1 miljoen verzoeken per maand | Gratis |
| Verzendscript elk kwartier | Kort per keer | Gratis |
| Mails (al gekozen) | ca. 110.000 per jaar | ca. € 2 per maand |

**Hoe zeker is de schatting voor de rekenkracht?** Niet heel zeker. Scaleway noemt op zijn
website geen exacte prijs per seconde, en het hangt af van hoe vaak de database wakker wordt. Ik
meet het in de testfase en zet er een bestedingslimiet op. Valt het tegen, dan kan het verzendscript
minder vaak kijken (bijvoorbeeld elk half uur), wat het meteen goedkoper maakt.

**Kleine kanttekening:** een slapende database heeft een paar seconden nodig om wakker te worden.
Voor iemand die zich aanmeldt betekent dat hooguit een paar seconden wachten na de klik op de knop.

## Wat jij straks zelf doet

1. Scaleway-account aanmaken (dat was al nodig voor de mail), met tweestapsverificatie.
2. Een bestedingslimiet instellen, bijvoorbeeld € 10 per maand.
3. De verwerkersovereenkomst downloaden en bewaren (zie het privacyadvies).
4. Een sleutel voor ons script aanmaken en die op de plek zetten die ik aangeef (niet in de chat).

De rest bouw ik: de database, de vier scripts, en een klein beheerscript waarmee je kunt zien
hoeveel abonnees er zijn en per loopje hoeveel mensen een seintje willen.

## Bronnen

- [Scaleway Serverless SQL Database](https://www.scaleway.com/en/serverless-sql-database/)
- [Scaleway Serverless SQL Database, veelgestelde vragen](https://www.scaleway.com/en/docs/serverless-sql-databases/faq/)
- [Scaleway Serverless prijzen (Functions en Jobs)](https://www.scaleway.com/en/pricing/serverless/)
- [Supabase prijzen](https://supabase.com/pricing)
- [Supabase, pauzeren van gratis projecten](https://supabase.com/docs/guides/platform/free-project-pausing)

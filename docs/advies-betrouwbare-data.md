# Advies: betrouwbare inschrijfdata

De belofte van Loopseintje is simpel: twee mails per loopje, en die kloppen. Eén verkeerde datum kost meer vertrouwen dan tien goede opleveren. Zie het als een wekker: een wekker die één keer niet afgaat, vertrouw je daarna niet meer. Dit advies gaat over hoe we zorgen dat de wekker altijd op de goede tijd staat.

## Wat er al goed staat

De monitor van het prototype doet al veel goed. Dat houden we:

- **Nooit gokken.** Geen bron of twijfel, dan is de waarde "onbekend" en krijg jij een taakje (issue).
- **Bewijs bij elke datum.** De AI moet een zin letterlijk van de site citeren, en dag en maand moeten in die zin staan.
- **Jouw correctie wint altijd.** Wat jij in een loopje-bestand invult, overschrijft de computer nooit.
- **Oude edities herkennen.** Ligt een datum in het verleden, dan gaat het om vorig jaar.

Dat dit werkt, zie je in de gevonden wijzigingen. Zo merkte de monitor op 30 oktober dat het Goffert Run Festival van 18 naar 17 april verschoof, en kwam de opening op 2 november 12:00 netjes binnen. En op 11 december vond hij de opening van de Posbankloop (1 januari 2027).

## Waar het nog mis kan gaan

Voor één wekelijkse mail aan jou is de huidige opzet genoeg. Voor twee mails per loopje aan echte lezers niet. Dit zijn de gaten:

1. **Eén controle per dag, en dan nog laat.** GitHub start de nachtelijke run zo'n 5 uur te laat (rond 10:30). Verschuift een datum 's middags, dan zien we dat pas een dag later. Voor de mail op de dag zelf is dat te laat.
2. **We kijken vaak alleen naar de homepage.** De echte stand (open, vol, wachtlijst) staat meestal op de inschrijfpagina, vaak bij een ander bedrijf zoals een kaartjessite.
3. **De openingstijd ontbreekt vaak.** Van de Posbankloop weten we de dag (1 januari), maar niet het uur. Opent die om 00:00, dan komt een mail om 08:00 te laat.
4. **Een loopje kan eerder vol zijn.** Door een voorinschrijving voor leden of vorige deelnemers, of omdat het in minuten uitverkoopt.
5. **Stilte valt niet op.** Gaat een site plat, verhuist hij, of wordt het domein iets heel anders (zoals bij de Groot Ginkelse Loop, nu een gokwebsite), dan vindt de monitor gewoon niets. Niets vinden lijkt dan op "niets veranderd".

## Advies 1: vaker kijken naarmate de opening dichterbij komt

Vergelijk het met het weerbericht: voor over drie weken kijk je één keer, voor morgen kijk je vaker. Zo ook hier:

| Tijd tot opening | Hoe vaak controleren |
|---|---|
| Meer dan 2 weken | 1 keer per dag (zoals nu) |
| 2 weken tot 2 dagen | 2 keer per dag |
| Laatste 2 dagen | Elke paar uur, en vlak voor elke mail |
| Eerste dag na opening | Elk uur (om te zien wanneer hij vol raakt) |

Dit kost weinig: de AI kijkt alleen als de pagina echt veranderd is. Bij 20 loopjes blijft het onder een paar euro per maand (nu: 9 cent in december).

Voor het tijdstip is GitHub alleen niet betrouwbaar genoeg. Een simpele oplossing is een gratis "wekkerdienst" (zoals cron-job.org) die GitHub op het juiste moment een seintje geeft om te starten. Dan draait het wel op tijd, zonder eigen server.

## Advies 2: een laatste check vlak voor elke mail

Dit is het belangrijkste advies. Een piloot loopt voor elke vlucht een checklist af, ook als het vliegtuig gisteren prima vloog. Wij doen hetzelfde:

- **Vlak voor de mail van de dag ervoor** en **vlak voor de mail op de dag zelf** halen we de pagina opnieuw op.
- De mail gaat alleen weg als de datum nog steeds met hoge zekerheid op de pagina staat.
- Klopt er iets niet of is het onduidelijk? Dan gaat de mail niet weg en krijg jij direct een seintje (mail of telefoon), niet pas een issue dat je later ziet.

Liever een mail die niet komt dan een mail die fout is. Dat sluit aan bij "nooit gokken".

## Advies 3: twee bronnen waar het kan

Laat de monitor per loopje twee pagina's lezen: de site van de organisator en de inschrijfpagina zelf.

- Zeggen ze hetzelfde: hoge zekerheid.
- Spreken ze elkaar tegen: issue voor jou, geen mail.
- Voor "open" en "vol" geldt de inschrijfpagina, want die weet het als eerste.

Het veld `inschrijfpagina` staat al in de loopje-bestanden, maar is nog vaak leeg. Dat invullen is een goed klusje voor een rustige avond.

## Advies 4: de openingstijd bepaalt wanneer de mail komt

De mail op de dag zelf heeft alleen zin als hij er ruim voor de opening is. Voorstel:

- **Tijd bekend, overdag (bijvoorbeeld 12:00 of 20:00):** mail op de dag zelf ongeveer 1 tot 2 uur van tevoren.
- **Tijd bekend, 's nachts of vroeg (00:00 tot 08:00):** de "dag zelf"-mail gaat de avond ervoor, rond 20:00 ("vannacht om 00:00 opent..."). De eerste mail schuift een dag op.
- **Tijd onbekend:** mail om 07:00 op de dag zelf, met de zin "tijdstip niet bekend, check de site vanaf de ochtend". En vlak voor de opening blijven we vaker kijken, zodat we het tijdstip alsnog oppikken.

Dit raakt ook aan het punt Bezorging: een mail om 07:00 moet niet in de spam of in een wachtrij blijven hangen.

## Advies 5: wat te doen als een datum verschuift

Er zijn twee momenten:

- **Voor de eerste mail:** geen probleem. We sturen gewoon op de nieuwe datum. De lezer merkt niets.
- **Na de eerste mail, voor de tweede:** stuur een korte correctiemail: "Let op: de inschrijving is verschoven naar ...". Die mail vervangt de tweede mail niet, maar is een uitzondering. Dat breekt de belofte van "maar twee mails" een beetje, maar lezers vinden dit juist fijn: het is precies waarvoor ze zich aanmeldden. Zeg dit eerlijk op de site: "Je krijgt 2 mails, en alleen een extra mail als er iets verandert."

Een verschuiving op het laatste moment is altijd iets voor jou om even met eigen ogen te bevestigen, voordat de correctiemail eruit gaat.

## Advies 6: als een loopje eerder vol raakt

Drie situaties, drie antwoorden:

1. **Vol voordat de tweede mail weg is** (bijvoorbeeld door voorinschrijving): stuur in plaats van de tweede mail een korte melding: "Helaas, al vol. Er is een wachtlijst / kijk bij overschrijvingen." Het blijft bij twee mails, en de lezer staat niet voor niets klaar.
2. **Loopjes die vaak in korte tijd uitverkopen:** het veld `verkoopt_vaak_uit` bestaat al. Gebruik het om in de mail te waarschuwen ("vorig jaar binnen 2 uur vol, wees op tijd") en om de mail op de dag zelf wat eerder te sturen.
3. **Leren van vorig jaar:** laat de monitor op de dag van opening elk uur kijken en noteer wanneer het loopje vol raakte. Na een jaar weet je per loopje hoe snel het gaat, en vult `verkoopt_vaak_uit` zichzelf. Dit is meteen nuttige, eigen informatie die hardloopkalenders niet hebben.

Let ook op voorinschrijvingen: sommige loopjes geven leden of vorige deelnemers eerder toegang. Dan zijn er twee openingsmomenten. Begin simpel: zet het in de notities van het loopje en vermeld het in de mail.

## Advies 7: alarm als het stil wordt

Stilte moet opvallen. Laat de monitor een seintje geven als:

- een pagina twee dagen niet te laden is;
- een pagina ineens geen enkele datum of het woord "inschrijving" meer bevat;
- een loopje binnen 14 dagen opent, maar de laatste geslaagde controle ouder is dan een dag;
- de AI-kosten of het aantal issues ineens hard stijgen.

Plus één overzichtsmail per week aan jou: per loopje de stand, de laatste controle en of er iets openstaat. Een soort APK-rapport in één oogopslag.

## Advies 8: hulp van buiten

De monitor hoeft het niet alleen te doen:

- **Organisatoren.** Vraag ze om hun opening even te mailen als die bekend is. Veel organisatoren willen juist dat hun lopers niet mislopen. Een bevestigde datum krijgt in de mail het label "bevestigd door de organisatie". Dit sluit aan bij het punt Relatie met organisatoren.
- **Lezers.** Zet onder elke mail een link "Klopt er iets niet?". Komt daar een melding binnen, dan krijg jij een issue. Honderd paar ogen zien meer dan één script.

## Hoeveel tijd kost dit jou?

Het doel uit de keuzes blijft: hooguit een uur per week. Met dit advies verwacht ik:

- Op gewone weken: 10 tot 20 minuten, vooral issues nakijken.
- Rond drukke openingen (januari, voorjaar): soms een snelle check op je telefoon, omdat een mail op jou wacht.
- Eenmalig: een paar avonden om de inschrijfpagina's in te vullen en organisatoren te mailen.

## Voorgestelde volgorde

Niet alles hoeft meteen. Wat het meeste oplevert voor het minste werk eerst:

1. **Laatste check vlak voor elke mail** (advies 2). Zonder dit geen mails aan lezers.
2. **Op tijd draaien met een wekkerdienst, en vaker kijken vlak voor een opening** (advies 1).
3. **Alarm bij stilte en een weekoverzicht** (advies 7).
4. **Mailtijd afhankelijk van de openingstijd** (advies 4).
5. **Inschrijfpagina's invullen als tweede bron** (advies 3).
6. **Correctiemail en "helaas vol"-mail** (advies 5 en 6). Pas nodig zodra er lezers zijn.
7. **Bijhouden hoe snel loopjes vol raken, en organisatoren en lezers laten meehelpen** (advies 6 en 8). Groeit mee met het project.

Punt 1 tot en met 3 horen bij het prototype en kunnen al nu. De rest hoort bij de fase waarin lezers mails krijgen.

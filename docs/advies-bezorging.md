# Advies: bezorging (hoe komen de mails in de inbox en niet in de spam?)

Peildatum: 18 december 2026. Hoort bij [advies-mailinfrastructuur.md](advies-mailinfrastructuur.md)
(daar kozen we Scaleway als "postbode").

## Kort advies

1. **Eigen domein**, bijvoorbeeld `loopseintje.nl`, en versturen vanaf een apart subdomein
   (`seintje@post.loopseintje.nl`).
2. **Drie DNS-instellingen** op dat domein: SPF, DKIM en DMARC. Scaleway geeft de waarden, het is
   een kwartier werk.
3. **Afmelden met één klik** in elke mail, ook al zijn het herinneringen.
4. **Alleen mailen naar wie dat echt wil** (bevestigingsmail bij aanmelden) en adressen die niet
   werken meteen opruimen.
5. **Rustig opbouwen**: eerst jij en een paar vrienden, dan langzaam meer.
6. **Vaste tijden**: de dag ervoor om 19:00, op de dag zelf ruim voor de opening. En niet
   vertrouwen op het tijdstip van GitHub Actions, want dat start uren te laat.

## Hoe een inbox beslist: het beeld

Zie Gmail als een portier bij een club. Bij elke mail kijkt die naar drie dingen:

1. **Ben je wie je zegt dat je bent?** Dat is de identiteitscontrole: SPF, DKIM en DMARC.
2. **Hoe heb je je eerder gedragen?** Dat is je reputatie: klikken mensen op "spam", of openen ze
   je mail? Een nieuw domein heeft nog geen reputatie, dus de portier is eerst voorzichtig.
3. **Ziet de mail er normaal uit?** Inhoud, links, afmeldknop.

Gaat één van de drie mis, dan belandt de mail in de spam of wordt hij geweigerd.

## 1. Identiteit: domein, SPF, DKIM en DMARC

Zonder eigen domein lukt het niet. Een mail "van" een gmail-adres die via Scaleway komt, wordt
door Gmail zelf als nep gezien.

| Instelling | Wat het is, in gewone taal |
|---|---|
| **SPF** | Een openbare lijst: "deze servers mogen namens mij mailen". Daar zetten we Scaleway op. |
| **DKIM** | Een digitale handtekening op elke mail. De ontvanger kan zien dat de mail echt van ons komt en onderweg niet is veranderd. |
| **DMARC** | Een instructie aan de ontvanger: "wat moet je doen met mail die niet klopt?" Plus een adres waar ze rapporten naartoe sturen. |

Het zijn drie regels tekst bij je domeinregistrar (de partij waar je het domein koopt).
Scaleway laat zien wat je moet invullen en controleert daarna of het goed staat.

**Waarom een subdomein?** Als er ooit iets misgaat met de reputatie van de verzendmails, blijft je
gewone adres (bijvoorbeeld `dirk@loopseintje.nl`) daar buiten. Het kost niets extra.

**DMARC stap voor stap:** we beginnen met `p=none` (alleen rapporteren). Na een paar weken zonder
problemen zetten we het op `p=quarantine` (verdachte mail naar de spam). Dat maakt het voor
oplichters lastiger om mails namens Loopseintje te sturen.

## 2. De regels van de grote inboxen

Gmail, Yahoo en Outlook hebben sinds 2024 en 2025 harde regels. Voor iedere afzender:

- SPF en DKIM moeten kloppen, en er moet een DMARC-instelling zijn.
- Minder dan 0,1% van de ontvangers mag op "spam" klikken. Boven de 0,3% helpt Gmail je niet meer.
- Reclamemails moeten **afmelden met één klik** hebben (een knop die Gmail zelf naast de afzender toont).

Wie op een dag meer dan **5.000 mails naar Gmail-adressen** stuurt, telt als "grote afzender", en
dat blijft je **voor altijd**, ook als het daarna minder wordt. Outlook heeft dezelfde grens en
**weigert** sinds mei 2025 mail die de controle niet haalt (dus niet eens de spam, gewoon weg).

**Wat dit voor ons betekent:** bij 10.000 abonnees kan de openingsdag van een groot loopje die grens
halen. We doen daarom vanaf het begin alles alsof we al een grote afzender zijn. Dat kost niets extra.

**Afmelden met één klik, ook voor herinneringen?** Strikt genomen geldt de regel voor reclame. Maar:
zodra er sponsorplekken in de mail staan, is het reclame. En een makkelijke afmeldknop voorkomt dat
mensen op "spam" klikken, wat veel schadelijker is. Dus: altijd erin. Scaleway kan de benodigde
extra regel (`List-Unsubscribe`) aan elke mail meegeven; dat heb ik in hun code gecontroleerd.

Twee soorten afmelden, allebei met één klik:
- "Geen mails meer voor dit loopje"
- "Helemaal afmelden"

Een afmelding verwerken we meteen (Gmail vraagt binnen 2 dagen).

## 3. Reputatie: goed gedrag opbouwen

- **Alleen mensen die het echt willen.** Na aanmelden komt een bevestigingsmail met een knop. Pas
  na die klik sturen we iets. Dat houdt tikfouten en nep-aanmeldingen buiten de deur. (Dit hoort
  ook bij de AVG, zie het privacyadvies.)
- **Kapotte adressen opruimen.** Scaleway blokkeert een adres automatisch als de mailbox niet
  bestaat of vol is, en meldt dat aan ons script. Klikt iemand op "spam", dan stoppen we direct
  met mailen naar dat adres.
- **Rustig beginnen.** Een nieuw domein dat op dag één 6.000 mails stuurt, lijkt op een spammer.
  Begin met jezelf en een paar vrienden, groei in een paar weken naar honderden. Juist omdat er
  per loopje maar 2 mails gaan, groeit dit vanzelf geleidelijk.
- **Grote verzendingen spreiden.** Gaan er voor één loopje duizenden mails uit, dan versturen we
  ze in porties verspreid over een half uur, niet allemaal in dezelfde seconde.
- **Meekijken.** Gratis: Google Postmaster Tools (laat je reputatie bij Gmail zien) en de
  DMARC-rapporten. Daar zie je het als het misgaat, voordat abonnees gaan klagen.

## 4. De mail zelf

- **Herkenbare afzender**, altijd dezelfde: `Loopseintje <seintje@post.loopseintje.nl>`.
- **Onderwerp dat zegt wat erin staat**: "Morgen om 20:00 opent de inschrijving van de
  Zevenheuvelenloop". Geen hoofdletters, geen uitroeptekens.
- **Vooral tekst**, weinig plaatjes, geen verkorte links (zoals bit.ly). Links gaan naar de echte
  site van de organisator.
- **Antwoorden moet kunnen**: een adres waar een mens leest, geen "noreply".
- **In de welkomstmail vragen** of mensen het adres aan hun contacten toevoegen. Dan komen de
  mails bijna altijd in de inbox.

**Let op het tabblad "Reclame" in Gmail.** Gmail sorteert mail met reclame vaak in een apart
tabblad. Voor een seintje op de dag zelf is dat jammer: dan ziet iemand het misschien te laat.
Houd sponsorblokken daarom klein en rustig, of zet ze alleen in de mail van de dag ervoor. Dat is
een afweging voor het verdienmodel.

## 5. Het verstuurtijdstip

Voorstel:

| Mail | Wanneer | Waarom |
|---|---|---|
| Dag ervoor | **19:00** | Mensen lezen 's avonds rustig hun mail en kunnen alvast een herinnering zetten. |
| Dag zelf, opening heeft een tijd | **1 uur voor de opening** (maar niet vóór 07:00) | Vers in de inbox op het moment dat het telt. |
| Dag zelf, tijd onbekend of om middernacht | **07:00** | Ligt bovenaan als mensen wakker worden. |

Scaleway kan bij elke mail een uiterste tijd meegeven ("bezorg niet meer na ..."). Die zetten we
op een paar uur na de opening, zodat er nooit een "vandaag opent..."-mail de volgende dag aankomt.

**Het probleem: GitHub Actions is niet op tijd.** De nachtelijke controle start nu elke dag zo'n
5 uur te laat (zie DECISIONS.md). Voor een mail die om 19:00 moet komen is dat onbruikbaar.
Oplossing: een gratis externe wekker (zoals cron-job.org) die elk kwartier GitHub vraagt "start
de verzendstap nu". Zo'n directe startopdracht voert GitHub wel meteen uit. Het script kijkt dan
zelf welke mails op dat moment aan de beurt zijn, en onthoudt wat al verstuurd is zodat niemand
iets dubbel krijgt. Alternatief: Scaleway heeft zelf ook een geplande-taken-dienst, maar dat is
een extra stuk om te beheren.

## Stappenplan (als de eerste abonnees eraan komen)

1. Domein kopen (ca. € 12 per jaar).
2. Scaleway-account aanmaken, subdomein `post.loopseintje.nl` toevoegen, SPF, DKIM en DMARC
   (`p=none`) invullen bij de registrar.
3. Google Postmaster Tools instellen voor het domein.
4. Ik bouw: versturen via Scaleway, afmeldknop met één klik, opruimen van kapotte adressen,
   spreiden van grote verzendingen, en de externe wekker.
5. Twee tot vier weken testen met jezelf en vrienden. Controleren dat de mails in de inbox komen
   (Gmail, Outlook, KPN, Ziggo).
6. DMARC naar `p=quarantine` en daarna de eerste echte abonnees.

## Bronnen

- [Gmail: regels voor afzenders](https://support.google.com/mail/answer/14229414?hl=en)
- [Outlook: regels voor grote afzenders](https://techcommunity.microsoft.com/blog/microsoftdefenderforoffice365blog/strengthening-email-ecosystem/4399730)
- [Scaleway TEM: begrippen (blokkeerlijst, webhooks, DMARC)](https://www.scaleway.com/en/docs/transactional-email/concepts/)
- [Scaleway Python-code: extra regels en uiterste bezorgtijd per mail](https://github.com/scaleway/scaleway-sdk-python/blob/main/scaleway/scaleway/tem/v1alpha1/types.py)

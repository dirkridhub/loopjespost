# Advies: waarmee versturen we de mails straks?

Peildatum: 18 december 2026. Prijzen veranderen; check ze opnieuw voordat je iets afsluit.

## Kort advies

**Kies Scaleway Transactional Email.** Europees (Parijs), je betaalt alleen wat je verstuurt,
geen daglimiet. Bij 10.000 abonnees kost het naar schatting **ongeveer € 25 tot 30 per jaar**.

Tweede keus, als je liever een Nederlands bedrijf met een prettiger dashboard hebt:
**Lettermint**, voor ongeveer € 10 tot 15 per maand.

## Eerst: wat hebben we eigenlijk nodig?

Zie het als post bezorgen. Er zijn twee delen:

1. **Het adresboek**: wie wil een seintje voor welk loopje. Dat is voor Loopseintje heel eigen
   (per persoon een eigen lijstje loopjes), dus dat houden we zelf bij, in onze eigen code.
2. **De postbode**: een dienst die een mail betrouwbaar in de inbox aflevert. Dat besteden we uit.

Nieuwsbriefprogramma's (Laposta, Mailchimp, Brevo-campagnes) zijn gemaakt voor "één brief aan
iedereen". Wij sturen juist veel kleine, persoonlijke mails op verschillende dagen. Daarom past een
**losse postbode** beter: een dienst waar ons script per mail zegt "stuur dit naar die persoon".

## Hoeveel mails zijn het?

Rekenvoorbeeld bij 10.000 abonnees die elk gemiddeld 5 loopjes per jaar volgen:

- 10.000 x 5 loopjes x 2 mails = **100.000 mails per jaar**
- plus ongeveer 10.000 bevestigingsmails bij het aanmelden: **ca. 110.000 per jaar**
- gemiddeld ca. 9.000 per maand, maar het is piekerig: in een drukke maand misschien 25.000,
  en op de openingsdag van een groot loopje (bijvoorbeeld 3.000 geinteresseerden) **6.000 op één dag**.

Die piekdag is belangrijk: een dienst met een daglimiet valt dan meteen af.

## De opties naast elkaar

| Dienst | Waar | Prijs | Kosten per jaar (110.000 mails) | Daglimiet |
|---|---|---|---|---|
| **Scaleway TEM** | Frankrijk | 300 gratis, daarna € 0,25 per 1.000 | **ca. € 27** | Nee |
| Amazon SES | VS (kan vanuit EU-servers) | $ 0,16 per 1.000 (oud tarief $ 0,10) | ca. € 15 | Nee |
| Lettermint | Nederland | € 10 per maand voor 10.000, daarna € 1,50 per 1.000 | ca. € 150 tot 170 | Nee |
| Brevo Starter | Frankrijk | $ 18 per maand voor 40.000 (pakket kies je vooraf) | ca. € 200 | Gratis versie: 300 per dag |
| Resend Pro | VS | $ 20 per maand voor 50.000 | ca. € 230 | Gratis versie: 100 per dag |

Volgen mensen veel meer loopjes, bijvoorbeeld 20 per jaar (400.000 mails), dan kost Scaleway
ongeveer € 100 per jaar en Amazon ongeveer € 60. Het blijft dus betaalbaar.

## Waarom Scaleway

- **Betaalbaar én schaalbaar**: geen vast bedrag per maand, je betaalt per verzonden mail.
  Bij 100 abonnees kost het bijna niets, bij 10.000 een paar euro per maand.
- **Geen daglimiet**, dus de piekdag van een groot loopje is geen probleem.
- **Europees**: data blijft in de EU, prettig voor de privacy van je abonnees.
- **Simpel voor ons script**: één aanroep per mail.

Waarom niet Amazon, terwijl die nog goedkoper is? Het verschil is ongeveer € 10 per jaar, en
Amazon is een Amerikaans bedrijf met een ingewikkelder beheeromgeving. Dat is het niet waard.

## Waar je op moet letten

- **Nieuwe accounts beginnen met een limiet** van 10.000 mails per maand. Dat is genoeg voor de
  start. Groeit het, dan vraag je ruim vóór een drukke maand een verhoging aan.
- **Eigen domeinnaam nodig** (bijvoorbeeld loopseintje.nl, ca. € 10 tot 15 per jaar). Daar zetten we
  een paar instellingen op (SPF, DKIM en DMARC: een soort handtekening die laat zien dat de mail
  echt van ons is). Zonder die handtekening belandt de mail in de spam.
- **Afmelden met één klik**: Gmail en Yahoo eisen dat van afzenders die veel mailen. Dat bouwen we
  zelf in, het is ook gewoon netjes.
- **Bouncende adressen** (adres bestaat niet meer) moeten we zelf van de lijst halen. Scaleway
  meldt die; ons script ruimt ze op.

## Wat dit niet oplost

Het adresboek: waar we de aanmeldingen en de gekozen loopjes opslaan, en het aanmeldformulier op
de website. Dat is een aparte keuze voor de fase waarin er echte abonnees komen.

## Bronnen

- [Scaleway TEM, prijzen](https://www.scaleway.com/en/transactional-email-tem/)
- [Scaleway TEM, limieten](https://www.scaleway.com/en/docs/transactional-email/reference-content/tem-capabilities-and-limits/)
- [Amazon SES, prijzen](https://aws.amazon.com/ses/pricing/)
- [Lettermint, prijzen](https://lettermint.co/nl/prijzen)
- [Brevo, functies per pakket](https://www.brevo.com/pricing/sales-platform/see-all-features/)
- [Brevo, prijsoverzicht (extern artikel)](https://dev.to/techsifted/brevo-pricing-2026-every-plan-explained-with-the-hidden-costs-4oe3)
- [Resend, prijzen](https://resend.com/pricing)

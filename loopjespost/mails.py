"""The texts of every mail. Plain and short: mostly text, links to the organiser's own site."""
from __future__ import annotations

import datetime as dt
import html
from dataclasses import dataclass, field
from urllib.parse import urlencode

from .loopjes import DAG, OPEN, VOORAF, opening
from .merk import merk

WEEKDAYS = ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"]
MONTHS = ["januari", "februari", "maart", "april", "mei", "juni", "juli",
          "augustus", "september", "oktober", "november", "december"]


@dataclass
class Mail:
    to: str
    subject: str
    text: str
    html: str
    headers: dict[str, str] = field(default_factory=dict)
    send_before: dt.datetime | None = None


def link(pad: str, **params) -> str:
    query = urlencode({k: v for k, v in params.items() if v})
    return f"{merk()['api_url']}/{pad}" + (f"?{query}" if query else "")


def datum(day: dt.date) -> str:
    return f"{WEEKDAYS[day.weekday()]} {day.day} {MONTHS[day.month - 1]}"


def _render(paragraphs: list) -> tuple[str, str]:
    """paragraphs: strings, or (text, url) for a link on its own line."""
    text_parts, html_parts = [], []
    for p in paragraphs:
        if isinstance(p, tuple):
            label, url = p
            text_parts.append(f"{label}:\n{url}")
            html_parts.append(f'<p><a href="{html.escape(url)}">{html.escape(label)}</a></p>')
        else:
            text_parts.append(p)
            html_parts.append(f"<p>{html.escape(p)}</p>")
    body = "\n".join(html_parts)
    page = ('<!doctype html><html><body style="font-family:-apple-system,Segoe UI,Arial,sans-serif;'
            'font-size:16px;line-height:1.5;color:#1d1d1f;max-width:560px">' + body + "</body></html>")
    return "\n\n".join(text_parts), page


def _extra(soort: str) -> list:
    """Dirk's own line for this mail from merk.yaml (mail_extra), or nothing."""
    tekst = ((merk().get("mail_extra") or {}).get(soort) or "").strip()
    return [tekst] if tekst else []


def _footer(sleutel: str, loopje: dict | None, aantal: str = "Per loop krijg je er twee: de dag ervoor en op de dag zelf.") -> list:
    m = merk()
    lines = []
    if (m.get("sponsorregel") or "").strip():
        lines.append(m["sponsorregel"].strip())
    if loopje:
        lines.append(f"Je krijgt deze mail omdat je via {m['naam']} een seintje wilde voor {loopje['naam']}. "
                     + aantal)
        lines.append(("Geen mails meer over deze loop", link("afmelden", s=sleutel, l=loopje["id"])))
    lines.append(("Je lopen bekijken of aanpassen", link("mijn", s=sleutel)))
    lines.append(("Helemaal afmelden", link("afmelden", s=sleutel)))
    lines.append("Klopt er iets niet? Beantwoord deze mail, dan kijk ik ernaar.")
    return ["--"] + lines


def _unsubscribe_headers(sleutel: str) -> dict[str, str]:
    """Lets Gmail and others show their own one-click unsubscribe button."""
    return {
        "List-Unsubscribe": f"<{link('afmelden', s=sleutel, klik='1')}>",
        "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
    }


def bevestiging(email: str, code: str, loopjes: list[dict]) -> Mail:
    m = merk()
    names = ", ".join(l["naam"] for l in loopjes) or "je lopen"
    text, page = _render([
        "Hoi,",
        f"Iemand (hopelijk jij) wil via {m['naam']} een seintje krijgen voor: {names}.",
        ("Ja, dat klopt: bevestig mijn aanmelding", link("bevestig", c=code)),
        "Per loop krijg je twee mails: de dag voordat de inschrijving opent en op de dag zelf. Verder niets.",
        "Was jij dit niet? Dan hoef je niets te doen. Zonder klik bewaren we je adres niet langer dan 7 dagen.",
        *_extra("bevestiging"),
        f"Groet,\n{m['naam']}",
    ])
    return Mail(to=email, subject=f"Bevestig je aanmelding bij {m['naam']}", text=text, html=page)


def _when(loopje: dict, soort: str) -> tuple[str, str]:
    """(subject start, sentence) such as ("Morgen om 20:00", "morgen, vrijdag 1 januari, om 20:00")."""
    open_at = opening(loopje)
    day = open_at.date()
    tijd = loopje.get("opent_tijd")
    if not tijd:
        if soort == VOORAF:
            return "Morgen", f"morgen, {datum(day)}. Het tijdstip is niet bekend"
        return "Vandaag", f"vandaag, {datum(day)}. Het tijdstip is niet bekend, dus kijk vanaf de ochtend op de site"
    if open_at.hour >= 8:
        if soort == VOORAF:
            return f"Morgen om {tijd}", f"morgen, {datum(day)}, om {tijd}"
        return f"Vandaag om {tijd}", f"vandaag om {tijd}"
    # Night or early morning: the day mail goes the evening before.
    eve = day - dt.timedelta(days=1)
    night = f"in de nacht van {WEEKDAYS[eve.weekday()]} op {datum(day)}, om {tijd}"
    if soort == VOORAF:
        return f"In de nacht van {WEEKDAYS[eve.weekday()]} op {WEEKDAYS[day.weekday()]} om {tijd}", night
    return f"Vannacht om {tijd}", f"vannacht om {tijd} ({datum(day)})"


def _nu_open(email: str, sleutel: str, loopje: dict, deadline: dt.datetime) -> Mail:
    """Registration opened without us knowing the date beforehand: one mail, right away."""
    m = merk()
    naam = loopje["naam"]
    paragraphs = ["Hoi,", f"De inschrijving van {naam} is nu open. Hier schrijf je je in:",
                  (f"Schrijf je in voor {naam}", loopje.get("inschrijfpagina") or loopje.get("website"))]
    if loopje.get("verkoopt_vaak_uit"):
        paragraphs.append("Wees er snel bij, want deze loop raakt vaak vol.")
    if loopje.get("status_zin") and not loopje.get("status_handmatig"):
        paragraphs.append(f"Zo staat het op de site van de organisator: \"{loopje['status_zin']}\"")
    paragraphs += _extra("nu_open")
    race = ""
    if loopje.get("datum_loopje"):
        race = f" op {datum(dt.date.fromisoformat(loopje['datum_loopje']))}"
    paragraphs.append(f"Dit was mijn laatste mail over {naam}. Succes, en een fijne loop{race}!\n{m['eigenaar']}")
    text, page = _render(paragraphs + _footer(
        sleutel, loopje, "Ik wist de openingsdatum niet op tijd, daarom krijg je hem nu pas."))
    return Mail(to=email, subject=f"De inschrijving van {naam} is nu open", text=text, html=page,
                headers=_unsubscribe_headers(sleutel), send_before=deadline)


def seintje(email: str, sleutel: str, loopje: dict, soort: str, deadline: dt.datetime) -> Mail:
    if soort == OPEN:
        return _nu_open(email, sleutel, loopje, deadline)
    m = merk()
    start, when = _when(loopje, soort)
    subject = f"{start} opent de inschrijving van {loopje['naam']}"
    url = loopje.get("inschrijfpagina") or loopje.get("website")
    naam = loopje["naam"]
    if soort == VOORAF:
        paragraphs = ["Hoi,", f"De inschrijving van {naam} opent {when}."]
        if loopje.get("verkoopt_vaak_uit"):
            paragraphs.append("Deze loop raakt vaak snel vol.")
        if loopje.get("opent_tijd") and opening(loopje).hour < 8:
            next_mail = "Morgenavond krijg je van mij nog één mail met de link."
        elif loopje.get("opent_tijd"):
            next_mail = "Morgen krijg je van mij een uur van tevoren nog één mail met de link."
        else:
            next_mail = "Morgenochtend krijg je van mij nog één mail met de link."
        paragraphs.append(f"Zet nu een wekker, dan hoef je er morgen niet meer aan te denken. {next_mail}")
        paragraphs.append((f"Alvast de inschrijving van {naam} bekijken", url))
    else:
        paragraphs = ["Hoi,", f"De inschrijving van {naam} opent {when}. Hier schrijf je je in:",
                      (f"Schrijf je in voor {naam}", url)]
        if loopje.get("verkoopt_vaak_uit"):
            paragraphs.append("Wees er snel bij, want deze loop raakt vaak vol.")
    if loopje.get("bron_zin") and not loopje.get("handmatig"):
        paragraphs.append(f"Zo staat het op de site van de organisator: \"{loopje['bron_zin']}\"")
    paragraphs += _extra("dag_ervoor" if soort == VOORAF else "dag_zelf")
    if soort == VOORAF:
        paragraphs.append(f"Tot morgen,\n{m['eigenaar']}")
    else:
        race = ""
        if loopje.get("datum_loopje"):
            race = f" op {datum(dt.date.fromisoformat(loopje['datum_loopje']))}"
        paragraphs.append(f"Dit was mijn laatste mail over {naam}. Succes, en een fijne loop{race}!\n{m['eigenaar']}")
    text, page = _render(paragraphs + _footer(sleutel, loopje))
    return Mail(to=email, subject=subject, text=text, html=page,
                headers=_unsubscribe_headers(sleutel), send_before=deadline)


def melding(subject: str, regels: list[str]) -> Mail:
    """A message for Dirk himself (sent to the contact address)."""
    m = merk()
    text, page = _render(regels)
    return Mail(to=m["contact_email"], subject=f"[{m['naam']}] {subject}", text=text, html=page)

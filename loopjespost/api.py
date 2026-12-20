"""The small web script at Scaleway: sign up, confirm, unsubscribe, and the personal page.

handle(event, context) has the shape Scaleway Serverless Functions expect. lokaal.py runs the same
code on your own computer.

Addresses never appear in logs or in error messages.
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import json
import os
import time
from urllib.parse import parse_qs, urlparse

from . import mails
from .adresboek import OngeldigAdres, TeDruk, verbind
from .loopjes import TZ, kan_volgen, lees_lijst
from .merk import merk
from .postbode import uit_omgeving

_cache: dict = {}


def _lijst() -> dict:
    """The race list, cached for 5 minutes."""
    if _cache.get("tot", 0) < time.time():
        _cache["lijst"] = lees_lijst(os.environ.get("LOOPJES_URL", "public/loopjes.json"))
        _cache["tot"] = time.time() + 300
    return _cache["lijst"]


def _boek():
    if "boek" not in _cache:
        boek = verbind(os.environ.get("DATABASE_URL", "sqlite:///lokaal/adresboek.db"))
        boek.maak_tabellen()
        _cache["boek"] = boek
    return _cache["boek"]


def _postbode():
    if "postbode" not in _cache:
        _cache["postbode"] = uit_omgeving()
    return _cache["postbode"]


def _now() -> dt.datetime:
    return dt.datetime.now(TZ)


# -- responses ----------------------------------------------------------------------------
def _cors() -> dict:
    site = urlparse(merk()["site_url"])
    return {"Access-Control-Allow-Origin": f"{site.scheme}://{site.netloc}",
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type"}


def _json(status: int, data: dict) -> dict:
    return {"statusCode": status, "headers": {"Content-Type": "application/json", **_cors()},
            "body": json.dumps(data, ensure_ascii=False)}


def _page(title: str, body_html: str, status: int = 200) -> dict:
    m = merk()
    page = f"""<!doctype html>
<html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><link rel="icon" href="{html.escape(m['site_url'])}/logo/loopseintje-favicon.svg" type="image/svg+xml"><title>{html.escape(title)} - {html.escape(m['naam'])}</title>
<style>
body{{font-family:Figtree,"Segoe UI","Helvetica Neue",Arial,sans-serif;margin:0;line-height:1.6;color:#1E1A12;background:#FFFCF0;font-size:18px}}
.kop{{background:#FFD21F;padding:22px}} .kop a{{font-weight:800;font-size:1.4rem;color:#1E1A12;text-decoration:none}}
.blad{{max-width:560px;margin:32px auto;padding:30px 32px;background:#fff;border:1.5px solid #E9DFB8;border-radius:20px}}
h1{{font-size:1.7rem;line-height:1.15;margin:0 0 12px}} a{{color:#1E1A12}}
button{{font:inherit;font-weight:700;padding:13px 24px;border:0;border-radius:999px;background:#1E1A12;color:#FFD21F;cursor:pointer}}
label{{display:block;padding:10px 0;border-bottom:1px solid #E9DFB8}} .klein{{color:#665E4C;font-size:.92rem}}
@media (max-width:600px){{.blad{{margin:20px 14px;padding:24px 20px}}}}
</style></head><body>
<div class="kop"><a href="{html.escape(m['site_url'])}/"><img src="{html.escape(m['site_url'])}/logo/loopseintje-woordmerk.svg" alt="{html.escape(m['naam'])}" height="34" style="display:block;height:34px;width:auto"></a></div>
<div class="blad"><h1>{html.escape(title)}</h1>
{body_html}
</div></body></html>"""
    return {"statusCode": status, "headers": {"Content-Type": "text/html; charset=utf-8",
                                              "Referrer-Policy": "no-referrer"}, "body": page}


# -- request parsing ------------------------------------------------------------------------
def _body(event: dict) -> str:
    body = event.get("body") or ""
    if event.get("isBase64Encoded"):
        try:
            body = base64.b64decode(body).decode("utf-8")
        except Exception:
            pass
    return body


def _form(event: dict) -> dict[str, list[str]]:
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    body = _body(event)
    if "json" in headers.get("content-type", ""):
        data = json.loads(body or "{}")
        return {k: (v if isinstance(v, list) else [str(v)]) for k, v in data.items()}
    return parse_qs(body)


def _route(event: dict) -> str:
    path = (event.get("path") or "/").rstrip("/")
    return path.rsplit("/", 1)[-1]


# -- handlers ---------------------------------------------------------------------------------
def handle(event: dict, context=None) -> dict:
    method = (event.get("httpMethod") or "GET").upper()
    query = event.get("queryStringParameters") or {}
    route = _route(event)
    try:
        if method == "OPTIONS":
            return {"statusCode": 204, "headers": _cors(), "body": ""}
        if route == "aanmelden" and method == "POST":
            return aanmelden(_form(event))
        if route == "bevestig":
            return bevestig(query.get("c", ""))
        if route == "afmelden":
            form = _form(event) if method == "POST" else {}
            return afmelden(query.get("s", ""), query.get("l", ""), method == "POST", form)
        if route == "mijn":
            return mijn(query.get("s", ""), _form(event) if method == "POST" else None)
        return _page("Niets te zien", f"<p>Ga naar <a href=\"{html.escape(merk()['site_url'])}/\">de site</a>.</p>", 404)
    except Exception as e:
        print(f"FOUT in {route}: {type(e).__name__}: {e}")
        if route == "aanmelden":
            return _json(500, {"ok": False, "bericht": "Er ging iets mis aan onze kant. Probeer het later nog eens."})
        return _page("Er ging iets mis", "<p>Probeer het later nog eens.</p>", 500)


def aanmelden(form: dict) -> dict:
    if (form.get("website") or [""])[0]:
        # Hidden field that only bots fill in. Pretend all is well.
        return _json(200, {"ok": True, "bericht": "Check je mail."})
    email = (form.get("email") or [""])[0]
    known = {l["id"]: l for l in _lijst()["loopjes"]}
    chosen = [i for i in dict.fromkeys(form.get("loopjes") or []) if i in known][:50]
    if not chosen:
        return _json(400, {"ok": False, "bericht": "Kies minstens één loopje."})
    try:
        abonnee, send = _boek().aanmelden(email, chosen, _now())
    except OngeldigAdres:
        return _json(400, {"ok": False, "bericht": "Dat e-mailadres lijkt niet te kloppen."})
    except TeDruk:
        return _json(429, {"ok": False, "bericht": "Het is even te druk. Probeer het over een uur nog eens."})
    if send:
        _postbode().stuur(mails.bevestiging(abonnee["email"], abonnee["bevestig_code"],
                                            [known[i] for i in chosen]))
    # Same answer whether the address was new, known, or just had a mail: reveals nothing.
    return _json(200, {"ok": True, "bericht": "Check je mail en klik op de link om je aanmelding te bevestigen."})


def _names(ids: list[str]) -> list[str]:
    known = {l["id"]: l["naam"] for l in _lijst()["loopjes"]}
    return [known.get(i, i) for i in ids]


def bevestig(code: str) -> dict:
    abonnee = _boek().bevestig(code, _now())
    if not abonnee:
        return _page("Deze link werkt niet (meer)",
                     "<p>Misschien is hij ouder dan 7 dagen. Meld je gerust opnieuw aan via de site.</p>", 404)
    items = "".join(f"<li>{html.escape(n)}</li>" for n in _names(abonnee["loopjes"]))
    return _page("Gelukt, je bent aangemeld", f"""
<p>Je krijgt een seintje voor:</p><ul>{items}</ul>
<p>Per loopje twee mails: de dag voordat de inschrijving opent en op de dag zelf.</p>
<p class="klein">Tip: zet {html.escape(merk()['afzender_email'])} in je contacten, dan komen de mails niet in de spam.</p>
<p><a href="{html.escape(mails.link('mijn', s=abonnee['sleutel']))}">Meer loopjes kiezen of iets aanpassen</a></p>""")


def afmelden(sleutel: str, loopje: str, post: bool, form: dict) -> dict:
    # A GET only shows a button: virus scanners in mailboxes open links, and must not unsubscribe anyone.
    one_click = (form.get("List-Unsubscribe") or [""])[0] == "One-Click"
    if not post:
        what = f"geen mails meer over {html.escape(_names([loopje])[0])}" if loopje else "helemaal afmelden"
        return _page("Afmelden", f"""
<p>Klik op de knop om je af te melden: {what}.</p>
<form method="post"><button type="submit">Afmelden</button></form>""")
    ok = _boek().afmelden(sleutel, loopje or None)
    if one_click:
        return {"statusCode": 200, "headers": {"Content-Type": "text/plain"}, "body": "ok"}
    if not ok:
        return _page("Al afgemeld", "<p>We hebben dit adres niet (meer). Je krijgt geen mails van ons.</p>")
    if loopje:
        return _page("Afgemeld voor dit loopje", f"""
<p>Je krijgt geen mails meer over {html.escape(_names([loopje])[0])}.</p>
<p><a href="{html.escape(mails.link('mijn', s=sleutel))}">Je andere loopjes bekijken</a></p>""")
    return _page("Je bent afgemeld", "<p>Je adres en je loopjes zijn verwijderd. Je krijgt geen mails meer van ons.</p>")


def mijn(sleutel: str, form: dict | None) -> dict:
    boek = _boek()
    if form is not None:
        abonnee = boek.zet_loopjes(sleutel, list(dict.fromkeys(form.get("loopjes") or [])), _now())
        saved = abonnee is not None
    else:
        abonnee, saved = boek.via_sleutel(sleutel), False
    if not abonnee:
        return _page("Deze link werkt niet", "<p>Misschien ben je afgemeld. Meld je gerust opnieuw aan via de site.</p>", 404)
    today = _now().date()
    rows = []
    for l in _lijst()["loopjes"]:
        followed = l["id"] in abonnee["loopjes"]
        if not followed and not kan_volgen(l, today):
            continue
        when = f" <span class=\"klein\">inschrijving opent {mails.datum(dt.date.fromisoformat(l['opent_datum']))}</span>" \
            if l.get("opent_datum") else ""
        rows.append(f'<label><input type="checkbox" name="loopjes" value="{html.escape(l["id"])}"'
                    f'{" checked" if followed else ""}> {html.escape(l["naam"])}{when}</label>')
    note = "<p><strong>Opgeslagen.</strong></p>" if saved else ""
    return _page("Jouw loopjes", f"""{note}
<form method="post">{''.join(rows)}<p><button type="submit">Opslaan</button></p></form>
<p class="klein">Uitvinken = geen mails meer over dat loopje.
<a href="{html.escape(mails.link('afmelden', s=sleutel))}">Helemaal afmelden</a></p>""")

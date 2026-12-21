"""Build the public site into public/: sign-up page, privacy statement and loopjes.json.

Run with: python -m loopjespost.site
Runs in GitHub after the daily check, so the race list on the page stays current.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import shutil
import sys
from urllib.parse import urlparse
from pathlib import Path

from .events import load_events
from .loopjes import TZ, bouw_lijst
from .merk import ROOT, merk
from .plaatsen import coordinaten

PRIVACY_UPDATED = "18 december 2026"


MAANDEN = ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus",
           "september", "oktober", "november", "december"]


def _lang(day: dt.date) -> str:
    return f"{day.day} {MAANDEN[day.month - 1]} {day.year}"


def _domein(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def _races(loopjes: list[dict], today: dt.date, coords: dict, bijnamen: dict) -> list[dict]:
    """What the sign-up page shows per race. Past races are left out."""
    out = []
    for l in loopjes:
        race_day = dt.date.fromisoformat(l["datum_loopje"]) if l["datum_loopje"] else None
        if race_day and race_day < today:
            continue
        if l["status"] in ("open", "vol"):
            state = l["status"]
        elif l["opent_datum"]:
            state = "datum"
        else:
            state = "onbekend"
        url = l["inschrijfpagina"] or l["website"]
        note = ""
        if state == "datum" and l["bron_zin"] and len(l["bron_zin"]) <= 220:
            bron = _domein(l["bron_url"]) if l["bron_url"] else _domein(l["website"])
            note = f"Op {bron} staat: \u201c{l['bron_zin']}\u201d"
        out.append({
            "id": l["id"],
            "name": l["naam"],
            "where": l["plaats"],
            "hot": l["verkoopt_vaak_uit"],
            "trail": "trail" in l["naam"].lower(),
            "km": l["afstanden_km"],
            "when": _lang(race_day) if race_day else "datum nog niet bekend",
            "ym": race_day.strftime("%Y-%m") if race_day else "",
            "state": state,
            "date": l["opent_datum"],
            "tijd": l["opent_tijd"],
            "note": note,
            "site": _domein(url),
            "url": url,
            "ll": list(coords[l["id"]]) if l["id"] in coords else None,
            "alias": bijnamen.get(l["id"]) or [],
        })
    return out


def _fill(template: str, values: dict) -> str:
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", value)
    return template



def bouw(root: Path = ROOT, out: Path | None = None, nu: dt.datetime | None = None) -> Path:
    nu = nu or dt.datetime.now(TZ)
    out = out or root / "public"
    out.mkdir(parents=True, exist_ok=True)
    (out / ".gitignore").write_text("# Gebouwd door loopjespost.site, niet zelf aanpassen\n*\n")
    m = merk()
    events = load_events(root / "events")
    lijst = bouw_lijst(events, root / "data", nu)
    coords = coordinaten(events, root / "data" / "plaatsen.json")
    bijnamen = {e["id"]: [str(b) for b in (e.get("bijnamen") or [])] for e in events}
    (out / "loopjes.json").write_text(json.dumps(lijst, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    values = {k: html.escape(str(m[k])) for k in
              ("naam", "slogan", "contact_email", "eigenaar", "api_url", "maildienst")}
    values["plausible"] = m["plausible_snippet"] or ""  # pasted as-is from the Plausible dashboard
    values["bijgewerkt"] = PRIVACY_UPDATED
    races = _races(lijst["loopjes"], nu.date(), coords, bijnamen)
    # Inside a <script>: escape "<" so a race name can never close the tag.
    values["races_json"] = json.dumps(races, ensure_ascii=False).replace("<", "\\u003c")
    values["stand"] = _lang(nu.date())
    src = root / "site"
    # A new version number whenever the script or style changes, so browsers never mix an old
    # cached app.js with a new page (that left the race list empty once).
    values["v"] = hashlib.sha256((src / "app.js").read_bytes() + (src / "renner.js").read_bytes() + (src / "stijl.css").read_bytes() + (src / "dirk.jpg").read_bytes()).hexdigest()[:10]
    for name in ("index.html", "privacy.html", "manifest.webmanifest"):
        (out / name).write_text(_fill((src / name).read_text(encoding="utf-8"), values), encoding="utf-8")
    for name in ("stijl.css", "app.js", "renner.js", "dirk.jpg", "woonplaatsen.json"):
        shutil.copy(src / name, out / name)
    shutil.copytree(src / "logo", out / "logo", dirs_exist_ok=True)
    # The mails show the logo as PNG (mail programs don't show SVG).
    shutil.copy(root / "logo" / "loopseintje-woordmerk.png", out / "logo" / "loopseintje-woordmerk.png")
    return out


if __name__ == "__main__":
    print(f"Site gebouwd in {bouw()}")
    sys.exit(0)

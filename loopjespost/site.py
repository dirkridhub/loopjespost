"""Build the public site into public/: sign-up page, privacy statement and loopjes.json.

Run with: python -m loopjespost.site
Runs in GitHub after the daily check, so the race list on the page stays current.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import shutil
import sys
from pathlib import Path

from .events import load_events
from .loopjes import TZ, bouw_lijst, kan_volgen
from .mails import datum
from .merk import ROOT, merk

PRIVACY_UPDATED = "18 december 2026"


def _race_rows(loopjes: list[dict], today: dt.date) -> str:
    def sort_key(l):
        return (l["opent_datum"] or "9999", l["naam"].lower())

    rows = []
    for l in sorted((l for l in loopjes if kan_volgen(l, today)), key=sort_key):
        if l["opent_datum"]:
            when = f"inschrijving opent {datum(dt.date.fromisoformat(l['opent_datum']))}"
            if l["opent_tijd"]:
                when += f" om {l['opent_tijd']}"
        else:
            when = "openingsdatum nog niet bekend"
        race = f"{datum(dt.date.fromisoformat(l['datum_loopje']))}, " if l["datum_loopje"] else ""
        extra = f"{race}{l['plaats']}" if l["plaats"] else race.rstrip(", ")
        zoek = html.escape(f"{l['naam']} {l['plaats']}".lower())
        rows.append(
            f'    <label data-zoek="{zoek}"><input type="checkbox" name="loopjes" value="{html.escape(l["id"])}">'
            f'<span><span class="naam">{html.escape(l["naam"])}</span><br>'
            f'<span class="wanneer">{html.escape(extra)}{" · " if extra else ""}{html.escape(when)}</span></span></label>'
        )
    return "\n".join(rows)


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
    lijst = bouw_lijst(load_events(root / "events"), root / "data", nu)
    (out / "loopjes.json").write_text(json.dumps(lijst, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    values = {k: html.escape(str(m[k])) for k in
              ("naam", "slogan", "contact_email", "eigenaar", "api_url", "maildienst")}
    values["plausible"] = m["plausible_snippet"] or ""  # pasted as-is from the Plausible dashboard
    values["bijgewerkt"] = PRIVACY_UPDATED
    values["loopjes"] = _race_rows(lijst["loopjes"], nu.date())
    src = root / "site"
    for name in ("index.html", "privacy.html"):
        (out / name).write_text(_fill((src / name).read_text(encoding="utf-8"), values), encoding="utf-8")
    shutil.copy(src / "stijl.css", out / "stijl.css")
    return out


if __name__ == "__main__":
    print(f"Site gebouwd in {bouw()}")
    sys.exit(0)

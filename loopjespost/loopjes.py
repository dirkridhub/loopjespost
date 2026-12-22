"""The public race list (loopjes.json) and when each race's two mails go out.

loopjes.json is built in GitHub from events/ and data/state/, published with the site, and read
by the send script at Scaleway. It holds only public facts about races.
"""
from __future__ import annotations

import datetime as dt
import json
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

from .status import effective_status

TZ = ZoneInfo("Europe/Amsterdam")
VOORAF = "voor"      # the mail the day before
DAG = "dag"          # the mail on the day itself
OPEN = "open"        # instead of those two: registration turned out to be open already
OPEN_DAYS = 2        # keep trying that mail until this many days after we saw it
SENDABLE = ("nog_niet_open", "onbekend")


def bouw_lijst(events: list[dict], data_dir: Path, nu: dt.datetime) -> dict:
    """All races with what we tell readers, Dirk's corrections included."""
    loopjes = []
    for event in events:
        state_path = data_dir / "state" / f"{event['id']}.json"
        state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
        s = effective_status(event, state.get("status"))
        opent, status = s["inschrijving_opent_datum"], s["inschrijving_status"]
        loopjes.append({
            "id": event["id"],
            "naam": event["naam"],
            "plaats": event.get("plaats") or "",
            "afstanden_km": event.get("afstanden_km") or [],
            "website": event.get("website") or "",
            "inschrijfpagina": event.get("inschrijfpagina") or "",
            "verkoopt_vaak_uit": bool(event.get("verkoopt_vaak_uit")),
            "datum_loopje": s["datum_loopje"]["waarde"],
            "status": status["waarde"],
            "status_zin": status["bron_zin"],
            "status_url": status["bron_url"],
            "status_handmatig": status["handmatig"],
            "open_sinds": state.get("open_sinds") or "",
            "opent_datum": opent["waarde"],
            "opent_tijd": s["inschrijving_opent_tijd"]["waarde"],
            "bron_zin": opent["bron_zin"],
            "bron_url": opent["bron_url"],
            "handmatig": opent["handmatig"],
            "gecontroleerd_op": state.get("gecontroleerd_op") or "",
        })
    return {"gemaakt_op": nu.astimezone(dt.timezone.utc).isoformat(timespec="seconds"), "loopjes": loopjes}


def lees_lijst(bron: str) -> dict:
    """A file path or an https URL (the published loopjes.json)."""
    if bron.startswith(("http://", "https://")):
        req = urllib.request.Request(bron, headers={"User-Agent": "Loopseintje-verzender"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    return json.loads(Path(bron).read_text(encoding="utf-8"))


def kan_volgen(loopje: dict, vandaag: dt.date) -> bool:
    """Show a race on the sign-up page unless its registration already opened."""
    if loopje["status"] in ("open", "vol"):
        return False
    if loopje["opent_datum"]:
        return dt.date.fromisoformat(loopje["opent_datum"]) >= vandaag
    if loopje["datum_loopje"]:
        return dt.date.fromisoformat(loopje["datum_loopje"]) >= vandaag
    return True


def opening(loopje: dict) -> dt.datetime | None:
    """When registration opens, local time. Unknown time: midnight of that day."""
    if not loopje.get("opent_datum"):
        return None
    day = dt.date.fromisoformat(loopje["opent_datum"])
    hour, minute = (int(x) for x in loopje["opent_tijd"].split(":")) if loopje.get("opent_tijd") else (0, 0)
    return dt.datetime.combine(day, dt.time(hour, minute), TZ)


def _at(day: dt.date, hour: int, minute: int = 0) -> dt.datetime:
    return dt.datetime.combine(day, dt.time(hour, minute), TZ)


def planning(loopje: dict) -> dict[str, tuple[dt.datetime, dt.datetime]] | None:
    """{soort: (send from, send no later than)} or None when there is no opening date.

    Rules (from the delivery advice):
    - Opening time known, 08:00 or later: day before 19:00, and on the day 1 hour before (not before 07:00).
    - Opening in the night or early morning (before 08:00): two evenings before 19:00, and the evening
      before 20:00 ("tonight at 00:00").
    - Time unknown: day before 19:00, and on the day 07:00.
    """
    if not loopje.get("opent_datum"):
        return None
    day = dt.date.fromisoformat(loopje["opent_datum"])
    one = dt.timedelta(days=1)
    tijd = loopje.get("opent_tijd")
    if tijd:
        open_at = opening(loopje)
        if open_at.hour >= 8:
            dag_from = max(open_at - dt.timedelta(hours=1), _at(day, 7))
            return {VOORAF: (_at(day - one, 19), _at(day - one, 23)),
                    DAG: (dag_from, open_at)}
        return {VOORAF: (_at(day - 2 * one, 19), _at(day - 2 * one, 23)),
                DAG: (_at(day - one, 20), min(_at(day - one, 23, 30), open_at))}
    return {VOORAF: (_at(day - one, 19), _at(day - one, 23)),
            DAG: (_at(day, 7), _at(day, 12))}


def open_venster(loopje: dict) -> tuple[dt.datetime, dt.datetime] | None:
    """(from, until) for the "now open" mail, or None when we did not see this race open."""
    if loopje["status"] != "open" or not loopje.get("open_sinds"):
        return None
    seen = dt.date.fromisoformat(loopje["open_sinds"])
    return _at(seen, 7), _at(seen + dt.timedelta(days=OPEN_DAYS), 23)


def _open_mail(loopje: dict, nu: dt.datetime) -> list[tuple[str, dt.datetime]]:
    window = open_venster(loopje)
    if not window or not window[0] <= nu < window[1]:
        return []
    local = nu.astimezone(TZ)
    if loopje.get("datum_loopje") and loopje["datum_loopje"] < local.date().isoformat():
        return []
    if not 7 <= local.hour < 23:  # not in the night
        return []
    return [(OPEN, _at(local.date(), 23))]


def aan_de_beurt(loopje: dict, nu: dt.datetime) -> list[tuple[str, dt.datetime]]:
    """Mails for this race that should go out now: [(soort, deadline)]."""
    if loopje["status"] not in (*SENDABLE, "open"):
        return []
    plan = planning(loopje) or {}
    due = [(soort, until) for soort, (start, until) in plan.items() if start <= nu < until]
    # "Open" while the date is still ahead (early birds, or a misread page): keep to the date.
    ahead = plan and opening(loopje) > nu
    if loopje["status"] == "open" and not due and not ahead:
        return _open_mail(loopje, nu)
    return due


def afgelopen(loopjes: list[dict], nu: dt.datetime) -> dict[str, dt.datetime]:
    """Races whose registration opened and whose mails are done: {id: moment it opened}.

    Follow-links from before that moment can go. Someone who follows the race later (it is full
    and they want next year's mail) stays.
    """
    out = {}
    for loopje in loopjes:
        window = open_venster(loopje)
        if window and nu < window[1]:
            continue  # the "now open" mail may still have to go out
        plan = planning(loopje)
        if plan:
            opened = max(opening(loopje), plan[DAG][1])
            if window:
                opened = max(opened, window[0])
            if nu - opening(loopje) > dt.timedelta(days=1):
                out[loopje["id"]] = min(opened, nu)
        elif window:
            out[loopje["id"]] = window[1]
    return out

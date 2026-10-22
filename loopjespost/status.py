"""What we tell readers about a race: Dirk's corrections in events/ win over the monitor."""
from __future__ import annotations

import datetime as dt

# Monitor field -> where Dirk can correct it in the event file.
MANUAL = {
    "datum_loopje": ("datum_loopje",),
    "inschrijving_status": ("inschrijving", "status"),
    "inschrijving_opent_datum": ("inschrijving", "opent_datum"),
    "inschrijving_opent_tijd": ("inschrijving", "opent_tijd"),
}


def _manual_value(event: dict, path: tuple[str, ...]):
    value = event
    for key in path:
        value = (value or {}).get(key)
    if value in (None, ""):
        return None
    if isinstance(value, dt.date):
        return value.isoformat()
    return str(value)


def effective_status(event: dict, monitor: dict | None) -> dict:
    """Per field: {"waarde", "bron_zin", "bron_url", "handmatig"}."""
    out = {}
    bron = event.get("bron") or {}
    for name, path in MANUAL.items():
        manual = _manual_value(event, path)
        if manual is not None:
            out[name] = {"waarde": manual, "bron_zin": bron.get("zin") or "",
                         "bron_url": bron.get("url") or "", "handmatig": True}
            continue
        found = (monitor or {}).get(name) or {}
        out[name] = {
            "waarde": found.get("waarde") or ("onbekend" if name == "inschrijving_status" else ""),
            "bron_zin": found.get("bron_zin", ""),
            "bron_url": found.get("bron_url", ""),
            "handmatig": False,
        }
    return out

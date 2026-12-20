"""Coordinates of start places and the list of Dutch towns for "within X km of ...".

Both come from the free PDOK Locatieserver (Dutch government, no account needed).

- Per race: the coordinates of its 'plaats' (within its 'provincie'). Found coordinates are kept in
  data/plaatsen.json, so each place is looked up only once. Put 'lat' and 'lon' in an event file
  to set a start place by hand; that always wins.
- The town list (site/woonplaatsen.json) goes with the site. The visitor's browser compares it with
  the races, so a visitor's own town is never sent anywhere. Refresh it now and then with:
      python -m loopjespost.plaatsen
"""
from __future__ import annotations

import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from .merk import ROOT

PDOK = "https://api.pdok.nl/bzk/locatieserver/search/v3_1/free"
HEADERS = {"User-Agent": "Loopseintje-sitebouw"}


def _get(params: dict) -> dict:
    url = PDOK + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _point(wkt: str) -> tuple[float, float]:
    lon, lat = (float(x) for x in re.findall(r"-?\d+\.\d+", wkt)[:2])
    return round(lat, 4), round(lon, 4)


# Names people use that differ from the official ones at PDOK.
OFFICIEEL = {"den haag": "'s-Gravenhage", "den bosch": "'s-Hertogenbosch"}
PROVINCIE = {"friesland": "fryslân"}


def zoek(plaats: str, provincie: str = "") -> tuple[float, float] | None:
    """Coordinates of a town, or None. With a provincie, only a town in that province counts."""
    plaats = OFFICIEEL.get(plaats.lower(), plaats)
    provincie = PROVINCIE.get(provincie.lower(), provincie)
    docs = _get({"q": plaats, "fq": "type:woonplaats", "rows": 20,
                 "fl": "woonplaatsnaam,provincienaam,centroide_ll"})["response"]["docs"]
    for d in docs:
        if d["woonplaatsnaam"].lower() == plaats.lower() and (
                not provincie or d["provincienaam"].lower() == provincie.lower()):
            return _point(d["centroide_ll"])
    return None


def coordinaten(events: list[dict], cache_path: Path, lookup=zoek) -> dict[str, tuple[float, float]]:
    """{event id: (lat, lon)} for every race whose start place is known.

    New places are looked up and added to the cache. Without internet the site still builds:
    races whose place is not in the cache just get no distance.
    """
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    changed, out = False, {}
    for e in events:
        if e.get("lat") not in (None, "") and e.get("lon") not in (None, ""):
            out[e["id"]] = (float(e["lat"]), float(e["lon"]))
            continue
        key = f"{e['plaats']}|{e.get('provincie') or ''}"
        if key not in cache:
            try:
                found = lookup(e["plaats"], e.get("provincie") or "")
            except Exception as err:  # no internet, PDOK down: try again next build
                print(f"Plaats '{e['plaats']}' niet opgezocht: {err}")
                continue
            cache[key] = list(found) if found else None
            changed = True
            if not found:
                print(f"Plaats '{e['plaats']}' ({e.get('provincie')}) niet gevonden bij PDOK; zet lat en lon in events/{e['id']}.yaml")
        if cache.get(key):
            out[e["id"]] = tuple(cache[key])
    if changed:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(dict(sorted(cache.items())), ensure_ascii=False, indent=1) + "\n",
                              encoding="utf-8")
    return out


PROVINCIE_KORT = {"Drenthe": "Dr", "Flevoland": "Fl", "Friesland": "Fr", "Fryslân": "Fr", "Gelderland": "Gld",
                  "Groningen": "Gr", "Limburg": "L", "Noord-Brabant": "NB", "Noord-Holland": "NH",
                  "Overijssel": "Ov", "Utrecht": "U", "Zeeland": "Z", "Zuid-Holland": "ZH"}


def maak_woonplaatsen(out: Path) -> int:
    """All Dutch towns as [name, province abbreviation, lat, lon], sorted by name."""
    rows, start = [], 0
    while True:
        resp = _get({"q": "*:*", "fq": "type:woonplaats", "rows": 100, "start": start, "sort": "id asc",
                     "fl": "woonplaatsnaam,provincienaam,centroide_ll"})["response"]
        for d in resp["docs"]:
            lat, lon = _point(d["centroide_ll"])
            rows.append([d["woonplaatsnaam"], PROVINCIE_KORT.get(d["provincienaam"], d["provincienaam"]),
                         round(lat, 3), round(lon, 3)])
        start += 100
        if start >= resp["numFound"]:
            break
    # Also findable under the name people use ("Den Haag" for 's-Gravenhage).
    for gewoon, officieel in OFFICIEEL.items():
        rows += [[gewoon.title(), *r[1:]] for r in rows if r[0] == officieel]
    rows.sort(key=lambda r: (r[0].lower(), r[1]))
    out.write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return len(rows)


if __name__ == "__main__":
    n = maak_woonplaatsen(ROOT / "site" / "woonplaatsen.json")
    print(f"{n} woonplaatsen opgeslagen in site/woonplaatsen.json")
    sys.exit(0)

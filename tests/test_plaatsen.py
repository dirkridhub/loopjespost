import json

from loopjespost.plaatsen import coordinaten


def test_coordinates_cached_and_hand_set_wins(tmp_path):
    cache = tmp_path / "plaatsen.json"
    asked = []

    def lookup(plaats, provincie):
        asked.append(plaats)
        return {"Velp": (52.0, 5.99)}.get(plaats)

    events = [
        {"id": "posbankloop", "plaats": "Velp", "provincie": "Gelderland"},
        {"id": "nergens", "plaats": "Nergenshuizen", "provincie": "Gelderland"},
        {"id": "handmatig", "plaats": "Velp", "provincie": "Gelderland", "lat": 51.5, "lon": 5.5},
    ]
    out = coordinaten(events, cache, lookup)
    assert out == {"posbankloop": (52.0, 5.99), "handmatig": (51.5, 5.5)}
    assert json.loads(cache.read_text())["Velp|Gelderland"] == [52.0, 5.99]

    asked.clear()
    coordinaten(events, cache, lookup)
    assert asked == []  # both places are in the cache now (also the one that was not found)


def test_no_internet_still_builds(tmp_path):
    def lookup(plaats, provincie):
        raise OSError("geen internet")

    assert coordinaten([{"id": "a", "plaats": "Velp", "provincie": "Gelderland"}], tmp_path / "c.json", lookup) == {}
    assert not (tmp_path / "c.json").exists()

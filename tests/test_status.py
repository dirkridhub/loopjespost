import datetime as dt

from loopjespost.status import effective_status

MONITOR = {
    "datum_loopje": {"waarde": "2027-07-11", "bron_zin": "Zondag 11 juli 2027", "bron_url": "https://x.nl/"},
    "inschrijving_status": {"waarde": "vol", "bron_zin": "Andere afstanden zitten VOL", "bron_url": "https://x.nl/"},
    "inschrijving_opent_datum": {"waarde": "", "bron_zin": "", "bron_url": ""},
    "inschrijving_opent_tijd": {"waarde": "", "bron_zin": "", "bron_url": ""},
}


def test_monitor_values_are_used_when_nothing_is_filled_in():
    out = effective_status({"inschrijving": {"status": None}}, MONITOR)
    assert out["inschrijving_status"]["waarde"] == "vol"
    assert out["inschrijving_status"]["handmatig"] is False


def test_correction_in_event_file_wins_even_when_it_says_unknown():
    event = {
        "datum_loopje": None,
        "inschrijving": {"status": "onbekend"},
        "bron": {"url": "https://x.nl/", "zin": "Dirk: inschrijfpagina gaat nog over 2026."},
    }
    out = effective_status(event, MONITOR)
    assert out["inschrijving_status"] == {
        "waarde": "onbekend", "bron_zin": "Dirk: inschrijfpagina gaat nog over 2026.",
        "bron_url": "https://x.nl/", "handmatig": True,
    }
    assert out["datum_loopje"]["waarde"] == "2027-07-11"  # not corrected, so the monitor's value


def test_dates_from_yaml_become_text():
    out = effective_status({"datum_loopje": dt.date(2027, 7, 11)}, None)
    assert out["datum_loopje"]["waarde"] == "2027-07-11"
    assert out["inschrijving_status"]["waarde"] == "onbekend"

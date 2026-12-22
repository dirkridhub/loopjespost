"""Registration that opens without a date we knew: one "now open" mail, and never more than two in total."""
import datetime as dt

from loopjespost import loopjes as lj
from loopjespost.monitor import note_opening
from loopjespost.verzend import database_nodig, ronde
from test_aanmelden import at, boek, confirmed, lijst, post, race  # noqa: F401 (fixtures)

OPEN_PAGE = "<p>De inschrijving is geopend!</p>"


def opened(**kw):
    base = {"status": "open", "opent_datum": "", "bron_zin": "", "bron_url": "", "open_sinds": "2027-01-05",
            "status_zin": "De inschrijving is geopend!", "status_url": "https://deposbankloop.nl/",
            "status_handmatig": False}
    base.update(kw)
    return race(**base)


def go(boek, post, loopje, when, page=OPEN_PAGE):
    return ronde(lijst(loopje, made=when), boek, post, at(when), fetch=lambda url: page)["verzonden"]


def monitor(waarde):
    return {"status": {"inschrijving_status": {"waarde": waarde}}}


def test_monitor_remembers_the_day_it_saw_the_opening():
    event = {"id": "x"}
    s = note_opening(event, monitor("open"), monitor("onbekend"), "2027-01-05")
    assert s["open_sinds"] == "2027-01-05"
    assert note_opening(event, dict(s), s, "2027-01-06")["open_sinds"] == "2027-01-05"
    assert "open_sinds" not in note_opening(event, dict(s, **monitor("vol")), s, "2027-01-07")


def test_race_already_open_at_first_sight_or_before_this_feature_is_no_news():
    event = {"id": "x"}
    assert "open_sinds" not in note_opening(event, monitor("open"), {}, "2027-01-05")
    assert "open_sinds" not in note_opening(event, monitor("open"), monitor("open"), "2027-01-05")


def test_dirks_correction_counts_as_opening():
    before = note_opening({"id": "x"}, monitor("onbekend"), {}, "2027-01-04")
    event = {"id": "x", "inschrijving": {"status": "open"}}
    assert note_opening(event, dict(before), before, "2027-01-05")["open_sinds"] == "2027-01-05"


def test_follower_gets_one_mail_and_is_tidied_up_afterwards(boek, post):
    a = confirmed(boek)
    assert go(boek, post, opened(), "2027-01-05T06:30") == 0   # not at night
    assert go(boek, post, opened(), "2027-01-05T10:15") == 1
    mail = post.sent[-1]
    assert mail.subject == "De inschrijving van Posbankloop is nu open"
    assert "De inschrijving is geopend!" in mail.text and "List-Unsubscribe" in mail.headers
    assert go(boek, post, opened(), "2027-01-06T10:15") == 0
    go(boek, post, opened(), "2027-01-08T03:00")
    assert boek.via_sleutel(a["sleutel"])["loopjes"] == []


def test_date_found_after_the_opening_still_gives_a_mail(boek, post):
    confirmed(boek)
    late = opened(opent_datum="2027-01-01", bron_zin="Geopend op 1 januari", bron_url="https://deposbankloop.nl/")
    assert go(boek, post, late, "2027-01-05T03:00") == 0
    assert go(boek, post, late, "2027-01-05T10:00") == 1


def test_no_third_mail_after_the_normal_two(boek, post):
    confirmed(boek)
    page = "<p>Op vrijdag 1 januari 2027 openen we de inschrijving. De inschrijving is geopend!</p>"
    assert go(boek, post, race(), "2026-12-31T19:00", page) == 1
    assert go(boek, post, race(), "2027-01-01T07:00", page) == 1
    after = opened(opent_datum="2027-01-01", open_sinds="2027-01-01")
    for when in ("2027-01-01T12:00", "2027-01-02T12:00", "2027-01-03T12:00", "2027-01-04T12:00"):
        assert go(boek, post, after, when, page) == 0


def test_mail_is_held_when_the_page_no_longer_says_open(boek, post):
    confirmed(boek)
    assert go(boek, post, opened(), "2027-01-05T10:00", "<p>Vol!</p>") == 0
    assert "tegengehouden" in post.sent[-1].subject
    assert go(boek, post, opened(), "2027-01-05T11:00") == 1


def test_old_openings_and_past_races_stay_silent():
    assert lj.aan_de_beurt(opened(open_sinds=""), at("2027-01-05T10:00")) == []
    assert lj.aan_de_beurt(opened(), at("2027-01-08T10:00")) == []
    assert lj.aan_de_beurt(opened(datum_loopje="2027-01-04"), at("2027-01-05T10:00")) == []


def test_choosing_a_full_race_is_kept_for_next_year(boek, post):
    full = race(status="vol")
    early = confirmed(boek)
    late, _ = boek.aanmelden("laat@example.com", ["posbankloop"], at("2027-01-01T18:00"))
    boek.bevestig(late["bevestig_code"], at("2027-01-01T18:05"))
    go(boek, post, full, "2027-01-03T03:00")
    assert boek.via_sleutel(early["sleutel"])["loopjes"] == []
    assert boek.via_sleutel(late["sleutel"])["loopjes"] == ["posbankloop"]


def test_database_sleeps_between_hourly_retries():
    l = lijst(opened(), made="2027-01-05T10:20")
    assert database_nodig(l, at("2027-01-05T10:30"))      # fresh list: send at once
    assert not database_nodig(l, at("2027-01-05T11:30"))
    assert database_nodig(l, at("2027-01-05T12:00"))


def test_open_while_the_date_is_still_ahead_keeps_to_the_date(boek, post):
    confirmed(boek)
    l = opened(opent_datum="2027-01-08", opent_tijd="20:00", open_sinds="2027-01-05",
               bron_zin="Vrijdag 8 januari om 20:00", bron_url="https://deposbankloop.nl/")
    page = OPEN_PAGE + "Vrijdag 8 januari om 20:00"
    assert go(boek, post, l, "2027-01-05T10:00", page) == 0
    assert go(boek, post, l, "2027-01-07T19:00", page) == 1
    assert go(boek, post, l, "2027-01-08T19:00", page) == 1
    assert post.sent[-1].subject == "Vandaag om 20:00 opent de inschrijving van Posbankloop"
    assert go(boek, post, l, "2027-01-08T21:00", page) == 0

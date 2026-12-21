"""Sign up, confirm, send and unsubscribe, end to end, with an SQLite address book and a mail folder."""
import datetime as dt
import json
import re
from urllib.parse import parse_qs, urlparse

import pytest

from loopjespost import api, loopjes as lj
from loopjespost.adresboek import Adresboek, OngeldigAdres, verbind
from loopjespost.postbode import MapPostbode
from loopjespost.verzend import ronde

TZ = lj.TZ
PAGE = "<html><body><p>Op vrijdag 1 januari 2027 openen we de inschrijving.</p></body></html>"


def race(**kw):
    base = {"id": "posbankloop", "naam": "Posbankloop", "plaats": "Velp", "afstanden_km": [6, 15],
            "website": "https://deposbankloop.nl/", "inschrijfpagina": "", "verkoopt_vaak_uit": False,
            "datum_loopje": "2027-09-26", "status": "nog_niet_open", "opent_datum": "2027-01-01",
            "opent_tijd": "", "bron_zin": "Op vrijdag 1 januari 2027 openen we de inschrijving",
            "bron_url": "https://deposbankloop.nl/", "handmatig": False, "gecontroleerd_op": "2026-12-18"}
    base.update(kw)
    return base


def at(text):
    return dt.datetime.fromisoformat(text).replace(tzinfo=TZ)


@pytest.fixture
def boek(tmp_path):
    b = verbind(f"sqlite:///{tmp_path / 'boek.db'}")
    b.maak_tabellen()
    return b


@pytest.fixture
def post(tmp_path):
    return MapPostbode(tmp_path / "mails")


def confirmed(boek, email="loper@example.com", races=("posbankloop",)):
    abonnee, _ = boek.aanmelden(email, list(races), at("2026-12-20T10:00"))
    boek.bevestig(abonnee["bevestig_code"], at("2026-12-20T10:05"))
    return abonnee


# -- address book ------------------------------------------------------------------------------
def test_nothing_is_sent_before_the_link_is_clicked(boek):
    abonnee, send = boek.aanmelden(" Loper@Example.com ", ["posbankloop"], at("2026-12-20T10:00"))
    assert send and abonnee["email"] == "loper@example.com"
    assert boek.ontvangers("posbankloop", lj.VOORAF) == []
    boek.bevestig(abonnee["bevestig_code"], at("2026-12-20T10:05"))
    assert [r["email"] for r in boek.ontvangers("posbankloop", lj.VOORAF)] == ["loper@example.com"]


def test_signing_up_twice_gives_one_mail_per_ten_minutes(boek):
    _, first = boek.aanmelden("a@example.com", ["x"], at("2026-12-20T10:00"))
    _, again = boek.aanmelden("a@example.com", ["y"], at("2026-12-20T10:03"))
    _, later = boek.aanmelden("a@example.com", ["y"], at("2026-12-20T10:20"))
    assert (first, again, later) == (True, False, True)


def test_new_race_for_existing_subscriber_waits_for_confirmation(boek):
    abonnee = confirmed(boek, races=["posbankloop"])
    boek.aanmelden(abonnee["email"], ["stuwwalloop"], at("2026-12-21T10:00"))
    assert boek.via_sleutel(abonnee["sleutel"])["loopjes"] == ["posbankloop"]
    boek.bevestig(abonnee["bevestig_code"], at("2026-12-21T10:01"))
    assert boek.via_sleutel(abonnee["sleutel"])["loopjes"] == ["posbankloop", "stuwwalloop"]


def test_bad_address_is_refused(boek):
    with pytest.raises(OngeldigAdres):
        boek.aanmelden("geen-adres", ["x"], at("2026-12-20T10:00"))


def test_unsubscribe_everything_really_deletes(boek):
    abonnee = confirmed(boek)
    assert boek.afmelden(abonnee["sleutel"])
    assert boek.tellingen() == {"bevestigd": 0, "onbevestigd": 0, "per_loopje": {}}
    assert not boek.afmelden(abonnee["sleutel"])


def test_cleanup_follows_the_retention_periods(boek):
    boek.aanmelden("nooit@example.com", ["x"], at("2026-12-01T10:00"))
    abonnee = confirmed(boek, races=["posbankloop", "stuwwalloop"])
    out = boek.opruimen(at("2026-12-20T12:00"), afgelopen_loopjes=["posbankloop"])
    assert out["onbevestigd_verwijderd"] == 1
    assert boek.via_sleutel(abonnee["sleutel"])["loopjes"] == ["stuwwalloop"]


# -- when mails go out -------------------------------------------------------------------------
@pytest.mark.parametrize("tijd, voor, dag", [
    ("", "2026-12-31T19:00", "2027-01-01T07:00"),         # time unknown
    ("20:00", "2026-12-31T19:00", "2027-01-01T19:00"),    # evening: 1 hour before
    ("08:00", "2026-12-31T19:00", "2027-01-01T07:00"),    # morning: not before 07:00
    ("00:00", "2026-12-30T19:00", "2026-12-31T20:00"),    # midnight: both a day earlier
])
def test_mail_moments(tijd, voor, dag):
    plan = lj.planning(race(opent_tijd=tijd))
    assert plan[lj.VOORAF][0] == at(voor)
    assert plan[lj.DAG][0] == at(dag)


def test_no_mails_when_full_or_without_date():
    assert lj.aan_de_beurt(race(status="vol"), at("2026-12-31T19:05")) == []
    assert lj.aan_de_beurt(race(opent_datum=""), at("2026-12-31T19:05")) == []


def test_no_day_mail_after_opening_time():
    assert lj.aan_de_beurt(race(opent_tijd="20:00"), at("2027-01-01T20:01")) == []


# -- send round --------------------------------------------------------------------------------
def lijst(*races, made="2026-12-31T03:30"):
    return {"gemaakt_op": at(made).isoformat(), "loopjes": list(races)}


def test_round_sends_each_mail_once(boek, post):
    confirmed(boek)
    log = ronde(lijst(race()), boek, post, at("2026-12-31T19:05"), fetch=lambda url: PAGE)
    assert log["verzonden"] == 1
    mail = post.sent[0]
    assert mail.subject == "Morgen opent de inschrijving van Posbankloop"
    assert "List-Unsubscribe" in mail.headers and "afmelden?s=" in mail.text
    again = ronde(lijst(race()), boek, post, at("2026-12-31T19:20"), fetch=lambda url: PAGE)
    assert again["verzonden"] == 0
    day = ronde(lijst(race()), boek, post, at("2027-01-01T07:00"), fetch=lambda url: PAGE)
    assert day["verzonden"] == 1 and post.sent[-1].subject.startswith("Vandaag opent")


def test_round_holds_mail_when_the_sentence_is_gone_and_tells_dirk_once(boek, post):
    confirmed(boek)
    moved = "<p>De inschrijving is verschoven naar later.</p>"
    log = ronde(lijst(race()), boek, post, at("2026-12-31T19:05"), fetch=lambda url: moved)
    assert log["verzonden"] == 0 and log["tegengehouden"]
    assert [m.subject for m in post.sent] == ["[Loopseintje] Mail tegengehouden: Posbankloop"]
    ronde(lijst(race()), boek, post, at("2026-12-31T19:20"), fetch=lambda url: moved)
    assert len(post.sent) == 1  # no second alert
    ronde(lijst(race()), boek, post, at("2026-12-31T19:35"), fetch=lambda url: PAGE)
    assert post.sent[-1].to == "loper@example.com"  # sentence back: mail goes after all


def test_dirks_own_date_needs_no_page_check(boek, post):
    confirmed(boek)
    log = ronde(lijst(race(handmatig=True)), boek, post, at("2026-12-31T19:05"),
                fetch=lambda url: (_ for _ in ()).throw(AssertionError("should not fetch")))
    assert log["verzonden"] == 1


def test_old_race_list_raises_an_alarm(boek, post):
    ronde(lijst(made="2026-12-28T03:00"), boek, post, at("2026-12-31T19:05"), fetch=lambda url: PAGE)
    assert "niet bijgewerkt" in post.sent[0].subject


# -- the web script ------------------------------------------------------------------------------
@pytest.fixture
def web(tmp_path, monkeypatch, boek, post):
    path = tmp_path / "loopjes.json"
    path.write_text(json.dumps(lijst(race())), encoding="utf-8")
    monkeypatch.setattr(api, "_cache", {"boek": boek, "postbode": post,
                                        "lijst": json.loads(path.read_text()), "tot": 1e12})
    return post


def call(method, path, body=None, query=None, content_type="application/json"):
    return api.handle({"httpMethod": method, "path": path, "queryStringParameters": query or {},
                       "headers": {"Content-Type": content_type},
                       "body": json.dumps(body) if content_type == "application/json" and body else (body or "")})


def query_of(url):
    return {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}


def test_web_flow_sign_up_confirm_change_unsubscribe(web, boek):
    resp = call("POST", "/aanmelden", {"email": "loper@example.com", "loopjes": ["posbankloop", "bestaat-niet"]})
    assert resp["statusCode"] == 200 and json.loads(resp["body"])["ok"]
    mail = web.sent[-1]
    assert mail.subject == "Bevestig je aanmelding bij Loopseintje"
    confirm = re.search(r"\S+/bevestig\?\S+", mail.text).group(0)

    page = call("GET", "/bevestig", query=query_of(confirm))
    assert "Gelukt" in page["body"] and "Posbankloop" in page["body"]
    mine = re.search(r'href="([^"]+/mijn\?[^"]+)"', page["body"]).group(1).replace("&amp;", "&")
    sleutel = query_of(mine)["s"]

    # A GET only shows a button (mail scanners open links)
    assert "<button" in call("GET", "/afmelden", query={"s": sleutel})["body"]
    assert boek.via_sleutel(sleutel)

    saved = call("POST", "/mijn", "", {"s": sleutel}, "application/x-www-form-urlencoded")
    assert "Opgeslagen" in saved["body"] and boek.via_sleutel(sleutel)["loopjes"] == []

    gone = call("POST", "/afmelden", "", {"s": sleutel}, "application/x-www-form-urlencoded")
    assert "afgemeld" in gone["body"] and boek.via_sleutel(sleutel) is None


def test_one_click_unsubscribe_from_gmail(web, boek):
    abonnee = confirmed(boek)
    resp = call("POST", "/afmelden", "List-Unsubscribe=One-Click", {"s": abonnee["sleutel"], "klik": "1"},
                "application/x-www-form-urlencoded")
    assert resp["statusCode"] == 200 and boek.via_sleutel(abonnee["sleutel"]) is None


def test_bots_filling_the_hidden_field_get_no_mail(web):
    call("POST", "/aanmelden", {"email": "bot@example.com", "loopjes": ["posbankloop"], "website": "spam"})
    assert web.sent == []


def test_known_address_gets_the_same_answer(web, boek):
    confirmed(boek)
    resp = call("POST", "/aanmelden", {"email": "loper@example.com", "loopjes": ["posbankloop"]})
    assert json.loads(resp["body"])["bericht"].startswith("Check je mail")


# -- the site ----------------------------------------------------------------------------------
def test_site_builds_with_brand_and_races(tmp_path):
    from loopjespost.site import bouw
    out = bouw(out=tmp_path / "public", nu=at("2026-12-18T21:00"))
    index = (out / "index.html").read_text(encoding="utf-8")
    assert "Loopseintje" in index and "Ehrmann Posbankloop" in index and "{{" not in index
    assert "{{" not in (out / "privacy.html").read_text(encoding="utf-8")
    data = json.loads((out / "loopjes.json").read_text(encoding="utf-8"))
    assert {"posbankloop", "stuwwalloop"} <= {l["id"] for l in data["loopjes"]}


def test_database_url_uit_losse_scaleway_variabelen(monkeypatch):
    from loopjespost.adresboek import database_url

    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DB_HOST", raising=False)
    assert database_url() == "sqlite:///lokaal/adresboek.db"
    monkeypatch.setenv("DB_HOST", "abc.pg.sdb.fr-par.scw.cloud")
    monkeypatch.setenv("SCALEWAY_APPLICATION_ID", "app-id")
    monkeypatch.setenv("SCW_SECRET_KEY", "sl/eutel")  # SCW_ works too
    assert database_url() == "postgres://app-id:sl%2Feutel@abc.pg.sdb.fr-par.scw.cloud:5432/loopseintje?sslmode=require"
    monkeypatch.setenv("DATABASE_URL", "sqlite:///x.db")
    assert database_url() == "sqlite:///x.db"


def test_round_only_wakes_the_database_when_needed():
    from loopjespost.verzend import database_nodig

    l = lijst(race())
    assert not database_nodig(l, at("2026-12-31T12:00"))       # nothing due: database stays asleep
    assert database_nodig(l, at("2026-12-31T19:05"))           # mail the evening before
    assert database_nodig(l, at("2026-12-31T03:05"))           # daily tidy-up round
    assert database_nodig(lijst(race(), made="2026-12-29T03:30"), at("2026-12-31T12:00"))  # stale list


def test_mail_house_style_and_own_text(monkeypatch):
    from loopjespost import mails, merk as merkmod

    data = dict(merkmod.merk())
    data["mail_extra"] = {"dag_ervoor": "Mijn eigen grap."}
    data["sponsorregel"] = "Mogelijk gemaakt door de bakker."
    monkeypatch.setattr(mails, "merk", lambda: data)
    mail = mails.seintje("a@b.nl", "sleutel", race(), "voor", at("2027-01-01T20:00"))
    assert "Mijn eigen grap." in mail.text and "Mijn eigen grap." in mail.html
    assert "Mogelijk gemaakt door de bakker." in mail.html
    assert "#FFD21F" in mail.html and "loopseintje-woordmerk.png" in mail.html
    bevestig = mails.bevestiging("a@b.nl", "code", [race()])
    assert "Mijn eigen grap." not in bevestig.text  # only the mail it was meant for

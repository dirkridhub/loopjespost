"""The address book: who follows which race. Lives at Scaleway (PostgreSQL), never in GitHub.

Locally and in tests it uses an SQLite file, so you can try everything without an account.
The SQL is kept plain so it runs on both.
"""
from __future__ import annotations

import datetime as dt
import os
import re
import secrets
import sqlite3
import ssl
from urllib.parse import quote, unquote, urlparse

from .loopjes import DAG, OPEN

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CONFIRM_DAYS = 7               # unconfirmed sign-ups are removed after this (privacy advice)
RESEND_MINUTES = 10            # at most one confirmation mail per address per 10 minutes
MAX_SIGNUPS_PER_HOUR = 200     # brake against someone signing up thousands of strangers

SCHEMA = [
    """CREATE TABLE IF NOT EXISTS abonnees (
        id TEXT PRIMARY KEY,
        email TEXT UNIQUE NOT NULL,
        sleutel TEXT UNIQUE NOT NULL,
        bevestig_code TEXT UNIQUE NOT NULL,
        aangemeld_op TEXT NOT NULL,
        bevestigd_op TEXT,
        bevestigmail_op TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS volgt (
        abonnee_id TEXT NOT NULL,
        loopje_id TEXT NOT NULL,
        aangevraagd_op TEXT NOT NULL,
        bevestigd_op TEXT,
        PRIMARY KEY (abonnee_id, loopje_id)
    )""",
    """CREATE TABLE IF NOT EXISTS verzonden (
        abonnee_id TEXT NOT NULL,
        loopje_id TEXT NOT NULL,
        soort TEXT NOT NULL,
        op TEXT NOT NULL,
        PRIMARY KEY (abonnee_id, loopje_id, soort)
    )""",
    """CREATE TABLE IF NOT EXISTS meldingen (
        sleutel TEXT PRIMARY KEY,
        op TEXT NOT NULL
    )""",
]


class OngeldigAdres(ValueError):
    pass


class TeDruk(RuntimeError):
    pass


def tijd(moment: dt.datetime) -> str:
    """UTC timestamp as sortable text."""
    return moment.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def normaliseer(email: str) -> str:
    email = (email or "").strip().lower()
    if len(email) > 254 or not EMAIL.match(email):
        raise OngeldigAdres(email)
    return email


def scaleway(naam: str) -> str:
    """SCALEWAY_<naam>, or SCW_<naam> (the name the Scaleway tools use locally)."""
    waarde = os.environ.get(f"SCALEWAY_{naam}") or os.environ.get(f"SCW_{naam}")
    if not waarde:
        raise KeyError(f"SCALEWAY_{naam} ontbreekt")
    return waarde


def database_url(standaard: str = "sqlite:///lokaal/adresboek.db") -> str:
    """Where the address book is.

    DATABASE_URL if set. Otherwise, at Scaleway, built from DB_HOST (the database address),
    SCALEWAY_APPLICATION_ID and SCALEWAY_SECRET_KEY, so the secret key only has to be entered once.
    (Scaleway reserves names starting with SCW_ in functions; SCW_* still works locally.)
    Without either: the local test file.
    """
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    host = os.environ.get("DB_HOST")
    if host:
        gebruiker = quote(scaleway("APPLICATION_ID"), safe="")
        sleutel = quote(scaleway("SECRET_KEY"), safe="")
        naam = os.environ.get("DB_NAME", "loopseintje")
        return f"postgres://{gebruiker}:{sleutel}@{host}:5432/{naam}?sslmode=require"
    return standaard


def verbind(database_url: str):
    """sqlite:///pad/naar/bestand.db  or  postgres://gebruiker:sleutel@host:5432/naam"""
    if database_url.startswith("sqlite:///"):
        conn = sqlite3.connect(database_url[len("sqlite:///"):])
        return Adresboek(conn, "?")
    if database_url.startswith(("postgres://", "postgresql://")):
        import pg8000.dbapi

        u = urlparse(database_url)
        conn = pg8000.dbapi.connect(
            user=unquote(u.username or ""), password=unquote(u.password or ""),
            host=u.hostname, port=u.port or 5432, database=u.path.lstrip("/"),
            ssl_context=ssl.create_default_context(),
        )
        return Adresboek(conn, "%s")
    raise ValueError("DATABASE_URL moet met sqlite:/// of postgres:// beginnen")


class Adresboek:
    def __init__(self, conn, placeholder: str = "?"):
        self.conn = conn
        self.ph = placeholder

    # -- plumbing -------------------------------------------------------------------------
    def _q(self, sql: str, args: tuple = ()):
        cur = self.conn.cursor()
        cur.execute(sql.replace("?", self.ph), args)
        return cur

    def _rows(self, sql: str, args: tuple = ()) -> list[dict]:
        cur = self._q(sql, args)
        names = [c[0] for c in cur.description]
        return [dict(zip(names, row)) for row in cur.fetchall()]

    def _one(self, sql: str, args: tuple = ()) -> dict | None:
        rows = self._rows(sql, args)
        return rows[0] if rows else None

    def commit(self):
        self.conn.commit()

    def maak_tabellen(self):
        for sql in SCHEMA:
            self._q(sql)
        self.commit()

    # -- signing up -----------------------------------------------------------------------
    def aanmelden(self, email: str, loopjes: list[str], nu: dt.datetime) -> tuple[dict, bool]:
        """Store a sign-up as unconfirmed. Returns (subscriber, send_confirmation_mail).

        The same address signing up again gets the same treatment, so the page never reveals
        whether someone is already subscribed. New races wait until the link in the mail is clicked.
        """
        email = normaliseer(email)
        if not loopjes:
            raise ValueError("geen loopjes gekozen")
        recent = self._one("SELECT COUNT(*) AS n FROM abonnees WHERE aangemeld_op >= ?",
                           (tijd(nu - dt.timedelta(hours=1)),))
        abonnee = self._one("SELECT * FROM abonnees WHERE email = ?", (email,))
        if abonnee is None:
            if recent["n"] >= MAX_SIGNUPS_PER_HOUR:
                raise TeDruk()
            abonnee = {
                "id": secrets.token_hex(8), "email": email,
                "sleutel": secrets.token_urlsafe(24), "bevestig_code": secrets.token_urlsafe(24),
                "aangemeld_op": tijd(nu), "bevestigd_op": None, "bevestigmail_op": None,
            }
            self._q("INSERT INTO abonnees (id, email, sleutel, bevestig_code, aangemeld_op) VALUES (?, ?, ?, ?, ?)",
                    (abonnee["id"], email, abonnee["sleutel"], abonnee["bevestig_code"], abonnee["aangemeld_op"]))
        for loopje in loopjes:
            self._q("INSERT INTO volgt (abonnee_id, loopje_id, aangevraagd_op) VALUES (?, ?, ?) "
                    "ON CONFLICT DO NOTHING", (abonnee["id"], loopje, tijd(nu)))
        last = abonnee.get("bevestigmail_op")
        send = not last or last < tijd(nu - dt.timedelta(minutes=RESEND_MINUTES))
        if send:
            self._q("UPDATE abonnees SET bevestigmail_op = ? WHERE id = ?", (tijd(nu), abonnee["id"]))
        self.commit()
        return abonnee, send

    def bevestig(self, code: str, nu: dt.datetime) -> dict | None:
        abonnee = self._one("SELECT * FROM abonnees WHERE bevestig_code = ?", (code or "",))
        if abonnee is None:
            return None
        if not abonnee["bevestigd_op"]:
            self._q("UPDATE abonnees SET bevestigd_op = ? WHERE id = ?", (tijd(nu), abonnee["id"]))
        self._q("UPDATE volgt SET bevestigd_op = ? WHERE abonnee_id = ? AND bevestigd_op IS NULL",
                (tijd(nu), abonnee["id"]))
        self.commit()
        return self.via_sleutel(abonnee["sleutel"])

    # -- personal link --------------------------------------------------------------------
    def via_sleutel(self, sleutel: str) -> dict | None:
        abonnee = self._one("SELECT * FROM abonnees WHERE sleutel = ? AND bevestigd_op IS NOT NULL",
                            (sleutel or "",))
        if abonnee is None:
            return None
        rows = self._rows("SELECT loopje_id FROM volgt WHERE abonnee_id = ? AND bevestigd_op IS NOT NULL "
                          "ORDER BY loopje_id", (abonnee["id"],))
        abonnee["loopjes"] = [r["loopje_id"] for r in rows]
        return abonnee

    def zet_loopjes(self, sleutel: str, loopjes: list[str], nu: dt.datetime) -> dict | None:
        """Replace the races of a confirmed subscriber (via the personal link, no new confirmation)."""
        abonnee = self.via_sleutel(sleutel)
        if abonnee is None:
            return None
        for loopje in set(abonnee["loopjes"]) - set(loopjes):
            self._q("DELETE FROM volgt WHERE abonnee_id = ? AND loopje_id = ?", (abonnee["id"], loopje))
        for loopje in set(loopjes) - set(abonnee["loopjes"]):
            self._q("INSERT INTO volgt (abonnee_id, loopje_id, aangevraagd_op, bevestigd_op) VALUES (?, ?, ?, ?) "
                    "ON CONFLICT (abonnee_id, loopje_id) DO UPDATE SET bevestigd_op = excluded.bevestigd_op",
                    (abonnee["id"], loopje, tijd(nu), tijd(nu)))
        self.commit()
        return self.via_sleutel(sleutel)

    def afmelden(self, sleutel: str, loopje: str | None = None) -> bool:
        """One race, or everything. 'Everything' really deletes the address."""
        abonnee = self._one("SELECT id FROM abonnees WHERE sleutel = ?", (sleutel or "",))
        if abonnee is None:
            return False
        if loopje:
            self._q("DELETE FROM volgt WHERE abonnee_id = ? AND loopje_id = ?", (abonnee["id"], loopje))
        else:
            self._verwijder(abonnee["id"])
        self.commit()
        return True

    def verwijder_adres(self, email: str) -> bool:
        """For bounces, spam complaints and 'please delete my data' requests."""
        abonnee = self._one("SELECT id FROM abonnees WHERE email = ?", (normaliseer(email),))
        if abonnee is None:
            return False
        self._verwijder(abonnee["id"])
        self.commit()
        return True

    def _verwijder(self, abonnee_id: str):
        for table in ("volgt", "verzonden"):
            self._q(f"DELETE FROM {table} WHERE abonnee_id = ?", (abonnee_id,))
        self._q("DELETE FROM abonnees WHERE id = ?", (abonnee_id,))

    # -- sending --------------------------------------------------------------------------
    def ontvangers(self, loopje: str, soort: str) -> list[dict]:
        """Confirmed followers of a race that have not yet had this mail.

        The "now open" mail replaces the day mail, so whoever had that one is skipped: never more than two.
        """
        gehad = (soort, DAG) if soort == OPEN else (soort, soort)
        return self._rows(
            "SELECT a.id, a.email, a.sleutel FROM abonnees a JOIN volgt v ON v.abonnee_id = a.id "
            "WHERE v.loopje_id = ? AND v.bevestigd_op IS NOT NULL AND a.bevestigd_op IS NOT NULL "
            "AND NOT EXISTS (SELECT 1 FROM verzonden z WHERE z.abonnee_id = a.id "
            "AND z.loopje_id = v.loopje_id AND z.soort IN (?, ?)) ORDER BY a.id",
            (loopje, *gehad))

    def markeer_verzonden(self, abonnee_id: str, loopje: str, soort: str, nu: dt.datetime):
        self._q("INSERT INTO verzonden (abonnee_id, loopje_id, soort, op) VALUES (?, ?, ?, ?) "
                "ON CONFLICT DO NOTHING", (abonnee_id, loopje, soort, tijd(nu)))
        self.commit()

    def eerste_keer(self, sleutel: str, nu: dt.datetime) -> bool:
        """True the first time this key is seen. Used so Dirk gets each alert only once."""
        if self._one("SELECT 1 AS x FROM meldingen WHERE sleutel = ?", (sleutel,)):
            return False
        self._q("INSERT INTO meldingen (sleutel, op) VALUES (?, ?)", (sleutel, tijd(nu)))
        self.commit()
        return True

    # -- housekeeping (retention periods from the privacy advice) --------------------------
    def opruimen(self, nu: dt.datetime, afgelopen_loopjes: dict[str, dt.datetime]) -> dict:
        grens = tijd(nu - dt.timedelta(days=CONFIRM_DAYS))
        oud = self._rows("SELECT id FROM abonnees WHERE bevestigd_op IS NULL AND aangemeld_op < ?", (grens,))
        for row in oud:
            self._verwijder(row["id"])
        cur = self._q("DELETE FROM volgt WHERE bevestigd_op IS NULL AND aangevraagd_op < ?", (grens,))
        pending = cur.rowcount
        # After registration opened, the link to that race (and its sent-log) has done its job.
        links = 0
        for loopje, geopend in afgelopen_loopjes.items():
            links += self._q("DELETE FROM volgt WHERE loopje_id = ? AND aangevraagd_op < ?",
                             (loopje, tijd(geopend))).rowcount
            self._q("DELETE FROM verzonden WHERE loopje_id = ?", (loopje,))
        self._q("DELETE FROM meldingen WHERE op < ?", (tijd(nu - dt.timedelta(days=60)),))
        self.commit()
        return {"onbevestigd_verwijderd": len(oud), "losse_aanvragen_verwijderd": max(pending, 0),
                "afgelopen_koppelingen": max(links, 0)}

    def tellingen(self) -> dict:
        """Numbers only, never addresses: safe to print in logs."""
        totaal = self._one("SELECT COUNT(*) AS n FROM abonnees WHERE bevestigd_op IS NOT NULL")["n"]
        open_ = self._one("SELECT COUNT(*) AS n FROM abonnees WHERE bevestigd_op IS NULL")["n"]
        per = self._rows("SELECT loopje_id, COUNT(*) AS n FROM volgt WHERE bevestigd_op IS NOT NULL "
                         "GROUP BY loopje_id ORDER BY loopje_id")
        return {"bevestigd": totaal, "onbevestigd": open_, "per_loopje": {r["loopje_id"]: r["n"] for r in per}}

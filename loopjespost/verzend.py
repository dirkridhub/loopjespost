"""The send round. Runs every 15 minutes (a scheduled trigger at Scaleway).

Each round: read the public race list, see which mails are due, do the last check per race,
send to the followers who have not had that mail yet, and tidy up the address book.

Locally:  python -m loopjespost.verzend --nu 2026-12-31T19:05
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import sys
from typing import Callable

from . import mails
from .adresboek import Adresboek, database_url, verbind
from .controle import laatste_check
from .loopjes import OPEN, TZ, aan_de_beurt, afgelopen, lees_lijst
from .postbode import Postbode, uit_omgeving


def ronde(
    lijst: dict,
    boek: Adresboek,
    postbode: Postbode,
    nu: dt.datetime,
    fetch: Callable[[str], str],
) -> dict:
    """One send round. Returns counts only (never addresses), safe for logs."""
    log = {"verzonden": 0, "tegengehouden": [], "fouten": 0}
    gemaakt = dt.datetime.fromisoformat(lijst["gemaakt_op"])
    if nu - gemaakt > dt.timedelta(hours=36) and boek.eerste_keer(f"oude-lijst:{nu.date()}", nu):
        # Silence must stand out: the monitor or the site build has stopped.
        postbode.stuur(mails.melding("De lijst met lopen is niet bijgewerkt", [
            f"loopjes.json is gemaakt op {gemaakt.astimezone(TZ):%d-%m %H:%M}, meer dan 36 uur geleden.",
            "Kijk op GitHub bij Actions of de dagelijkse controle en het bouwen van de site nog lopen.",
            "Mails gaan wel door: vlak voor elke mail controleren we de site van de organisator opnieuw.",
        ]))
    for loopje in lijst["loopjes"]:
        for soort, deadline in aan_de_beurt(loopje, nu):
            ontvangers = boek.ontvangers(loopje["id"], soort)
            if not ontvangers:
                continue
            reden = laatste_check(loopje, fetch, soort)
            if reden:
                log["tegengehouden"].append(f"{loopje['id']}/{soort}: {reden}")
                dag = loopje["open_sinds"] if soort == OPEN else loopje["opent_datum"]
                if boek.eerste_keer(f"tegengehouden:{loopje['id']}:{soort}:{dag}", nu):
                    wat = ("Is de inschrijving echt open? Zet dan status: open" if soort == OPEN
                           else "Klopt de datum wel? Zet hem dan")
                    postbode.stuur(mails.melding(
                        f"Mail tegengehouden: {loopje['naam']}",
                        [f"De mail '{soort}' voor {loopje['naam']} ({len(ontvangers)} ontvangers) is niet verstuurd.",
                         f"Reden: {reden}.",
                         f"Elk{' uur' if soort == OPEN else 'e 15 minuten'} wordt het opnieuw geprobeerd, tot "
                         f"{deadline.astimezone(TZ):%d-%m %H:%M}. {wat} in "
                         f"events/{loopje['id']}.yaml (dat telt als jouw bevestiging).",
                         (loopje["naam"], loopje.get("bron_url") or loopje.get("website"))]))
                continue
            for r in ontvangers:
                try:
                    postbode.stuur(mails.seintje(r["email"], r["sleutel"], loopje, soort, deadline))
                except Exception as e:  # one bad address must not stop the rest
                    log["fouten"] += 1
                    print(f"FOUT bij versturen ({loopje['id']}/{soort}): {type(e).__name__}", file=sys.stderr)
                    continue
                boek.markeer_verzonden(r["id"], loopje["id"], soort, nu)
                log["verzonden"] += 1
    log["opgeruimd"] = boek.opruimen(nu, afgelopen(lijst["loopjes"], nu))
    return log


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Eén verzendronde")
    parser.add_argument("--nu", help="doe alsof het nu dit tijdstip is (JJJJ-MM-DDTUU:MM), voor testen")
    args = parser.parse_args(argv)
    nu = dt.datetime.fromisoformat(args.nu).replace(tzinfo=TZ) if args.nu else dt.datetime.now(TZ)
    print(ronde_uit_omgeving(nu))
    return 0


def database_nodig(lijst: dict, nu: dt.datetime) -> bool:
    """Only wake the address book when there is something to do.

    The Scaleway database costs money for 5 minutes after every visit, so a visit every
    quarter would keep it awake all day. It is needed when a mail is due, when the list
    is stale (to warn Dirk), and once a day for tidying up (the 03:00 round).
    """
    if nu.astimezone(TZ).hour == 3 and nu.astimezone(TZ).minute < 15:
        return True
    if nu - dt.datetime.fromisoformat(lijst["gemaakt_op"]) > dt.timedelta(hours=36):
        return True
    soorten = {soort for loopje in lijst["loopjes"] for soort, _ in aan_de_beurt(loopje, nu)}
    if soorten - {OPEN}:
        return True
    # "Now open" stays due for two days. Send right after a new list, then retry once an hour.
    vers = nu - dt.datetime.fromisoformat(lijst["gemaakt_op"]) < dt.timedelta(minutes=30)
    return OPEN in soorten and (vers or nu.minute < 15)


def ronde_uit_omgeving(nu: dt.datetime) -> dict:
    from .fetch import Fetcher

    lijst = lees_lijst(os.environ.get("LOOPJES_URL", "public/loopjes.json"))
    if not database_nodig(lijst, nu):
        return {"verzonden": 0, "overgeslagen": "niets aan de beurt"}
    boek = verbind(database_url())
    boek.maak_tabellen()
    return ronde(lijst, boek, uit_omgeving(), nu, Fetcher().get)


if __name__ == "__main__":
    sys.exit(main())

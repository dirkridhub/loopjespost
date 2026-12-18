"""Small admin tool for Dirk. Shows numbers, never a list of addresses.

    python -m loopjespost.beheer                 # how many subscribers, per race
    python -m loopjespost.beheer verwijder a@b.nl   # privacy request or bounce: delete one address

Uses DATABASE_URL (the Scaleway address book) or the local test file.
"""
import json
import os
import sys

from .adresboek import verbind


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    boek = verbind(os.environ.get("DATABASE_URL", "sqlite:///lokaal/adresboek.db"))
    boek.maak_tabellen()
    if argv[:1] == ["verwijder"] and len(argv) == 2:
        print("Verwijderd." if boek.verwijder_adres(argv[1]) else "Dit adres staat er niet in.")
        return 0
    print(json.dumps(boek.tellingen(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

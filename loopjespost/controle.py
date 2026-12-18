"""The last check just before a mail goes out: is the sentence the date came from still on the page?

Like a pilot's checklist: the monitor saw the date earlier, but we look again right before sending.
Free (no AI): if the organiser changed or removed the sentence, we hold the mail and tell Dirk.
"""
from __future__ import annotations

from typing import Callable

from .extract import main_text
from .monitor import _squash


def laatste_check(loopje: dict, fetch: Callable[[str], str]) -> str | None:
    """None when it is safe to send, otherwise the reason not to."""
    if loopje.get("handmatig"):
        return None  # Dirk filled in the date himself: his word counts
    zin, url = loopje.get("bron_zin"), loopje.get("bron_url")
    if not zin or not url:
        return "geen bronzin bekend om te controleren"
    try:
        text = main_text(fetch(url))
    except Exception as e:  # site down, robots.txt, timeout
        return f"pagina niet te laden ({str(e)[:120]})"
    if _squash(zin).strip(" .!?\"'") not in _squash(text):
        return f"de zin \"{zin}\" staat niet meer op {url}"
    return None

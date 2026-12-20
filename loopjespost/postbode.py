"""Who delivers the mail. Chosen with POSTBODE:

- scaleway: Scaleway Transactional Email (the real choice; needs a checked domain)
- smtp:     an ordinary mail account, e.g. Gmail with an app password (fine for a small test
            with friends, before there is a domain)
- map:      writes each mail as a file into a folder (local testing, nothing is sent)
"""
from __future__ import annotations

import json
import os
import re
import smtplib
import urllib.request
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from pathlib import Path

from .mails import Mail
from .merk import merk

TEM_URL = "https://api.scaleway.com/transactional-email/v1alpha1/regions/{region}/emails"


class Postbode:
    def stuur(self, mail: Mail) -> None:
        raise NotImplementedError


class MapPostbode(Postbode):
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.sent: list[Mail] = []

    def stuur(self, mail: Mail) -> None:
        self.sent.append(mail)
        n = len(list(self.folder.glob("*.eml"))) + 1
        safe = re.sub(r"[^a-z0-9]+", "-", mail.to.lower())
        (self.folder / f"{n:04d}-{safe}.eml").write_bytes(bytes(_message(mail)))


class SmtpPostbode(Postbode):
    def __init__(self, host: str, port: int, user: str, password: str):
        self.host, self.port, self.user, self.password = host, port, user, password

    def stuur(self, mail: Mail) -> None:
        # Port 587 with STARTTLS: Scaleway Functions block outgoing 25 and 465.
        with smtplib.SMTP(self.host, self.port, timeout=30) as smtp:
            smtp.starttls()
            smtp.login(self.user, self.password)
            smtp.send_message(_message(mail))


class ScalewayPostbode(Postbode):
    def __init__(self, secret_key: str, project_id: str, region: str = "fr-par"):
        self.secret_key, self.project_id, self.region = secret_key, project_id, region

    def stuur(self, mail: Mail) -> None:
        m = merk()
        body = {
            "from": {"email": m["afzender_email"], "name": m["afzender_naam"]},
            "to": [{"email": mail.to}],
            "subject": mail.subject,
            "text": mail.text,
            "html": mail.html,
            "project_id": self.project_id,
            "additional_headers": [{"key": k, "value": v} for k, v in
                                   {"Reply-To": m["contact_email"], **mail.headers}.items()],
        }
        if mail.send_before:
            body["send_before"] = mail.send_before.isoformat()
        req = urllib.request.Request(
            TEM_URL.format(region=self.region), data=json.dumps(body).encode("utf-8"), method="POST",
            headers={"X-Auth-Token": self.secret_key, "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            if resp.status >= 300:
                raise RuntimeError(f"Scaleway weigerde de mail ({resp.status})")


def _message(mail: Mail) -> EmailMessage:
    m = merk()
    msg = EmailMessage()
    msg["From"] = formataddr((m["afzender_naam"], m["afzender_email"]))
    msg["To"] = mail.to
    msg["Reply-To"] = m["contact_email"]
    msg["Subject"] = mail.subject
    msg["Message-ID"] = make_msgid(domain=m["afzender_email"].split("@")[-1])
    for key, value in mail.headers.items():
        msg[key] = value
    msg.set_content(mail.text)
    msg.add_alternative(mail.html, subtype="html")
    return msg


def uit_omgeving() -> Postbode:
    kind = os.environ.get("POSTBODE", "map")
    if kind == "scaleway":
        from .adresboek import scaleway

        return ScalewayPostbode(scaleway("SECRET_KEY"), scaleway("PROJECT_ID"),
                                os.environ.get("SCALEWAY_REGION", "fr-par"))
    if kind == "smtp":
        return SmtpPostbode(os.environ.get("SMTP_HOST", "smtp.gmail.com"), int(os.environ.get("SMTP_PORT", "587")),
                            os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
    if kind == "map":
        return MapPostbode(Path(os.environ.get("MAILMAP", "lokaal/mails")))
    raise ValueError(f"POSTBODE '{kind}' onbekend; kies scaleway, smtp of map")

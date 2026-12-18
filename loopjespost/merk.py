"""Name, addresses and URLs of the service, from merk.yaml. Nothing else may hard-code them."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = ["naam", "site_url", "api_url", "afzender_naam", "afzender_email", "contact_email", "eigenaar"]


@lru_cache(maxsize=1)
def merk() -> dict:
    path = Path(os.environ.get("MERK_BESTAND") or ROOT / "merk.yaml")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    for key in REQUIRED:
        if not data.get(key):
            raise ValueError(f"merk.yaml: '{key}' ontbreekt")
    # Environment variables win, so the deployed function can differ from local testing.
    for key in ("site_url", "api_url", "afzender_email", "afzender_naam", "contact_email"):
        env = os.environ.get(key.upper())
        if env:
            data[key] = env
    data["site_url"] = data["site_url"].rstrip("/")
    data["api_url"] = data["api_url"].rstrip("/")
    data.setdefault("slogan", "")
    data.setdefault("plausible_snippet", "")
    data.setdefault("maildienst", "Scaleway Transactional Email (Frankrijk)")
    return data

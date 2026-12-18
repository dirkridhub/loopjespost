"""Upload deploy/functie.zip to both Scaleway functions and deploy them.

    SCW_SECRET_KEY=... SCW_FUNCTIE_API=... SCW_FUNCTIE_VERZEND=... python deploy/zet_online.py

The two IDs are in the Scaleway console (Serverless Functions > your function > Settings).
Runs the same way from GitHub Actions, with these values as repository secrets.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

ZIP = Path(__file__).resolve().parent / "functie.zip"
BASE = "https://api.scaleway.com/functions/v1beta1/regions/{region}/functions/{id}"


def _call(method, url, key, body=None):
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"X-Auth-Token": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read() or b"{}")


def deploy(function_id: str, key: str, region: str, data: bytes):
    base = BASE.format(region=region, id=function_id)
    upload = _call("GET", f"{base}/upload-url?content_length={len(data)}", key)
    headers = {"Content-Type": "application/octet-stream", "Content-Length": str(len(data))}
    for name, values in (upload.get("headers") or {}).items():
        headers[name] = values[0] if isinstance(values, list) else values
    req = urllib.request.Request(upload["url"], data=data, method="PUT", headers=headers)
    urllib.request.urlopen(req, timeout=120).read()
    _call("POST", f"{base}/deploy", key, {})


def main() -> int:
    key = os.environ["SCW_SECRET_KEY"]
    region = os.environ.get("SCW_REGION", "fr-par")
    data = ZIP.read_bytes()
    for name in ("SCW_FUNCTIE_API", "SCW_FUNCTIE_VERZEND"):
        deploy(os.environ[name], key, region, data)
        print(f"{name}: geupload, wordt nu online gezet (duurt een paar minuten)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

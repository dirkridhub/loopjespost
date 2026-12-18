"""Entry points for Scaleway Serverless Functions.

- api:     the web script (sign up, confirm, unsubscribe, personal page). Public.
- verzend: one send round. Private, started every 15 minutes by a CRON trigger.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "package"))
sys.path.insert(0, HERE)
os.environ.setdefault("MERK_BESTAND", os.path.join(HERE, "merk.yaml"))


def api(event, context):
    from loopjespost import api as web

    return web.handle(event, context)


def verzend(event, context):
    from loopjespost.loopjes import TZ
    from loopjespost.verzend import ronde_uit_omgeving
    import datetime as dt
    import json

    log = ronde_uit_omgeving(dt.datetime.now(TZ))
    print(json.dumps(log, ensure_ascii=False))  # counts only, never addresses
    return {"statusCode": 200, "headers": {"Content-Type": "application/json"}, "body": json.dumps(log)}

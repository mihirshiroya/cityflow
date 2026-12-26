"""Send only fixed operational messages. Never log the secret webhook URL."""

import os
import sys
import http.client
import json
from urllib.parse import urlsplit


def alert(message):
    print("ALERT", message, file=sys.stderr, flush=True)
    endpoint = os.getenv("CITYFLOW_ALERT_URL")
    if not endpoint:
        return False
    try:
        url = urlsplit(endpoint)
        if url.scheme != "https" or not url.hostname or url.username or url.fragment:
            raise ValueError("invalid endpoint")
        client = http.client.HTTPSConnection(url.hostname, url.port, timeout=8)
        try:
            path = (url.path or "/") + ("?" + url.query if url.query else "")
            client.request(
                "POST",
                path,
                json.dumps({"text": "CityFlow synthetic pilot — " + message}),
                {"Content-Type": "application/json"},
            )
            status = client.getresponse().status
            if not 200 <= status < 300:
                raise RuntimeError("delivery rejected")
        finally:
            client.close()
        return True
    except Exception as exc:
        print("ALERT delivery failed", type(exc).__name__, file=sys.stderr)
        return False


if __name__ == "__main__":
    from dotenv import load_dotenv
    from cityflow.config import ROOT

    load_dotenv(ROOT / ".env")
    sys.exit(0 if alert("Test notification") else 1)

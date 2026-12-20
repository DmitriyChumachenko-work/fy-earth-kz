"""Tiny HTTP helper with retries (standard library only)."""
import json
import time
import urllib.request

USER_AGENT = "fy-earth-kz/0.1 (+https://github.com/DmitriyChumachenko-work/fy-earth-kz)"


def fetch(url, *, as_json=True, tries=3, timeout=60, pause=3.0, opener=urllib.request.urlopen):
    """GET ``url``; return parsed JSON or raw bytes. Retries on any error."""
    last = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with opener(req, timeout=timeout) as resp:
                data = resp.read()
            return json.loads(data.decode("utf-8")) if as_json else data
        except Exception as exc:  # noqa: BLE001 - network errors come in many shapes
            last = exc
            if attempt < tries - 1:
                time.sleep(pause)
    raise last

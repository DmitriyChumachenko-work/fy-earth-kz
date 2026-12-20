"""Parallel, resumable download of frames into ``out/<YYYYMMDD>/``."""
import csv
import os
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Iterable, List, Tuple

from .catalog import Frame
from .http import fetch


def plan(frames: Iterable[Frame], out: str, kind: str = "map") -> List[Tuple[str, str]]:
    jobs = []
    for f in frames:
        urls = {"map": [f.map_url], "layer": [f.layer_url], "both": [f.map_url, f.layer_url]}[kind]
        for url in filter(None, urls):
            jobs.append((url, os.path.join(out, f.day, url.rsplit("/", 1)[-1])))
    return jobs


def _one(job, get):
    url, path = job
    if os.path.exists(path):
        return "skip"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        data = get(url, as_json=False)
    except Exception as exc:  # noqa: BLE001
        return f"error: {exc}"
    tmp = path + ".part"
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.replace(tmp, path)  # never leave half-written files under the final name
    return "ok"


def download(jobs, threads: int = 8, get: Callable = fetch, progress=None):
    results = {"ok": 0, "skip": 0, "error": 0}
    with ThreadPoolExecutor(threads) as pool:
        for i, r in enumerate(pool.map(lambda j: _one(j, get), jobs), 1):
            results["error" if r.startswith("error") else r] += 1
            if progress:
                progress(i, len(jobs), r)
    return results


def write_index(frames: Iterable[Frame], path: str):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["product", "time_utc", "satellite", "instrument",
                    "min_lon", "max_lon", "min_lat", "max_lat", "layer_file"])
        for f in sorted(frames, key=lambda x: (x.product, x.time)):
            w.writerow([f.product, f.time.isoformat(), f.satellite, f.instrument, *f.bbox,
                        (f.layer_url or "").rsplit("/", 1)[-1]])

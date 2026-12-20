"""Command line: ``fy-earth products | download | animate``."""
import argparse
import os
import sys

from . import catalog
from .animate import build_gif, group_frames, title_for
from .download import download, plan, write_index
from .geo import BBox


def main(argv=None):
    ap = argparse.ArgumentParser(prog="fy-earth", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("products", help="list products available for Central Asia")

    d = sub.add_parser("download", help="download the latest time steps")
    d.add_argument("--last", type=int, default=1, help="time steps per product (15-min products: 8 = 2 h)")
    d.add_argument("--only", default="", help="comma-separated product codes, e.g. GCLR,CTH,DUST")
    d.add_argument("--kind", choices=["map", "layer", "both"], default="map")
    d.add_argument("--out", default="frames")
    d.add_argument("--threads", type=int, default=8)

    a = sub.add_parser("animate", help="build country-scale GIFs from downloaded maps")
    a.add_argument("--src", default="frames")
    a.add_argument("--out", default="animations")
    a.add_argument("--bbox", default="45.5,88.5,39,56", help="min_lon,max_lon,min_lat,max_lat")
    a.add_argument("--width", type=int, default=900)
    a.add_argument("--ms", type=int, default=300)
    a.add_argument("--utc-offset", type=int, default=5)

    args = ap.parse_args(argv)

    if args.cmd == "products":
        for p in catalog.find_products():
            print(f"{p.abbr:40s} {p.name}")
        return 0

    if args.cmd == "download":
        only = {x.strip() for x in args.only.split(",") if x.strip()}
        frames = []
        for p in catalog.find_products():
            if only and p.abbr not in only:
                continue
            try:
                frames += catalog.list_frames(p, last=args.last)
            except Exception as exc:  # noqa: BLE001
                print(f"! {p.abbr}: {exc}", file=sys.stderr)
        jobs = plan(frames, args.out, args.kind)
        print(f"{len(frames)} frames, {len(jobs)} files")
        res = download(jobs, args.threads,
                       progress=lambda i, n, r: i % 50 == 0 and print(f"{i}/{n}"))
        write_index(frames, os.path.join(args.out, "index.csv"))
        print(res)
        return 0 if res["error"] == 0 else 1

    if args.cmd == "animate":
        target = BBox.parse(args.bbox)
        for key, items in sorted(group_frames(args.src).items()):
            out = os.path.join(args.out, key.split("_CentralAsia")[0] + ".gif")
            n = build_gif(items, out, title_for(key), ms=args.ms, target=target,
                          width=args.width, utc_offset=args.utc_offset)
            print(("+ " if n else "- too few frames: ") + out + (f" ({n} frames)" if n else ""))
        return 0


if __name__ == "__main__":
    sys.exit(main())

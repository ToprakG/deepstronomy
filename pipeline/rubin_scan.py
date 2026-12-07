"""Scan Rubin/Fink coverage: where are there enough nights to link a TNO?

One conesearch per tile, asking only for the cheap columns: how many diaObjects Rubin has there
(each is one night of one moving thing, since Fink matches known objects separately) and when the
first one appeared. That is enough to find the fields with cadence, without downloading every
source of every object.

Usage:
    python pipeline/rubin_scan.py --step 15 --out data/rubin/scan.csv
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import orbitsift_fast  # noqa: E402

orbitsift_fast.install()

from orbitsift import net, rubin  # noqa: E402

CONE = 0.95          # deg, the radius that holds a 1 deg tile with its margin


def probe(ra, dec, start, stop):
    payload = {"ra": ra, "dec": dec, "radius": round(CONE * 3600), "startdate": start, "stopdate": stop,
               "columns": "r:diaObjectId,r:nDiaSources,f:firstDiaSourceMjdTaiFink", "output-format": "csv"}
    b = net.fetch(rubin.FINK + "conesearch", json.dumps(payload).encode(), {"Content-Type": "application/json"})
    rows = list(csv.DictReader(io.StringIO(b.decode())))
    if not rows:
        return 0, 0
    n = len(rows)
    try:
        first = np.array([float(r["firstDiaSourceMjdTaiFink"]) for r in rows if r.get("firstDiaSourceMjdTaiFink")])
        nights = len(np.unique(np.floor(first - 0.5))) if len(first) else 0
    except Exception:
        nights = 0
    return n, nights


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2024-01-01")
    ap.add_argument("--end", default="2026-12-07")
    ap.add_argument("--step", type=int, default=15)
    ap.add_argument("--decs", default="-40,-25,-10,5")
    ap.add_argument("--out", default="data/rubin/scan.csv")
    args = ap.parse_args()

    net.settings["contact"] = os.environ.get("ORBITSIFT_CONTACT", "")
    decs = [float(x) for x in args.decs.split(",")]
    out = []
    print(f"scan {args.start}..{args.end}, RA step {args.step}, decs {decs}", flush=True)
    for dec in decs:
        for ra in range(0, 360, args.step):
            try:
                n, nights = probe(ra + 0.5, dec, args.start, args.end)
            except Exception as e:  # noqa: BLE001
                print(f"  {ra:3d} {dec:+5.0f}  error {str(e)[:50]}", flush=True)
                continue
            out.append(dict(ra=ra + 0.5, dec=dec, n_objects=n, first_nights=nights))
            print(f"  {ra:3d} {dec:+5.0f}  objects {n:6d}  first-nights {nights:3d}", flush=True)

    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["ra", "dec", "n_objects", "first_nights"])
        w.writeheader()
        w.writerows(out)
    best = sorted(out, key=lambda r: -(r["first_nights"] * np.log1p(r["n_objects"])))[:10]
    print("\nbest tiles by nights x objects:")
    for r in best:
        print(f"  RA {r['ra']:6.1f}  Dec {r['dec']:+5.0f}  objects {r['n_objects']:6d}  nights {r['first_nights']:3d}")
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()

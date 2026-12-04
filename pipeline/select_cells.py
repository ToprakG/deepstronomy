"""Rank PS1 sky cells for a moving-object search.

Reads the inventory produced by ps1_inventory.py and applies the selection we
pre-registered in the plan:

    * low Galactic latitude      |b| < 10 deg
    * southern sky               dec < -20 deg
    * usable baseline            span_days > 1000
    * enough detections          rows > 200_000

Outputs a shortlist with an estimate of the download budget (~380 MB/cell).

Usage:
    python pipeline/select_cells.py data/pipeline/ps1_inventory_200.parquet
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pyarrow.parquet as pq
import pyarrow.compute as pc
import pyarrow as pa

DEFAULTS = dict(max_abs_b=10.0, max_dec=-20.0, min_span=1000.0, min_rows=200_000)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("inventory", nargs="?", default="data/pipeline/ps1_inventory_200.parquet")
    ap.add_argument("--max-abs-b", type=float, default=DEFAULTS["max_abs_b"])
    ap.add_argument("--min-abs-b", type=float, default=0.0)
    ap.add_argument("--max-dec", type=float, default=DEFAULTS["max_dec"])
    ap.add_argument("--min-span", type=float, default=DEFAULTS["min_span"])
    ap.add_argument("--min-rows", type=int, default=DEFAULTS["min_rows"])
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--ra-min", type=float, default=None)
    ap.add_argument("--ra-max", type=float, default=None)
    ap.add_argument("--dec-min", type=float, default=None)
    ap.add_argument("--dec-max", type=float, default=None)
    ap.add_argument("--out", default="data/pipeline/search_cells.parquet")
    args = ap.parse_args()

    t = pq.read_table(args.inventory)
    n0 = t.num_rows

    # drop rows missing the columns we need
    for col in ("glat", "dec", "span_days", "rows"):
        if col not in t.column_names:
            sys.exit(f"inventory is missing '{col}' — run ps1_inventory.py first")

    mask = pc.and_(
        pc.less(pc.abs(t["glat"]), args.max_abs_b),
        pc.and_(
            pc.greater_equal(pc.abs(t["glat"]), args.min_abs_b),
            pc.and_(
                pc.less(t["dec"], args.max_dec),
                pc.and_(
                    pc.greater(t["span_days"], args.min_span),
                    pc.greater(t["rows"], args.min_rows),
                ),
            ),
        ),
    )
    t = t.filter(mask)

    if args.ra_min is not None and args.ra_max is not None:
        t = t.filter(pc.and_(pc.greater_equal(t["ra"], args.ra_min),
                             pc.less_equal(t["ra"], args.ra_max)))
    if args.dec_min is not None and args.dec_max is not None:
        t = t.filter(pc.and_(pc.greater_equal(t["dec"], args.dec_min),
                             pc.less_equal(t["dec"], args.dec_max)))

    print(f"{n0:,} cells -> {t.num_rows:,} pass the selection")
    if t.num_rows == 0:
        print("nothing passed; loosen the cuts")
        return

    order = pc.sort_indices(t, sort_keys=[("rows", "descending")])
    t = t.take(order)
    top = t.slice(0, args.top)

    budget = sum(top["bytes"].to_pylist()) / 1e9
    print(f"\ntop {top.num_rows} cells  (est. download {budget:.1f} GB)\n")
    print(f"{'rows':>10} {'span_d':>7} {'glat':>6} {'ra':>7} {'dec':>7} {'MB':>6}  key")
    for r in top.to_pylist():
        print(f"{r['rows']:>10,} {r['span_days']:>7.0f} {r['glat']:>6.2f} "
              f"{r['ra']:>7.2f} {r['dec']:>7.2f} {r['bytes']/1e6:>6.0f}  "
              f"{r['key'].split('dataset/')[-1]}")

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(t, args.out, compression="zstd")
    print(f"\nwrote all {t.num_rows:,} passing cells -> {args.out}")


if __name__ == "__main__":
    main()

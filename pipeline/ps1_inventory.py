"""Inventory the Pan-STARRS1 detection HATS catalogue without downloading it.

For every partition we fetch only the parquet footer (a few KB via HTTP range),
which yields row count and per-row-group min/max statistics for `obsTime`.
That is enough to answer the only question that matters before searching:

    does this sky cell have a multi-year baseline?

Usage:
    python pipeline/ps1_inventory.py --limit 60 --workers 16
    python pipeline/ps1_inventory.py --workers 24            # full catalogue
"""

from __future__ import annotations

import argparse
import json
import re
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import fsspec
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

S3 = "https://stpubdata.s3.amazonaws.com/"
PREFIX = "panstarrs/ps1/public/hats/detection/detection/dataset/"
NS = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
KEY_RE = re.compile(r"Norder=(\d+)/Dir=(\d+)/Npix=(\d+)\.parquet$")


def list_partitions() -> list[dict]:
    """Enumerate every partition key, following continuation tokens."""
    fs = fsspec.filesystem("https")
    out, token, page = [], None, 0
    while True:
        params = {"list-type": "2", "prefix": PREFIX, "max-keys": "1000"}
        if token:
            params["continuation-token"] = token
        root = ET.fromstring(fs.cat_file(f"{S3}?{_qs(params)}"))
        for c in root.findall("s3:Contents", NS):
            key, size = c.find("s3:Key", NS).text, int(c.find("s3:Size", NS).text)
            m = KEY_RE.search(key)
            if not m:
                continue
            out.append({
                "key": key,
                "norder": int(m.group(1)),
                "npix": int(m.group(3)),
                "bytes": size,
            })
        tok = root.find("s3:NextContinuationToken", NS)
        token = tok.text if tok is not None else None
        page += 1
        if not token:
            break
        if page % 5 == 0:
            print(f"  listed {len(out):,} partitions ...", flush=True)
    return out


def _qs(d: dict) -> str:
    from urllib.parse import urlencode
    return urlencode(d)


def stats_for(part: dict) -> dict | None:
    """Fetch footer only; extract rows and obsTime span."""
    url = S3 + part["key"]
    try:
        with fsspec.filesystem("https").open(url, "rb") as f:
            pf = pq.ParquetFile(f)
            md = pf.metadata
            names = pf.schema_arrow.names
            jt = names.index("obsTime")
            lo, hi = np.inf, -np.inf
            for rg in range(md.num_row_groups):
                st = md.row_group(rg).column(jt).statistics
                if st is None:
                    continue
                lo, hi = min(lo, st.min), max(hi, st.max)
            filters = set()
            if "filterID" in names:
                jf = names.index("filterID")
                for rg in range(md.num_row_groups):
                    st = md.row_group(rg).column(jf).statistics
                    if st is not None:
                        filters.update(range(int(st.min), int(st.max) + 1))
            return {
                **part,
                "rows": md.num_rows,
                "rowgroups": md.num_row_groups,
                "mjd_min": None if lo == np.inf else float(lo),
                "mjd_max": None if hi == -np.inf else float(hi),
                "filters": sorted(filters),
            }
    except Exception as e:  # noqa: BLE001 - report and continue
        return {**part, "rows": None, "error": str(e)[:80]}


def add_sky_coords(rows: list[dict]) -> None:
    try:
        from astropy_healpix import healpix_to_lonlat
        from astropy.coordinates import SkyCoord
        import astropy.units as u
    except ImportError:
        return
    for r in rows:
        nside = 2 ** r["norder"]
        lon, lat = healpix_to_lonlat(r["npix"], nside, order="nested")
        c = SkyCoord(lon, lat, frame="icrs")
        r["ra"] = float(c.ra.deg)
        r["dec"] = float(c.dec.deg)
        r["glon"] = float(c.galactic.l.deg)
        r["glat"] = float(c.galactic.b.deg)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="0 = all")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--out", default="data/pipeline/ps1_inventory.parquet")
    args = ap.parse_args()

    t0 = time.time()
    print("listing partitions ...")
    parts = list_partitions()
    print(f"{len(parts):,} partitions, {sum(p['bytes'] for p in parts)/1e12:.2f} TB on disk")

    if args.limit:
        # stratify: take an evenly spaced subset so all sky regions are represented
        step = max(1, len(parts) // args.limit)
        parts = parts[::step][: args.limit]
        print(f"sampling {len(parts)} partitions")

    done, rows = 0, []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(stats_for, p): p for p in parts}
        for f in as_completed(futs):
            r = f.result()
            if r:
                rows.append(r)
            done += 1
            if done % 50 == 0:
                print(f"  {done}/{len(parts)}  {time.time()-t0:.0f}s", flush=True)

    add_sky_coords(rows)
    for r in rows:
        if r.get("mjd_min") is not None:
            r["span_days"] = r["mjd_max"] - r["mjd_min"]
        else:
            r["span_days"] = None

    table = pa.Table.from_pylist(rows)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, out, compression="zstd")

    ok = [r for r in rows if r.get("rows")]
    spans = np.array([r["span_days"] for r in ok if r["span_days"] is not None])
    print(f"\nwrote {out}  ({len(rows):,} rows, {time.time()-t0:.0f}s)")
    print(f"partitions with usable stats: {len(ok):,}")
    print(f"span_days: median={np.median(spans):.0f}  p80={np.percentile(spans,80):.0f}  max={spans.max():.0f}")
    good = [r for r in ok if (r["span_days"] or 0) > 730]
    print(f"partitions with >2 yr baseline: {len(good):,} / {len(ok):,} ({100*len(good)/max(1,len(ok)):.0f}%)")

    good.sort(key=lambda r: (-(r["span_days"] or 0), -(r["rows"] or 0)))
    print("\ntop cells by baseline (candidate search regions):")
    print(f"{'rows':>10} {'span_d':>7} {'filters':>8} {'ra':>8} {'dec':>8} {'glat':>7}")
    for r in good[:12]:
        print(f"{r['rows']:>10,} {r['span_days']:>7.0f} {str(r['filters']):>8} "
              f"{r.get('ra', float('nan')):>8.2f} {r.get('dec', float('nan')):>8.2f} "
              f"{r.get('glat', float('nan')):>7.2f}")


if __name__ == "__main__":
    main()

"""Correct-direction validation: for cells we already hold, which benchmark objects
were actually inside them at the times PS1 observed them, and are they detected?

The earlier approach picked cells from object positions sampled coarsely and never
checked that PS1 observed the cell while the object was inside it. This inverts the
question, which cannot have that bug.

Usage:
    python pipeline/validate_cells.py data/cell_41001.parquet [more cells...]
"""

from __future__ import annotations

import datetime
import glob
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import requests

DATE0 = datetime.datetime(2009, 5, 1)
MJD0 = 54952.0


def horizons_id(name: str) -> str:
    m = re.match(r"^\((\d+)\)", name.strip())
    return m.group(1) if m else name.strip()


def track(name: str):
    oid = horizons_id(name)
    url = ("https://ssd.jpl.nasa.gov/api/horizons.api?format=text"
           f"&COMMAND='{oid}'&OBJ_DATA='NO'&MAKE_EPHEM='YES'&EPHEM_TYPE='OBSERVER'"
           "&CENTER='500@399'&START_TIME='2009-05-01'&STOP_TIME='2014-04-01'"
           "&STEP_SIZE='1d'&QUANTITIES='1'&CSV_FORMAT='YES'")
    try:
        body = requests.get(url, timeout=120).text
        block = body.split("$$SOE")[1].split("$$EOE")[0]
    except Exception:  # noqa: BLE001
        return name, None
    ra, dec = [], []
    for line in block.strip().splitlines():
        p = [x.strip() for x in line.split(",")]
        if len(p) < 5 or not p[3] or not p[4]:
            continue
        a = p[3].split()
        sign = -1.0 if p[4].strip().startswith("-") else 1.0
        d = p[4].replace("+", " ").replace("-", " ").split()
        ra.append((float(a[0]) + float(a[1]) / 60 + float(a[2]) / 3600) * 15.0)
        dec.append(sign * (float(d[0]) + float(d[1]) / 60 + float(d[2]) / 3600))
    if not ra:
        return name, None
    return name, (np.arange(len(ra), dtype=float), np.array(ra), np.array(dec))


def main() -> None:
    paths = sys.argv[1:] or sorted(glob.glob("data/cell_*.parquet"))
    names = list(pd.read_json("data/pipeline/benchmark_confirmed.json")[0])
    with ThreadPoolExecutor(max_workers=4) as ex:
        tracks = dict(ex.map(track, names))
    tracks = {k: v for k, v in tracks.items() if v}
    print(f"tracks: {len(tracks)}/{len(names)}")

    grand_in, grand_hit = 0, 0
    for path in paths:
        df = pq.ParquetFile(path).read(
            columns=["ra", "dec", "obsTime", "filterID", "psfFlux"]).to_pandas()
        ra = df.ra.to_numpy(); dec = df.dec.to_numpy()
        ra_lo, ra_hi = ra.min() - 0.05, ra.max() + 0.05
        dec_lo, dec_hi = dec.min() - 0.05, dec.max() + 0.05
        ra_r, dec_r = np.radians(ra), np.radians(dec)
        print(f"\n{path}: {len(df):,} detections, "
              f"RA {ra_lo:.1f}-{ra_hi:.1f} Dec {dec_lo:.1f}-{dec_hi:.1f}")

        rows = []
        for name, (idx, ra_t, dec_t) in tracks.items():
            for night, g in df.groupby(np.floor(df.obsTime.values)):
                day = g.obsTime.median() - MJD0
                if day < 0 or day > len(ra_t) - 1:
                    continue
                pra = float(np.interp(day, idx, ra_t))
                pdec = float(np.interp(day, idx, dec_t))
                if not (ra_lo <= pra <= ra_hi and dec_lo <= pdec <= dec_hi):
                    continue
                sep = np.degrees(np.hypot((ra_r - np.radians(pra)) * np.cos(dec_r),
                                          dec_r - np.radians(pdec))) * 3600
                j = int(np.argmin(sep))
                rows.append(dict(name=name, night=night, sep=sep[j],
                                 mag=-2.5 * np.log10(g.psfFlux.iloc[j])))
        if not rows:
            print("  no benchmark object was inside this cell while it was observed")
            continue
        r = pd.DataFrame(rows)
        inside = r.groupby("name").size()
        hit = r[r.sep < 3.0].groupby("name").size()
        print(f"  objects inside during observations: {len(inside)}")
        for nm in inside.index:
            h = int(hit.get(nm, 0))
            print(f"    {nm:22s} nights inside={inside[nm]:2d}  detected={h:2d}")
            grand_in += int(inside[nm]); grand_hit += h
        print(f"  object-nights inside: {int(inside.sum())}, with detection: {int(hit.sum())}")

    print(f"\nTOTAL object-nights inside cells: {grand_in}   detected: {grand_hit}")
    if grand_in:
        print(f"recovery: {100*grand_hit/grand_in:.0f}%")


if __name__ == "__main__":
    main()

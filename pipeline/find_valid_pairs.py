"""Find object-cell pairs where the object is inside the cell *while PS1 observed it*.

The first attempt validated a pair where the object crossed the cell in 2009 but PS1
did not observe that cell until 2010-08, after it had left. This checks the time
condition against the inventory's per-cell MJD range.

Usage:
    python pipeline/find_valid_pairs.py
"""

from __future__ import annotations

import datetime
import json
import re
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import requests
import astropy.units as u
from astropy_healpix import lonlat_to_healpix

MJD0 = 54983.0          # 2009-06-01 (verified with astropy)
DATE0 = datetime.datetime(2009, 6, 1)


def horizons_id(name: str) -> str:
    m = re.match(r"^\((\d+)\)", name.strip())
    return m.group(1) if m else name.strip()


def track(name: str):
    oid = horizons_id(name)
    url = ("https://ssd.jpl.nasa.gov/api/horizons.api?format=text"
           f"&COMMAND='{oid}'&OBJ_DATA='NO'&MAKE_EPHEM='YES'&EPHEM_TYPE='OBSERVER'"
           "&CENTER='500@399'&START_TIME='2009-06-01'&STOP_TIME='2014-04-01'"
           "&STEP_SIZE='30d'&QUANTITIES='1'&CSV_FORMAT='YES'")
    try:
        t = requests.get(url, timeout=90).text
        b = t.split("$$SOE")[1].split("$$EOE")[0]
    except Exception:  # noqa: BLE001
        return name, None
    days, ra, dec = [], [], []
    for line in b.strip().splitlines():
        p = [x.strip() for x in line.split(",")]
        if len(p) < 5 or not p[3] or not p[4]:
            continue
        a = p[3].split()
        sign = -1.0 if p[4].strip().startswith("-") else 1.0
        d = p[4].replace("+", " ").replace("-", " ").split()
        try:
            dt = datetime.datetime.strptime(p[0][:11].strip(), "%Y-%b-%d")
        except ValueError:
            continue
        days.append((dt - DATE0).days + MJD0)
        ra.append((float(a[0]) + float(a[1]) / 60 + float(a[2]) / 3600) * 15.0)
        dec.append(sign * (float(d[0]) + float(d[1]) / 60 + float(d[2]) / 3600))
    if not days:
        return name, None
    return name, (np.array(days, float), np.array(ra), np.array(dec))


def main() -> None:
    names = list(pd.read_json("data/pipeline/benchmark_confirmed.json")[0])
    cells = pd.read_parquet("data/pipeline/ps1_inventory_full.parquet")
    cell_by = {(int(r.norder), int(r.npix)): r for _, r in cells.iterrows()}

    with ThreadPoolExecutor(max_workers=3) as ex:
        tracks = dict(ex.map(track, names))
    ok = {k: v for k, v in tracks.items() if v is not None}
    print(f"horizons tracks: {len(ok)}/{len(names)}")

    rows = []
    for name, (mjd, ra, dec) in ok.items():
        for norder in sorted(cells.norder.unique()):
            idx = lonlat_to_healpix(ra * u.deg, dec * u.deg, nside=2**int(norder), order="nested")
            for k, i in enumerate(idx):
                r = cell_by.get((int(norder), int(i)))
                if r is None or not (r.mjd_min <= mjd[k] <= r.mjd_max):
                    continue
                rows.append(dict(name=name, key=r.key, bytes=int(r.bytes), norder=int(norder),
                                 mjd=float(mjd[k]), ra=float(ra[k]), dec=float(dec[k])))
    df = pd.DataFrame(rows, columns=["name", "key", "bytes", "norder", "mjd", "ra", "dec"])
    df = df.drop_duplicates(["name", "key"]) if len(df) else df
    df.to_parquet("data/pipeline/valid_pairs.parquet", index=False)
    print(f"valid object-cell pairs: {len(df)}   objects {df.name.nunique()}   cells {df.key.nunique()}")
    if len(df):
        print("\ncheapest cells:")
        print(df.drop_duplicates("key").sort_values("bytes")[["name", "key", "bytes"]]
              .head(8).to_string(index=False))
        print(f"\ntotal download to cover every pair: {df.drop_duplicates('key').bytes.sum()/1e9:.1f} GB")


if __name__ == "__main__":
    main()

"""Map the confirmed benchmark objects to PS1 cells, and pick a cheap test set.

For each object we need (a) which cell it passes through during the survey and
(b) its position at the exact times PS1 observed that cell. Horizons provides
the positions; the cell catalogue provides the observation times.

Usage:
    python pipeline/plan_validation.py
"""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pyarrow.parquet as pq
import requests
import astropy.units as u
from astropy_healpix import lonlat_to_healpix, healpix_to_lonlat

EPOCHS = ["2009-07-01", "2009-12-01", "2010-05-01", "2010-10-01",
          "2011-03-01", "2011-08-01", "2012-01-01", "2012-06-01",
          "2012-11-01", "2013-04-01", "2013-09-01", "2014-02-01"]


def horizons_id(name: str) -> str:
    m = re.match(r"^\((\d+)\)", name.strip())
    return m.group(1) if m else name.strip()


def parse_ra(h):
    a = h.split()
    return (float(a[0]) + float(a[1]) / 60 + float(a[2]) / 3600) * 15.0


def parse_dec(d):
    sign = -1.0 if d.strip().startswith("-") else 1.0
    a = d.replace("+", " ").replace("-", " ").split()
    return sign * (float(a[0]) + float(a[1]) / 60 + float(a[2]) / 3600)


def query(name):
    oid = horizons_id(name)
    url = ("https://ssd.jpl.nasa.gov/api/horizons.api?format=text"
           f"&COMMAND='{oid}'&OBJ_DATA='NO'&MAKE_EPHEM='YES'&EPHEM_TYPE='OBSERVER'"
           "&CENTER='500@399'&START_TIME='2009-06-01'&STOP_TIME='2014-04-01'"
           "&STEP_SIZE='150d'&QUANTITIES='1'&CSV_FORMAT='YES'")
    try:
        body = requests.get(url, timeout=60).text
        block = body.split("$$SOE")[1].split("$$EOE")[0]
        pts = []
        for line in block.strip().splitlines():
            p = [x.strip() for x in line.split(",")]
            if len(p) >= 5 and p[3] and p[4]:
                pts.append((parse_ra(p[3]), parse_dec(p[4])))
        return name, pts
    except Exception:  # noqa: BLE001
        return name, None


def main() -> None:
    names = json.load(open("data/pipeline/benchmark_confirmed.json"))
    cells = pq.read_table("data/pipeline/cells_b20_40.parquet").to_pandas()
    cell_by_pix = {(int(r.norder), int(r.npix)): r for _, r in cells.iterrows()}

    with ThreadPoolExecutor(max_workers=6) as ex:
        res = dict(ex.map(query, names))

    rows = []
    for name, pts in res.items():
        if not pts:
            continue
        ra = np.array([p[0] for p in pts])
        dec = np.array([p[1] for p in pts])
        hits = {}
        for norder in sorted(cells.norder.unique()):
            idx = lonlat_to_healpix(ra * u.deg, dec * u.deg, nside=2**int(norder), order="nested")
            for k, i in enumerate(idx):
                key = (int(norder), int(i))
                if key in cell_by_pix:
                    hits.setdefault(key, []).append(k)
        for (norder, npix), ep in hits.items():
            r = cell_by_pix[(norder, npix)]
            rows.append(dict(name=name, norder=norder, npix=npix,
                             bytes=int(r.bytes), rows=int(r.rows), key=r.key,
                             epochs=len(ep)))

    import pandas as pd
    df = pd.DataFrame(rows)
    df.to_parquet("data/pipeline/object_cell_map.parquet", index=False)
    print(f"{len(df)} object-cell pairs for {df.name.nunique()} objects in {df.key.nunique()} cells")
    print(f"\ncells with the most benchmark objects:")
    g = df.groupby("key").agg(objects=("name", "nunique"), mb=("bytes", lambda s: s.iloc[0] / 1e6),
                              norder=("norder", "first")).sort_values("objects", ascending=False)
    print(g.head(12).to_string())
    cheap = g[g.mb < 400].head(10)
    print(f"\ncheapest useful cells (<400 MB):")
    print(cheap.to_string())


if __name__ == "__main__":
    main()

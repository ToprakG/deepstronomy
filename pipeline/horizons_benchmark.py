"""Accurate cell membership for the detectable benchmark objects, using JPL Horizons.

Two-body propagation drifts ~10-20 arcmin, which is significant against 0.9-degree
cells. Rather than integrate 8,000 bodies, query Horizons for the small set that is
actually bright enough to matter.

Usage:
    python pipeline/horizons_benchmark.py
"""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pyarrow.parquet as pq
import requests
import astropy.units as u
from astropy_healpix import lonlat_to_healpix

MAG_LIMIT = 21.8
EPOCHS = ["2009-07-01", "2009-12-01", "2010-05-01", "2010-10-01",
          "2011-03-01", "2011-08-01", "2012-01-01", "2012-06-01",
          "2012-11-01", "2013-04-01", "2013-09-01", "2014-02-01"]


def horizons_id(name: str) -> str:
    m = re.match(r"^\((\d+)\)", name.strip())
    if m:
        return m.group(1)
    return name.strip()


def parse_ra(h: str) -> float:
    a = h.split()
    return (float(a[0]) + float(a[1]) / 60 + float(a[2]) / 3600) * 15.0


def parse_dec(d: str) -> float:
    sign = -1.0 if d.strip().startswith("-") else 1.0
    a = d.replace("+", " ").replace("-", " ").split()
    return sign * (float(a[0]) + float(a[1]) / 60 + float(a[2]) / 3600)


def query(name: str):
    oid = horizons_id(name)
    url = ("https://ssd.jpl.nasa.gov/api/horizons.api?format=text"
           f"&COMMAND='{oid}'&OBJ_DATA='NO'&MAKE_EPHEM='YES'&EPHEM_TYPE='OBSERVER'"
           "&CENTER='500@399'&START_TIME='2009-06-01'&STOP_TIME='2014-04-01'"
           "&STEP_SIZE='150d'&QUANTITIES='1'&CSV_FORMAT='YES'")
    try:
        r = requests.get(url, timeout=60)
        body = r.text
        block = body.split("$$SOE")[1].split("$$EOE")[0]
        pts = []
        for line in block.strip().splitlines():
            parts = [p.strip() for p in line.split(",")]
            if len(parts) < 5:
                continue
            ra, dec = parts[3], parts[4]
            if not ra or not dec:
                continue
            pts.append((parse_ra(ra), parse_dec(dec)))
        return name, pts
    except Exception as e:  # noqa: BLE001
        return name, None


def main() -> None:
    bench = pq.read_table("data/pipeline/benchmark_objects.parquet").to_pandas()
    bright = bench[bench.min_mag < MAG_LIMIT].copy()
    print(f"benchmark objects brighter than r={MAG_LIMIT}: {len(bright)}")

    cells = pq.read_table("data/pipeline/cells_b20_40.parquet").to_pandas()
    cell_sets = {int(o): set(g.npix.astype(int)) for o, g in cells.groupby("norder")}

    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(query, bright.name.tolist()))

    found, failed = [], 0
    for name, pts in results:
        if not pts:
            failed += 1
            continue
        ra = np.array([p[0] for p in pts])
        dec = np.array([p[1] for p in pts])
        inside = False
        for norder, pix in cell_sets.items():
            idx = lonlat_to_healpix(ra * u.deg, dec * u.deg,
                                    nside=2**norder, order="nested")
            if any(int(i) in pix for i in idx):
                inside = True
                break
        if inside:
            found.append(name)

    print(f"queried {len(results)}, failed {failed}")
    print(f"\nconfirmed inside our cells by Horizons: {len(found)}")
    for n in found[:20]:
        print(f"  {n}")
    json.dump(found, open("data/pipeline/benchmark_confirmed.json", "w"), indent=1)
    print("\nwrote data/pipeline/benchmark_confirmed.json")


if __name__ == "__main__":
    main()

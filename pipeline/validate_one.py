"""Single-object validation: is a known TNO present in the PS1 catalogue where we predict?

The cheapest decisive test. Downloads one PS1 cell, predicts the object's position at
each PS1 exposure time from JPL Horizons, and looks for a detection nearby.

Usage:
    python pipeline/validate_one.py "2011 HO60" panstarrs/ps1/public/hats/detection/detection/dataset/Norder=5/Dir=10000/Npix=10964.parquet
"""

from __future__ import annotations

import sys

import numpy as np
import pyarrow.parquet as pq
import requests

BUCKET = "https://stpubdata.s3.amazonaws.com/"


def horizons_track(name: str):
    """Daily RA/Dec track over the PS1 window, for interpolation."""
    url = ("https://ssd.jpl.nasa.gov/api/horizons.api?format=text"
           f"&COMMAND='{name}'&OBJ_DATA='NO'&MAKE_EPHEM='YES'&EPHEM_TYPE='OBSERVER'"
           "&CENTER='500@399'&START_TIME='2009-05-01'&STOP_TIME='2014-04-01'"
           "&STEP_SIZE='1d'&QUANTITIES='1'&CSV_FORMAT='YES'")
    body = requests.get(url, timeout=120).text
    block = body.split("$$SOE")[1].split("$$EOE")[0]
    jd, ra, dec = [], [], []
    for line in block.strip().splitlines():
        p = [x.strip() for x in line.split(",")]
        if len(p) < 5 or not p[3] or not p[4]:
            continue
        a = p[3].split(); d = p[4].replace("+", " ").replace("-", " ").split()
        sign = -1.0 if p[4].strip().startswith("-") else 1.0
        jd.append(float(p[0]) if p[0].replace(".", "").isdigit() else np.nan)
        ra.append((float(a[0]) + float(a[1]) / 60 + float(a[2]) / 3600) * 15.0)
        dec.append(sign * (float(d[0]) + float(d[1]) / 60 + float(d[2]) / 3600))
    ra = np.array(ra); dec = np.array(dec)
    return np.arange(len(ra), dtype=float), ra, dec   # index = days since start


def main() -> None:
    name = sys.argv[1]
    key = sys.argv[2]
    path = f"data/cell_{abs(hash(key))%100000}.parquet"

    print(f"object: {name}")
    idx, ra_t, dec_t = horizons_track(name)
    print(f"  horizons track: {len(ra_t)} daily points")

    import os
    if not os.path.exists(path) or os.path.getsize(path) < 1e6:
        print(f"  downloading {key.split('dataset/')[-1]} ...")
        r = requests.get(BUCKET + key, stream=True, timeout=600)
        r.raise_for_status()
        with open(path, "wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
    df = pq.ParquetFile(path).read(columns=["ra", "dec", "obsTime", "filterID", "psfFlux", "psfQf"]).to_pandas()
    print(f"  cell: {len(df):,} detections, {df.obsTime.min():.0f}..{df.obsTime.max():.0f} MJD")

    df["night"] = np.floor(df.obsTime.values)
    ra_r = np.radians(df.ra.values); dec_r = np.radians(df.dec.values)

    hits, nights = 0, 0
    for night, g in df.groupby("night"):
        t_mid = g.obsTime.median()
        day = (t_mid - 54952.0)          # 2009-05-01 MJD
        if day < 0 or day > len(ra_t) - 2:
            continue
        nights += 1
        pra = np.interp(day, idx, ra_t)
        pdec = np.interp(day, idx, dec_t)
        sep = np.degrees(np.hypot((ra_r - np.radians(pra)) * np.cos(dec_r),
                                  dec_r - np.radians(pdec))) * 3600
        j = int(np.argmin(sep))
        if sep[j] < 3.0:
            hits += 1
            if hits <= 6:
                print(f"    {night:.0f}  sep={sep[j]:5.2f}\"  mag~{-2.5*np.log10(g.psfFlux.iloc[j]):.1f}")

    print(f"\nnights with a predicted position in this cell: {nights}")
    print(f"nights with a PS1 detection within 3\": {hits}")
    if nights:
        print(f"recovery: {100*hits/nights:.0f}%")


if __name__ == "__main__":
    main()

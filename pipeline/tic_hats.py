"""Order-agnostic TIC sampler from the HATS catalogue on S3.

The TIC HATS archive is variable-order: a given sky cell is stored at one order only
(Norder 1-6 here), 1,580 partitions in total. MAST cone queries are throttled, so this
builds a partition index once and answers cones locally.

Usage:
    python pipeline/tic_hats.py 348.65 23.0 2.0
"""

from __future__ import annotations

import json
import os
import sys

import fsspec
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

import astropy.units as u
from astropy_healpix import healpix_to_lonlat

BUCKET = "https://stpubdata.s3.amazonaws.com"
PREFIX = "tess/public/hats/tic/tic/dataset"
INDEX = "data/pipeline/tic_hats_index.json"
COLS = ["ID", "GAIA", "ra", "dec", "Tmag"]


def build_index(force: bool = False) -> dict:
    if os.path.exists(INDEX) and not force:
        return json.load(open(INDEX))
    fs = fsspec.filesystem("https")
    idx, token, page = {}, None, 0
    while True:
        from urllib.parse import urlencode
        q = {"list-type": "2", "prefix": PREFIX + "/", "max-keys": "1000"}
        if token:
            q["continuation-token"] = token
        xml = fs.cat_file(f"{BUCKET}/?{urlencode(q)}").decode()
        import re
        for m in re.finditer(r"<Key>([^<]*)</Key>[\s\S]*?<Size>(\d+)</Size>", xml):
            key, size = m.group(1), int(m.group(2))
            mm = re.search(r"Norder=(\d+)/Dir=\d+/Npix=(\d+)\.parquet$", key)
            if mm:
                idx[f"{int(mm.group(1))}:{int(mm.group(2))}"] = size
        nm = re.search(r"<NextContinuationToken>([^<]*)<", xml)
        token = nm.group(1) if nm else None
        page += 1
        if not token:
            break
    os.makedirs(os.path.dirname(INDEX), exist_ok=True)
    json.dump(idx, open(INDEX, "w"))
    return idx


def pixels_within(ra0, dec0, radius, norder):
    nside = 2 ** norder
    npix = 12 * nside * nside
    lon, lat = healpix_to_lonlat(np.arange(npix), nside, order="nested")
    dra = np.radians(lon.deg - ra0) * np.cos(np.radians(dec0))
    ddec = np.radians(lat.deg - dec0)
    sep = np.degrees(np.hypot(dra, ddec))
    pixrad = np.degrees(np.sqrt(4 * np.pi / npix))
    return np.nonzero(sep <= radius + pixrad)[0]


def sample(ra0, dec0, radius, tmag_lo=9.0, tmag_hi=13.5, n=None, seed=0, verbose=False):
    idx = build_index()
    orders = sorted({int(k.split(":")[0]) for k in idx})
    frames, bytes_hit = [], 0
    for order in orders:
        hits = [p for p in pixels_within(ra0, dec0, radius, order)
                if f"{order}:{int(p)}" in idx]
        if not hits:
            continue
        if verbose:
            print(f"  order {order}: {len(hits)} partitions, "
                  f"{sum(idx[f'{order}:{int(p)}'] for p in hits)/1e6:.0f} MB")
        for p in hits:
            d = int(p) // 10000
            url = f"{BUCKET}/{PREFIX}/Norder={order}/Dir={d}/Npix={int(p)}.parquet"
            try:
                with fsspec.filesystem("https").open(url, "rb") as f:
                    t = pq.ParquetFile(f).read(columns=COLS).to_pandas()
                frames.append(t)
                bytes_hit += idx[f"{order}:{int(p)}"]
            except Exception:  # noqa: BLE001
                continue
    if not frames:
        return pd.DataFrame(columns=COLS)
    df = pd.concat(frames, ignore_index=True).dropna(subset=["Tmag", "ra", "dec"])

    dra = np.radians(df.ra.values - ra0) * np.cos(np.radians(dec0))
    ddec = np.radians(df.dec.values - dec0)
    sep = np.degrees(np.hypot(dra, ddec))
    df = df[(sep <= radius) & (df.Tmag >= tmag_lo) & (df.Tmag <= tmag_hi)]
    df = df.drop_duplicates("ID")
    if n and len(df) > n:
        df = df.sample(n=n, random_state=seed)
    if verbose:
        print(f"  {bytes_hit/1e6:.0f} MB read, {len(df)} stars selected")
    return df.reset_index(drop=True)


if __name__ == "__main__":
    ra, dec, rad = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
    d = sample(ra, dec, rad, verbose=True)
    print(f"{len(d)} stars")
    print(d.head())

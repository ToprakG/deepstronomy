"""Headroom test for option 2: does SPOC leave single transits on the table?

Runs our single-transit filter over real SPOC FFI light curves from a late sector,
then asks two questions:

  1. do we recover the TOIs that are already known in this field?
  2. do we find events beyond them?

If (1) fails the filter is wrong. If (1) passes and (2) is empty, option 2 is a re-search.

Usage:
    python pipeline/spoc_headroom.py --sector 60 --n 150
"""

from __future__ import annotations

import argparse
import os
import warnings
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import requests

warnings.filterwarnings("ignore")

import astropy.io.fits as fits
from astroquery.mast import Catalogs, Observations
from tglc_search import detrend, single_transit

BUCKET = "https://stpubdata.s3.amazonaws.com/mast/hlsp/tess-spoc"
CACHE = "data/spoc"
THRESHOLD = 7.0


def spoc_url(tic, sector):
    s = str(int(tic)).zfill(16)
    path = "/".join(s[i:i + 4] for i in range(0, 16, 4))
    fn = f"hlsp_tess-spoc_tess_phot_{s}-s{sector:04d}_tess_v1_lc.fits"
    return f"{BUCKET}/s{sector:04d}/target/{path}/{fn}"


def build_sample(sector, radius, n, tmag_lo=9.0, tmag_hi=13.5):
    """TIC sample from the local HATS index (MAST cone queries get throttled)."""
    from tic_hats import sample as tic_sample
    import time as _t
    o = None
    for attempt in range(4):
        try:
            o = Observations.query_criteria(obs_collection="TESS",
                                            obs_id=f"tess-s{sector:04d}*",
                                            dataproduct_type="image")[0]
            break
        except Exception:
            _t.sleep(3 + 3 * attempt)
    if o is None:
        raise RuntimeError("MAST pointings query failed")
    ra, dec = float(o["s_ra"]), float(o["s_dec"])
    import os
    cache = f"data/pipeline/tic_samples/s{sector:04d}_{radius:.1f}_{tmag_lo}_{tmag_hi}.parquet"
    if os.path.exists(cache):
        sel = pd.read_parquet(cache)
    else:
        sel = tic_sample(ra, dec, radius, tmag_lo, tmag_hi, n=n, seed=sector)
        sel["ID"] = sel["ID"].astype(int)
        if len(sel):
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            sel.to_parquet(cache, index=False)
    return sel, ra, dec


def fetch(row, sector):
    os.makedirs(CACHE, exist_ok=True)
    path = f"{CACHE}/s{sector:04d}_{int(row['ID'])}.fits"
    if os.path.exists(path) and os.path.getsize(path) > 10000:
        return path
    try:
        r = requests.get(spoc_url(row["ID"], sector), timeout=180)
        if r.status_code != 200 or len(r.content) < 10000:
            return None
        open(path, "wb").write(r.content)
        return path
    except Exception:  # noqa: BLE001
        return None


def load(path):
    d = fits.open(path)[1].data
    t = np.array(d["TIME"], float)
    f = np.array(d["PDCSAP_FLUX"], float)
    q = np.array(d["QUALITY"])
    ok = np.isfinite(t) & np.isfinite(f) & (q == 0) & (f > 0)
    return t[ok], f[ok]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sector", type=int, default=60)
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--radius", type=float, default=0.35)
    args = ap.parse_args()

    sample, ra0, dec0 = build_sample(args.sector, args.radius, args.n)
    print(f"sector {args.sector} at RA={ra0:.1f} Dec={dec0:.1f}: {len(sample)} bright stars", flush=True)

    with ThreadPoolExecutor(max_workers=8) as ex:
        paths = list(ex.map(lambda r: fetch(r, args.sector), [r for _, r in sample.iterrows()]))
    got = [(s, p) for (_, s), p in zip(sample.iterrows(), paths) if p]
    print(f"fetched {len(got)} light curves", flush=True)

    rows = []
    for s, p in got:
        t, f = load(p)
        if len(t) < 400:
            continue
        t, fn, sigma = detrend(t, f)
        snr, depth, dhr, t0 = single_transit(t, fn, sigma)
        rows.append(dict(tic=int(s["ID"]), tmag=float(s["Tmag"]), n=len(t),
                         snr=snr, depth_ppm=depth, dur_hr=dhr, t0=t0))
    df = pd.DataFrame(rows)
    if df.empty:
        print("nothing usable")
        return
    print(f"\nsearched {len(df)} light curves; median peak SNR {df.snr.median():.2f}, "
          f"max {df.snr.max():.2f}")
    print(f"events above SNR {THRESHOLD}: {(df.snr > THRESHOLD).sum()}")

    # crossmatch against known TOIs
    tids = ",".join(str(t) for t in df.tic.tolist())
    q = ("https://exoplanetarchive.ipac.caltech.edu/TAP/sync?format=json&query="
         + requests.utils.quote(f"select tid,toi,tfopwg_disp,pl_orbper from toi where tid in ({tids})"))
    try:
        toi = pd.DataFrame(requests.get(q, timeout=120).json())
    except Exception:  # noqa: BLE001
        toi = pd.DataFrame()
    known = set(toi.tid.tolist()) if len(toi) else set()
    print(f"known TOIs among the sample: {len(known)}")
    if len(toi):
        print(toi.to_string(index=False))

    cand = df[df.snr > THRESHOLD].sort_values("snr", ascending=False)
    print(f"\nhigh-SNR events: {len(cand)}")
    for _, r in cand.iterrows():
        tag = "KNOWN TOI" if r.tic in known else "new"
        print(f"  TIC {int(r.tic):>12d} Tmag={r.tmag:5.2f} SNR={r.snr:5.1f} "
              f"depth={r.depth_ppm:8.0f} ppm dur={r.dur_hr:4.1f} hr  [{tag}]")

    df.to_parquet("data/pipeline/spoc_headroom.parquet", index=False)
    print("\nwrote data/pipeline/spoc_headroom.parquet")


if __name__ == "__main__":
    main()

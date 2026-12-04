"""Track B pilot: fetch faint-star TGLC light curves and search for single transits.

Niche: Tmag 13-16 hosts, periods longer than the 16-day limit of RAVEN, and single
transits that a multi-sector BLS search would miss.

Usage:
    python pipeline/tglc_search.py --sector 40 --n 120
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
from scipy.ndimage import median_filter
from tess_stars2px import tess_stars2px_function_entry

CACHE = "data/tglc"


def tglc_url(gaia, sector, cam, ccd):
    g = str(int(gaia)).zfill(16)
    p = "00" + g[:14]
    path = "/".join(p[i:i + 4] for i in range(0, 16, 4))
    fn = (f"hlsp_tglc_tess_ffi_gaiaid-{int(gaia)}-s{sector:04d}"
          f"-cam{cam}-ccd{ccd}_tess_v1_llc.fits")
    return (f"https://stpubdata.s3.amazonaws.com/mast/hlsp/tglc/"
            f"s{sector:04d}/cam{cam}-ccd{ccd}/{path}/{fn}")


def build_sample(sector: int, radius: float, n: int) -> pd.DataFrame:
    o = Observations.query_criteria(obs_collection="TESS", obs_id=f"tess-s{sector:04d}*",
                                    dataproduct_type="image")[0]
    ra, dec = float(o["s_ra"]), float(o["s_dec"])
    cat = Catalogs.query_criteria(catalog="TIC", objType="STAR",
                                  coordinates=f"{ra} {dec}", radius=radius)
    mag = np.array(cat["Tmag"], float)
    sel = cat[(mag >= 13.0) & (mag <= 16.0)].to_pandas()
    sel = sel[[c for c in ("ID", "GAIA", "Tmag", "ra", "dec", "Teff", "rad", "mass") if c in sel.columns]]
    sel = sel.dropna(subset=["GAIA"]).head(n)
    cams, ccds = [], []
    for _, r in sel.iterrows():
        res = tess_stars2px_function_entry(int(r["ID"]), float(r["ra"]), float(r["dec"]), sector)
        cams.append(int(res[4][0])); ccds.append(int(res[5][0]))
    sel["cam"] = cams; sel["ccd"] = ccds
    sel = sel[(sel.cam > 0) & (sel.ccd > 0)]
    return sel


def fetch(row, sector):
    os.makedirs(CACHE, exist_ok=True)
    path = f"{CACHE}/s{sector:04d}_{int(row['GAIA'])}.fits"
    if os.path.exists(path) and os.path.getsize(path) > 10000:
        return path
    url = tglc_url(row["GAIA"], sector, int(row["cam"]), int(row["ccd"]))
    try:
        r = requests.get(url, timeout=120)
        if r.status_code != 200 or len(r.content) < 10000:
            return None
        open(path, "wb").write(r.content)
        return path
    except Exception:  # noqa: BLE001
        return None


def load(path):
    d = fits.open(path)[1].data
    t = np.array(d["time"], float)
    f = np.array(d["cal_psf_flux"], float)
    flags = np.array(d["TGLC_flags"])
    ok = np.isfinite(t) & np.isfinite(f) & (flags == 0) & (f > 0)
    return t[ok], f[ok]


def detrend(t, f):
    """Rolling-median detrend with iterative outlier clipping and a robust scatter."""
    if len(t) < 200:
        return t, f / np.median(f), np.nan
    cad = np.median(np.diff(t))
    win = max(51, int(0.75 / cad) | 1)
    fn = f / median_filter(f, size=win, mode="nearest")
    med = np.median(fn)
    for _ in range(3):
        mad = 1.4826 * np.median(np.abs(fn - med))
        keep = np.abs(fn - med) < 5 * mad
        if keep.all():
            break
        t, fn = t[keep], fn[keep]
        med = np.median(fn)
    sigma = 1.4826 * np.median(np.abs(fn - med))
    return t, fn, sigma


def single_transit(t, fn, sigma, durations_hr=(2, 4, 6, 9, 12)):
    """Box-car matched filter with a red-noise aware uncertainty.

    The uncertainty at each duration is the scatter of the light curve binned to
    that duration, not sigma/sqrt(N). TESS light curves are correlated on hours,
    and ignoring that inflates every SNR.
    """
    cad = np.median(np.diff(t))
    if not np.isfinite(sigma) or sigma <= 0:
        return (0.0, 0.0, 0.0, np.nan)
    best = (0.0, 0.0, 0.0, np.nan)
    for dhr in durations_hr:
        nb = max(3, int(dhr / 24 / cad))
        if nb >= len(fn) - 1:
            continue
        nbin = len(fn) // nb
        if nbin < 20:
            continue
        binned = fn[: nbin * nb].reshape(nbin, nb).mean(axis=1)
        noise = 1.4826 * np.median(np.abs(binned - np.median(binned)))
        if noise <= 0:
            continue
        box = np.convolve(fn, np.ones(nb) / nb, mode="same")
        seg = box[nb:-nb]
        if len(seg) < 20:
            continue
        snr = (1.0 - seg) / noise
        k = int(np.argmax(snr))
        if snr[k] > best[0]:
            best = (float(snr[k]), float((1.0 - seg[k]) * 1e6), float(dhr), float(t[nb + k]))
    return best


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sector", type=int, default=40)
    ap.add_argument("--n", type=int, default=120)
    ap.add_argument("--radius", type=float, default=0.4)
    ap.add_argument("--inject", type=int, default=0)
    args = ap.parse_args()

    sample = build_sample(args.sector, args.radius, args.n)
    print(f"sector {args.sector}: {len(sample)} stars with 13<=Tmag<=16 to try", flush=True)

    with ThreadPoolExecutor(max_workers=8) as ex:
        paths = list(ex.map(lambda r: fetch(r, args.sector), [r for _, r in sample.iterrows()]))
    got = [(s, p) for (_, s), p in zip(sample.iterrows(), paths) if p]
    print(f"fetched {len(got)} light curves", flush=True)

    rows = []
    for s, p in got:
        t, f = load(p)
        if len(t) < 300:
            continue
        t, fn, sigma = detrend(t, f)
        snr, depth, dhr, t0 = single_transit(t, fn, sigma)
        rows.append(dict(tic=int(s["ID"]), tmag=float(s["Tmag"]), n=len(t),
                         snr=snr, depth_ppm=depth, dur_hr=dhr))
    df = pd.DataFrame(rows)
    if df.empty:
        print("no usable light curves")
        return
    print(f"\nsearched {len(df)} light curves")
    print(df[["tmag", "n", "snr", "depth_ppm", "dur_hr"]].describe().round(1).to_string())
    print("\ntop candidates by |SNR|:")
    print(df.reindex(df.snr.abs().sort_values(ascending=False).index)
          .head(8)[["tic", "tmag", "snr", "depth_ppm", "dur_hr"]].to_string(index=False))
    df.to_parquet("data/pipeline/tglc_pilot.parquet", index=False)
    print("\nwrote data/pipeline/tglc_pilot.parquet")


if __name__ == "__main__":
    main()

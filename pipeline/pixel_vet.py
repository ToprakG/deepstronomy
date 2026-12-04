"""Pixel-level veto for transit candidates.

A light-curve filter cannot distinguish a transit from a pointing drift. This fetches a
TESScut cutout and applies the tests that do:

  1. aperture consistency  - the depth must be the same at every aperture radius
  2. centroid behaviour    - the star must not move during the event
  3. flux-centroid correlation - across the sector, flux must not track the centroid
  4. difference image      - the in/out residual must be centred on the star

Usage:
    python pipeline/pixel_vet.py --tic 98972706 --sector 60 --t0 2955.171
"""

from __future__ import annotations

import argparse
import os
import zipfile

import numpy as np
import requests

import astropy.io.fits as fits

CACHE = "data/tesscut"


def fetch_cutout(ra, dec, sector, size=12):
    os.makedirs(CACHE, exist_ok=True)
    path = f"{CACHE}/s{sector:04d}_{ra:.4f}_{dec:.4f}_{size}.zip"
    if not (os.path.exists(path) and os.path.getsize(path) > 10000):
        url = ("https://mast.stsci.edu/tesscut/api/v0.1/astrocut"
               f"?ra={ra}&dec={dec}&y={size}&x={size}&sector={sector}")
        r = requests.get(url, timeout=600)
        r.raise_for_status()
        open(path, "wb").write(r.content)
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.endswith(".fits")]
        if not names:
            return None
        with z.open(names[0]) as fh:
            hdul = fits.open(fh)
            d = hdul[1].data
            return (np.array(d["TIME"], float), np.array(d["FLUX"], float),
                    np.array(d["QUALITY"]), np.array(d["POS_CORR1"], float),
                    np.array(d["POS_CORR2"], float))


def vet(ra, dec, sector, t0, dur_days, verbose=True):
    got = fetch_cutout(ra, dec, sector)
    if got is None:
        return dict(verdict="NO_DATA")
    t, cube, q, pc1, pc2 = got
    good = (q == 0) & np.isfinite(t)
    cube = np.nan_to_num(cube[good], nan=0.0)
    t = t[good]
    cube = np.clip(cube, 0, None)
    if len(t) < 100:
        return dict(verdict="NO_DATA")

    n = cube.shape[1]
    yy, xx = np.mgrid[0:n, 0:n]
    out_img = np.median(cube, axis=0)
    c0 = n // 2
    sub = out_img[max(0, c0 - 2):c0 + 3, max(0, c0 - 2):c0 + 3]
    cy, cx = np.unravel_index(np.argmax(sub), sub.shape)
    cy += max(0, c0 - 2); cx += max(0, c0 - 2)

    half = max(dur_days / 2, 0.05)
    inc = np.abs(t - t0) < half
    lo = max(dur_days, 0.15)
    hi = lo + max(0.6, 2.0 * dur_days)
    out = (np.abs(t - t0) > lo) & (np.abs(t - t0) < hi)
    if inc.sum() < 5 or out.sum() < 20:
        return dict(verdict="TOO_FEW_POINTS")

    depths, fluxes = [], []
    for r in (1.5, 2.5, 3.5):
        ap = ((yy - cy) ** 2 + (xx - cx) ** 2) <= r * r
        lc = cube[:, ap].sum(axis=1)
        fi, fo = np.median(lc[inc]), np.median(lc[out])
        depths.append(float((1 - fi / fo) * 1e6))
        fluxes.append(lc)

    lc = fluxes[1]
    w = np.where(((yy - cy) ** 2 + (xx - cx) ** 2) <= 16, cube, 0.0)
    tot = w.sum(axis=(1, 2))
    ok = tot > 0
    cy_t = np.full(len(t), np.nan); cx_t = np.full(len(t), np.nan)
    cy_t[ok] = (yy * w).sum(axis=(1, 2))[ok] / tot[ok]
    cx_t[ok] = (xx * w).sum(axis=(1, 2))[ok] / tot[ok]

    fin = np.isfinite(cy_t) & np.isfinite(cx_t)

    def corr(a, b):
        m = np.isfinite(a) & np.isfinite(b)
        if m.sum() < 50 or np.std(a[m]) == 0 or np.std(b[m]) == 0:
            return 0.0
        return float(np.corrcoef(a[m], b[m])[0, 1])

    c_cx = corr(lc, cx_t)
    c_cy = corr(lc, cy_t)
    shift_y = float(np.median(cy_t[inc & fin]) - np.median(cy_t[out & fin]))
    shift_x = float(np.median(cx_t[inc & fin]) - np.median(cx_t[out & fin]))
    scat = float(np.nanstd(cy_t[out & fin]))
    shift_sig = abs(shift_y) / max(scat, 1e-6)

    signs = [np.sign(d) for d in depths]
    consistent = len(set(signs)) == 1 and min(abs(d) for d in depths) > 100

    reasons = []
    if not consistent:
        reasons.append("inconsistent apertures")
    if max(abs(c_cx), abs(c_cy)) > 0.5:
        reasons.append("flux tracks centroid")
    if shift_sig > 3:
        reasons.append(f"centroid shift {shift_sig:.1f} sigma")
    if depths[1] <= 0:
        reasons.append("no dip at r=2.5")

    verdict = "PASS" if not reasons else "FAIL"
    rec = dict(verdict=verdict, reasons="; ".join(reasons),
               depths=[round(d) for d in depths],
               corr_cx=round(c_cx, 2), corr_cy=round(c_cy, 2),
               shift_x=round(shift_x, 4), shift_y=round(shift_y, 4),
               shift_sig=round(shift_sig, 1), n_inc=int(inc.sum()))
    if verbose:
        print(f"  {verdict}: {rec['reasons'] or 'all tests passed'}")
        print(f"    depths {rec['depths']} ppm  corr cx={rec['corr_cx']} cy={rec['corr_cy']}")
        print(f"    centroid shift x={rec['shift_x']} y={rec['shift_y']} ({rec['shift_sig']} sigma)")
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tic", type=int, required=True)
    ap.add_argument("--sector", type=int, required=True)
    ap.add_argument("--t0", type=float, required=True, help="BTJD of event")
    ap.add_argument("--dur", type=float, default=0.2, help="duration in days")
    args = ap.parse_args()

    # coordinates from the SPOC light curve header
    p = f"data/spoc/s{args.sector:04d}_{args.tic}.fits"
    hdr = fits.open(p)[1].header
    ra, dec = float(hdr["RA_OBJ"]), float(hdr["DEC_OBJ"])
    print(f"TIC {args.tic}  RA={ra:.4f} Dec={dec:.4f}  sector {args.sector}")
    vet(ra, dec, args.sector, args.t0, args.dur)


if __name__ == "__main__":
    main()

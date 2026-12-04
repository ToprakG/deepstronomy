"""Settle a TESS candidate: everything needed to decide planet / EB / blend / noise.

Runs the checks that killed the earlier candidates, in one place:

  1. host parameters (TIC): radius, Teff, parallax, luminosity class
  2. shape: flat-bottomed (U) versus grazing (V), by BIC
  3. geometry: does the event duration fit a transit of that star?
  4. catalogue: is it already a TOI?
  5. repetition: is the star observed in other sectors, and does the event repeat?

Usage:
    python pipeline/triage.py --sector 30 --tic 268532343
"""

from __future__ import annotations

import argparse
import glob
import os
import warnings

import numpy as np
import requests
from scipy.optimize import least_squares

warnings.filterwarnings("ignore")

import astropy.io.fits as fits
from astroquery.mast import Catalogs
from tglc_search import detrend, single_transit


def load_lc(path):
    d = fits.open(path)[1].data
    t = np.array(d["TIME"], float)
    f = np.array(d["PDCSAP_FLUX"], float)
    q = np.array(d["QUALITY"])
    ok = np.isfinite(t) & np.isfinite(f) & (q == 0) & (f > 0)
    t, f = t[ok], f[ok]
    o = np.argsort(t)
    return t[o], f[o]


def shape_bic(t, fn, sig, t0, dur_days):
    w = np.abs(t - t0) < max(1.8 * dur_days, 0.15)
    tt, ff = t[w], fn[w]
    n = len(tt)
    half0 = dur_days / 2

    def vmodel(p):
        depth, half = p
        x = np.abs(tt - t0)
        return 1.0 - depth * np.clip(1 - x / half, 0, None)

    def umodel(p):
        depth, half, ing = p
        x = np.abs(tt - t0)
        ing = min(ing, half)
        m = np.ones_like(tt)
        m[x <= half - ing] -= depth
        e = (x > half - ing) & (x < half)
        m[e] -= depth * (1 - (x[e] - (half - ing)) / ing)
        return m

    out = {}
    for name, mod, x0, lo, hi, k in [
        ("V", vmodel, [0.002, half0], [0, 0.02], [0.3, 0.8], 2),
        ("U", umodel, [0.002, half0, half0 * 0.2], [0, 0.02, 0.002], [0.3, 0.8, 0.3], 3),
    ]:
        try:
            r = least_squares(lambda p: (mod(p) - ff) / sig, x0,
                              bounds=(lo, hi), max_nfev=400)
            c2 = float(np.sum(r.fun ** 2))
            out[name] = (c2 + k * np.log(n), r.x)
        except Exception:  # noqa: BLE001
            out[name] = (np.inf, None)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sector", type=int, required=True)
    ap.add_argument("--tic", type=int, required=True)
    args = ap.parse_args()

    p = f"data/spoc/s{args.sector:04d}_{args.tic}.fits"
    if not os.path.exists(p):
        print(f"no cached light curve for {p}")
        return
    t, f = load_lc(p)
    t, fn, sig = detrend(t, f)
    snr, depth, dhr, t0 = single_transit(t, fn, sig)
    print(f"TIC {args.tic}  sector {args.sector}")
    print(f"  event: depth {depth:.0f} ppm, {dhr:g} h, SNR {snr:.1f}, t0 {t0:.2f}")
    print(f"  scatter: {sig*1e6:.0f} ppm, n={len(t)}")

    # 1 host
    try:
        c = Catalogs.query_criteria(catalog="TIC", ID=args.tic)
        r = c[0]
        teff = float(r["Teff"]) if np.isfinite(float(r["Teff"])) else None
        rad = float(r["rad"]) if np.isfinite(float(r["rad"])) else None
        plx = float(r["plx"]) if np.isfinite(float(r["plx"])) else None
        eplx = float(r["e_plx"]) if np.isfinite(float(r["e_plx"])) else None
        print(f"\n  host: Teff={teff} R={rad} R_sun  plx={plx}±{eplx} mas  class={r['lumclass']}")
    except Exception as e:  # noqa: BLE001
        rad = None
        print(f"  host: TIC lookup failed ({e})")

    # 2 shape
    bic = shape_bic(t, fn, sig, t0, dhr / 24.0)
    dv, du = bic["V"][0], bic["U"][0]
    print(f"\n  shape: BIC(V)={dv:.1f}  BIC(U)={du:.1f}  -> "
          f"{'flat (U)' if du < dv else 'grazing (V)'} preferred by {abs(du-dv):.1f}")

    # 3 geometry
    if rad:
        rp_rs = np.sqrt(max(depth, 1) * 1e-6)
        rp = rp_rs * rad
        a_min = rad * 0.00465  # R_sun -> AU
        p_min_days = 365.25 * a_min ** 1.5
        t_full_days = p_min_days / np.pi
        print(f"\n  geometry: Rp/Rs={rp_rs:.4f} -> Rp={rp:.2f} R_sun")
        print(f"            minimum orbit for this radius: a={a_min:.3f} AU, P={p_min_days:.1f} d")
        print(f"            a full transit at that period lasts ~{t_full_days:.1f} d"
              f" (observed {dhr/24:.3f} d)")
        if rad > 5 and dhr / 24 < 0.5:
            print("            -> RED GIANT with a short event: geometrically impossible as a full transit")

    # 4 TOI
    try:
        q = ("https://exoplanetarchive.ipac.caltech.edu/TAP/sync?format=json&query="
             + requests.utils.quote(f"select toi,tfopwg_disp,pl_orbper from toi where tid={args.tic}"))
        j = requests.get(q, timeout=60).json()
        print(f"\n  TOI: {j if j else 'not in catalogue'}")
    except Exception:  # noqa: BLE001
        print("\n  TOI: query failed")

    # 5 repetition
    others = [f for f in glob.glob(f"data/spoc/*_{args.tic}.fits")
              if f"s{args.sector:04d}_" not in f]
    if others:
        print(f"\n  other sectors available: {len(others)}")
        for f2 in others:
            t2, f2f = load_lc(f2)
            if len(t2) < 400:
                continue
            t2, fn2, sig2 = detrend(t2, f2f)
            s2, d2, h2, e2 = single_transit(t2, fn2, sig2)
            print(f"    {os.path.basename(f2)}: depth {d2:.0f} ppm, {h2:g} h, SNR {s2:.1f}")
    else:
        print("\n  repetition: no other sectors cached")


if __name__ == "__main__":
    main()

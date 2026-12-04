"""Shape-aware veto: is a candidate a transit or just stellar variability?

A box-car filter cannot tell a transit from a starspot. This fits two models to each
candidate window and compares them by BIC:

  transit  - a limb-darkened transit (batman), 4 free parameters
  smooth   - a Gaussian dip, 3 free parameters

The smooth model has fewer parameters, so the transit must earn its place. The
difference BIC_smooth - BIC_transit is reported as the shape score; positive means the
transit shape fits better than a smooth bump of the same depth.

Usage:
    python pipeline/shape_test.py --sector 60 --n 150
"""

from __future__ import annotations

import argparse
import glob
import os
import warnings

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

warnings.filterwarnings("ignore")

import batman

import sys
sys.path.insert(0, "pipeline")
from spoc_headroom import load as spoc_load
from tglc_search import detrend, single_transit


def trap_model(t, t0, depth, dur, ing):
    x = np.abs(t - t0)
    half = max(dur, 1e-4) / 2.0
    ing = min(max(ing, 1e-5), half * 0.9)
    m = np.ones_like(t)
    core = x <= (half - ing)
    edge = (x > half - ing) & (x < half)
    m[core] -= depth
    if ing > 0:
        m[edge] -= depth * (1.0 - (x[edge] - (half - ing)) / ing)
    return m


def gauss_model(t, t0, amp, sig):
    return 1.0 - amp * np.exp(-0.5 * ((t - t0) / sig) ** 2)


def fit_transit(t, f, sig, t0g, durg):
    def res(p):
        return (trap_model(t, *p) - f) / sig
    lo = [t0g - 0.3, 0.0, 0.005, 1e-4]
    hi = [t0g + 0.3, 0.4, 1.5, 0.5]
    x0 = [t0g, 0.01, durg, durg * 0.1]
    try:
        r = least_squares(res, x0, bounds=(lo, hi), max_nfev=200)
        return r.x, float(np.sum(r.fun ** 2))
    except Exception:  # noqa: BLE001
        return None, np.inf


def fit_gauss(t, f, sig, t0g):
    def res(p):
        return (gauss_model(t, *p) - f) / sig
    lo = [t0g - 0.3, 0.0, 0.005]
    hi = [t0g + 0.3, 0.4, 0.5]
    x0 = [t0g, 0.01, 0.1]
    try:
        r = least_squares(res, x0, bounds=(lo, hi), max_nfev=200)
        return r.x, float(np.sum(r.fun ** 2))
    except Exception:  # noqa: BLE001
        return None, np.inf


def poly_design(t, t0, dur, deg=6):
    """Smooth-model basis: polynomial in normalised time across the window."""
    x = (t - t0) / max(dur, 1e-4)
    return np.vstack([x ** k for k in range(deg + 1)]).T


def shape_score(t, f, sig, t0, dur):
    """Positive => a transit is preferred over a flexible smooth model.

    The smooth model is a degree-6 polynomial across the window, which can reproduce
    slow waves, dip-then-brighten systematics, and starspot structure. The transit
    model is the same polynomial plus a limb-darkened transit. The transit must earn
    its four extra parameters.
    """
    win = np.abs(t - t0) < max(1.8 * dur, 0.12)
    if win.sum() < 40:
        return np.nan, np.nan, np.nan
    tt, ff = t[win], f[win]
    n = len(tt)
    A = poly_design(tt, t0, dur)

    # smooth-only model
    coef, *_ = np.linalg.lstsq(A / sig, (ff - 1) / sig, rcond=None)
    r = (A @ coef) - (ff - 1)
    c2s = float(np.sum((r / sig) ** 2))

    # joint fit: polynomial + transit, alternating least squares
    def joint(p):
        dt, dur_t, ing = p
        trans = 1.0 - trap_model(tt, t0, dt, dur_t, ing)
        y = (ff - trans) + 1.0
        coef, *_ = np.linalg.lstsq(A / sig, (y - 1) / sig, rcond=None)
        pred = A @ coef + (trans - 1.0)
        return (pred - (ff - 1)) / sig

    best = (np.inf, None)
    for dt0 in (0.003, 0.01, 0.03):
        for ing0 in (0.02, 0.1):
            x0 = [dt0, dur, ing0 * dur]
            lo = [0.0, 0.3 * dur, 1e-4]
            hi = [0.5, 2.0 * dur, 0.5 * dur]
            try:
                res = least_squares(joint, x0, bounds=(lo, hi), max_nfev=120)
                c2 = float(np.sum(res.fun ** 2))
                if c2 < best[0]:
                    best = (c2, res.x)
            except Exception:  # noqa: BLE001
                pass
    if best[1] is None:
        return np.nan, np.nan, c2s
    c2t = best[0]
    bic_s = c2s + (7) * np.log(n)
    bic_t = c2t + (10) * np.log(n)
    return float(bic_s - bic_t), float(best[1][0]), c2s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sector", type=int, default=60)
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--sign", type=float, default=1.0, help="1 = dips, -1 = brightenings")
    args = ap.parse_args()

    files = sorted(glob.glob(f"data/spoc/s{args.sector:04d}_*.fits"))[: args.n]
    print(f"{len(files)} light curves, sign={args.sign}")

    rows = []
    for fpath in files:
        t, flux = spoc_load(fpath)
        if len(t) < 400:
            continue
        t, fn, sig = detrend(t, flux)
        if not np.isfinite(sig) or sig <= 0:
            continue
        if args.sign < 0:
            fn = 2.0 - fn                     # invert: brightenings become dips
        snr, depth, dhr, t0 = single_transit(t, fn, sig)
        if not np.isfinite(t0) or snr < 5:
            continue
        score, dt, dg = shape_score(t, fn, sig, t0, dhr / 24.0)
        rows.append(dict(file=os.path.basename(fpath), snr=snr, depth=depth,
                         dur=dhr, t0=t0, score=score, transit_depth=dt))
    df = pd.DataFrame(rows)
    if df.empty:
        print("no candidates")
        return
    print(f"candidates SNR>5: {len(df)}")
    print(f"  shape score > 0 (transit preferred): {(df.score > 0).sum()}")
    print(f"  shape score > 10:                    {(df.score > 10).sum()}")
    print(f"  shape score > 25:                    {(df.score > 25).sum()}")
    print("\ntop by shape score:")
    print(df.sort_values("score", ascending=False).head(10)
          [["file", "snr", "depth", "dur", "score"]].to_string(index=False))
    df.to_parquet(f"data/pipeline/shape_s{args.sector}_sign{int(args.sign)}.parquet", index=False)


if __name__ == "__main__":
    main()

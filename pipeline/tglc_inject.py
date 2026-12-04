"""Injection-recovery for the TGLC single-transit search.

Measures the depth at which a synthetic transit is recovered as a function of host
magnitude, which is the quantity that decides whether this track can produce anything.

Usage:
    python pipeline/tglc_inject.py --n 100 --depth 1000 --dur 6
"""

from __future__ import annotations

import argparse
import glob
import os

import numpy as np
import pandas as pd

from tglc_search import CACHE, detrend, load, single_transit

THRESHOLD = 7.0


def inject_transit(t, fn, depth_ppm, dur_hr, t0, ingress_frac=0.15):
    """Multiply the flux by a trapezoid of the given depth (ppm) and duration."""
    depth = depth_ppm * 1e-6
    half = dur_hr / 24.0 / 2.0
    ingress = half * ingress_frac
    model = np.ones_like(fn)
    dt = np.abs(t - t0)
    core = dt < (half - ingress)
    edge = (dt >= (half - ingress)) & (dt < half)
    model[core] -= depth
    if ingress > 0:
        model[edge] -= depth * (1.0 - (dt[edge] - (half - ingress)) / ingress)
    return fn * model


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--depth", type=float, default=1000.0)
    ap.add_argument("--dur", type=float, default=6.0)
    ap.add_argument("--sector", type=int, default=40)
    args = ap.parse_args()

    files = sorted(glob.glob(f"{CACHE}/s{args.sector:04d}_*.fits"))[: args.n]
    print(f"{len(files)} light curves")

    rng = np.random.default_rng(7)
    rows = []
    for f in files:
        t, flux = load(f)
        if len(t) < 500:
            continue
        t, fn, sigma = detrend(t, flux)
        if len(t) < 500:
            continue
        # inject at a random time away from the edges
        t0 = rng.uniform(t[10], t[-10])
        fn2 = inject_transit(t, fn, args.depth, args.dur, t0)
        snr, depth, dhr, trec = single_transit(t, fn2, sigma, durations_hr=(args.dur,))
        ok = (snr >= THRESHOLD) and (abs(trec - t0) < args.dur / 24.0)
        rows.append(dict(file=os.path.basename(f), snr=snr, recovered=ok,
                         depth_ppm=depth, t_inj=t0, t_rec=trec))

    df = pd.DataFrame(rows)
    if df.empty:
        print("nothing to report")
        return
    print(f"\nrecovered {df.recovered.sum()}/{len(df)} "
          f"({100*df.recovered.mean():.1f}%) at depth {args.depth} ppm, {args.dur} hr")
    print(df.snr.describe().round(2).to_string())


if __name__ == "__main__":
    main()

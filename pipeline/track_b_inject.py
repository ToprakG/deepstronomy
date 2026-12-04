"""End-to-end injection recovery for the Track B chain.

Injects single transits of known depth into real SPOC light curves and measures how often
the box filter and shape test recover them. Gives the denominator the search needs.

Usage:
    python pipeline/track_b_inject.py --n 200
"""

from __future__ import annotations

import argparse
import glob

import numpy as np
import pandas as pd

from spoc_headroom import load
from tglc_search import detrend, single_transit
from shape_test import shape_score


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sector", type=int, default=56)
    ap.add_argument("--n", type=int, default=200)
    args = ap.parse_args()

    files = sorted(glob.glob(f"data/spoc/s{args.sector:04d}_*.fits"))[: args.n]
    rng = np.random.default_rng(42)
    rows = []
    for f in files:
        t, flux = load(f)
        if len(t) < 400:
            continue
        t, fn, sig = detrend(t, flux)
        if not np.isfinite(sig) or sig <= 0 or len(t) < 400:
            continue
        depth = float(np.exp(rng.uniform(np.log(200), np.log(20000))))
        dur_hr = float(rng.uniform(2, 9))
        t0 = rng.uniform(t[10], t[-10])
        half = dur_hr / 24 / 2
        model = np.ones_like(fn)
        model[np.abs(t - t0) < half] -= depth * 1e-6
        fn2 = fn * model

        snr, d, dhr, trec = single_transit(t, fn2, sig, durations_hr=(dur_hr,))
        found = snr >= 5 and abs(trec - t0) < dur_hr / 24
        score = np.nan
        passed = False
        if found:
            score, _, _ = shape_score(t, fn2, sig, trec, dur_hr / 24)
            passed = np.isfinite(score) and score > 0
        rows.append(dict(file=f.split('/')[-1], depth=depth, dur=dur_hr,
                         sigma_ppm=sig * 1e6, snr=snr, found=found,
                         shape_score=score, passed=passed))

    df = pd.DataFrame(rows)
    if df.empty:
        print("nothing")
        return
    print(f"n={len(df)}  detected {df.found.mean()*100:.0f}%  "
          f"passed shape {df.passed.mean()*100:.0f}%")
    print("\nrecovery by injected depth:")
    df["bin"] = pd.cut(df.depth, [200, 500, 1000, 2000, 5000, 10000, 20000])
    print(df.groupby("bin", observed=True)[["found", "passed"]].mean().round(2).to_string())
    print("\nrecovery by out-of-transit scatter:")
    df["sb"] = pd.cut(df.sigma_ppm, [0, 500, 1000, 2000, 3000, 1e5])
    print(df.groupby("sb", observed=True)[["found", "passed"]].mean().round(2).to_string())
    df.drop(columns=["bin","sb"], errors="ignore").to_parquet("data/pipeline/track_b_injection.parquet", index=False)


if __name__ == "__main__":
    main()

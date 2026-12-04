"""Track B on TGLC: faint hosts (Tmag 13-16), sectors 1-49, single transits.

The only place with documented empty space: only 2 faint single-transit TOIs exist in the
whole catalogue. This runs the same chain (box -> shape -> pixel vet) on TGLC light curves.

Usage:
    python pipeline/run_track_b_tglc.py --sectors 1-10 --n 400
"""

from __future__ import annotations

import argparse
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import requests

from spoc_headroom import build_sample
from tglc_search import detrend, load as tglc_load, single_transit, tglc_url
from shape_test import shape_score
from pixel_vet import vet

OUT = "data/pipeline/track_b_tglc_candidates.csv"


def parse(s):
    if "-" in s:
        a, b = s.split("-")
        return list(range(int(a), int(b) + 1))
    return [int(x) for x in s.split(",")]


def fetch_tglc(gaia, sector, cam, ccd):
    os.makedirs("data/tglc", exist_ok=True)
    path = f"data/tglc/s{sector:04d}_{int(gaia)}.fits"
    if os.path.exists(path) and os.path.getsize(path) > 5000:
        return path
    try:
        r = requests.get(tglc_url(gaia, sector, cam, ccd), timeout=90)
        if r.status_code != 200 or len(r.content) < 5000:
            return None
        open(path, "wb").write(r.content)
        return path
    except Exception:  # noqa: BLE001
        return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sectors", default="1-10")
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--radius", type=float, default=1.5)
    args = ap.parse_args()

    from tess_stars2px import tess_stars2px_function_entry

    rows, summary = [], []
    for sector in parse(args.sectors):
        print(f"\n=== sector {sector} ===", flush=True)
        try:
            sample, ra0, dec0 = build_sample(sector, args.radius, args.n, 13.0, 16.0)
        except Exception as e:  # noqa: BLE001
            print(f"  sample failed: {e}")
            continue
        cams, ccds = [], []
        for _, r in sample.iterrows():
            try:
                res = tess_stars2px_function_entry(int(r["ID"]), float(r["ra"]),
                                                   float(r["dec"]), sector)
                cams.append(int(res[4][0])); ccds.append(int(res[5][0]))
            except Exception:  # noqa: BLE001
                cams.append(0); ccds.append(0)
        sample = sample.assign(cam=cams, ccd=ccds)
        sample = sample[sample["GAIA"].notna()]
        sample = sample[(sample.cam > 0) & (sample.ccd > 0)]
        print(f"  {len(sample)} stars on detector", flush=True)

        def _f(r):
            try:
                return fetch_tglc(r["GAIA"], sector, int(r["cam"]), int(r["ccd"]))
            except Exception:
                return None
        with ThreadPoolExecutor(max_workers=10) as ex:
            paths = list(ex.map(_f, [r for _, r in sample.iterrows()]))
        got = [(s, p) for (_, s), p in zip(sample.iterrows(), paths) if p]
        print(f"  fetched {len(got)}", flush=True)

        n_cand = n_shape = n_pass = 0
        for s, p in got:
            t, f = tglc_load(p)
            if len(t) < 400:
                continue
            t, fn, sig = detrend(t, f)
            if not np.isfinite(sig) or sig <= 0 or len(t) < 400:
                continue
            snr, depth, dhr, t0 = single_transit(t, fn, sig)
            if snr < 5 or not np.isfinite(t0):
                continue
            n_cand += 1
            score, _, _ = shape_score(t, fn, sig, t0, dhr / 24.0)
            if not np.isfinite(score) or score <= 0:
                continue
            n_shape += 1
            try:
                rec = vet(float(s["ra"]), float(s["dec"]), sector, float(t0),
                          dhr / 24.0, verbose=False)
            except Exception as e:  # noqa: BLE001
                rec = dict(verdict="VET_ERROR", reasons=str(e)[:60])
            if rec["verdict"] == "PASS":
                n_pass += 1
            rows.append(dict(sector=sector, tic=int(s["ID"]), gaia=int(s["GAIA"]),
                             tmag=float(s["Tmag"]), sigma_ppm=sig * 1e6,
                             snr=snr, depth=depth, dur=dhr, score=score, t0=t0,
                             **{k: rec.get(k) for k in
                                ("verdict", "reasons", "corr_cx", "corr_cy", "shift_sig")}))
            print(f"    TIC {int(s['ID']):>11d} Tmag={float(s['Tmag']):5.2f} score={score:6.1f} "
                  f"snr={snr:5.1f} -> {rec['verdict']}", flush=True)

        print(f"  sector {sector}: {n_cand} box, {n_shape} shape, {n_pass} PASS", flush=True)
        summary.append(dict(sector=sector, lcs=len(got), box=n_cand, nshape=n_shape, passed=n_pass))

    df = pd.DataFrame(rows)
    if len(df):
        if os.path.exists(OUT):
            df = pd.concat([pd.read_csv(OUT), df]).drop_duplicates(["sector", "tic"], keep="last")
        df.to_csv(OUT, index=False)
        print(f"\nwrote {OUT}: {len(df)} rows, {(df.verdict=='PASS').sum()} PASS")
        print(df.verdict.value_counts().to_string())
    if summary:
        s = pd.DataFrame(summary)
        print("\nper sector:")
        print(s.to_string(index=False))
        print(f"totals: {s.lcs.sum()} light curves, {s.box.sum()} box, "
              f"{s.nshape.sum()} shape, {s.passed.sum()} PASS")


if __name__ == "__main__":
    main()

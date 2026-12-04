"""Track B end-to-end run: search late sectors for single transits, vet every candidate.

Chain: box filter -> shape test -> pixel vet. Writes one row per candidate so a long run is
resumable and partial results are usable.

Usage:
    python pipeline/run_track_b.py --sectors 56-62 --n 120
"""

from __future__ import annotations

import argparse
import os

import numpy as np
import pandas as pd

import astropy.io.fits as fits

from spoc_headroom import build_sample, fetch, load
from tglc_search import detrend, single_transit
from shape_test import shape_score
from pixel_vet import vet

OUT = "data/pipeline/track_b_candidates.csv"


def parse_sectors(s):
    if "-" in s:
        a, b = s.split("-")
        return list(range(int(a), int(b) + 1))
    return [int(x) for x in s.split(",")]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sectors", default="56-62")
    ap.add_argument("--n", type=int, default=120)
    ap.add_argument("--radius", type=float, default=0.35)
    ap.add_argument("--score-min", type=float, default=0.0)
    ap.add_argument("--clean", action="store_true", help="delete light curves after each sector")
    args = ap.parse_args()

    rows = []
    for sector in parse_sectors(args.sectors):
        print(f"\n=== sector {sector} ===", flush=True)
        try:
            sample, ra0, dec0 = build_sample(sector, args.radius, args.n)
        except Exception as e:  # noqa: BLE001
            print(f"  sample failed: {e}")
            continue
        print(f"  {len(sample)} stars", flush=True)

        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=8) as ex:
            paths = list(ex.map(lambda r: fetch(r, sector), [r for _, r in sample.iterrows()]))
        got = [(s, p) for (_, s), p in zip(sample.iterrows(), paths) if p]
        print(f"  fetched {len(got)}", flush=True)

        n_cand = n_shape = n_pass = n_rejected = 0
        for s, p in got:
            t, f = load(p)
            if len(t) < 400:
                continue
            t, fn, sig = detrend(t, f)
            if not np.isfinite(sig) or sig <= 0 or len(t) < 400:
                continue
            snr, depth, dhr, t0 = single_transit(t, fn, sig)
            if snr < 5 or not np.isfinite(t0):
                continue
            # astrophysical vetoes before spending a cutout
            if sig * 1e6 > 3000 or depth > 30000:
                n_rejected += 1
                continue
            n_cand += 1
            score, _, _ = shape_score(t, fn, sig, t0, dhr / 24.0)
            if not np.isfinite(score) or score <= args.score_min:
                continue
            n_shape += 1

            tic = int(s["ID"])
            hdr = fits.open(p)[1].header
            ra, dec = float(hdr["RA_OBJ"]), float(hdr["DEC_OBJ"])
            try:
                rec = vet(ra, dec, sector, float(t0), dhr / 24.0, verbose=False)
            except Exception as e:  # noqa: BLE001
                rec = dict(verdict="VET_ERROR", reasons=str(e)[:80])
            if rec["verdict"] == "PASS":
                n_pass += 1
                try:
                    import requests as _rq
                    _q = ("https://exoplanetarchive.ipac.caltech.edu/TAP/sync?format=json&query="
                          + _rq.utils.quote(f"select toi,tfopwg_disp from toi where tid={tic}"))
                    _j = _rq.get(_q, timeout=60).json()
                    rec["known_toi"] = _j[0]["toi"] if _j else ""
                except Exception:
                    rec["known_toi"] = "?"
            rows.append(dict(sector=sector, tic=tic, tmag=float(s["Tmag"]),
                             snr=snr, depth=depth, dur=dhr, score=score,
                             t0=t0, **{k: rec.get(k) for k in
                                       ("verdict", "reasons", "corr_cx", "corr_cy", "shift_sig",
                                        "known_toi")}))
            print(f"    TIC {tic:>11d} score={score:6.1f} snr={snr:5.1f} -> {rec['verdict']}"
                  f" {rec.get('reasons','')}"
                  f" {'[TOI ' + rec['known_toi'] + ']' if rec.get('known_toi') else ''}", flush=True)

        if args.clean:
            keep = {int(r["tic"]) for r in rows if r["sector"] == sector}
            for f in os.listdir("data/spoc"):
                if not f.startswith(f"s{sector:04d}_"):
                    continue
                if int(f.split("_")[1].split(".")[0]) not in keep:
                    os.remove(os.path.join("data/spoc", f))
        print(f"  sector {sector}: {n_cand} box candidates ({n_rejected} rejected as "
              f"variable/EB), {n_shape} shape, {n_pass} vetted PASS",
              flush=True)

    df = pd.DataFrame(rows)
    if len(df):
        if os.path.exists(OUT):
            old = pd.read_csv(OUT)
            df = pd.concat([old, df]).drop_duplicates(["sector", "tic"], keep="last")
        df.to_csv(OUT, index=False)
        print(f"\nwrote {OUT}: {len(df)} candidate rows, "
              f"{(df.verdict == 'PASS').sum()} PASS")
        print(df.verdict.value_counts().to_string())


if __name__ == "__main__":
    main()

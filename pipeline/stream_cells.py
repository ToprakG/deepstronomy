"""Stream PS1 cells, extract per-night moving-object tracklets, and record statistics.

Never downloads a full file: reads only the six columns needed, processes, discards.
Writes one small JSON per cell so a long run is resumable and partial results are useful.

Stages:
  0  quality cuts + collapse repeated detections of the same source within a night
  1  TTI-pair rate filter (0.2-8 arcsec/hr) with flux-consistency check

Usage:
    python pipeline/stream_cells.py --limit 50 --out data/run1
    python pipeline/stream_cells.py --limit 50 --out data/run1 --inject 200
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import fsspec
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy.spatial import cKDTree

BUCKET = "https://stpubdata.s3.amazonaws.com/"
COLS = ["ra", "dec", "obsTime", "filterID", "psfFlux", "psfQf"]

RATE_MIN, RATE_MAX = 0.2, 8.0      # arcsec/hr
CLUSTER_R = 1.5                    # arcsec, same-source repeats within a night
PAIR_R = 2.5                       # arcsec, max separation for a plausible pair
DT_MIN, DT_MAX = 0.08, 3.0         # hr between exposures


def unit_vectors(ra_deg, dec_deg):
    ra, dec = np.radians(ra_deg), np.radians(dec_deg)
    return np.stack([np.cos(dec) * np.cos(ra),
                     np.cos(dec) * np.sin(ra),
                     np.sin(dec)], axis=1)


def cluster_night(ra, dec, radius_arcsec=CLUSTER_R):
    """Return a cluster id per detection (union of detections within radius)."""
    n = len(ra)
    if n == 0:
        return np.array([], dtype=int)
    x = unit_vectors(ra, dec)
    thr = 2 * np.sin(np.radians(radius_arcsec / 3600.0) / 2.0)
    pairs = cKDTree(x).query_pairs(thr, output_type="ndarray")
    parent = np.arange(n)

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for i, j in pairs:
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[ri] = rj
    return np.array([find(i) for i in range(n)])


def process_cell(key: str, inject: int = 0, seed: int = 0):
    fs = fsspec.filesystem("https")
    t0 = time.time()
    with fs.open(BUCKET + key, "rb") as f:
        df = pq.ParquetFile(f).read(columns=COLS).to_pandas()
    read_s = time.time() - t0

    df = df[np.isfinite(df.psfFlux) & (df.psfFlux > 0) & (df.psfQf > 0.8)].copy()
    if len(df) == 0:
        return None
    df["mag"] = -2.5 * np.log10(df.psfFlux)
    df["night"] = np.floor(df.obsTime.values)
    df["_idx"] = np.arange(len(df))
    df["_inj"] = False

    n_inj = 0
    if inject:
        rng = np.random.default_rng(seed)
        k = rng.choice(len(df), size=min(inject, len(df)), replace=False)
        src = df.iloc[k].copy()
        rate = rng.uniform(0.5, 5.0, len(k))
        ang = rng.uniform(0, 2 * np.pi, len(k))
        # add a second exposure 0.25 hr later, moved along the track
        step = np.radians(rate * 0.25 / 3600.0)
        ra2 = src.ra.values + np.degrees(step * np.cos(ang)) / np.cos(np.radians(src.dec.values))
        dec2 = src.dec.values + np.degrees(step * np.sin(ang))
        extra = src.copy()
        extra["ra"] = ra2
        extra["dec"] = dec2
        extra["obsTime"] = src.obsTime.values + 0.25 / 24.0
        extra["night"] = np.floor(extra.obsTime.values)
        extra["_inj"] = True
        df = pd.concat([df, extra], ignore_index=True)
        df["_idx"] = np.arange(len(df))
        n_inj = len(k)

    t1 = time.time()
    n_clusters = 0
    n_pairs = 0
    n_keep = 0
    inj_ids = set(df.loc[df._inj, "_idx"].tolist())
    inj_hit = set()
    rates = []
    for _, g in df.groupby("night"):
        if len(g) < 2:
            continue
        ra = g.ra.values; dec = g.dec.values
        cid = cluster_night(ra, dec)
        n_clusters += len(np.unique(cid))

        x = unit_vectors(ra, dec)
        thr = 2 * np.sin(np.radians(PAIR_R / 3600.0) / 2.0)
        pr = cKDTree(x).query_pairs(thr, output_type="ndarray")
        if len(pr) == 0:
            continue
        n_pairs += len(pr)
        dt = np.abs(g.obsTime.values[pr[:, 0]] - g.obsTime.values[pr[:, 1]]) * 24.0
        sep = np.degrees(np.arccos(np.clip(
            np.sum(x[pr[:, 0]] * x[pr[:, 1]], axis=1), -1, 1))) * 3600.0
        mag = g.mag.values
        dmag = np.abs(mag[pr[:, 0]] - mag[pr[:, 1]])
        with np.errstate(divide="ignore", invalid="ignore"):
            rate = sep / dt
        ok = (dt > DT_MIN) & (dt < DT_MAX) & (rate > RATE_MIN) & (rate < RATE_MAX) & (dmag < 0.5)
        n_keep += int(ok.sum())
        if inj_ids and ok.any():
            gi = g._idx.values
            for a, b in pr[ok]:
                for x in (gi[a], gi[b]):
                    if x in inj_ids:
                        inj_hit.add(int(x))
        if ok.any():
            rates.append(rate[ok][:500])

    proc_s = time.time() - t1
    rates = np.concatenate(rates) if rates else np.array([])
    return dict(
        key=key, rows=len(df), read_s=round(read_s, 1), proc_s=round(proc_s, 1),
        nights=int(df.night.nunique()), clusters=int(n_clusters),
        pairs=int(n_pairs), kept=int(n_keep), injected=n_inj,
        rate_med=float(np.median(rates)) if len(rates) else None,
        inj_total=int(n_inj), inj_recovered=len(inj_hit),
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=50)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--out", default="data/run1")
    ap.add_argument("--inject", type=int, default=0)
    ap.add_argument("--cells", default="data/pipeline/cells_b20_40.parquet")
    args = ap.parse_args()

    cells = pd.read_parquet(args.cells).sort_values("bytes")
    cells = cells.iloc[args.offset: args.offset + args.limit]
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)

    print(f"processing {len(cells)} cells -> {out}", flush=True)
    done = 0
    for _, r in cells.iterrows():
        stamp = out / f"{r.norder}_{r.npix}.json"
        if stamp.exists():
            done += 1
            continue
        try:
            rec = process_cell(r.key, inject=args.inject, seed=int(r.npix))
        except Exception as e:  # noqa: BLE001
            rec = dict(key=r.key, error=str(e)[:200])
        if rec:
            json.dump(rec, open(stamp, "w"))
        done += 1
        if rec and "error" not in rec:
            print(f"  {done}/{len(cells)} rows={rec['rows']:,} kept={rec['kept']} "
                  f"read={rec['read_s']}s proc={rec['proc_s']}s", flush=True)


if __name__ == "__main__":
    main()

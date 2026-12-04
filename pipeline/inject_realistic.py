"""Realistic injection-recovery: what fraction of synthetic TNOs survive the pipeline?

The earlier injection test used identical flux, zero astrometric noise and a fixed
0.25 hr separation, so 100% recovery told us nothing. This injects sources the way PS1
would actually record them:

  * placed at the real exposure times of a real night
  * astrometric noise per detection (PS1 single-epoch ~0.1-0.2 arcsec)
  * photometric noise and a magnitude distribution
  * random dropout of individual exposures
  * rates drawn from a plausible TNO distribution

Recovery is measured per injected object, as a function of magnitude and rate.

Usage:
    python pipeline/inject_realistic.py --cells 3 --n 2000
"""

from __future__ import annotations

import argparse

import fsspec
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy.spatial import cKDTree

from stream_cells import (BUCKET, COLS, DT_MAX, DT_MIN, PAIR_R, RATE_MAX, RATE_MIN,
                          unit_vectors)


def load_cell(key: str):
    with fsspec.filesystem("https").open(BUCKET + key, "rb") as f:
        df = pq.ParquetFile(f).read(columns=COLS).to_pandas()
    df = df[np.isfinite(df.psfFlux) & (df.psfFlux > 0) & (df.psfQf > 0.8)].copy()
    df["mag"] = -2.5 * np.log10(df.psfFlux)
    df["night"] = np.floor(df.obsTime.values)
    return df


def inject(df: pd.DataFrame, n: int, rng: np.random.Generator, ast_err: float = 0.15, nights=None):
    """Return synthetic detections plus a per-object truth table."""
    nights = df.groupby("night").obsTime.apply(lambda s: np.sort(s.unique()))
    pool = nights if nights is not None else df.groupby("night").obsTime.apply(lambda s: np.sort(s.unique()))
    nights = pool
    usable = [k for k, v in nights.items() if len(v) >= 2]
    if not usable:
        return None, None

    rows, truth = [], []
    for i in range(n):
        night = rng.choice(usable)
        times = nights.loc[night]
        if len(times) < 2:
            continue
        k = rng.integers(2, min(len(times), 4) + 1)
        sel = np.sort(rng.choice(times, size=k, replace=False))

        base = df[df.night == night]
        j = rng.integers(len(base))
        ra0, dec0 = base.ra.iloc[j], base.dec.iloc[j]

        mag = rng.uniform(19.0, 22.5)
        rate = np.exp(rng.uniform(np.log(0.5), np.log(5.0)))   # arcsec/hr
        pa = rng.uniform(0, 2 * np.pi)

        t_ref = sel[0]
        for t in sel:
            if rng.random() < 0.15:                            # dropout
                continue
            dt_hr = (t - t_ref) * 24.0
            step = np.radians(rate * dt_hr / 3600.0)
            ra = ra0 + np.degrees(step * np.cos(pa)) / np.cos(np.radians(dec0))
            dec = dec0 + np.degrees(step * np.sin(pa))
            ra += rng.normal(0, ast_err / 3600.0) / np.cos(np.radians(dec))
            dec += rng.normal(0, ast_err / 3600.0)
            # photometric scatter, roughly Poisson at the faint end
            m = mag + rng.normal(0, 0.05 + 0.1 * max(0.0, mag - 20.0))
            flux = 10 ** (-0.4 * (m - 25.0))
            rows.append(dict(ra=ra, dec=dec, obsTime=t, filterID=1,
                             psfFlux=flux, psfQf=1.0, mag=m, night=night,
                             _inj=True, _obj=i))
        truth.append(dict(obj=i, mag=mag, rate=rate, night=night,
                          n_exp=len(sel)))

    if not rows:
        return None, None
    return pd.DataFrame(rows), pd.DataFrame(truth)


def cluster_ids(ra, dec, radius=1.5):
    n = len(ra)
    x = unit_vectors(ra, dec)
    thr = 2 * np.sin(np.radians(radius / 3600.0) / 2.0)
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


def run(df: pd.DataFrame, inj: pd.DataFrame):
    """Pair detections within nights and return the set of objects recovered."""
    mix = pd.concat([df, inj], ignore_index=True)
    mix["_idx"] = np.arange(len(mix))
    recovered = set()
    for night, g in mix.groupby("night"):
        if len(g) < 2:
            continue
        ra = g.ra.values; dec = g.dec.values
        x = unit_vectors(ra, dec)
        thr = 2 * np.sin(np.radians(PAIR_R / 3600.0) / 2.0)
        pr = cKDTree(x).query_pairs(thr, output_type="ndarray")
        if len(pr) == 0:
            continue
        dt = np.abs(g.obsTime.values[pr[:, 0]] - g.obsTime.values[pr[:, 1]]) * 24.0
        sep = np.degrees(np.arccos(np.clip(
            np.sum(x[pr[:, 0]] * x[pr[:, 1]], axis=1), -1, 1))) * 3600.0
        with np.errstate(divide="ignore", invalid="ignore"):
            rate = sep / dt
        dmag = np.abs(g.mag.values[pr[:, 0]] - g.mag.values[pr[:, 1]])
        ok = ((dt > DT_MIN) & (dt < DT_MAX) & (rate > RATE_MIN) &
              (rate < RATE_MAX) & (dmag < 0.5))
        obj = g._obj.values if "_obj" in g else np.full(len(g), -1)
        for a, b in pr[ok]:
            if obj[a] >= 0 and obj[a] == obj[b]:
                recovered.add(int(obj[a]))
    return recovered


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", type=int, default=3)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--cells-file", default="data/pipeline/run50.parquet")
    args = ap.parse_args()

    cells = pd.read_parquet(args.cells_file).sort_values("bytes").iloc[::7].head(args.cells)
    all_truth, all_rec = [], []
    for _, r in cells.iterrows():
        rng = np.random.default_rng(int(r.npix))
        df = load_cell(r.key)
        inj, truth = inject(df, args.n, rng)
        if inj is None:
            continue
        rec = run(df, inj)
        truth["recovered"] = truth.obj.isin(rec)
        all_truth.append(truth)
        print(f"Npix={r.npix:7d} injected={len(truth)} recovered={truth.recovered.sum()} "
              f"({100*truth.recovered.mean():.1f}%)", flush=True)

    t = pd.concat(all_truth, ignore_index=True)
    print(f"\nTOTAL injected {len(t):,}  recovered {t.recovered.sum():,} "
          f"({100*t.recovered.mean():.1f}%)")
    print("\nby magnitude:")
    t["mbin"] = pd.cut(t.mag, [19, 20, 20.5, 21, 21.5, 22, 22.5])
    print(t.groupby("mbin", observed=True).recovered.agg(["size", "mean"]).round(3).to_string())
    print("\nby rate (arcsec/hr):")
    t["rbin"] = pd.cut(t.rate, [0.5, 1, 2, 3, 5])
    print(t.groupby("rbin", observed=True).recovered.agg(["size", "mean"]).round(3).to_string())
    t.drop(columns=["mbin","rbin"], errors="ignore").to_parquet("data/pipeline/injection_truth.parquet", index=False)


if __name__ == "__main__":
    main()

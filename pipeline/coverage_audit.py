"""Coverage audit: where do detectable known objects exist, and were they already found?

For each candidate sky region we compute:
  1. how many known objects (a > 20 au) are detectable there during the PS1 window
  2. for a sample, how many were actually observed by PS1 (MPC observatory F51)

A region worth searching has many detectable objects and few prior detections.

Usage:
    python pipeline/coverage_audit.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import requests

import astropy.units as u
from astropy.coordinates import SkyCoord, get_body_barycentric, solar_system_ephemeris
from astropy.time import Time

from tno_benchmark import earth_heliocentric, heliocentric_ecliptic, radec

REGIONS = {
    "galactic |b|<10": lambda b, beta: np.abs(b) < 10,
    "ecliptic |beta|<15": lambda b, beta: np.abs(beta) < 15,
    "searched 20<|b|<40": lambda b, beta: (np.abs(b) >= 20) & (np.abs(b) < 40),
    "high |b|>60": lambda b, beta: np.abs(b) > 60,
}


def main() -> None:
    mpc = pq.read_table("data/pipeline/mpcorb.parquet").to_pandas()
    d = mpc[(mpc.a > 20) & mpc.a.notna() & mpc.e.notna() & (mpc.e < 1)
            & mpc.epoch_mjd.notna() & mpc.H.notna()].reset_index(drop=True)
    print(f"objects: {len(d):,}")

    epochs = np.arange(54983.0, 56747.0, 30.0)
    p = d[["a", "e", "i", "node", "peri", "M", "n", "epoch_mjd"]].to_numpy(float)
    H = d["H"].to_numpy(float)

    hits = {k: set() for k in REGIONS}
    best_mag = {}

    for mjd in epochs:
        M = np.mod(p[:, 5] + p[:, 6] * (mjd - p[:, 7]), 360.0)
        xyz = heliocentric_ecliptic(p[:, 0], p[:, 1], p[:, 2], p[:, 3], p[:, 4], M)
        earth = earth_heliocentric(mjd)
        ra, dec = radec(xyz, earth)

        rh = np.linalg.norm(xyz, axis=-1)
        delta = np.linalg.norm(xyz - earth, axis=-1)
        cos_a = (rh**2 + delta**2 - np.linalg.norm(earth)**2) / (2 * rh * delta)
        alpha = np.arccos(np.clip(cos_a, -1, 1))
        phase = -2.5 * np.log10(np.clip((1 + np.cos(alpha)) / 2, 1e-6, None))
        m = H + 5 * np.log10(rh * delta) + phase

        c = SkyCoord(ra * u.deg, dec * u.deg, frame="icrs")
        b = c.galactic.b.deg
        beta = c.barycentrictrueecliptic.lat.deg
        ok = (dec > -30) & np.isfinite(m) & (m < 21.8)

        for name, fn in REGIONS.items():
            sel = ok & fn(b, beta)
            for j in np.nonzero(sel)[0]:
                hits[name].add(int(j))
                if m[j] < best_mag.get(int(j), 99):
                    best_mag[int(j)] = float(m[j])

    print("\ndetectable known objects by region (PS1 window, m<21.8, Dec>-30):")
    summary = []
    for name in REGIONS:
        idx = sorted(hits[name])
        summary.append((name, len(idx)))
        print(f"  {name:22s} {len(idx):5d}")
    print("  (an object can appear in more than one region)")

    # sample MPC coverage per region
    print("\nPS1 (F51) detections for a sample of 15 per region:")
    for name in REGIONS:
        idx = sorted(hits[name])[:15]
        counts = []
        for j in idx:
            tic = d.iloc[j]["name"]
            tic = tic.split("(")[-1].split(")")[0] if tic.startswith("(") else tic
            try:
                r = requests.get("https://data.minorplanetcenter.net/api/get-obs",
                                  json={"desigs": [tic], "output_format": ["OBS80"]}, timeout=60)
                body = r.text
                if '"OBS80"' not in body:
                    continue
                import json as _j
                s = _j.loads(body)[0]["OBS80"]
                counts.append(sum(1 for line in s.splitlines() if line.strip() and line[-3:] == "F51"))
            except Exception:
                continue
        if counts:
            print(f"  {name:22s} n={len(counts):2d}  median F51={np.median(counts):5.0f}  "
                  f"zero={sum(1 for c in counts if c == 0):2d}")


if __name__ == "__main__":
    main()

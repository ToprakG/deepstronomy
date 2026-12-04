"""How many known distant objects should PS1 have seen in our 1,303 cells?

This is the number that decides whether the sprint is a re-search or a genuine
discovery run. We do not need PS1's own catalogue for a first estimate: we have
every known orbit (MPCORB), and we can propagate them back to the PS1 survey
window (2009-06 to 2014-03) and ask which ones pass through our cells.

Propagation is two-body Keplerian, no planetary perturbations. That is good
enough to decide which 3-degree cell an object is in, and not good enough for
astrometry. Accuracy is checked against JPL Horizons for a few objects.

Usage:
    python pipeline/tno_benchmark.py
"""

from __future__ import annotations

import numpy as np
import pyarrow.parquet as pq
from astropy.coordinates import get_body_barycentric, solar_system_ephemeris
from astropy.time import Time
import astropy.units as u
from astropy_healpix import lonlat_to_healpix

OBLIQUITY = np.radians(23.4392911)

# PS1 3pi survey window, in MJD
MJD_START = 54983.0   # 2009-06-01
MJD_END = 56747.0     # 2014-03-31
STEP = 30.0           # days between trial epochs


def kepler(M, e):
    """Solve Kepler's equation, vectorised."""
    E = M + e * np.sin(M)
    for _ in range(30):
        dE = (E - e * np.sin(E) - M) / (1.0 - e * np.cos(E))
        E -= dE
        if np.max(np.abs(dE)) < 1e-10:
            break
    return E


def heliocentric_ecliptic(a, e, inc, node, peri, M):
    """Elements (au, deg, deg) -> heliocentric ecliptic J2000 xyz (au)."""
    E = kepler(np.radians(M), e)
    xv = a * (np.cos(E) - e)
    yv = a * np.sqrt(1.0 - e**2) * np.sin(E)

    w = np.radians(peri)
    O = np.radians(node)
    i = np.radians(inc)

    cw, sw = np.cos(w), np.sin(w)
    cO, sO = np.cos(O), np.sin(O)
    ci, si = np.cos(i), np.sin(i)

    x = (cO * cw - sO * sw * ci) * xv + (-cO * sw - sO * cw * ci) * yv
    y = (sO * cw + cO * sw * ci) * xv + (-sO * sw + cO * cw * ci) * yv
    z = (sw * si) * xv + (cw * si) * yv
    return np.stack([x, y, z], axis=-1)


def earth_heliocentric(mjd):
    """Earth position relative to the Sun, ecliptic J2000 (au)."""
    t = Time(mjd, format="mjd")
    with solar_system_ephemeris.set("builtin"):
        e = get_body_barycentric("earth", t).xyz.to(u.au).value
        s = get_body_barycentric("sun", t).xyz.to(u.au).value
    v = e - s
    # equatorial -> ecliptic
    c, sn = np.cos(OBLIQUITY), np.sin(OBLIQUITY)
    x = v[0]
    y = c * v[1] + sn * v[2]
    z = -sn * v[1] + c * v[2]
    return np.stack([x, y, z], axis=-1)


def radec(obj_ecl, earth_ecl):
    """Geocentric unit vector -> RA, Dec (deg)."""
    g = obj_ecl - earth_ecl
    g = g / np.linalg.norm(g, axis=-1, keepdims=True)
    # ecliptic -> equatorial
    c, sn = np.cos(OBLIQUITY), np.sin(OBLIQUITY)
    x = g[..., 0]
    y = c * g[..., 1] - sn * g[..., 2]
    z = sn * g[..., 1] + c * g[..., 2]
    dec = np.degrees(np.arcsin(np.clip(z, -1, 1)))
    ra = np.degrees(np.arctan2(y, x)) % 360.0
    return ra, dec


def main() -> None:
    mpc = pq.read_table("data/pipeline/mpcorb.parquet").to_pandas()
    dist = mpc[(mpc.a > 20) & mpc.epoch_mjd.notna() & mpc.a.notna()].copy()
    print(f"distant objects (a > 20 au) with usable elements: {len(dist):,}")

    cells = pq.read_table("data/pipeline/cells_b20_40.parquet").to_pandas()
    cell_sets = {int(o): set(g.npix.astype(int)) for o, g in cells.groupby("norder")}
    print(f"cells: {len(cells):,} across norders {sorted(cell_sets)} "
          f"({sum(41253.0/(12*4.0**o) for o in cells.norder):.0f} deg2)")

    epochs = np.arange(MJD_START, MJD_END, STEP)
    print(f"trial epochs: {len(epochs)} from MJD {epochs[0]:.0f} to {epochs[-1]:.0f}")

    p = dist[["a", "e", "i", "node", "peri", "M", "n", "epoch_mjd"]].to_numpy(float)
    hits = {}
    mag_best = {}
    total_eval = 0

    for k, mjd in enumerate(epochs):
        M = p[:, 5] + p[:, 6] * (mjd - p[:, 7])
        M = np.mod(M, 360.0)
        xyz = heliocentric_ecliptic(p[:, 0], p[:, 1], p[:, 2], p[:, 3], p[:, 4], M)
        earth = earth_heliocentric(mjd)
        ra, dec = radec(xyz, earth)
        total_eval += len(ra)

        # apparent magnitude for every object at this epoch
        rh = np.linalg.norm(xyz, axis=-1)
        delta = np.linalg.norm(xyz - earth, axis=-1)
        cos_a = (rh**2 + delta**2 - np.linalg.norm(earth)**2) / (2 * rh * delta)
        alpha = np.arccos(np.clip(cos_a, -1, 1))
        phase = -2.5 * np.log10(np.clip((1 + np.cos(alpha)) / 2.0, 1e-6, None))
        mag = p[:, 0] * 0  # placeholder for H
        with np.errstate(invalid="ignore"):
            m = mag + 5 * np.log10(rh * delta) + phase
        mpc_H = dist["H"].to_numpy(float)
        m = mpc_H + 5 * np.log10(rh * delta) + phase

        for norder, npix_set in cell_sets.items():
            nside = 2**norder
            idx = lonlat_to_healpix(ra * u.deg, dec * u.deg, nside=nside, order="nested")
            hit = np.isin(idx, np.fromiter(npix_set, dtype=np.int64))
            if hit.any():
                for j in np.nonzero(hit)[0]:
                    key = int(j)
                    hits.setdefault(key, set()).add(k)
                    best = mag_best.get(key, 99.0)
                    if np.isfinite(m[j]) and m[j] < best:
                        mag_best[key] = float(m[j])

    print(f"\nevaluations: {total_eval:,}")
    print(f"distinct known objects passing through our cells: {len(hits):,}")

    bright = [k for k in hits if mag_best.get(k, 99) < 21.8]
    very = [k for k in hits if mag_best.get(k, 99) < 20.5]
    print(f"  brighter than r=21.8 at some epoch: {len(bright):,}")
    print(f"  brighter than r=20.5:               {len(very):,}")
    print("\n  brightest objects crossing our cells:")
    for key in sorted(bright, key=lambda k: mag_best[k])[:15]:
        r0 = dist.iloc[key]
        print(f"    mag={mag_best[key]:5.1f}  {r0['name'][:26]:28s} a={r0.a:7.2f}")

    out = dist.iloc[sorted(hits)].copy()
    out["epochs_in_cells"] = [len(hits[k]) for k in sorted(hits)]
    out["min_mag"] = [mag_best.get(k, np.nan) for k in sorted(hits)]
    out.sort_values("min_mag", inplace=True)
    out.to_parquet("data/pipeline/benchmark_objects.parquet", index=False)
    print("\nwrote data/pipeline/benchmark_objects.parquet")


if __name__ == "__main__":
    main()

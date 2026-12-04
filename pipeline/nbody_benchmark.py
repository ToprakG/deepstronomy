"""N-body propagation of known distant objects back to the PS1 survey window.

Two-body drift is ~10-20 arcmin over 13 years (validated against JPL Horizons),
too coarse for 0.9-degree cells. This integrates Sun + four giants with REBOUND
and carries MPCORB objects as test particles, starting from their own osculating
epoch so no inconsistent placement is introduced.

Usage:
    python pipeline/nbody_benchmark.py
"""

from __future__ import annotations

import numpy as np
import pyarrow.parquet as pq
import rebound
from astropy.coordinates import get_body_barycentric_posvel, solar_system_ephemeris
from astropy.time import Time
import astropy.units as u
from astropy_healpix import lonlat_to_healpix

OBLIQ = np.radians(23.4392911)
MJD_START, MJD_END, STEP = 54983.0, 56747.0, 30.0   # 2009-06-01 .. 2014-03-31

GIANTS = [("jupiter", 9.5458e-4), ("saturn", 2.8581e-4),
          ("uranus", 4.3662e-5), ("neptune", 5.1514e-5)]


def ecl_from_equ(v):
    c, s = np.cos(OBLIQ), np.sin(OBLIQ)
    return np.array([v[0], c * v[1] + s * v[2], -s * v[1] + c * v[2]])


def equ_from_ecl(v):
    c, s = np.cos(OBLIQ), np.sin(OBLIQ)
    return np.array([v[0], c * v[1] - s * v[2], s * v[1] + c * v[2]])


def helio_state(body: str, mjd: float):
    with solar_system_ephemeris.set("builtin"):
        p, v = get_body_barycentric_posvel(body, Time(mjd, format="mjd"))
        sp, sv = get_body_barycentric_posvel("sun", Time(mjd, format="mjd"))
    pos = ecl_from_equ((p - sp).xyz.to(u.au).value)
    vel = ecl_from_equ((v - sv).xyz.to(u.au / u.day).value)
    return pos, vel


def elements_to_state(a, e, inc, node, peri, M):
    """Vectorised heliocentric ecliptic state from osculating elements (AU, deg, AU/day)."""
    M = np.radians(M); inc = np.radians(inc)
    node = np.radians(node); peri = np.radians(peri)

    E = M.copy()
    for _ in range(60):
        E = E - (E - e * np.sin(E) - M) / (1.0 - e * np.cos(E))

    xv = a * (np.cos(E) - e)
    yv = a * np.sqrt(1.0 - e * e) * np.sin(E)
    r = np.hypot(xv, yv)

    n = np.sqrt(4.0 * np.pi**2 / a**3) / 365.25     # rad/day
    vxv = -n * a * a / r * np.sin(E)
    vyv = n * a * a / r * np.sqrt(1.0 - e * e) * np.cos(E)

    cw, sw = np.cos(peri), np.sin(peri)
    cO, sO = np.cos(node), np.sin(node)
    ci, si = np.cos(inc), np.sin(inc)

    Px, Py, Pz = cO * cw - sO * sw * ci, sO * cw + cO * sw * ci, sw * si
    Qx, Qy, Qz = -cO * sw - sO * cw * ci, -sO * sw + cO * cw * ci, cw * si

    pos = np.stack([xv * Px + yv * Qx, xv * Py + yv * Qy, xv * Pz + yv * Qz])
    vel = np.stack([vxv * Px + vyv * Qx, vxv * Py + vyv * Qy, vxv * Pz + vyv * Qz])
    return pos, vel


def main() -> None:
    short = pq.read_table("data/pipeline/benchmark_objects.parquet").to_pandas()
    mpc = pq.read_table("data/pipeline/mpcorb.parquet").to_pandas()
    if "epoch_mjd" not in short.columns:
        short = short.merge(mpc[["name", "epoch_mjd"]].drop_duplicates("name"), on="name", how="left")
    d = short[(short.e.notna()) & (short.e < 1) & (short.epoch_mjd > 60000)].reset_index(drop=True)
    print(f"N-body refinement on shortlist: {len(d):,} objects")

    t0 = float(d.epoch_mjd.max())
    pos, vel = elements_to_state(d.a.values, d.e.values, d.i.values,
                                 d.node.values, d.peri.values, d.M.values)

    sim = rebound.Simulation()
    sim.units = ("AU", "yr", "Msun")
    sim.add(m=1.0)
    for body, m in GIANTS:
        p, v = helio_state(body, t0)
        sim.add(m=m, x=p[0], y=p[1], z=p[2],
                vx=v[0] * 365.25, vy=v[1] * 365.25, vz=v[2] * 365.25)
    for k in range(len(d)):
        sim.add(m=0.0, x=pos[0, k], y=pos[1, k], z=pos[2, k],
                vx=vel[0, k] * 365.25, vy=vel[1, k] * 365.25, vz=vel[2, k] * 365.25)
    sim.move_to_com()
    print(f"REBOUND: {sim.N} particles, integrating {t0:.0f} -> {MJD_START:.0f} MJD")

    epochs = np.arange(t0, MJD_START, -STEP)
    sim.integrator = "whfast"
    sim.dt = -0.05  # yr, negative because we integrate backwards
    store = []
    for i, target in enumerate(epochs):
        sim.integrate(target, exact_finish_time=0)
        arr = np.array([p.xyz for p in sim.particles])
        store.append(arr[5:] - arr[0])
        if i % 10 == 0:
            print(f"  epoch {i+1}/{len(epochs)}", flush=True)
    store = np.array(store)
    print(f"recorded {len(epochs)} epochs, array {store.shape}")

    cells = pq.read_table("data/pipeline/cells_b20_40.parquet").to_pandas()
    cell_sets = {int(o): np.fromiter(set(g.npix.astype(int)), dtype=np.int64)
                 for o, g in cells.groupby("norder")}

    hits: dict[int, int] = {}
    for k, mjd in enumerate(epochs):
        earth, _ = helio_state("earth", mjd)
        g = store[k] - earth
        g /= np.linalg.norm(g, axis=-1, keepdims=True)
        eq = np.stack([g[:, 0],
                       np.cos(OBLIQ) * g[:, 1] - np.sin(OBLIQ) * g[:, 2],
                       np.sin(OBLIQ) * g[:, 1] + np.cos(OBLIQ) * g[:, 2]], axis=1)
        dec = np.degrees(np.arcsin(np.clip(eq[:, 2], -1, 1)))
        ra = np.degrees(np.arctan2(eq[:, 1], eq[:, 0])) % 360.0
        for norder, pix in cell_sets.items():
            idx = lonlat_to_healpix(ra * u.deg, dec * u.deg, nside=2**norder, order="nested")
            for j in np.nonzero(np.isin(idx, pix))[0]:
                hits[int(j)] = hits.get(int(j), 0) + 1

    print(f"\nknown distant objects crossing our cells: {len(hits):,}")
    out = d.iloc[sorted(hits)].copy()
    out["epochs_in_cells"] = [hits[k] for k in sorted(hits)]
    out.sort_values("epochs_in_cells", ascending=False, inplace=True)
    out.to_parquet("data/pipeline/benchmark_objects.parquet", index=False)
    print(out[["name", "a", "e", "i", "epochs_in_cells"]].head(15).to_string(index=False))
    print("\nwrote data/pipeline/benchmark_objects.parquet")


if __name__ == "__main__":
    main()

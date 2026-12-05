"""Method test for position-only, distance-grid TNO linking.

The question: with PS1-like cadence (a dozen nights over five years), can a distance-grid
linker separate real TNOs from chance alignments? Tracklet priors failed; this drops the
angle prior and enumerates distance instead.

Runs on a synthetic field with known truth, so recovery and false positives are both measured.

Usage:
    python pipeline/orbit_linker.py
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from tno_benchmark import earth_heliocentric

OBLIQ = np.radians(23.4392911)


def ecl_to_equ(v):
    c, s = np.cos(OBLIQ), np.sin(OBLIQ)
    return np.array([v[0], c * v[1] - s * v[2], s * v[1] + c * v[2]])


def equ_to_ecl(v):
    c, s = np.cos(OBLIQ), np.sin(OBLIQ)
    return np.array([v[0], c * v[1] + s * v[2], -s * v[1] + c * v[2]])


def tangent_basis(ra_deg, dec_deg):
    ra, dec = np.radians(ra_deg), np.radians(dec_deg)
    east = np.array([-np.sin(ra), np.cos(ra), 0.0])
    north = np.array([-np.cos(ra) * np.sin(dec), -np.sin(ra) * np.sin(dec), np.cos(dec)])
    return east, north


def reflex_offset(e0, e1, d, ra0, dec0):
    """Angular offset (deg east, deg north) from Earth's motion between e0 and e1."""
    v = ecl_to_equ((e1 - e0) / d)          # radians
    east, north = tangent_basis(ra0, dec0)
    return np.degrees(v @ east), np.degrees(v @ north)


def make_field(n_bg, n_inj, nights, rng, box=(2.0, 2.0)):
    ra0, dec0 = 90.0, -25.0
    bg = []
    for t in nights:
        ra = ra0 + rng.uniform(-box[0] / 2, box[0] / 2, n_bg) / np.cos(np.radians(dec0))
        dec = dec0 + rng.uniform(-box[1] / 2, box[1] / 2, n_bg)
        bg.append(pd.DataFrame(dict(night=t, ra=ra, dec=dec, obj=-1)))
    bg = pd.concat(bg, ignore_index=True)

    inj = []
    for k in range(n_inj):
        d = np.exp(rng.uniform(np.log(25), np.log(90)))
        ra_t = ra0 + rng.uniform(-box[0] / 3, box[0] / 3)
        dec_t = dec0 + rng.uniform(-box[1] / 3, box[1] / 3)
        n = np.array([np.cos(np.radians(dec_t)) * np.cos(np.radians(ra_t)),
                      np.cos(np.radians(dec_t)) * np.sin(np.radians(ra_t)),
                      np.sin(np.radians(dec_t))])
        P = d * equ_to_ecl(n)          # heliocentric position along the line of sight
        for t in nights:
            g = ecl_to_equ(P) - ecl_to_equ(earth_heliocentric(t))
            g = g / np.linalg.norm(g)
            dec = np.degrees(np.arcsin(g[2]))
            ra = np.degrees(np.arctan2(g[1], g[0])) % 360
            inj.append(dict(night=t, ra=ra, dec=dec, obj=k, d_true=d))
    inj = pd.DataFrame(inj)
    return bg, inj


def unit(ra_deg, dec_deg):
    ra, dec = np.radians(ra_deg), np.radians(dec_deg)
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], axis=-1)


def link(field, seeds, d_grid, tol_arcsec=10.0, min_match=2, fit_rms=None):
    from scipy.spatial import cKDTree
    from orbit_fit import fit_orbit
    nights = np.sort(field.night.unique())
    by_night = {n: g for n, g in field.groupby("night")}
    trees = {n: cKDTree(unit(g.ra.values, g.dec.values)) for n, g in by_night.items()}
    thr = 2 * np.sin(np.radians(tol_arcsec / 3600) / 2)
    out = []
    fits_done = 0
    MAX_FITS = 800
    for (t0, ra0, dec0, obj0) in seeds:
        e0 = earth_heliocentric(t0)
        for t1 in nights:
            if t1 == t0:
                continue
            g1 = by_night[t1]; dt = t1 - t0
            rx, ry = reflex_offset(e0, earth_heliocentric(t1), 1.0, ra0, dec0)
            dra = (g1.ra.values - ra0) * np.cos(np.radians(dec0))
            ddec = g1.dec.values - dec0
            for d in d_grid:
                mu_x = (dra - rx / d) / dt
                mu_y = (ddec - ry / d) / dt
                match = np.zeros(len(g1), int)
                obs_t = [[t0] * len(g1), [ra0] * len(g1), [dec0] * len(g1)]
                obs = [[(t0, ra0, dec0)] for _ in range(len(g1))]
                obs[0][0:0] = []
                for t2 in nights:
                    if t2 in (t0, t1):
                        continue
                    dk = t2 - t0
                    rx2, ry2 = reflex_offset(e0, earth_heliocentric(t2), 1.0, ra0, dec0)
                    pr = ra0 + (mu_x * dk + rx2 / d) / np.cos(np.radians(dec0))
                    pd_ = dec0 + (mu_y * dk + ry2 / d)
                    dist, idx = trees[t2].query(unit(pr, pd_))
                    hit = dist < thr
                    match += hit
                    g2 = by_night[t2]
                    for k in np.nonzero(hit)[0]:
                        obs[k].append((t2, float(g2.ra.values[idx[k]]), float(g2.dec.values[idx[k]])))
                for i in np.nonzero(match >= max(min_match, 4))[0]:
                    o = [(t1, float(g1.ra.values[i]), float(g1.dec.values[i]))] + obs[i]
                    o = sorted({round(t, 3): (t, a, b) for t, a, b in o}.values())
                    rms = None
                    if fit_rms is not None and len(o) >= 4 and fits_done < MAX_FITS:
                        fits_done += 1
                        ts = [x[0] for x in o]; ras = [x[1] for x in o]; decs = [x[2] for x in o]
                        r = fit_orbit(t0, ts, ras, decs, d, ra0, dec0,
                                      float(g1.ra.values[i]), float(g1.dec.values[i]), t1)
                        rms = r["rms"] if r else 999.0
                        if rms > fit_rms:
                            continue
                    out.append(dict(obj0=obj0, d=d, match=int(match[i]), ra=ra0, dec=dec0,
                                    rms=rms, n_nights=len(o)))
    return pd.DataFrame(out)


def unit(ra_deg, dec_deg):
    ra, dec = np.radians(ra_deg), np.radians(dec_deg)
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], axis=-1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bg", type=int, default=800)
    ap.add_argument("--inj", type=int, default=60)
    ap.add_argument("--seeds", type=int, default=40)
    ap.add_argument("--tol", type=float, default=10.0)
    ap.add_argument("--min-match", type=int, default=2)
    ap.add_argument("--fit-rms", type=float, default=None)
    args = ap.parse_args()

    rng = np.random.default_rng(3)
    nights = np.array([55000, 55200, 55400, 55700, 56000, 56200, 56400, 56700], float)
    bg, inj = make_field(args.bg, args.inj, nights, rng)
    field = pd.concat([bg, inj[["night", "ra", "dec", "obj"]]], ignore_index=True)
    print(f"field: {len(field):,} positions ({args.bg} background/night + {args.inj} injected)")

    # seeds: half injected, half background
    inj_seeds = inj[inj.night == nights[0]].sample(min(args.seeds // 2, args.inj), random_state=1)
    bg_seeds = bg[bg.night == nights[0]].sample(args.seeds // 2, random_state=1)
    seeds = [(float(r.night), float(r.ra), float(r.dec), int(r.obj)) for _, r in inj_seeds.iterrows()]
    seeds += [(float(r.night), float(r.ra), float(r.dec), -1) for _, r in bg_seeds.iterrows()]

    import os as _os
    n_g = int(_os.environ.get("DGRID", "5"))
    d_grid = np.linspace(25.0, 90.0, n_g)
    res = link(field, seeds, d_grid, tol_arcsec=args.tol, min_match=args.min_match, fit_rms=args.fit_rms)
    print(f"chains: {len(res)}")
    if len(res):
        truth = res[res.obj0 >= 0]
        fake = res[res.obj0 < 0]
        print(f"  from injected seeds: {len(truth)}   from background seeds: {len(fake)}")
        ok = 0
        for _, r in truth.iterrows():
            dt = inj[(inj.obj == r.obj0)]
            if len(dt) and abs(r.d - dt.d_true.iloc[0]) / dt.d_true.iloc[0] < 0.35:
                ok += 1
        print(f"  injected chains with distance within 35% of truth: {ok}")


if __name__ == "__main__":
    main()


def link_iterative(field, seeds, d_grid, tol_coarse=300.0, tol_fine=30.0,
                   min_nights=4, rms_max=1.0, max_fits=600):
    """Grid seed -> initial orbit -> predict -> re-match -> refit, repeated a few times."""
    from scipy.spatial import cKDTree
    from orbit_fit import fit_orbit, state_from_pair, predict_radec
    nights = np.sort(field.night.unique())
    by_night = {n: g for n, g in field.groupby("night")}
    trees = {n: cKDTree(unit(g.ra.values, g.dec.values)) for n, g in by_night.items()}
    out, fits = [], 0

    for (t0, ra0, dec0, obj0) in seeds:
        for t1 in nights:
            if t1 == t0:
                continue
            g1 = by_night[t1]
            for d in d_grid:
                if fits >= max_fits:
                    return pd.DataFrame(out)
                fits += 1
                P0, v = state_from_pair(t0, ra0, dec0, t1, float(g1.ra.values[0]),
                                       float(g1.dec.values[0]), d)
                obs = [(t0, ra0, dec0)]
                tol = tol_coarse
                rms = None
                for _ in range(3):
                    ra_p, dec_p = predict_radec(P0, v, t0, nights)
                    obs = [(t0, ra0, dec0)]
                    for t2, ra2, dec2 in zip(nights, ra_p, dec_p):
                        d2, i2 = trees[t2].query(unit(ra2, dec2))
                        if d2 < 2 * np.sin(np.radians(tol / 3600) / 2):
                            g2 = by_night[t2]
                            obs.append((float(t2), float(g2.ra.values[i2]),
                                        float(g2.dec.values[i2])))
                    obs = sorted({round(t, 3): (t, a, b) for t, a, b in obs}.values())
                    if len(obs) < min_nights:
                        break
                    ts = [x[0] for x in obs]; ras = [x[1] for x in obs]; decs = [x[2] for x in obs]
                    r = fit_orbit(t0, ts, ras, decs, d, ra0, dec0,
                                  float(g1.ra.values[0]), float(g1.dec.values[0]), t1)
                    if r is None:
                        break
                    P0, v = r["state"][:3], r["state"][3:]
                    rms = r["rms"]
                    tol = tol_fine
                if rms is not None and rms < rms_max and len(obs) >= min_nights:
                    out.append(dict(obj0=obj0, d=d, rms=rms, n_nights=len(obs),
                                    ra=ra0, dec=dec0))
    return pd.DataFrame(out)

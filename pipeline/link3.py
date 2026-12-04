"""Three-night linker: build per-night tracklets, then require consistency across nights.

This is the discriminator the earlier runs said we need. A per-night tracklet carries a
rate and position angle measured over the night's exposure sequence. A real object keeps
that rate and angle on the next night, and lands where the rate predicts.

Outputs, for one cell: the number of three-night chains that survive, on real data
(background) and on injected data (signal).

Usage:
    python pipeline/link3.py --npix 6168
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from inject_realistic import inject, load_cell
from stream_cells import unit_vectors

TRACK_R = 3.0        # arcsec, max separation within a night's pair
DT_MIN, DT_MAX = 0.1, 3.0
RATE_MIN, RATE_MAX = 0.2, 8.0
RATE_TOL = 1.5       # arcsec/hr agreement between nights
PA_TOL = 40.0        # degrees
POS_TOL = 35.0       # arcsec, position tolerance at the second/third night


def uv1(ra_deg, dec_deg):
    ra, dec = np.radians(ra_deg), np.radians(dec_deg)
    return np.array([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])


def night_tracklets(g: pd.DataFrame) -> pd.DataFrame:
    ra = g.ra.values; dec = g.dec.values; t = g.obsTime.values
    x = unit_vectors(ra, dec)
    thr = 2 * np.sin(np.radians(TRACK_R / 3600.0) / 2.0)
    pr = cKDTree(x).query_pairs(thr, output_type="ndarray")
    if len(pr) == 0:
        return pd.DataFrame()
    dt = np.abs(t[pr[:, 0]] - t[pr[:, 1]]) * 24.0
    sep = np.degrees(np.arccos(np.clip(
        np.sum(x[pr[:, 0]] * x[pr[:, 1]], axis=1), -1, 1))) * 3600.0
    with np.errstate(divide="ignore", invalid="ignore"):
        rate = sep / dt
    ok = (dt > DT_MIN) & (dt < DT_MAX) & (rate > RATE_MIN) & (rate < RATE_MAX)
    if not ok.any():
        return pd.DataFrame()
    a, b = pr[ok, 0], pr[ok, 1]
    # position angle, measured on the sky (RA scaled by cos dec)
    ddec = np.radians(dec[b] - dec[a])
    dra = np.radians(ra[b] - ra[a]) * np.cos(np.radians(dec[a]))
    pa = np.degrees(np.arctan2(ddec, dra)) % 360.0
    return pd.DataFrame(dict(
        t_mid=0.5 * (t[a] + t[b]),
        ra=0.5 * (ra[a] + ra[b]),
        dec=0.5 * (dec[a] + dec[b]),
        rate=rate[ok], pa=pa,
        mag=0.5 * (g.mag.values[a] + g.mag.values[b]),
        obj=g._obj.values[a] if "_obj" in g else -1,
    ))


def inject_triple(df, triples, n, rng, ast_err=0.15):
    """Place synthetic objects on all three nights of a triple."""
    rows, truth = [], []
    by_night = {k: np.sort(g.obsTime.unique()) for k, g in df.groupby("night")}
    for i in range(n):
        trip = triples[rng.integers(len(triples))]
        base = df[df.night == trip[0]]
        j = rng.integers(len(base))
        ra0, dec0 = base.ra.iloc[j], base.dec.iloc[j]
        rate = np.exp(rng.uniform(np.log(0.5), np.log(5.0)))
        pa = rng.uniform(0, 2 * np.pi)
        mag = rng.uniform(19, 22.5)
        t0 = float(np.min(by_night[trip[0]]))
        placed = 0
        for night in trip:
            ts_all = by_night[night]
            ts = np.array([np.min(ts_all), np.max(ts_all)]) if len(ts_all) > 1 else ts_all
            for tt in ts:
                dt_hr = (tt - t0) * 24.0
                step = np.radians(rate * dt_hr / 3600.0)
                ra = ra0 + np.degrees(step * np.cos(pa)) / np.cos(np.radians(dec0))
                dec = dec0 + np.degrees(step * np.sin(pa))
                ra += rng.normal(0, ast_err / 3600.0) / np.cos(np.radians(dec))
                dec += rng.normal(0, ast_err / 3600.0)
                m = mag + rng.normal(0, 0.05)
                rows.append(dict(ra=ra, dec=dec, obsTime=tt, filterID=1,
                                 psfFlux=10 ** (-0.4 * (m - 25.0)), psfQf=1.0,
                                 mag=m, night=night, _obj=i))
                placed += 1
        truth.append(dict(obj=i, mag=mag, rate=rate, placed=placed))
    return pd.DataFrame(rows), pd.DataFrame(truth)


def build_tracklets(df: pd.DataFrame) -> pd.DataFrame:
    out = [night_tracklets(g) for _, g in df.groupby("night")]
    out = [o for o in out if len(o)]
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def link(tr: pd.DataFrame, nights_used, tol=POS_TOL, max_seeds=1500, rng=None):
    """Count chains that survive on three consecutive observed nights."""
    chains = 0
    recovered = set()
    rng = rng or np.random.default_rng(0)
    for n0, n1, n2 in nights_used:
        a = tr[np.floor(tr.t_mid) == n0]
        b = tr[np.floor(tr.t_mid) == n1]
        c = tr[np.floor(tr.t_mid) == n2]
        if len(a) == 0 or len(b) == 0 or len(c) == 0:
            continue
        tb = cKDTree(unit_vectors(b.ra.values, b.dec.values))
        tc = cKDTree(unit_vectors(c.ra.values, c.dec.values))
        if len(a) > max_seeds:
            a = a.iloc[rng.choice(len(a), max_seeds, replace=False)]
        for _, s in a.iterrows():
            dt_b = (n1 - n0) * 24.0
            dt_c = (n2 - n0) * 24.0
            # predicted position from the seed's own rate and angle
            step_b = np.radians(s.rate * dt_b / 3600.0)
            step_c = np.radians(s.rate * dt_c / 3600.0)
            pa = np.radians(s.pa)
            pb = (s.ra + np.degrees(step_b * np.cos(pa)) / np.cos(np.radians(s.dec)),
                  s.dec + np.degrees(step_b * np.sin(pa)))
            pc = (s.ra + np.degrees(step_c * np.cos(pa)) / np.cos(np.radians(s.dec)),
                  s.dec + np.degrees(step_c * np.sin(pa)))
            thr = 2 * np.sin(np.radians(tol / 3600.0) / 2.0)
            ib = tb.query_ball_point(uv1(*pb), thr)
            if not ib:
                continue
            ic = tc.query_ball_point(uv1(*pc), thr)
            if not ic:
                continue
            okb = [i for i in np.atleast_1d(ib)
                   if abs(b.rate.values[i] - s.rate) < RATE_TOL
                   and min(abs(b.pa.values[i] - s.pa), 360 - abs(b.pa.values[i] - s.pa)) < PA_TOL]
            if not okb:
                continue
            okc = [i for i in np.atleast_1d(ic)
                   if abs(c.rate.values[i] - s.rate) < RATE_TOL
                   and min(abs(c.pa.values[i] - s.pa), 360 - abs(c.pa.values[i] - s.pa)) < PA_TOL]
            if not okc:
                continue
            for j in okb:
                for k in okc:
                    chains += 1
                    ob, oc = int(b.obj.values[j]), int(c.obj.values[k])
                    if ob >= 0 and ob == oc and ob == int(s.obj):
                        recovered.add(ob)
    return chains, recovered


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--npix", type=int, default=6168)
    ap.add_argument("--n", type=int, default=3000)
    args = ap.parse_args()

    cells = pd.read_parquet("data/pipeline/run50.parquet")
    row = cells[cells.npix == args.npix].iloc[0]
    df = load_cell(row.key)
    df["_obj"] = -1
    print(f"cell {args.npix}: {len(df):,} detections, {df.night.nunique()} nights")

    tr = build_tracklets(df)
    print(f"per-night tracklets: {len(tr):,}")

    # choose night triples spanning < 40 days, requiring all three observed
    nights = np.sort(df.night.unique())
    triples = [(nights[i], nights[j], nights[k])
               for i in range(len(nights)) for j in range(i + 1, len(nights))
               for k in range(j + 1, len(nights))
               if nights[k] - nights[i] < 40]
    triples = triples[:12]
    print(f"using {len(triples)} night triples")

    chains, rec = link(tr, triples)
    print(f"BACKGROUND: {chains:,} three-night chains on real data")

    rng = np.random.default_rng(args.npix)
    inj, truth = inject_triple(df, triples, args.n, rng)
    if inj is not None:
        mix = pd.concat([df, inj], ignore_index=True)
        tr2 = build_tracklets(mix)
        chains2, _ = link(tr2, triples)
        truth["recovered"] = truth.obj.isin(rec)
        print(f"WITH INJECTION: {chains2:,} chains (+{chains2-chains:,})")
        print(f"injected objects recovered by 3-night link: "
              f"{truth.recovered.sum()}/{len(truth)} "
              f"({100*truth.recovered.mean():.1f}%)")


if __name__ == "__main__":
    main()

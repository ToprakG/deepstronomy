"""Two-body orbit fitting for linked detections.

The distance grid is a crude substitute for solving for range. This takes a grid hypothesis
(seed, second detection, trial distance), converts it to a heliocentric state vector, and
fits that state to all matched nights by least squares with RK4 propagation.

A grid hit that refines to sub-arcsecond residuals is a real orbit; one that does not is a
chance alignment.

Usage:
    python pipeline/orbit_fit.py
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import least_squares

from tno_benchmark import earth_heliocentric

OBLIQ = np.radians(23.4392911)
MU = 4 * np.pi**2 / 365.25**2      # AU^3 / day^2


def equ_to_ecl(v):
    c, s = np.cos(OBLIQ), np.sin(OBLIQ)
    return np.array([v[0], c * v[1] + s * v[2], -s * v[1] + c * v[2]])


def ecl_to_equ(v):
    c, s = np.cos(OBLIQ), np.sin(OBLIQ)
    return np.array([v[0], c * v[1] - s * v[2], s * v[1] + c * v[2]])


def los(ra_deg, dec_deg):
    ra, dec = np.radians(ra_deg), np.radians(dec_deg)
    v = np.array([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])
    return equ_to_ecl(v)


def position_at_distance(t, ra, dec, d):
    """Heliocentric position with |P| = d along the given line of sight.

    Solves |E + Delta*n| = d for the range Delta, which is not d.
    """
    E = earth_heliocentric(t)
    n = los(ra, dec)
    b = float(E @ n)
    c = float(E @ E) - d * d
    disc = b * b - c
    if disc <= 0:
        return None
    Delta = -b + np.sqrt(disc)
    return E + Delta * n


def state_from_pair(t0, ra0, dec0, t1, ra1, dec1, d):
    """Heliocentric state at t0 given two angles and a trial heliocentric distance."""
    P0 = position_at_distance(t0, ra0, dec0, d)
    P1 = position_at_distance(t1, ra1, dec1, d)
    if P0 is None or P1 is None:
        return None, None
    return P0, (P1 - P0) / (t1 - t0)


def accel(r):
    return -MU * r / np.linalg.norm(r) ** 3


def propagate(P0, v, t0, times, dt=4.0):
    """RK4 two-body propagation; returns positions at `times`."""
    P = np.array(P0, float); V = np.array(v, float)
    t = t0
    out = []
    order = np.argsort(times)
    ts = np.asarray(times)[order]
    for tt in ts:
        while t < tt - 1e-9:
            h = min(dt, tt - t)
            k1v = accel(P); k1x = V
            k2v = accel(P + 0.5 * h * k1x); k2x = V + 0.5 * h * k1v
            k3v = accel(P + 0.5 * h * k2x); k3x = V + 0.5 * h * k2v
            k4v = accel(P + h * k3x);      k4x = V + h * k3v
            P = P + h / 6 * (k1x + 2 * k2x + 2 * k3x + k4x)
            V = V + h / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
            t += h
        out.append(P.copy())
    res = np.array(out)
    inv = np.empty_like(order); inv[order] = np.arange(len(order))
    return res[inv]


def predict_radec(P0, v, t0, times):
    pos = propagate(P0, v, t0, times)
    g = np.array([ecl_to_equ(p) - ecl_to_equ(earth_heliocentric(t))
                  for p, t in zip(pos, times)])
    g /= np.linalg.norm(g, axis=1, keepdims=True)
    dec = np.degrees(np.arcsin(g[:, 2]))
    ra = np.degrees(np.arctan2(g[:, 1], g[:, 0])) % 360
    return ra, dec


def residuals(params, t0, times, ra_obs, dec_obs):
    P0, v = params[:3], params[3:]
    ra, dec = predict_radec(P0, v, t0, times)
    dra = (ra - ra_obs) * np.cos(np.radians(dec_obs))
    ddec = dec - dec_obs
    return np.concatenate([dra, ddec]) * 3600      # arcsec


def fit_orbit(t0, times, ra_obs, dec_obs, d_guess, ra0, dec0, ra1, dec1, t1):
    P0, v = state_from_pair(t0, ra0, dec0, t1, ra1, dec1, d_guess)
    if P0 is None:
        return None
    x0 = np.concatenate([P0, v])
    try:
        r = least_squares(residuals, x0, args=(t0, np.asarray(times),
                                               np.asarray(ra_obs), np.asarray(dec_obs)),
                          diff_step=1e-6, max_nfev=15)
    except Exception:  # noqa: BLE001
        return None
    res = residuals(r.x, t0, np.asarray(times), np.asarray(ra_obs), np.asarray(dec_obs))
    return dict(state=r.x, rms=float(np.sqrt(np.mean(res**2))), maxres=float(np.max(np.abs(res))))


if __name__ == "__main__":
    import orbit_linker as ol
    rng = np.random.default_rng(3)
    nights = np.array([55000, 55200, 55400, 55700, 56000, 56200, 56400, 56700], float)
    bg, inj = ol.make_field(0, 12, nights, rng)
    print("fitting injected orbits from their first three nights:\n")
    ok = 0
    for obj, g in inj.groupby("obj"):
        g = g.sort_values("night").reset_index(drop=True)
        truth_d = g.d_true.iloc[0]
        for d_guess in (truth_d, truth_d * 0.8, truth_d * 1.25):
            res = fit_orbit(g.night[0], g.night.values, g.ra.values, g.dec.values,
                            d_guess, g.ra[0], g.dec[0], g.ra[1], g.dec[1], g.night[1])
            if res:
                print(f"  obj {obj:2d} d_true={truth_d:5.1f} d_guess={d_guess:5.1f} "
                      f"-> rms {res['rms']:7.2f}\" max {res['maxres']:8.1f}\"")
                if d_guess == truth_d and res["rms"] < 1.0:
                    ok += 1
                break
    print(f"\norbits recovered at truth distance with rms < 1\": {ok}/12")

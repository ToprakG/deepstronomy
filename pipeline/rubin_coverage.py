"""Where has Rubin actually observed the ecliptic, and with how many nights?

Rubin is the only public dataset deeper than the DECam catalogue that has never been linked for
TNOs: Fink's SSO association matches alerts to known MPC objects at 1", so a TNO moving ~1'/day
becomes a new diaObject every night and nobody links them. That is the gap.

But linking needs nights. This prints, for a grid of ecliptic tiles, how many single-night
detections Rubin has there and over how many nights, so we can pick the fields worth running.

Usage:
    python pipeline/rubin_coverage.py --start 2024-01-01 --end 2026-12-06
"""

from __future__ import annotations

import argparse
import os
import sys
import warnings

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import orbitsift_fast  # noqa: E402

orbitsift_fast.install()

from orbitsift import net, rubin, tiles  # noqa: E402

warnings.filterwarnings("ignore")


def ecliptic_dec(ra):
    """Declination of ecliptic latitude 0 at this RA (found by scanning dec, not by a formula)."""
    from astropy.coordinates import SkyCoord
    import astropy.units as u

    decs = np.arange(-40.0, 40.01, 0.25)
    c = SkyCoord(np.full_like(decs, ra) * u.deg, decs * u.deg, frame="icrs")
    return float(decs[np.argmin(np.abs(c.barycentrictrueecliptic.lat.deg))])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2024-01-01")
    ap.add_argument("--end", default="2026-12-06")
    ap.add_argument("--step", type=int, default=5)
    args = ap.parse_args()

    env = os.environ.get("ORBITSIFT_CONTACT")
    if not env:
        print("set ORBITSIFT_CONTACT first", file=sys.stderr)
        return
    net.settings["contact"] = env

    print(f"Rubin ecliptic coverage {args.start}..{args.end}")
    print(f"{'tile':>9s} {'single-night':>12s} {'nights':>6s} {'exposures':>9s}")
    for ra in range(195, 350, args.step):
        dec = ecliptic_dec(ra + 0.5)
        t = tiles.tile(ra + 0.5, dec)
        try:
            T = rubin.alerts(t, args.start, args.end)
            ok = rubin.select(T)
        except Exception as e:  # noqa: BLE001
            print(f"{t['id']:>9s}  error: {str(e)[:60]}", flush=True)
            continue
        n = int(ok.sum())
        nights = len(np.unique(np.floor(T["midpointMjdTai"][ok] - 0.5))) if n else 0
        exps = len(np.unique(rubin._name(T)[ok])) if n else 0
        print(f"{t['id']:>9s} {n:12d} {nights:6d} {exps:9d}", flush=True)


if __name__ == "__main__":
    main()

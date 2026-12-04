"""Verify a reported object position against public archives.

Given a position (and optionally a date), check whether independent public data contain a
source there, and whether its motion is consistent with a distant Solar System object.

Built for the case where positions arrive from a collaborator: it is the first thing to run.

Usage:
    python pipeline/verify_position.py --ra 210.8 --dec 54.3 --radius 2
    python pipeline/verify_position.py --ra 210.8 --dec 54.3 --radius 2 --epoch 58000
"""

from __future__ import annotations

import argparse
import io

import numpy as np
import pandas as pd
import requests


def ztf_detections(ra, dec, radius_arcsec, band="r"):
    """All public ZTF detections near a position (IRSA light-curve API)."""
    url = "https://irsa.ipac.caltech.edu/cgi-bin/ZTF/nph_light_curves"
    params = {"POS": f"CIRCLE {ra} {dec} {radius_arcsec/3600.0}", "BANDNAME": band, "FORMAT": "CSV"}
    try:
        r = requests.get(url, params=params, timeout=120)
        if r.status_code != 200 or len(r.content) < 50:
            return pd.DataFrame()
        df = pd.read_csv(io.StringIO(r.text))
        return df
    except Exception:  # noqa: BLE001
        return pd.DataFrame()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ra", type=float, required=True)
    ap.add_argument("--dec", type=float, required=True)
    ap.add_argument("--radius", type=float, default=2.0, help="arcsec")
    ap.add_argument("--band", default="r")
    ap.add_argument("--epoch", type=float, default=None, help="MJD to centre the search on")
    args = ap.parse_args()

    print(f"position RA={args.ra:.4f} Dec={args.dec:.4f}  radius {args.radius}\"")
    df = ztf_detections(args.ra, args.dec, args.radius, args.band)
    if df.empty:
        print("  ZTF: no detections returned")
        return

    df = df[np.isfinite(df.get("mag", np.nan))]
    print(f"  ZTF: {len(df)} detections, {df.mjd.min():.0f}-{df.mjd.max():.0f} MJD")
    df = df.sort_values("mjd")
    print("\n  date (MJD)   mag    err   sep(\")")
    for _, row in df.head(15).iterrows():
        sep = np.hypot((row.ra - args.ra) * np.cos(np.radians(args.dec)), row.dec - args.dec) * 3600
        print(f"  {row.mjd:11.2f}  {row.mag:5.2f}  {row.magerr:4.2f}  {sep:6.2f}")

    if len(df) >= 3:
        t = df.mjd.values; ra = df.ra.values; dec = df.dec.values
        A = np.vstack([t - t.mean(), np.ones_like(t)]).T
        try:
            coef, *_ = np.linalg.lstsq(A, ra, rcond=None)
            coefd, *_ = np.linalg.lstsq(A, dec, rcond=None)
            rate = np.hypot(coef[0], coefd[0]) * 3600 * 24   # arcsec/day
            print(f"\n  linear fit over {len(df)} detections: {rate:.2f} arcsec/day")
            print(f"  (TNOs at 40 au move ~0.9 arcsec/day; MBAs 100-900)")
        except Exception:  # noqa: BLE001
            pass


if __name__ == "__main__":
    main()

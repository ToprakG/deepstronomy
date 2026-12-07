"""Re-measure someone else's astrometry in the DECam images, independently.

Given ADES positions (time + RA/Dec), find the CCD that holds each one, fetch it, and measure the
source at that position with a forced PSF fit tied to Gaia DR3 stars in the same frame. The
published positions are only the *starting point* of the fit: the measured position is what the
image says.

The quantity that matters is not our position alone but the per-CCD Gaia tie: if the frame itself is
tied to Gaia at 0.1", a disagreement with the published position is about the astrometry, not about
the WCS.

Usage:
    python pipeline/measure_cerati.py --psv data/candidates/cerati_2026DS78.psv --n 6
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pipeline"))
import orbitsift_fast  # noqa: E402  (also installs the catalogue fetch fix)

orbitsift_fast.install()

from orbitsift import images, net  # noqa: E402

CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "ccds")


def read_psv(path):
    rows, cols = [], None
    for line in open(path):
        s = line.rstrip("\n")
        if not s or s.startswith("#") or s.startswith("!"):
            continue
        p = s.split("|")
        if cols is None or s.lower().startswith("trksub"):
            cols = [c.strip() for c in p]
            continue
        if len(p) < 8 or not p[4].strip():
            continue
        rows.append(dict(zip(cols, p)))
    return rows


def pick(rows, n):
    """n positions spread across the arc (always including the first and last)."""
    if len(rows) <= n:
        return rows
    ix = np.linspace(0, len(rows) - 1, n).round().astype(int)
    return [rows[i] for i in sorted(set(ix))]


def find_ccd(ra, dec, mjd):
    """The archive CCD whose exposure starts within a minute of mjd and covers (ra, dec)."""
    recs = images.archive_hdus(ra, dec, size=0.001)
    best = None
    for r in recs:
        try:
            m = images.mjd_of(r["file_dateobs"]) + (float(r.get("exptime") or 0) / 2) / 86400
        except Exception:
            continue
        dt = abs(m - mjd) * 86400
        if dt < 120 and (best is None or dt < best[1]):
            best = (r, dt)
    return best


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--psv", required=True)
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    os.makedirs(CACHE, exist_ok=True)
    rows = pick(read_psv(args.psv), args.n)
    print(f"{len(rows)} positions from {args.psv}", flush=True)

    out = []
    for r in rows:
        ra, dec = float(r["ra"]), float(r["dec"])
        mjd = images.mjd_of(r["obsTime"])
        rms = max(float(r.get("rmsRA") or 0.1), 0.05)
        found = find_ccd(ra, dec, mjd)
        if not found:
            print(f"  {r['obsTime']}  no CCD within 2 min", flush=True)
            continue
        rec, dt = found
        try:
            path = images.retrieve(rec, CACHE)
        except Exception as e:  # noqa: BLE001
            print(f"  {r['obsTime']}  fetch failed: {str(e)[:60]}", flush=True)
            continue
        m, _ = images.measure(path, lambda mid: (ra, dec, [[rms * rms, 0.0], [0.0, rms * rms]]))
        if "ra" not in m:
            print(f"  {r['obsTime']}  no measurement ({m.get('err')})", flush=True)
            continue
        dra = (m["ra"] - ra) * np.cos(np.radians(dec)) * 3600
        ddec = (m["dec"] - dec) * 3600
        sep = float(np.hypot(dra, ddec))
        star_rms = None
        if isinstance(m.get("stars"), dict) and m["stars"].get("rms") is not None:
            star_rms = float(m["stars"]["rms"])
        nstars = int((m.get("stars") or {}).get("n") or 0)
        # how much the Gaia tie moved the raw WCS position: if this is large, the frame needed it
        tie = 3600 * abs((m["ra"] - m["ra_raw"]) * np.cos(np.radians(dec))) if "ra_raw" in m else float("nan")
        print(f"  {r['obsTime'][:19]}  d={sep:5.2f}\"  (dRA {dra:+5.2f}, dDec {ddec:+5.2f})  "
              f"SNR {m.get('snr_fit', float('nan')):4.1f}  stars {nstars:2d}  gaia tie {tie:4.2f}\"  "
              f"{m.get('file', '')[:24]}", flush=True)
        out.append(dict(obsTime=r["obsTime"], ra=ra, dec=dec, ra_meas=m["ra"], dec_meas=m["dec"],
                        sep_arcsec=sep, dra=dra, ddec=ddec, snr=m.get("snr_fit"),
                        mag=m.get("mag"), star_rms=star_rms, n_stars=nstars, gaia_tie_arcsec=tie,
                        file=m.get("file"), dt_s=dt))

    if out:
        s = np.array([o["sep_arcsec"] for o in out])
        print(f"\n{len(out)} measured: median {np.median(s):.2f}\"  max {s.max():.2f}\"")
        p = args.out or (os.path.splitext(args.psv)[0] + "_measured.json")
        json.dump(out, open(p, "w"), indent=1)
        print(f"wrote {p}")


if __name__ == "__main__":
    main()

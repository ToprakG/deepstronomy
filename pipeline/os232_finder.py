"""Figure and numbers for the observing proposal: where OS-232 could be in early 2027.

Two hypotheses for the second epoch (the 2017 pair vs the 2014 single detection) give two orbits
and two sky strips. The uncertainty from a two-opposition arc is almost entirely *along* the track,
so each is a long thin arc, not a blob: the search is a linear mosaic.

Usage:
    python pipeline/os232_finder.py [--epoch 2027-03-15]
"""

from __future__ import annotations

import argparse
import json
import warnings

import numpy as np

warnings.filterwarnings("ignore")

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from astropy.time import Time  # noqa: E402

from orbitsift import orbit  # noqa: E402

FITS = {"2015+2017 (two detections)": ("data/candidates/sub_2015_2017_fit.json", "#1f77b4"),
        "2015+2014 (one detection)": ("data/candidates/sub_2014_2015_fit.json", "#d62728")}


def clones(path, epoch, n=4000, seed=7):
    d = json.load(open(path))["orbit"]
    x0, v0, cov, t0 = np.array(d["x0"]), np.array(d["v0"]), np.array(d["cov"]), d["t0_jd_tdb"]
    S = np.random.default_rng(seed).multivariate_normal(np.concatenate([x0, v0]), cov, n)
    ra, dec = orbit.predict(S, t0, Time(epoch, scale="utc").mjd, site="500")
    return np.ravel(ra), np.ravel(dec)


def geometry(ra, dec):
    """Principle axes of the clone cloud in the tangent plane: length, width (99.5%), area."""
    ra0, dec0 = np.median(ra), np.median(dec)
    x = (ra - ra0) * np.cos(np.radians(dec0)) * 3600
    y = (dec - dec0) * 3600
    C = np.cov(np.vstack([x, y]))
    w, V = np.linalg.eigh(C)
    u = V[:, np.argmax(w)]
    v = V[:, np.argmin(w)]
    along, across = x * u[0] + y * u[1], x * v[0] + y * v[1]
    lo, hi = np.percentile(along, [0.25, 99.75])
    lw = np.percentile(np.abs(across), 99.5) * 2
    return dict(ra=ra0, dec=dec0, length=(hi - lo) / 3600, width=lw / 3600,
                area=(hi - lo) / 3600 * lw / 3600,
                pa=float(np.degrees(np.arctan2(u[1], u[0]))), x=x, y=y, u=u)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--epoch", default="2027-03-15")
    args = ap.parse_args()

    fig, ax = plt.subplots(figsize=(9.5, 4.2))
    for label, (path, colour) in FITS.items():
        ra, dec = clones(path, args.epoch)
        g = geometry(ra, dec)
        print(f"{label}: centre RA {g['ra']:.2f} Dec {g['dec']:+.2f}  "
              f"strip {g['length']:.1f} x {g['width']:.2f} deg  area {g['area']:.2f} deg2  PA {g['pa']:.0f}")
        ax.scatter(ra, dec, s=0.8, color=colour, alpha=0.18, linewidths=0)
        ax.plot(g["ra"], g["dec"], "+", color=colour, markersize=10, markeredgewidth=1.5)
        # 0.4 deg^2 pointing, at the strip's centre
        h = 0.32
        ax.add_patch(plt.Rectangle((g["ra"] - h / np.cos(np.radians(g["dec"])), g["dec"] - h),
                                   2 * h / np.cos(np.radians(g["dec"])), 2 * h,
                                   fill=False, edgecolor=colour, linestyle="--", linewidth=0.8))
        ax.annotate(f"{label}\n{g['length']:.0f}° long, {g['width']*60:.0f}' wide",
                    (g["ra"], g["dec"]), textcoords="offset points", xytext=(8, 8),
                    color=colour, fontsize=8)

    ax.set_xlabel("RA (deg)")
    ax.set_ylabel("Dec (deg)")
    ax.invert_xaxis()
    ax.set_title(f"OS-232: where it could be on {args.epoch} (4000 orbit clones per hypothesis)")
    ax.grid(alpha=0.2)
    fig.tight_layout()
    out = "docs/img/os232_finder.png"
    fig.savefig(out, dpi=160)
    print("wrote", out)


if __name__ == "__main__":
    main()

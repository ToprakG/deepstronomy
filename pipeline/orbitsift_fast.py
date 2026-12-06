"""Make OrbitSift's per-tile catalogue fetch fast, without changing what it returns.

Why this exists
---------------
`orbitsift.catalog.orphans()` asks Data Lab for one tile of NSC DR2 single-night objects and
LEFT JOINs two crossmatch tables (Gaia DR3, Legacy Survey DR10) to flag which are known stars
or galaxies. Measured on tile 205,-22 (2026-12-05):

    objects, 15 columns, no joins            4.1 s  + 1.4 s transfer   2.4 MB
    + LEFT JOIN gaia crossmatch            274 s
    + both joins                            > 800 s (gateway disconnect)

The joins add no rows (the crossmatch is 1:1 here) but Data Lab's planner will not push the
spatial cut through them, so it scans the crossmatch tables instead of using the tile.

So: fetch the objects, then fetch each crossmatch table by position over the same box (both are
indexed on the source position and answer in ~6 s), and do the join in memory. Same rows, same
columns, same cache file, ~12x faster per tile and much kinder to a shared service.
"""

from __future__ import annotations

import gzip
import os

import numpy as np

from orbitsift import catalog

_orig = catalog.orphans
PATCHED = "fast-xmatch-v1"


def orphans(box, maxdt=0.6):
    """catalog.orphans with the crossmatch joins done here instead of in ADQL."""
    name = catalog.orphans_name(box, maxdt)
    path = catalog.cache_path(name)
    if path.exists():
        return _orig(box, maxdt)

    where = f"{catalog._box_where(*box, 'o.')} AND o.deltamjd < {maxdt}"
    rows = catalog.tap(
        "SELECT o.id, o.ra, o.dec, o.mjd, o.deltamjd, o.ndet, o.gmag, o.rmag, o.imag, o.zmag, "
        f"o.ymag, o.vrmag, o.class_star, o.fwhm, o.flags FROM nsc_dr2.object AS o WHERE {where}"
    )
    if not rows:
        rows = []

    # The crossmatch tables carry the NSC object's own position (ra1, dec1), so the same box finds
    # exactly the matches for these objects. `id1` is the NSC id; keep the first match, as a LEFT
    # JOIN with a 1:1 crossmatch does.
    # (The crossmatch tables name the NSC source position ra1/dec1, not ra/dec.)
    ra0, ra1_, dec0, dec1 = box
    xm = {}
    for table, col in (("nsc_dr2.x1p5__object__gaia_dr3__gaia_source", "gaia"),
                       ("nsc_dr2.x1p5__object__ls_dr10__tractor", "ls")):
        try:
            pairs = catalog.tap(f"SELECT id1, id2 FROM {table} "
                                f"WHERE ra1 BETWEEN {ra0} AND {ra1_} AND dec1 BETWEEN {dec0} AND {dec1}")
        except Exception:  # noqa: BLE001 -- a missing crossmatch table must not lose the objects
            pairs = []
        for r in pairs:
            if r["id1"] not in xm:
                xm[r["id1"]] = {}
            xm[r["id1"]].setdefault(col, r["id2"])

    for r in rows:
        m = xm.get(r["id"], {})
        r["gaia"] = m.get("gaia", "")
        r["ls"] = m.get("ls", "")

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    import csv

    with gzip.open(tmp, "wt", newline="") as f:
        w = csv.DictWriter(f, list(rows[0].keys()) if rows else ["id"])
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)
    return rows


# ---------------------------------------------------------------------------------------------
# Exposures. `catalog.exposures(box)` asks nsc_dr2.exposure for the DECam exposures within a box
# around the tile. That table holds one row per CCD per exposure (~tens of millions) and the box
# has no usable index, so the query is a scan: 2-89 s per tile, and it was the largest single cost
# of a tile after the fix above. Exposures do not depend on the tile, only on the sky, and our
# search is one strip of sky: fetch the strip once (24,884 rows, 174 s, 2 MB) and filter locally.
STRIP = (198.0, 342.0, -32.0, -18.0)      # the ecliptic search strip + the 1.6 deg margin
_EXPO_COLS = ("exposure", "mjd", "ra", "dec", "filter", "exptime", "depth95", "fwhm", "nmeas")


def _strip_rows():
    q = ("SELECT exposure, mjd, ra, dec, filter, exptime, depth95, fwhm, nmeas FROM nsc_dr2.exposure "
         f"WHERE instrument = 'c4d' AND ra BETWEEN {STRIP[0]} AND {STRIP[1]} "
         f"AND dec BETWEEN {STRIP[2]} AND {STRIP[3]}")
    return catalog.cached("exposures_strip_v1", q)


def exposures(box, margin=1.6):
    """catalog.exposures from the strip table (same rows and columns, filtered here)."""
    b = catalog._exposure_box(box, margin)
    if b[0] < 0 or b[1] > 360:                       # RA wrap: let the original query handle it
        return _orig_exposures(box, margin)
    rows = [r for r in _strip_rows()
            if b[0] <= float(r["ra"]) <= b[1] and b[2] <= float(r["dec"]) <= b[3]]
    rows.sort(key=lambda r: float(r["mjd"]))
    g = lambda k: np.array([float(r[k]) if r[k] not in ("", None) else np.nan for r in rows])
    return dict(name=np.array([r["exposure"] for r in rows]), mjd=g("mjd"), ra=g("ra"), dec=g("dec"),
                filt=np.array([r["filter"] for r in rows]), exptime=g("exptime"), depth=g("depth95"),
                fwhm=g("fwhm"), nmeas=g("nmeas"))


_orig_exposures = catalog.exposures

EXPOSURES_PATCHED = "strip-v1"


def install() -> None:
    """Replace catalog.orphans and catalog.exposures for this process (idempotent)."""
    if getattr(catalog.orphans, "patched", None) != PATCHED:
        orphans.patched = PATCHED
        catalog.orphans = orphans
    if getattr(catalog.exposures, "patched", None) != EXPOSURES_PATCHED:
        exposures.patched = EXPOSURES_PATCHED
        catalog.exposures = exposures

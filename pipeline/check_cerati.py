"""Independent check of Cerati's designated-object astrometry.

For each object with published positions, ask JPL Horizons where the object was at each
observation time, and compare with the published position. Horizons knows nothing about his
pipeline, so the residuals test the astrometry against an independent ephemeris.

Usage:
    python pipeline/check_cerati.py
"""

from __future__ import annotations

import time

import numpy as np
import pandas as pd
import requests

from astropy.time import Time

HORIZONS = "https://ssd.jpl.nasa.gov/api/horizons.api"


def load_positions(path="data/cerati/designated_v3.psv"):
    rows, cols = [], None
    for line in open(path):
        s = line.rstrip("\n")
        if s.startswith("#") or s.startswith("!"):
            continue
        p = s.split("|")
        if cols is None:
            cols = p
            continue
        if len(p) < 8 or not p[0].strip():
            continue
        rows.append(dict(zip(cols, p)))
    df = pd.DataFrame(rows)
    for c in ("ra", "dec", "mag", "rmsRA", "rmsDec"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def horizons_positions(designation, times):
    """RA/Dec (deg) at each Time, from Horizons, one request."""
    t = Time(list(times), format="isot", scale="utc")
    jd = ",".join(f"{x:.6f}" for x in t.jd)
    params = {
        "format": "text", "COMMAND": f"'{designation}'", "OBJ_DATA": "'NO'",
        "MAKE_EPHEM": "'YES'", "EPHEM_TYPE": "'OBSERVER'", "CENTER": "'500@399'",
        "TLIST": f"'{jd}'", "TLIST_TYPE": "'JD'", "QUANTITIES": "'1'",
        "CSV_FORMAT": "'YES'",
    }
    r = requests.get(HORIZONS, params=params, timeout=120)
    body = r.text
    if "$$SOE" not in body:
        return None
    block = body.split("$$SOE")[1].split("$$EOE")[0]
    out = []
    for line in block.strip().splitlines():
        p = [x.strip() for x in line.split(",")]
        if len(p) < 5 or not p[3] or not p[4]:
            continue
        a = p[3].split()
        sign = -1.0 if p[4].strip().startswith("-") else 1.0
        d = p[4].replace("+", " ").replace("-", " ").split()
        ra = (float(a[0]) + float(a[1]) / 60 + float(a[2]) / 3600) * 15.0
        dec = sign * (float(d[0]) + float(d[1]) / 60 + float(d[2]) / 3600)
        out.append((ra, dec))
    return out if out else None


def main() -> None:
    pos = load_positions()
    cat = pd.read_parquet("data/pipeline/cerati_catalogue.parquet")
    mapping = dict(zip(cat.ID, cat.Desig))

    print(f"{len(pos)} positions, {pos.trkSub.nunique()} objects")
    rows = []
    for gct, g in pos.groupby("trkSub"):
        desig = mapping.get(gct)
        if not desig or not isinstance(desig, str):
            print(f"  {gct}: no designation")
            continue
        g = g.sort_values("obsTime")
        try:
            pred = horizons_positions(desig, g.obsTime.tolist())
        except Exception as e:  # noqa: BLE001
            print(f"  {gct}: horizons error {str(e)[:50]}")
            continue
        if pred is None or len(pred) != len(g):
            print(f"  {gct} ({desig}): horizons returned {0 if pred is None else len(pred)} "
                  f"of {len(g)}")
            continue
        pra = np.array([p[0] for p in pred]); pdec = np.array([p[1] for p in pred])
        dra = (g.ra.values - pra) * np.cos(np.radians(pdec))
        ddec = g.dec.values - pdec
        sep = np.hypot(dra, ddec) * 3600
        rows.append(dict(gct=gct, desig=desig, n=len(g),
                         med=float(np.median(sep)), mx=float(np.max(sep)),
                         yr0=g.obsTime.iloc[0][:4], yr1=g.obsTime.iloc[-1][:4]))
        print(f"  {gct} {desig:12s} n={len(g):2d}  median {np.median(sep):6.2f}\"  max {np.max(sep):7.2f}\"")
        time.sleep(0.5)

    if rows:
        d = pd.DataFrame(rows)
        print(f"\nobjects checked: {len(d)}")
        print(f"  median of medians: {d.med.median():.2f}\"")
        print(f"  worst object: {d.loc[d.med.idxmax(), 'desig']} at {d.med.max():.2f}\"")
        d.to_csv("data/pipeline/cerati_check.csv", index=False)


if __name__ == "__main__":
    main()

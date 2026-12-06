"""Run OrbitSift over ecliptic tiles and collect the links.

Tiles are 1-degree boxes centred on integer RA/Dec. We keep tiles where the ecliptic latitude is
small (where TNOs concentrate) and the declination is in the southern strip that NSC DR2 covers.

The catalogue fetch goes through `pipeline/orbitsift_fast_cli.py`: Data Lab will not push a tile's
spatial cut through OrbitSift's crossmatch LEFT JOINs, so a 1 deg^2 tile costs 4-13 minutes there
and ~25 s when the join is done in memory instead.

Usage:
    python pipeline/ecliptic_search.py --max 60 --jobs 3 --outdir data/ecliptic
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np

import astropy.units as u
from astropy.coordinates import SkyCoord

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = os.path.join(ROOT, ".venv", "bin", "python")
CLI = os.path.join(ROOT, "pipeline", "orbitsift_fast_cli.py")


def tile_list(ra_lo=200, ra_hi=340, dec_lo=-30, dec_hi=-20, beta_max=15):
    tiles = []
    for ra in range(ra_lo, ra_hi):
        for dec in range(dec_lo, dec_hi):
            c = SkyCoord((ra + 0.5) * u.deg, (dec + 0.5) * u.deg, frame="icrs")
            if abs(c.barycentrictrueecliptic.lat.deg) <= beta_max:
                tiles.append((ra + 0.5, dec + 0.5))
    return tiles


def done(directory: str) -> bool:
    # A links file alone is not enough: a tile killed during the known-object lookup leaves links
    # but no vet, and would be skipped silently. Only the vet result means the tile is finished.
    return bool(glob.glob(os.path.join(directory, "*_vet.json")))


def links_in(directory: str) -> int:
    n = 0
    for f in glob.glob(os.path.join(directory, "*_links.json")):
        try:
            n += len(json.load(open(f)).get("links", []))
        except Exception:
            pass
    return n


def run_tile(ra: float, dec: float, outdir: str, env: dict, timeout: int) -> tuple[str, str, float, int]:
    tag = f"{int(np.floor(ra)):03d}-{int(np.floor(dec)):+03d}"
    out = os.path.join(outdir, tag)
    if done(out):
        return tag, "cached", 0.0, links_in(out)
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    try:
        r = subprocess.run([PY, CLI, "run", "--tile", f"{ra}", f"{dec}", "--ident", "--outdir", out],
                           capture_output=True, text=True, timeout=timeout, env=env)
        lines = [l for l in r.stdout.splitlines() if "detections" in l and "links" in l]
        msg = lines[-1] if lines else (r.stderr.strip().splitlines()[-1] if r.stderr else "?")
        return tag, msg, time.time() - t0, links_in(out)
    except subprocess.TimeoutExpired:
        return tag, "TIMEOUT", time.time() - t0, links_in(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=50)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--outdir", default="data/ecliptic")
    ap.add_argument("--start", type=int, default=0)
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    tiles = tile_list()
    todo = tiles[args.start:args.start + args.max]
    print(f"{len(tiles)} ecliptic tiles in the southern strip; doing {len(todo)} from {args.start} "
          f"with {args.jobs} job(s)", flush=True)

    env = dict(os.environ)
    env.setdefault("SSL_CERT_FILE", subprocess.check_output(
        [PY, "-c", "import certifi;print(certifi.where())"], text=True).strip())
    env.setdefault("ORBITSIFT_CONTACT", "Toprak Gundogdu; independent researcher")

    total = 0
    n = 0
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = {pool.submit(run_tile, ra, dec, args.outdir, env, args.timeout): (ra, dec)
                   for ra, dec in todo}
        for f in as_completed(futures):
            tag, msg, secs, links = f.result()
            total += links
            n += 1
            print(f"  {tag}  {secs:5.0f}s  {msg[:78]}", flush=True)
            if n % 10 == 0:
                print(f"--- {n}/{len(todo)} tiles, {total} links so far", flush=True)

    print(f"\nfinished {n} tiles, {total} links", flush=True)


if __name__ == "__main__":
    main()

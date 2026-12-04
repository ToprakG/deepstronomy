"""Summarise a stream_cells run: background pair rates and extrapolation to the full region.

Usage:
    python pipeline/summarize_run.py data/run50
"""

from __future__ import annotations

import glob
import json
import sys

import numpy as np
import pandas as pd


def main() -> None:
    d = sys.argv[1] if len(sys.argv) > 1 else "data/run50"
    recs, errs = [], 0
    for f in glob.glob(f"{d}/*.json"):
        r = json.load(open(f))
        if "error" in r:
            errs += 1
        else:
            recs.append(r)
    df = pd.DataFrame(recs)
    if df.empty:
        print("no completed cells yet")
        return

    df["ratio"] = df.kept / df.pairs.replace(0, np.nan)
    print(f"cells completed: {len(df)}   errors: {errs}\n")
    print(df[["rows", "nights", "clusters", "pairs", "kept", "read_s", "proc_s", "ratio"]]
          .describe().round(2).to_string())

    print(f"\ntotal detections read : {df.rows.sum():,}")
    print(f"total clusters        : {df.clusters.sum():,}")
    print(f"candidate pairs       : {df.pairs.sum():,}")
    print(f"pairs surviving rate  : {df.kept.sum():,}  ({100*df.kept.sum()/df.pairs.sum():.0f}%)")
    print(f"read time             : {df.read_s.sum()/60:.1f} min")
    print(f"process time          : {df.proc_s.sum()/60:.1f} min")
    print(f"per cell              : read {df.read_s.mean():.0f}s  proc {df.proc_s.mean():.1f}s")

    n_region = 1303
    per = (df.read_s.mean() + df.proc_s.mean()) / 60
    print(f"\nextrapolation to {n_region} cells: {per*n_region/60:.1f} h")
    print(f"  (measured on {len(df)} cells, mean {per:.1f} min each)")

    print("\nbackground interpretation")
    print("  'kept' is dominated by chance alignments, not real motion.")
    print("  A working search needs kept/pairs << 1; this ratio is the null control.")


if __name__ == "__main__":
    main()

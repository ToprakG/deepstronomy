"""Parse the Minor Planet Center orbit database (MPCORB.DAT) into a compact parquet.

Stage 0b of the Track A pipeline: we need every known solar-system object's
orbit so we can subtract known detections before claiming a discovery.

Usage:
    python pipeline/mpcorb.py data/pipeline/MPCORB.DAT.gz data/pipeline/mpcorb.parquet

Column layout (fixed width, MPC documented):
    https://minorplanetcenter.org/iau/info/MPOrbitFormat.html
"""

from __future__ import annotations

import gzip
import sys
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

# name, start, end  (0-based, end-exclusive)
FIELDS = [
    ("packed_desig", 0, 7),
    ("H", 8, 13),
    ("G", 14, 19),
    ("packed_epoch", 20, 25),
    ("M", 26, 35),
    ("peri", 37, 46),
    ("node", 48, 57),
    ("i", 59, 68),
    ("e", 70, 79),
    ("n", 80, 91),
    ("a", 92, 103),
    ("U", 105, 106),
    ("reference", 107, 116),
    ("nobs", 117, 122),
    ("nopp", 123, 126),
    ("arc", 127, 136),
    ("rms", 137, 141),
    ("perts", 142, 145),
    ("computer", 146, 149),
    ("flags", 160, 165),
    ("name", 165, 194),
    ("last_obs", 194, 202),
]

NUMERIC_FLOAT = {"H", "G", "M", "peri", "node", "i", "e", "n", "a", "rms"}
NUMERIC_INT = {"nobs", "nopp"}

_MONTH = "123456789ABC"


def unpack_epoch(packed: str) -> float | None:
    """'K2669' -> MJD of 2026-06-09. Packed date: century letter, YY, month char, DD."""
    s = packed.strip()
    if len(s) != 5:
        return None
    try:
        century = 1800 if s[0] == "I" else 1900 if s[0] == "J" else 2000
        year = century + int(s[1:3])
        month = _MONTH.index(s[3]) + 1 if s[3] in _MONTH else None
        day = int(s[4])
        if month is None:
            return None
    except (ValueError, IndexError):
        return None
    # days since MJD epoch (1858-11-17), via Julian day number
    a = (14 - month) // 12
    y = year + 4800 - a
    m = month + 12 * a - 3
    jdn = day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045
    return jdn - 2400000.5


def clean_name(raw: str) -> str:
    # "4000      (1) Ceres              20260922" -> "4000      (1) Ceres"
    return raw.rstrip()[:34].strip()


def parse(path: Path) -> pa.Table:
    cols: dict[str, list] = {name: [] for name, _, _ in FIELDS}
    n_lines = 0
    skipped = 0
    started = False

    with gzip.open(path, "rt", errors="replace") as fh:
        for line in fh:
            if line.startswith("----"):
                started = True
                continue
            if not started or len(line) < 100:
                continue
            if not line[:1].isdigit() and not line[:1].isalpha():
                continue
            n_lines += 1
            for name, s, e in FIELDS:
                chunk = line[s:e]
                if name in NUMERIC_FLOAT:
                    try:
                        cols[name].append(float(chunk) if chunk.strip() else np.nan)
                    except ValueError:
                        cols[name].append(np.nan)
                elif name in NUMERIC_INT:
                    try:
                        cols[name].append(int(chunk))
                    except ValueError:
                        cols[name].append(-1)
                else:
                    cols[name].append(chunk.strip())

    if skipped:
        print(f"  ({skipped} malformed lines skipped)")

    cols["epoch_mjd"] = [unpack_epoch(x) for x in cols["packed_epoch"]]
    cols["name"] = [clean_name(x) for x in cols["name"]]
    cols["class"] = classify(cols["a"], cols["e"], cols["i"])

    return pa.table(cols)


def classify(a, e, i) -> list[str]:
    """Coarse dynamical class, enough for known-object subtraction decisions."""
    out = []
    for a_, e_, i_ in zip(a, e, i):
        if not np.isfinite(a_):
            out.append("unknown")
        elif a_ < 1.3:
            out.append("aten-amor")          # NEO-ish
        elif a_ < 2.0:
            out.append("mars-crosser")
        elif a_ < 3.2:
            out.append("main-belt")
        elif a_ < 30.0:
            out.append("outer")
        elif a_ < 30.1:
            out.append("tno-transition")
        else:
            out.append("tno" if i_ < 45 else "tno-retrograde")
    return out


def main() -> None:
    src = Path(sys.argv[1] if len(sys.argv) > 1 else "data/pipeline/MPCORB.DAT.gz")
    dst = Path(sys.argv[2] if len(sys.argv) > 2 else "data/pipeline/mpcorb.parquet")

    print(f"parsing {src} ...")
    table = parse(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, dst, compression="zstd")

    n = table.num_rows
    print(f"wrote {dst}  ({n:,} objects, {dst.stat().st_size / 1e6:.1f} MB)")

    cls = table.column("class").to_pylist()
    from collections import Counter
    counts = Counter(cls)
    for k, v in counts.most_common():
        print(f"  {k:18s} {v:>9,}")

    tno = table.filter(pa.compute.equal(table.column("class"), "tno"))
    print(f"\nTNOs (a>30 au, i<45): {tno.num_rows:,}")
    print("largest TNOs by absolute magnitude H (brightest first):")
    order = pa.compute.sort_indices(tno, sort_keys=[("H", "ascending")])
    top = tno.take(order.slice(0, 15))
    for name, h, a in zip(top.column("name").to_pylist(),
                          top.column("H").to_pylist(),
                          top.column("a").to_pylist()):
        print(f"  H={h:5.2f}  a={a:6.2f}  {name}")


if __name__ == "__main__":
    main()

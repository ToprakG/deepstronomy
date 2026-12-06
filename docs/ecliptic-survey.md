# Four hundred square degrees of ecliptic

Between 2026-12-05 and 2026-12-06 we pointed Gioele Cerati's OrbitSift at a strip of sky and let it
run for two and a half hours. This is what came back, and what it means.

The linking, vetting and orbit fitting are his, not ours. If you use this, cite the software:

> Cerati, G. (2026). *OrbitSift: Linking, Vetting and Archival Extension of Outer Solar System
> Orbits from Single-Night Catalogue Detections.* arXiv:2612.01499.
> Software: doi:10.5281/zenodo.24568670 (BSD-3-Clause).

What we added is the per-tile fetch fix in `pipeline/orbitsift_fast.py` (see the engineering log),
the choice of region, and the analysis below.

## The region

The target was the ecliptic band where distant objects concentrate, restricted to the southern sky
that the NOIRLab Source Catalog DR2 covers: ecliptic latitude within 15°, declination between −30°
and −20°, right ascension 200° to 340°. That is 1,320 tiles of one square degree each. We ran 400 of
them.

Each tile is a box 1.3° across, taken from NSC DR2. The catalog merges every public DECam exposure up
to late 2019 into objects. A distant object observed on one night appears in it as a *single-night
object* — all its measurements within a fraction of a day. Those orphans are the linkers' input.
OrbitSift fits an exact parallax model to each candidate chain of orphans and rejects the ones that
are chance alignments.

Two workers, about 35 seconds per empty tile and up to four minutes for a tile with links to
identify. Fifteen tiles hit the 900-second ceiling during the first pass and were re-run with a
2400-second one; every tile finished.

## What came back

10,639 candidate links across 400 tiles, every one vetted.

| verdict | count |
|---|---|
| vetoed — cosmic ray, trail, intra-night, missing nights, Kepler | 10,590 |
| **survivors** | **27** |
| identified as a known MPC object | 8 |
| unchecked (the static-source query failed) | 14 |

### Eighty per cent of that came from 10 per cent of the sky

OrbitSift has a density limit for exactly this reason: a tile with more than 30,000 single-night
objects per square degree is not linked, because at that density the chance alignments outnumber any
real object by so much that the result is noise. That cut is applied on the multi-tile path
(`catalog.block_orphans`) but not on the default single-tile path, which is the one we used.

Thirty-eight of the 400 tiles exceed it. They produced 8,511 of the 10,639 links — and **zero of the
27 survivors**. One tile, 216-26, holds 151,293 single-night objects and produced 4,502 links in 27
minutes of compute and a very long known-object lookup, all of it wasted.

So the honest denominator is the 350 tiles that are actually linkable: 2,127 links there, 27
survivors, 24 distinct positions, 0.07 per square degree.

The eight known objects are the important number, because they are the test that the chain works.
OrbitSift found each of them blind in the catalogue and then matched it to the Minor Planet Center's
orbit, at the object's own position:

| object | separation | found at V | MPC V |
|---|---|---|---|
| (2002 GH166) | 0.01″ | 22.5 | 22.5 |
| (2014 HF200) | 0.07″ | 21.5 | 21.7 |
| (2001 KU76) | 0.21″ | 22.7 | 22.3 |
| (2015 KF172) | 0.36″ | 23.0 | 23.6 |
| (2015 KU178) | 0.46″ | 22.8 | 22.9 |
| (2014 HB211) | 0.59″ | 22.9 | 22.7 |
| (2015 KJ176) | 4.45″ | 22.5 | 22.5 |
| (2025 MG388) | 7.17″ | 22.9 | 22.9 |

Sub-arcsecond agreement on six of eight, and the magnitudes agree to a few tenths. That is a real
detection chain: it finds distant objects in old images and it recognises the ones we already know.

## The survivors

Twenty-seven survivors at twenty-four distinct positions — three were the same object seen in
overlapping tiles. OrbitSift's own validation puts the chance-alignment survivor rate at 0.30 per
square degree at five nights, so we are below it, which is reassuring but does not make any
individual survivor real.

Twenty-three positions, all at V 21.6–23.3, all moving at rates consistent with 27–68 au. Two are
worth describing because they show what a survivor is and is not.

### RA 232.99, Dec −23.49

The best one. Thirteen detections over five consecutive nights in May 2015, rms 0.03″, V 22.1, and
it is not in the MPC: `known-check` screened 9,535 orbits and produced no match.

Two other single-night objects lie along its track, one in May 2014 and one in March 2017. Both fit
the 2015 arc individually, and they cannot both be right:

| fit | arc | rms | distance | a | e | i |
|---|---|---|---|---|---|---|
| 2015 only | 4 d | 0.032″ | 37 au | 815 au | 0.96 | 7° |
| 2015 + 2017 | 662 d | 0.052″ | 51 au | 43 au | 0.84 | 155° |
| 2015 + 2014 | 387 d | 0.036″ | 47 au | 57 au | 0.98 | 56° |
| all three | 1045 d | **37″** | — | — | — | — |

The last line is the diagnosis. A 2015 arc plus one extra epoch is enough freedom to fit almost any
orbit, and the two candidate epochs disagree with each other by 37″. One of them is a chance
alignment; the catalogue alone cannot say which.

Precovery with the 2015+2017 orbit then searched NSC DR2 along the predicted track: 17 exposures, an
expected 10.4 detections, and zero that passed the consistency test. So the 2017 epoch is not
corroborated either.

What we have is a real moving object, V 22.1, five nights, sub-arcsecond internal consistency, not in
the MPC, with an undetermined orbit. That is a candidate, and the honest label for it is "needs
follow-up", not "discovery".

### RA 200.50, Dec −20.04

The first one found, on the fifth tile. Ten detections over four nights in April 2015, rms 0.08″,
V 23.1, plus one 2014 detection that made it look like a two-opposition object at 48 au.

The 2015 detections reproduce in their own images: forced photometry puts them within 0.04–0.09″ of
the catalogue position at SNR 7.7–10.9. The 2014 one does not. Its catalogue position lands on a
diffraction spike from a star 3.5″ away — 22σ in the spike, 2.8σ in the pixel the cataloguer chose —
and forced photometry finds an elongated source 2.1″ off, not a point.

So the orbit was carried by an artefact. Without it the arc is four days, `a` has an error bar of 573
au, and a search along the line of variations through all of NSC DR2 (49 tiles, 714,507 detections,
79 candidates, four rotated-arc controls) returned no second epoch.

## What this establishes

The pipeline works, and it is cheap: 400 square degrees in two and a half hours on a laptop, with the
catalogue fetch fixed (see `docs/engineering-log.md` for why one tile used to cost thirteen minutes).

The survey produces candidates at a low rate, and every one of them is a single-opposition arc. NSC
DR2 spans 2013–2019, so an object that only appears on five consecutive nights in 2015 has a four-day
arc no matter how well those five nights fit together. Nothing in the catalogue can extend it: we
searched, and the extensions that turned up are indistinguishable from chance alignments.

That is the real limit of this method, and it is worth stating plainly: **a blind archival survey can
find moving objects, but it cannot on its own establish that any of them is new.** The missing piece
is one more epoch, from a deeper archive or from a telescope, and that is a different kind of work.

## Files

- `data/pipeline/ecliptic_links.json` — every vetted link, with its verdict and vetoes
- `data/candidates/cand_200-21.psv`, `cand_232.psv` — the two candidates in ADES
- `data/candidates/*_known.json`, `*_precovery.json`, `*_lov.json` — the checks
- `pipeline/ecliptic_search.py`, `pipeline/orbitsift_fast.py` — the runner and the fetch fix

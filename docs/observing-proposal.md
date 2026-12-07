# Observing request: recovery of OS-232

**Target:** a V ≈ 22.2 object at about 43 AU, seen on five consecutive nights in May 2015 and once
more in March 2017, not in the Minor Planet Center's orbit file.
**Ask:** about two hours of imaging on a 1–2 m telescope with a wide-field camera, in March 2027,
mosaicking two strips of 0.27 and 0.04 deg².
**Product:** a 12-year arc and a designation, or the elimination of one of two competing orbits.

---

## 1. What we have

A search of 400 deg² of the ecliptic in the NOIRLab Source Catalog DR2 (Cerati 2026's OrbitSift)
produced 27 surviving candidate tracks from 10,639 links. Eight of those were recovered MPC objects,
which is how we know the chain works — they came back at 0.01–7″ from their published positions.

One remained unidentified under the designation **OS-232**:

| | |
|---|---|
| position (2015) | RA 232.99, Dec −23.49 |
| detections | 13, on five consecutive nights, 2015-05-20 to 05-24 |
| brightness | V 22.1–22.3 |
| motion | ≈ 1.4′/day |
| internal fit | rms 0.03″ |
| MPC check | 9,535 orbits screened, no match |
| known-object checks | no Gaia or Legacy Survey counterpart; no precovery in any other NSC season |

A five-night chain at 0.03″ is not a chance alignment. The object is real. What is missing is its
distance: a four-day arc gives the angular rate but not the curvature, so the orbit is degenerate.

Two single-night objects lie along the track and each fits that arc on its own:

| extra epoch | arc | rms | distance | a | e | i |
|---|---|---|---|---|---|---|
| **2017-03-12 (two detections)** | 662 d | 0.052″ | **51 AU** | 43 AU | 0.84 | 155° |
| 2014-05-02 (one detection) | 387 d | 0.036″ | 47 AU | 57 AU | 0.98 | 56° |
| both | 1045 d | 37″ | — | — | — | — |

They cannot both be right; they miss each other by 37″. One is the object and one is a chance
alignment on the line of variation. **The observation decides which.**

## 2. Why it is worth a night

Either orbit is unusual. A retrograde TNO at i = 155° (2017 hypothesis) or one with e = 0.98 and
perihelion near 1 AU (2014 hypothesis) is a dynamically interesting object, and either would be a
new solar system body found in public archival data — the first this project has produced.

The two hypotheses also predict **different sky**, eight degrees apart:

| hypothesis | centre (2027-03-15) | strip | area | position angle |
|---|---|---|---|---|
| 2015+2017 | RA 226.53, Dec −24.91 | 5.4° × 3′ | **0.27 deg²** | ≈ 171° |
| 2015+2014 | RA 234.97, Dec −25.95 | 2.6° × 1′ | **0.04 deg²** | ≈ 120° |

The uncertainty is almost entirely *along* the track — the strips are a few arcminutes wide and
several degrees long. That is what makes the request small: a linear mosaic, not an area search.

One caveat, stated plainly: those widths come from the fit's own covariance, and a two-opposition
arc with one night at each end is a thin basis. If the covariance is optimistic, the strips are
longer than computed. The safe version of this request extends each strip by 1–2° at both ends,
which costs two or three extra pointings and does not change the total by more than about 50%.

![finder](img/os232_finder.png)

## 3. Observing plan

**Depth.** V = 23.0 at S/N ≈ 5, i.e. about 0.8 mag fainter than the object's known brightness. The
strips contain thousands of V < 23 sources, so a single detection proves nothing — the candidate is
identified by *motion*.

**Cadence.** Two options, either acceptable:

- **Two epochs on one night, 2–3 hours apart.** The object moves 3.5″/h, so 7–10″ between epochs —
  a 20–30σ shift against 0.3″ astrometry. Costs double the exposure time.
- **One epoch on each of two consecutive nights.** The object moves 1.4′ per day, which is
  unmistakable and cheaper in telescope time, but needs queue scheduling.

**Mosaic.** With a 0.4 deg² camera (0.63° field), ten pointings cover the first strip and five the
second, stepped at 0.54° so consecutive fields overlap by 15%. A 1 deg² camera needs six and three.
The exact centres for the March and May windows are in the appendix; scale the step to the camera
actually used.

| telescope | exposure per pointing to V = 23 | pointings (both strips) | total |
|---|---|---|---|
| 2 m, 0.4 deg² | ≈ 200–300 s | 15 | ≈ 1.3 h + overheads |
| 1 m, 1 deg² | ≈ 1200–1800 s | 9 | ≈ 3–4.5 h |
| 4 m, 0.3 deg² | ≈ 60–90 s | 17 | ≈ 0.6 h |

**Window.** December 2026 to April 2027, best in March. RA 15h, Dec −25 is within 5° of the zenith
from Cerro Tololo and transits near 3 a.m. in mid-March; in December it is up in the pre-dawn only.
Dark time is required — the object is faint and the field is uncrowded.

## 4. Getting the time without an institution

This does not have to wait for a proposal cycle. A 1 m telescope at a dark site reaching V ≈ 22.8 in
20–30 minutes of integration is rentable by the hour from the commercial remote observatories
(iTelescope, Telescope Live, Chilescope, e-EyE and similar). Three hours is typically a few hundred
dollars — inside the $500 the project already asks for — and the queue can be booked weeks ahead.

If a facility with a 2 m and a 0.4 deg² camera is available instead (LCO's Faulkes network, a
national 2 m), the same programme is 1.1 hours and the request is proportionally smaller. Either
way the ask is under one night.

It is also worth checking whether Rubin covers RA 226 before March: if it does, the recovery
happens in the alert stream for free, and this request becomes unnecessary.

**Conditions.** Seeing is not critical (2″ is fine); photometric sky is not required for detection,
only for the magnitude.

## 5. If we find it, and if we do not

**If a source moves as predicted**, we ask for two more nights within a month. That gives a
12-year arc, a secure orbit, and an MPC submission under the observing station's code, with the
archival discovery credited to this survey.

**If the strips are empty to V = 23**, then both candidate second epochs are chance alignments and
OS-232 stays a five-night arc — real, but without a distance. That is a clean negative and it costs
one night, which is exactly why it is worth taking now rather than after another decade of drift.

Either outcome is publishable: the survey result stands on its own, and this turns "27 survivors" into
"26 survivors and one object with a measured distance".

## 6. Data and credit

All positions, the survey code, and the two candidate orbits are public in the project repository.
If OS-232 turns out to be one of the unpublished candidates from a concurrent independent search
(Cerati 2026 lists 437), we will ask before submitting anywhere — the earliest-observation rule makes
the first measurer the discoverer, and that has to be settled by agreement, not by a race.

## Appendix: the 13 measurements

| night (UTC) | detections | RA (deg) | Dec (deg) | mag | band |
|---|---|---|---|---|---|
| 2015-05-20 | 1 | 233.0005 | −23.4457 | 22.03 | VR |
| 2015-05-21 | 3 | 232.9782 | −23.4412 | 21.99 | VR |
| 2015-05-22 | 3 | 232.9543 | −23.4364 | 22.04 | VR |
| 2015-05-23 | 3 | 232.9342 | −23.4323 | 22.16 | VR |
| 2015-05-24 | 3 | 232.9121 | −23.4277 | 22.23 | VR |
| 2017-03-12 | 2 | 233.1614 | −23.8357 | 22.03 | i |
| 2014-05-02 | 1 | 233.2942 | −23.2693 | 21.78 | VR |

Mid-exposure times are in `data/candidates/cand_232.psv` in ADES format; the orbit fits are
`sub_2015_2017_fit.json` and `sub_2014_2015_fit.json` in the same folder.

## Appendix B: pointing centres

For a 0.63° field (a 0.4 deg² camera), stepping 0.54° along each strip. Both windows are dark of
Moon and the field is above 40° for the run.

**Night of 2027-03-09** — dark (Moon 1%), field 40° at 01:00 local, 66° at 03:00, so run 00:30–05:00.
Strip A, 5.3° at PA −171°:

```
228.100 -24.690   227.524 -24.779   226.945 -24.867   226.365 -24.949   225.788 -25.031
225.208 -25.112   224.625 -25.191   224.042 -25.265   223.458 -25.342   222.909 -25.410
```

Strip B, 2.6° at PA +121°:

```
235.888 -27.245   235.588 -26.808   235.296 -26.367   235.006 -25.930   234.720 -25.491
```

**Night of 2027-05-05** — Moon 2%, field 76° at midnight, up all night (the cleaner window, with a
longer strip: 6.6° and 0.52 deg²).
Strip A:

```
227.213 -24.546   226.661 -24.601   226.111 -24.654   225.560 -24.706   225.008 -24.753
224.458 -24.802   223.905 -24.846   223.349 -24.891   222.801 -24.932   222.246 -24.972
221.672 -25.007   221.131 -25.045   220.616 -25.071
```

Strip B:

```
234.752 -27.177   234.583 -26.744   234.421 -26.313   234.261 -25.883   234.099 -25.452
```

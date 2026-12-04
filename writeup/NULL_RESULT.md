# No new trans-Neptunian objects from re-linking the Pan-STARRS1 catalogue

**A measured null result**
Toprak Gundogdu · 2 December 2026

---

## Summary

We set out to find new trans-Neptunian objects by re-linking single-epoch detections in the
public Pan-STARRS1 3π survey catalogue, in a southern strip at galactic latitude 20–40°.
The premise was that a multi-year linker with a different failure mode from PS1's own
pipeline might recover objects it missed.

It does not work, and the reasons are measurable rather than speculative. The strip was
already searched thoroughly by PS1, the objects that are there are already known, and the
catalogue-level discriminator needed to find anything new does not exist at these source
densities and exposure baselines.

We did not run the full region. We ran 50 cells, built and tested the linking stages, and
then checked the premise directly against 36 known objects in the same fields. Those checks
are enough to close the question at this depth, and they are what this note reports.

---

## 1. What we tried

Pan-STARRS1 imaged the sky north of declination −30° roughly twelve times per filter between
2009 and 2014. Its moving-object pipeline searched those images for trans-Neptunian objects
and published about 1,420 objects. The survey pattern was designed for near-Earth asteroids,
so most fields were visited in short sequences — typically two to four exposures within about
a quarter of an hour, on nights separated by days to months.

The proposal was to take the full single-epoch detection catalogue, ignore PS1's own linking,
and build our own: collapse repeated detections within a night, measure motion, and connect
detections across nights and years.

---

## 2. The catalogue

The complete PS1 detection catalogue is available as Parquet on a public S3 bucket
(`stpubdata`), partitioned by HEALPix cell. We measured it rather than trusting its metadata:

| Property | Value |
| --- | --- |
| Partitions | 45,718 |
| Size | 17.28 TB |
| Median epoch span per cell | 1,819 days |
| Cells with more than two years of coverage | 45,627 / 45,718 (99.8%) |
| Filters per cell | five (grizy) |

The collection metadata reports a size of 18,026,266,780. Read as bytes that is 18 GB; it is
actually kilobytes, and the catalogue is 18 TB. Any plan built on the metadata alone will be
wrong by three orders of magnitude.

We wrote a footer-only inventory: a Parquet footer fetch of a few kilobytes returns the row
count and the per-row-group minimum and maximum observation time. One second per partition,
24 minutes for the whole catalogue, and no data downloaded. This is how the table above was
produced.

---

## 3. Where to look, and why the Galactic plane is closed

The interesting region is the strip within about 10° of the Galactic plane, which the recent
literature identifies as unsearched at Rubin depth (Holman et al. 2026, arXiv:2610.38693:
2,830 square degrees). The November 2026 dwarf-planet candidate was found in exactly this
kind of crowded field.

We selected a block at RA 276–279°, Dec −24 to −21°, |b| ≈ 5.4°, downloaded one cell, and
measured it against a clean field:

| | Plane block | Clean field |
| --- | --- | --- |
| Cell area | 0.052 deg² | 13.4 deg² |
| Detections per night | 40,843 | 21,615 |
| **Sources deg⁻² night⁻¹** | **779,000** | 1,610 |
| Mean unrelated neighbours within 3″ | **1.70** | 0.0035 |
| Sources with such a neighbour | **82%** | 0.35% |

At that density, positional association does not work. A source in the plane block has, on
average, 1.7 unrelated neighbours inside three arcseconds; any candidate pairing has a
plausible partner supplied by chance. This is the quantitative form of what PS1's own MOPS
paper reports from the operations side — false detection rates "10–50× higher than expected"
near the plane — and of why the survey team stopped observing there.

We therefore rejected the plane and moved to |b| = 20–40°, Dec < −20°: 1,303 cells,
1,756 deg², 468 GB, at 34,400 sources deg⁻² night⁻¹ and a 7% chance-neighbour rate.

---

## 4. Background rates

We ran the streaming pipeline over 50 cells stratified across the size distribution. Nothing
was written to disk; six columns were read, the cell processed, the result reduced to a small
JSON.

| Measure | Value |
| --- | --- |
| Detections read | 65,794,704 |
| Clusters after within-night de-duplication | 34,576,816 |
| Candidate same-night pairs | 49,827,890 |
| Pairs surviving a 0.2–8″/hr rate cut | **23,091,241 (46%)** |
| Read time | 27.7 min |
| Process time | 2.6 min |
| Per cell | 36 s |
| Extrapolated to 1,303 cells | 13–20 h |

Forty-six per cent of chance pairs survive the rate filter. That is the central negative
result. A rate cut designed to separate distant slow movers from stars and main-belt
asteroids is, at these source densities and with PS1's short exposure pairs, almost a no-op.

The arithmetic is straightforward. Over a 12–24 minute exposure pair, a TNO at 40 au moves
0.5–1.5″. The PS1 point-spread function is about 1″ wide and single-epoch astrometry is good
to roughly 0.15″. The signal is comparable to the resolution and twice the noise, which is
not enough to discriminate in a field with tens of thousands of sources per square degree.

---

## 5. Completeness

We injected 6,000 synthetic objects into three cells at realistic exposure times, with
0.15″ astrometric noise, photometric scatter, 15% random dropouts and rates drawn
log-uniformly over 0.5–5″/hr.

| Cut | Objects | Recovered |
| --- | --- | --- |
| All | 6,000 | **68.0%** |
| r = 19–20 | 1,717 | 71.2% |
| r = 21.5–22 | 930 | 62.9% |
| r = 22–22.5 | 835 | 59.6% |
| rate 0.5–1″/hr | 1,807 | 67.2% |
| rate 3–5″/hr | 1,344 | 67.3% |

Two things stand out. Recovery falls with magnitude, driven by photometric scatter breaking a
Δmag < 0.5 consistency cut rather than by any detection limit. And recovery is flat in rate,
which is suspicious: faster objects should fail a 2.5″ pair radius over longer intra-night
gaps. Flatness suggests the loss is dominated by dropout and flux cuts, and that the pair
radius is not currently the binding constraint.

These sources were injected into the catalogue, so this measures pairing completeness given
detection. It is an upper bound on an end-to-end pipeline, not a sensitivity.

---

## 6. Three-night linking and the position-angle problem

The obvious next step is to require consistency across nights. We built per-night tracklets —
pairs of detections within a night carrying a rate and a position angle — and then required
three nights to agree in position and angle.

On a cell with 785,901 detections and 42 nights:

| | |
| --- | --- |
| Per-night tracklets | 294,402 |
| Seeds tested (18,000 across 12 night-triples) | 18,000 |
| **Background three-night chains** | **4,518 (25%)** |
| Injected objects forming three-night tracklets | 157 / 200 |
| **Injected objects recovered** | **0 / 3,000** |

A quarter of all seeds form a chain, and no injected object is recovered. The diagnosis is
specific. Tracing one injected object with a true rate of 1.62″/hr:

| | Linear extrapolation | Actual |
| --- | --- | --- |
| Night 2 (10 days later) | residual 205″ | — |
| Night 3 (14 days later) | residual 286″ | — |

The object's actual motion over ten days was almost purely south, 392″. Its night-one
tracklet reported a position angle of 244.6° — west and south. Over a 0.2-hour exposure pair
the object moves about 0.5″, against 0.15″ of astrometry; the measured direction carries tens
of degrees of error. **The position angle is not a measurement. It is noise with a direction.**

Adding Earth's reflex motion properly — a velocity-corrected distance grid from 20 to 140 au
— did not help: residuals stayed between 209″ and 292″. The model was right and the seed was
wrong.

So tracklet rate and angle priors cannot anchor a link from PS1 data. The intra-night baseline
is too short. What remains is position-only linking with an explicit search over orbital
elements — the Cerati (2026) approach, which recovers about 36% on comparable archival data
and costs orders of magnitude more compute.

---

## 7. The benchmark: 36 known objects

To test whether the strip was searched at all, we asked which known objects should be
detectable in our 1,303 cells.

Propagating all 8,197 catalogued objects beyond 20 au to the PS1 epoch window gave 665 that
cross our cells at some epoch. Adding an apparent-magnitude cut at r = 21.8 (PS1's
single-epoch limit) left 55. Re-checking cell membership with JPL Horizons rather than our own
propagation left **36**; the two-body propagation we used first is off by 10–20′ over thirteen
years, enough to move an object across a 0.9° cell boundary. Nineteen of the 55 assignments
were wrong.

Then we asked the Minor Planet Center how often PS1 (observatory code F51) actually detected
each of those 36:

| | |
| --- | --- |
| Observed by PS1 | **28 / 36 (78%)** |
| Median PS1 detections per object | **69** |
| Maximum | **323** |

The eight without PS1 detections are almost all 2025–2026 discoveries, which cannot appear in
a survey that ended in 2014.

**The strip was searched.** Those objects were detected dozens to hundreds of times and
linked by PS1's own pipeline. A re-search there can at best reproduce known objects.

---

## 8. What this means

Three independent measurements agree:

1. Thirty-six detectable objects in 1,756 deg², all already known.
2. A 46% background survival rate and a 25% false-chain rate, with zero injected recovery.
3. Twenty-eight of thirty-six benchmark objects already observed by PS1, median 69 detections.

Any one of these is arguable. Together they close the question for catalogue-level searches
at this depth in this band. There is no configuration of the method that produces a new
object, because the sky is searched and the discriminator does not exist.

The boundary is worth stating plainly: **PS1's exposure cadence is too short to measure a
TNO's direction, and its source density in the plane is too high to associate positions.**
Between those two limits, catalogue-level TNO discovery is not available.

---

## 9. Errors we made

These are recorded because each one produced a confident, wrong result that could have been
mistaken for a null.

- **A 30-day error in a reused constant.** We had 2009-06-01 at MJD 54953; it is 54983. Every
  time-based cut was shifted until caught.
- **No check that a cell was observed while the object was inside it.** One object crossed its
  cell in 2009; PS1 first observed that cell in August 2010. The pair looked valid and was
  not. This produced "0% recovery" three times before the cause was found.
- **Coarse sampling hid the previous error.** Cell membership was computed at twelve epochs
  across five years, which cannot tell whether a crossing coincided with an exposure.
- **Trusting two-body propagation.** It drifts 10–20′ over thirteen years and misassigned 19
  of 55 objects. Horizons was needed for anything cell-sized.
- **An injection model too clean to fail.** Identical flux, no astrometric noise and a fixed
  separation gave 100% recovery and meant nothing.
- **Injections placed on a single night**, so they could never form a three-night chain.

Every one of these was found by checking something we had assumed.

---

## 10. What would work

Two routes, neither cheap:

**Difference imaging in the plane.** Subtract static-sky templates from single-epoch images so
that crowding stops mattering, then detect movers in the residuals. This is the only way into
the 2,830 deg² within 10° of the plane, and it is a real project rather than a weekend: image
data instead of catalogues, 10²–10³ more compute, and a completeness analysis that has not
been done for slow movers in crowded fields.

**Rubin/LSST.** Its depth reaches roughly two magnitudes fainter than PS1, and its own TNO
search already excludes |b| < 10°. The unsearched band is unsearched because it is hard, not
because nobody looked.

---

## 11. Reproduction

The pipeline is in `pipeline/`. Nothing here requires a local copy of the survey.

```
pipeline/ps1_inventory.py     footer-only scan of the 45,718-cell catalogue
pipeline/mpcorb.py            parse the MPC orbit database
pipeline/tno_benchmark.py     propagate known objects to the PS1 epoch window
pipeline/horizons_benchmark.py  verify cell membership with JPL Horizons
pipeline/stream_cells.py      stream cells, collapse repeats, measure rates
pipeline/inject_realistic.py  injection-recovery with realistic noise
pipeline/link3.py             three-night linker
pipeline/summarize_run.py     aggregate a run
```

Data products are regenerable from the public bucket; `data/run50/` contains the per-cell
summary of the 50-cell run.

---

## References

- Holman et al. 2026, *2026 ED138: A Large Trans-Neptunian Object in Early Rubin Observatory
  Data, and How Many More May Remain*, arXiv:2610.38693
- Cerati 2026, *Linking Outer Solar System Objects in Archival DECam Imaging*, arXiv:2611.14330
- Denneau et al. 2013, *The Pan-STARRS Moving Object Processing System*, PASP 125, 926
- Lin et al. 2016, *Distant Solar System Objects identified in the Pan-STARRS1 survey*,
  arXiv:1607.04895
- Chambers et al. 2016, *The Pan-STARRS1 Surveys*, arXiv:1612.05560

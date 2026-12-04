# Searching public sky data for new objects

**Two null results and a measured boundary**
Toprak Gundogdu · 3 December 2026

---

## Summary

Over three days we tried to find something new in public telescope archives: first
trans-Neptunian objects in the Pan-STARRS1 catalogue, then single transits in TESS full-frame
light curves. Neither search produced an object.

Both produced something narrower and more useful: measured limits, measured efficiency, and a
clear account of where the data stop cooperating. This note collects the results, the numbers
behind them, and the five ways the analysis lied to us before we caught it.

The short version: at catalogue level, the accessible sky is already searched to its depth,
and the unsearched sky is not reachable without image-level processing that we did not build.

---

## Part 1 — Trans-Neptunian objects in Pan-STARRS1

### The premise

PS1 imaged the sky north of −30° about twelve times per filter between 2009 and 2014 and
published ~1,420 outer Solar System objects. The recent dwarf-planet candidate of November
2026 came from a crowded strip near the Galactic plane that earlier surveys avoided. The
obvious question was whether a different linker, run over the same public catalogue, could
find what PS1's pipeline missed.

### What the catalogue is

The full single-epoch detection catalogue is public on S3, partitioned by HEALPix cell.
Measured, not read from metadata:

| | |
| --- | --- |
| Partitions | 45,718 |
| Size | 17.28 TB |
| Cells with more than two years of baseline | 45,627 (99.8%) |
| Median epoch span | 1,819 days |

The collection metadata reports 18,026,266,780 as a size. Read as bytes that is 18 GB; it is
kilobytes, and the catalogue is 18 TB — a factor of 1,000 that would ruin any plan built on
the metadata alone.

### The Galactic plane is closed to catalogue methods

We selected a block at RA 276–279°, Dec −24…−21°, |b| ≈ 5.4°, downloaded one cell, and
measured the crowding:

| | Plane | Clean field |
| --- | --- | --- |
| Sources deg⁻² night⁻¹ | **779,000** | 1,610 |
| Mean unrelated neighbours within 3″ | **1.70** | 0.0035 |
| Sources with such a neighbour | **82%** | 0.35% |

At that density positional association does not work: a candidate pairing has a plausible
partner supplied by chance. The band within 10° of the plane is unsearched at Rubin depth
because catalogue detection fails there — not because nobody tried. We cannot claim it with
this method either.

### What the workable sky gave

Moving to |b| = 20–40°, Dec < −20°: 1,303 cells, 1,756 deg², 468 GB, 34,400 sources
deg⁻² night⁻¹, a 7% chance-neighbour rate.

A 50-cell run streamed 65.8 million detections. Of 49.8 million candidate same-night pairs,
**46% survived a 0.2–8″/hr rate cut** — the filter is nearly a no-op, because over a 12–24
minute exposure pair a TNO moves 0.5–1.5″ against a 1″ point-spread function and 0.15″
astrometry.

Injection–recovery with realistic noise gave **68%** pairing completeness, falling from 71% at
r = 19–20 to 60% at r = 22–22.5.

A three-night linker was built and failed diagnostically: 25% of seeds formed a chain and
**0 of 3,000 injected objects were recovered**. The cause is specific — a 0.2-hour exposure
pair gives a TNO's position angle ±30–60° of error, so the tracklet's direction is noise with
a direction. Adding Earth's reflex motion through a distance grid did not help, because the
seed, not the model, was wrong.

### The benchmark that closed it

Propagating the 8,197 known objects beyond 20 au to the PS1 window, filtering on apparent
magnitude, and confirming cell membership with JPL Horizons left **36 detectable known
objects** in our 1,756 deg².

The Minor Planet Center then answered the decisive question: **28 of those 36 were observed by
PS1**, with a median of **69 detections** each (maximum 323). The strip was searched, and
thoroughly.

---

## Part 1b — A coverage audit: where is there actually room?

The benchmark above used one region. To decide whether any other region is worth searching,
we ran the same test across four: propagate all 8,197 known objects with a > 20 au to the PS1
window (2009–2014, 60 epochs), keep those brighter than r = 21.8 at some epoch and north of
Dec = −30°, and for a sample of fifteen per region ask the Minor Planet Center how often PS1
(F51) detected them.

| Region | Detectable known objects | Median PS1 detections | Objects with zero |
| --- | --- | --- | --- |
| Galactic plane, \|b\| < 10° | 71 | **73** | **3 / 15** |
| Ecliptic, \|β\| < 15° | **309** | 154 | 1 / 15 |
| Searched region, 20 < \|b\| < 40° | 214 | 220 | 1 / 15 |
| High galactic, \|b\| > 60° | 79 | 251 | 0 / 15 |

Three conclusions follow.

**The ecliptic is the best remaining catalogue-level target.** It has 45% more detectable
objects than the region we searched and 30% lower prior coverage per object. If any sky is
under-exploited at this depth and still searchable, it is that one.

**The Galactic plane is confirmed as the gap, and confirmed as unusable.** It has the lowest
coverage of all — a median of 73 PS1 detections, a fifth of the sample with none — but it is
also the region where 82% of sources have an unrelated neighbour inside 3″.

**High galactic latitude is finished.** A median of 251 detections per object and no
zero-detection objects at all.

The sobering arithmetic: the ecliptic holds 309 detectable objects and ~93% were already
observed by PS1. The unexploited remainder is roughly **20 objects across the whole strip**,
and they are by construction the faint, crowded, awkward ones PS1 missed.

---

## Part 2 — Single transits in TESS

### The niche

Of 8,175 TOIs, only 109 have no period estimate, and only 2 of those are fainter than
Tmag 13. Long-period single transits are nearly absent from the catalogue, and they are the
only way to reach temperate planets around bright stars with TESS.

### The data confine the search

| Product | Limit | Sectors |
| --- | --- | --- |
| TESS-SPOC FFI | Tmag ≤ 13.5 | 1–81 |
| QLP | Tmag < 13.5 | 1–98 |
| TGLC | Tmag ≤ 16 | 1–55, partial |

Faint hosts and late sectors do not coincide. The search was therefore confined to bright
stars in sectors 27–80.

### The pipeline

Three stages, each removing roughly an order of magnitude:

1. **Box filter** with a red-noise-aware uncertainty (the scatter of the light curve binned to
   the transit duration, not σ/√N).
2. **Shape test** — a limb-darkened transit against a degree-6 polynomial, compared by BIC.
3. **Pixel veto** — TESScut aperture consistency, centroid stability, flux–centroid
   correlation, and presence of a dip.

### Results

| Stage | Count |
| --- | --- |
| Light curves searched | **29,907** |
| Box candidates | 8,764 |
| Rejected as variable/EB | 1,534 |
| Shape survivors | 319 |
| Pixel-vet passes | **11** |
| Planets | **0** |

**TIC 436484117** — a 7.4% dip, 6 hours, on a 13.5%-variable star. Real eclipse, on the star,
and a stellar one.

**TIC 453314522** — the interesting one. A 0.17% dip lasting 9 hours on a quiet star, shape
score 179, no centroid motion. Three measurements settle it: the host is a red giant
(parallax 0.301 ± 0.048 mas, R = 75 R☉); the event is flat-bottomed (ΔBIC = 11.8 against a
grazing V); and a 75 R☉ star cannot produce a 9-hour flat-bottomed transit at any period,
because its minimum orbital radius implies a transit lasting days. The consistent reading is a
blended eclipsing binary within ~1″, invisible at TESS's 21″ pixels.

**TIC 8545848** — 560 ppm, 9 hours, SNR 5.2. At that significance it is as likely noise as a
body.

Injection–recovery gives a mean end-to-end efficiency of **25%**, falling to 5–7% below
1,000 ppm. With 29,907 stars and zero planets, the 95% limit on the per-star rate of
detectable single transits of 2,000–20,000 ppm is ≈ 4 × 10⁻⁴.

---

## Part 3 — The remaining place

The band within 10° of the Galactic plane is the only place with real discovery space. It is
reachable in principle: PS1 single-epoch warps are public, and skycell 0584 sits at
l = 249.8°, b = −3.3° with 220 i-band warps.

It is not reachable this week. Difference imaging against a template built from the warps
leaves residuals of σ ≈ 19 against a photon noise of ~2, and ~400,000 pixels above 5σ per
epoch. A global PSF kernel brings it to 13.6; block-wise matching to 13.8. The fitted
photometric scale varies from 0.96 to 1.50 across the field, so the epochs are not comparable
as delivered, and the residual is dominated by bright-star wings and cosmic rays rather than
by a smooth kernel.

A usable pipeline needs per-exposure mixture-of-Gaussians PSF models, saturation and
cosmic-ray masks, and a calibrated template. That is a multi-day build.

---

## Part 4 — Five ways the analysis lied

Each of these produced a confident, wrong answer, and each was caught only by checking
something that looked like a null.

**A box filter is not a transit detector.** On bright stars it found dips and brightenings at
identical rates — 29 versus 26 above SNR 7. A null test on inverted flux would have shown
this immediately.

**The shape test's competitor was too rigid.** A Gaussian smooth model left a
dip-then-brighten artifact at the top of the list with a score of 116. A degree-6 polynomial
dropped it to 9.5.

**A silently empty window.** For a 12-hour event the out-of-transit window was
`|Δt| > 0.5 d and < 0.5 d`. The veto returned before testing anything, and three results
reported as "not tested" were in fact negative.

**A 30-day error in a reused constant.** 2009-06-01 was coded as MJD 54953; it is 54983. Every
time-based cut was shifted until caught.

**Two-body propagation trusted too far.** It drifts 10–20′ over thirteen years, which is
enough to move an object across a 0.9° cell. Nineteen of 55 assignments were wrong until
Horizons was used.

The pattern is consistent: the instrument, not the sky, is usually the limiting factor, and a
null result is the hardest kind to distrust.

---

## What would actually produce an object

1. **A real difference-imaging pipeline for the plane.** Days of engineering, then a numbers
   game. This is the only path with genuine discovery space.
2. **Independent verification of published candidates.** Cerati (2026) lists 275 tier-A
   multi-opposition candidates, 291 new, with median fit rms 0.087″. Their positions are
   withheld but offered on request. Verifying a handful in public DECam and PS1 images is
   feasible in days and would be a real contribution.
3. **High-resolution imaging for TESS candidates.** The missing stage for every TESS
   single-transit candidate; it needs telescope time, not code.

---

## Reproduction

```
pipeline/ps1_inventory.py      footer-only scan of the 45,718-cell PS1 catalogue
pipeline/mpcorb.py             parse the MPC orbit database
pipeline/horizons_benchmark.py verify cell membership against JPL Horizons
pipeline/stream_cells.py       stream PS1 cells, collapse repeats, measure rates
pipeline/link3.py              three-night linker
pipeline/run_track_b.py        TESS search + vet over a list of sectors
pipeline/shape_test.py         transit vs polynomial model comparison
pipeline/pixel_vet.py          TESScut aperture/centroid/correlation tests
pipeline/track_b_inject.py     injection-recovery
pipeline/tic_hats.py           order-agnostic TIC sampler from S3
```

Data products are regenerable from public archives. Candidate tables and injection results are
kept; light curves and cutouts are not.

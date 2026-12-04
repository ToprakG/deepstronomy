# Claudestronomy project description

**Applicant:** Toprak Gundogdu, independent researcher
**Contact:** [email / Signal]
**Code and results:** [repo link]

---

## What we want to look for

Two things, in order of how soon they can produce a result:

1. **Trans-Neptunian objects missed by the Pan-STARRS1 pipeline**, in the ecliptic strip that
   our coverage audit identifies as the least-exploited searchable sky.
2. **Objects in the Galactic plane** at low galactic latitude, where the recent dwarf-planet
   candidate was found and where no catalogue-level search works.

## What we have already done

Over the past week we ran two searches and published both, including their nulls.

**PS1 catalogue re-search.** We inventoried the full PS1 single-epoch detection catalogue
(45,718 partitions, 17.28 TB) using parquet footers only, built a streaming pipeline, and
measured what it can and cannot recover. Results:

- At |b| ≈ 5° the field has 779,000 sources deg⁻² night⁻¹ and 82% of sources have an unrelated
  neighbour within 3″. Catalogue-level association is impossible there. We rejected the plane
  on measurement.
- In the workable band, 65.8 million detections gave 49.8 million candidate pairs, of which
  46% survived a rate cut — the filter is nearly a no-op at PS1's exposure baseline.
- A three-night linker recovered 0 of 3,000 injected objects, because a 0.2-hour exposure pair
  gives a TNO's position angle ±30–60° of error.
- We benchmarked the region against 36 detectable known objects and found 28 had already been
  observed by PS1, a median of 69 times each.

**TESS single-transit search.** 29,907 bright stars across sectors 27–80, three-stage pipeline
(box filter → shape test → pixel veto), 8,764 candidates, 319 shape survivors, 11 pixel-vetted
events, zero planets. End-to-end efficiency measured by injection: 25%. The best candidate was
a 0.17% nine-hour dip on a 75 R☉ red giant, which the geometry rules out as a transit; it is a
blended eclipsing binary within an arcsecond.

**Coverage audit.** We propagated all 8,197 known objects beyond 20 au to the PS1 window and
counted detectable objects per region, then sampled MPC observations to see how many PS1 had
already found:

| Region | Detectable objects | Median PS1 detections |
| --- | --- | --- |
| Galactic plane, \|b\| < 10° | 71 | 73 |
| Ecliptic, \|β\| < 15° | 309 | 154 |
| Our searched band, 20 < \|b\| < 40° | 214 | 220 |
| High galactic, \|b\| > 60° | 79 | 251 |

The ecliptic has the most objects per unit of prior coverage. The plane has the least coverage
and is the only genuinely unsearched sky — and it is unsearchable by catalogue methods.

## What we propose to do

**Phase 1 — ecliptic orbit link (4–6 weeks).** Build the multi-year orbit linker that our
three-night test showed is required: position-only linking with a distance grid and a bound-
orbit constraint, validated against held-out known objects the way Cerati (2026) did. Target
the ~1,540 deg² ecliptic strip at Dec < −20°, sampled to stay within local disk limits.
Deliverable: a candidate list with per-object evidence, an injection–recovery completeness
curve, and a calibrated null if nothing survives.

**Phase 2 — plane difference imaging (needs compute).** PS1 single-epoch warps are public:
skycell 0584 at b = −3.3° has 220 i-band exposures. Naive difference imaging leaves residuals
of σ ≈ 19 against a photon noise of ~2, so the phase is a proper pipeline: mixture-of-Gaussians
PSF models per exposure, saturation and cosmic-ray masks, and a calibrated template. This is
the only route into the 10° band and the only phase with real discovery space.

## What would help

1. **~$500 of cloud compute with data locality** (AWS `us-east-1`, where the PS1 and TESS
   buckets live). This removes the 19-day download and 2.5 TB of local disk that currently
   block Phase 2. We do not need GPUs; we need to process where the data already are.
2. **An introduction to an observer or a high-resolution imaging programme** for TESS
   candidates. Every candidate we produce needs speckle or adaptive optics to exclude
   sub-arcsecond blends, and that is a conversation rather than a purchase.
3. **A confidential introduction to published candidate catalogues** where the authors are
   willing. We have audited Cerati (2026) and asked for a small subset of positions to verify
   independently; connections of that kind are worth more than compute.

## How we work

Every search ships with a held-out recovery test against known objects, an injection–recovery
completeness curve, a null control (shuffled sky or inverted flux), and a pre-registered
threshold. Code and candidate tables are public. Six of our own measurement errors are
documented in the write-ups, including a silent empty-window bug that made a veto return
without testing anything.

We would rather publish a calibrated null than an uncalibrated candidate.

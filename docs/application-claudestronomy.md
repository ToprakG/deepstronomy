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

**Phase 1 — ecliptic orbit link (done).** We stopped building a linker and used Cerati's
OrbitSift instead, after reproducing its published benchmark on our own machine. We ran 400 deg²
of the ecliptic strip at Dec < −20°: 10,639 links vetted, 27 survivors at 24 positions, and 8
recovered MPC objects at 0.01–7″, which is the calibration. Eighty per cent of the raw links and
none of the survivors came from the 38 tiles above OrbitSift's own 30,000 objects deg⁻² density
limit — a bug in its single-tile path, fixed and reported. One survivor, **OS-232**, has thirteen
detections over five nights at rms 0.03″, is not in the MPC, and has two competing second epochs
that disagree. Recovering it needs one night on a 1–2 m telescope; the request, the two predicted
strips and the exposure estimates are in [`observing-proposal.md`](observing-proposal.md).

**Phase 2 — plane difference imaging (needs compute).** PS1 single-epoch warps are public:
skycell 0584 at b = −3.3° has 220 i-band exposures. Naive difference imaging leaves residuals
of σ ≈ 19 against a photon noise of ~2, so the phase is a proper pipeline: mixture-of-Gaussians
PSF models per exposure, saturation and cosmic-ray masks, and a calibrated template. This is
the only route into the 10° band and the only phase with real discovery space.

## What would help

1. **Two hours on a 1–2 m telescope with a wide-field camera, in March 2027.** This is the
   smallest and most concrete thing on the list, and the only one that turns a candidate into a
   named object: mosaicking two strips of 0.27 and 0.04 deg² to V = 23 recovers OS-232, decides
   between its two orbits, and gives a 12-year arc. Details, exposure times and the finder chart
   are in [`observing-proposal.md`](observing-proposal.md).
2. **~$500 of cloud compute with data locality** (AWS `us-east-1`, where the PS1 and TESS
   buckets live). This removes the 19-day download and 2.5 TB of local disk that currently
   block Phase 2. We do not need GPUs; we need to process where the data already are.
3. **An introduction to an observer or a high-resolution imaging programme** for TESS
   candidates. Every candidate we produce needs speckle or adaptive optics to exclude
   sub-arcsecond blends, and that is a conversation rather than a purchase.
4. **A confidential introduction to published candidate catalogues** where the authors are
   willing. We have audited Cerati (2026) and asked for a small subset of positions to verify
   independently; connections of that kind are worth more than compute.

## How we work

Every search ships with a held-out recovery test against known objects, an injection–recovery
completeness curve, a null control (shuffled sky or inverted flux), and a pre-registered
threshold. Code and candidate tables are public. Six of our own measurement errors are
documented in the write-ups, including a silent empty-window bug that made a veto return
without testing anything.

We would rather publish a calibrated null than an uncalibrated candidate.

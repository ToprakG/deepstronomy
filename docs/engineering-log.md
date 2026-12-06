# Methodology decision

**Decided:** 01 Dec 2026. Supersedes PLAN.md §4.3 and the earlier version of this file.
**Status:** the field we selected is rejected. The method changed because of a measurement, not a preference.

---

## 1. The measurement that changed the decision

I downloaded one cell from the chosen production block (RA 277.2°, Dec −22.7°, |b| = 5.4°)
and measured it against a clean field.

| | Plane block cell | Clean field (`Npix=1540`) |
| --- | --- | --- |
| Detections | 1,753,552 | 258,187 |
| Distinct objects | 57,823 | 83,356 |
| Nights | 39 | 14 |
| Span | 1,924 d | 1,536 d |
| Median night gap | 12 d | 52 d |
| Cell area (HEALPix, Norder 8 vs 4) | 0.0524 deg² | 13.4 deg² |
| **Detections per night** | **40,843** | 21,615 |
| **Sources per deg² per night** | **779,000** | **1,610** |
| **Mean neighbours within 3″** | **1.70** | **0.0035** |
| P(has a neighbour within 3″) | **82%** | 0.35% |

**The plane field is ~480× denser in chance-pair terms.** On average a source there has
1.7 unrelated neighbours inside 3 arcseconds. Positional association — the foundation of
every tracklet method — does not work. You cannot say "this detection is the same object as
that one" when the sky supplies a plausible match by chance for every candidate you form.

This is exactly what PS1's own MOPS paper reports from the other direction: false detection
rates near the plane are "10–50× higher than expected," and the solar system team stopped
surveying the plane because of it.

### So the premise needs restating, carefully

- The band within 10° of the Galactic plane **is** genuinely unsearched at Rubin depth
  (Holman et al. 2026: 2,830 deg², "no search has yet covered [it] to this depth"). **[reported]**
- But it is unsearched **because catalogue-based detection fails there** — not merely because
  nobody got around to it.
- We therefore cannot claim it either. Not with this method.

### Where it becomes workable

The full inventory is validated — its `rows` column reproduces both cells I downloaded exactly
(1,753,552 and 258,187). Using it to compute per-night source density:

| Sky | Sources deg⁻² night⁻¹ | Mean neighbours within 3″ |
| --- | --- | --- |
| Plane block, \|b\| = 5.4° | **779,000** | **1.70** (82% of sources) |
| \|b\| = 20–40°, Dec < −20 (1,303 cells) | **34,400** | **0.075** (7%) |
| Clean reference field (high \|b\|) | 1,610 | 0.0035 (0.35%) |

So the plane is ~23× denser than the best available workable fields, and ~480× denser than a
clean high-latitude field.

**Conclusion: the |b| ≈ 5° block is rejected. Catalogue-based linking needs |b| ≳ 20°, and even
there the association radius must be tight (~1.5–2″) with multi-night confirmation to control
chance pairs.** A 7% per-night false-match rate is survivable across three nights; it is not
survivable across the year-long gaps the distance search must bridge, which is why the orbit
fit has to carry the discrimination rather than position alone.

---

## 2. What survives, and what it costs

Three honest options, scored on feasibility *and* on whether the result can be verified.

| Option | Feasible now? | Verifiable? | Real gap? |
| --- | --- | --- | --- |
| **A. Re-search moderate \|b\| (20–40°) with a multi-year linker** | yes | **yes — benchmark against PS1's published 1,420-object TNO catalogue** | modest: better linker, different blind spots |
| **B. Search the plane with difference imaging** | no — needs image-level pipeline | yes, eventually | **yes — this is the actual gap** |
| C. Digital tracking / shift-and-stack | partially | yes | yes, but 10–100× compute |

Option B is what the science actually calls for and what we cannot do this week. Option A is
the only version of Track A that we can both execute and *check*.

---

## 3. The decision

**Run Option A as the sprint. Treat it as a benchmarked re-search, not a discovery sweep.**

The framing matters and should be stated in any writeup: we are not claiming unsearched sky.
We are claiming that PS1's own TNO pipeline had a specific, documented blind spot — it
required two tracklets within a 60-day window — and that a multi-year linker with a distance
grid has the opposite failure mode. That is a testable claim about a published catalogue of
1,420 objects.

### The pipeline

**Stage 0 — quality and de-duplication**
- flag cuts (`psfQf`, edges, saturation)
- collapse repeats within 1.5″ on the same night
- store per-source: night, RA, Dec, mag, filter, S/N

**Stage 1 — TTI-pair rate filter**
- pair detections 12–24 min apart within a night; compute rate and position angle
- keep 0.2 < rate < 8.0 arcsec/hr
- this rejects stars (0″/hr) and main-belt asteroids (10–30″/hr)
- *caveat:* PS1 night spans are only ~0.26 hr, so rates carry ~30% error. This is a filter,
  never a measurement. At moderate |b| the background density makes it affordable.

**Stage 2 — multi-year orbit linking**
- grid heliocentric distance 25–100 au (log-spaced, ~30 values)
- at each distance, the apparent path follows from Earth's reflex motion; predict positions
  at every other night
- accept a night if a source lies within tolerance scaled to local density
- require ≥3 nights and one Keplerian fit with RMS < 0.5″

**Stage 3 — orbit fit and subtraction**
- least-squares fit (`find_orb` / ASSIST), compare against all 1.31 M MPCORB objects
- reject matches; propagate to every PS1 epoch and to the current epoch

**Stage 4 — precovery and vetting**
- predict into DECam / HSC / SkyMapper / ZTF; require independent detections
- cutout inspection, artefact classification
- only then: candidate

---

## 4. The gate that decides whether Track A lives

**Before any production run, reproduce PS1's own catalogue.**

PS1's Outer Solar System pipeline published ~1,420 objects from this same archive
(255 classical TNOs, 121 resonant, 89 SDOs, 154 Centaurs, plus Trojans). **[reported]**

### How big is the benchmark? Measured.

Propagated all 8,197 known objects with a > 20 au back to the PS1 window (2009-06 to
2014-03, 60 trial epochs) and counted those crossing our 1,303 cells. **[verified —
two-body propagation; see caveat]**

| Quantity | Count |
| --- | --- |
| Known distant objects crossing our cells at some epoch (two-body) | 665 |
| …brighter than r = 21.8 at that epoch (PS1 single-epoch limit) | 55 |
| …brighter than r = 20.5 | 10 |
| **…confirmed inside our cells by JPL Horizons** | **36** (13 designations unresolved) |
| Benchmark density | ~0.02 deg⁻² |

Sanity check: PS1's non-Trojan yield was ~631 objects over 30,000 deg² = 0.021 deg⁻². Our
0.02 deg⁻² matches. The number is right.

**So the benchmark is ~36 objects**, independently confirmed by Horizons rather than by my
own propagation. At 70% recovery that is ~25 objects — a real test, but a tight one: each
object is 2.8% of the benchmark.

The Horizons check mattered. Two-body propagation over 13 years moved objects by 10–20′,
which is enough to push them across a 0.9° cell boundary: of 55 candidates, only 36 survived
verification. Treat any future cell-assignment result as provisional until it is re-checked
against Horizons.

| Metric | Continue | Investigate | Kill Track A |
| --- | --- | --- | --- |
| Recovery of the ~36 confirmed benchmark objects | ≥ 70% | 40–70% | < 40% |
| Recovery of injected synthetics (r < 21) | ≥ 50% | 25–50% | < 25% |
| Null survivors per 10 cells (time-shuffled) | ≤ 1 | 2–5 | > 5 |
| New candidates surviving vetting | ≥ 1 per 100 cells | 0 | 0 with recovery ≥ 70% |

If recovery is below 40%, our pipeline is not better than the one already applied to this
data, and Track B becomes primary.

If recovery is high but no new candidates appear, the honest result is: *the PS1 TNO
catalogue is complete at this depth for this sky, and here is the measured sensitivity curve.*
That is a legitimate, publishable null — and precisely what Claudestronomy says it values.

---

## 4b. Validation status: what works and what cannot be done cheaply

Attempted the obvious test — find known benchmark objects in individual PS1 cells — and it
does not work. Recording this because the failure mode is instructive and was nearly
mistaken for a null result.

**Three bugs found, all in my own selection logic:**

1. **MJD constant off by 30 days.** I had `2009-06-01 = 54953`; it is **54983**. Every
   time-based cut was shifted.
2. **No check that the cell was observed while the object was inside it.** The first cell I
   tested (2011 HO60) had the object crossing in **2009**, while PS1 first observed that cell
   in **2010-08**, after it had left. The pair looked valid and was not.
3. **Coarse sampling hid (2).** Cell membership was computed at 12 epochs across five years,
   which cannot tell whether the crossing coincided with an actual exposure.

Each of these produced a confident "0% recovery", which is exactly how a working pipeline
gets declared broken — or, worse, how a broken one gets declared a null result.

**After fixing all three, the real obstruction appeared: the benchmark is too sparse to test
per cell.**

| Quantity | Value |
| --- | --- |
| Benchmark objects in the search region | 36 |
| Region area | 1,756 deg² |
| Surface density | 0.02 deg⁻² |
| Typical cell (Norder 6) | 0.84 deg² |
| **Expected objects per cell** | **0.03** |
| Cells tested | 4 |
| Objects found inside during observations | **0** (expected 0.1) |

This is not a bug. TNOs are simply spread too thin for per-cell spot checks: you would need
to inspect ~30 cells to expect a single benchmark object, and ~250 GB to cover them all.

**Consequence: real-object recovery is not separable from the production run.** It cannot be
used as a cheap gate. The cheap gate has to be **injection–recovery**, which manufactures the
signal density we need:

- inject ~200 synthetic objects per cell across r = 19–22 and rates 0.5–5″/hr
- run the full linker
- measure completeness versus magnitude and rate
- run the identical pipeline on time-shuffled data for the false-positive rate

The ~36 real objects then become a *confirmation* measured during the production run, not a
pre-flight test.

This changes the sprint order: build the injection harness first, and treat the benchmark as
a downstream check.

Reject: |b| < 15° for catalogue-based linking. Measured 82% chance-neighbour rate at |b| = 5.4°.

---

## 5. Field selection (revised)

Target: **|b| = 20–40°, Dec < −20°, baseline > 1,000 d.** That selection yields **1,303 cells,
1,756 deg², 468 GB**, with a median density of 34,400 sources deg⁻² night⁻¹ and a 7%
chance-neighbour rate at 3″. Already generated: `data/pipeline/cells_b20_40.parquet`.

Two cautions before committing:

1. **This sky has been searched.** PS1's own TNO pipeline covered it at r ≈ 21.8. The claim is
   not novelty of sky, it is a different linking failure mode. If the benchmark in §4 does not
   show us recovering their catalogue *and* finding extras, the field is not worth the compute.
2. **PS1 stops at Dec = −30°.** "Southern" here means a Dec −20…−30 strip. Check its overlap
   with PS1's published catalogue before assuming the strip is under-covered — if PS1 already
   searched it densely, this narrows further.

---

## 6. Expected outcome, honestly

| Outcome | Probability |
| --- | --- |
| Calibrated benchmark + completeness curve (fundable) | ~90% |
| Recovery of the ~55 benchmark objects ≥ 70% (method validated) | ~50% |
| New confirmed TNO candidate | ~5–10% |
| Provisional designation | ~3–5% |

The benchmark number is what lowers the discovery odds. Only ~55 known objects are even
detectable in our 1,756 deg², they are all already known, and PS1 already searched this sky.
So there is no large undiscovered population to sweep up here — the residual is whatever
PS1's linker missed, which is a small and specific set.

That is not a reason to skip it: measuring *how much* PS1 missed, with a validated pipeline,
is a real result. But it is a validation exercise, not a discovery engine.

**The discovery space is the plane, and it needs difference imaging.** That is the honest
place to put ambition, and it needs compute funding rather than cleverness.

---

## 7. What would reverse this decision

- A viable difference-imaging pipeline (Option B) makes the plane accessible; that is the
  real prize and should be scoped as a phase 2 with compute funding.
- If review of the PS1 catalogue shows it under-covered the Dec −20…−30 strip, the novelty
  rises substantially and the sprint becomes a genuine discovery run.
- If Track B's recovery tests (see PLAN.md §5) come back strong, the effort should move there.

---

## 8. Status

- Block rejected on measurement. `data/ps1_block_cell.parquet` retained as evidence.
- Field re-selected: `data/pipeline/cells_b20_40.parquet` (1,303 cells, 1,756 deg², 468 GB).
- Inventory validated: `rows` reproduces both downloaded cells exactly (1,753,552; 258,187),
  so the density numbers above can be trusted across the catalogue.
- Pipeline stages 0–2 specified, not implemented.
- **Done:** benchmark sized at ~36 Horizons-confirmed objects in our cells (`data/pipeline/benchmark_confirmed.json`).
- **Next task:** obtain the PS1 TNO catalogue and check what fraction of it falls in our 1,303
  cells. That number decides whether the sprint is a re-search or a discovery run.
  - VizieR is **currently unreachable** — both `vizier.cds.unistra.fr` / `vizier.u-strasbg.fr`
    return a 404 "page unavailable", and `tapvizier.cds.unistra.fr` times out (checked 01 Dec
    2026). Plan around it.
  - Fallback route: **MPC**. PS1's observatory code is **F51**; query discoveries by that code
    and filter to outer Solar System objects. This is independent of VizieR and is the same
    authority the candidates would eventually be submitted to.
  - Secondary: arXiv ancillary files for arXiv:1607.04895, and the ADAM precovery service.

---

## 9. Day 2 status

- Benchmark sized and confirmed: 36 objects (`data/pipeline/benchmark_confirmed.json`).
- Validation harness written and debugged: `pipeline/{find_valid_pairs,validate_one,validate_cells}.py`.
- Three selection bugs found and fixed (MJD constant, observation-time coincidence, coarse sampling).
  They are documented in §4b because each produced a false "0% recovery".
- Structural result: per-cell real-object validation is impossible at 0.03 objects/cell.
  Validation must be injection–recovery.
- **Next task:** build `pipeline/inject.py` — create synthetic TNOs in a cell's catalogue at
  known positions/rates, then run the linker over them. This is the actual gate.

---

## 10. Day 3: 50-cell runtime run

Ran the streaming pipeline over 50 cells stratified across the size distribution
(18 GB raw, 6 columns only, nothing written to disk). **Zero errors.**

| Measure | Value |
| --- | --- |
| Cells | 50 |
| Detections read | 65,794,704 |
| Clusters after de-duplication | 34,576,816 |
| Candidate same-night pairs | 49,827,890 |
| Pairs surviving the rate filter | 23,091,241 (**46%**) |
| Read time | 27.7 min |
| Process time | 2.6 min |
| Per cell | 36 s total |
| **Extrapolated to 1,303 cells** | **13–20 h** |

The extrapolation confirms the earlier estimate: the full region is about a day of
wall clock, not weeks, and never needs more than ~1 GB of disk.

### The result that matters: the filter does not discriminate

**46% of chance pairs survive a 0.2–8″/hr rate cut.** Injected movers are recovered at
100%, but only because the injections are trivial — identical flux, no astrometric noise,
a clean 0.25 hr separation. Against a background that passes nearly half of all random
pairs, the real signal-to-noise of single-night rate filtering is about 2:1.

A 2:1 filter over 23 million candidates yields millions of false positives. **Single-night
TTI filtering is not a usable search by itself.** This is a measured negative result, not a
guess, and it matches the physics: PS1's 12–24 minute exposure pairs give a TNO only
0.5–1.5″ of motion, comparable to the PSF width and the astrometric error.

### Two design faults found in my own pipeline

1. **Clustering and pairing are inconsistent.** Clusters are computed but never used; pairing
   runs on raw detections, including repeats of the same source. At a 1.5″ cluster radius a
   40 au TNO's two exposures (0.5–1.5″) would also be merged — the radius cannot serve both
   purposes.
2. **The injection model is too clean to measure completeness.** It needs astrometric noise
   matched to PS1 (~0.1–0.2″), magnitude scatter, and random dropouts before its recovery
   number means anything.

### What this changes

Multi-night orbit linking is not an optional refinement — it is the only discriminator with
enough power. Single-night filtering can at best pre-reduce the catalogue; the search has to
happen across nights, and the injection harness must be made realistic before it can be used
as a gate.

---

## 11. Day 3b: realistic injection–recovery

Replaced the trivial injection with one that mimics PS1: sources placed at real exposure
times, 0.15″ astrometric noise, photometric scatter, 15% random dropouts, rates drawn
log-uniformly over 0.5–5″/hr. 6,000 synthetic objects across 3 cells. **[verified]**

| Cut | Objects | Recovered |
| --- | --- | --- |
| Total | 6,000 | **68.0%** |
| r = 19–20 | 1,717 | 71.2% |
| r = 20–20.5 | 822 | 70.3% |
| r = 20.5–21 | 813 | 72.1% |
| r = 21–21.5 | 883 | 69.1% |
| r = 21.5–22 | 930 | 62.9% |
| r = 22–22.5 | 835 | 59.6% |
| rate 0.5–1″/hr | 1,807 | 67.2% |
| rate 1–2″/hr | 1,768 | 68.9% |
| rate 2–3″/hr | 1,081 | 68.5% |
| rate 3–5″/hr | 1,344 | 67.3% |

**Reading it honestly:**

- Pairing recovers **68%** of objects that are present in the catalogue. That is a real
  number, and it is the first completeness measurement in this project.
- Recovery falls with magnitude (71% → 60%), driven by photometric scatter breaking the
  Δmag < 0.5 cut rather than by any detection-efficiency term.
- Recovery is **flat in rate**, which is suspicious: faster objects should fail the 2.5″
  pair radius over long intra-night gaps. It suggests the loss is dominated by dropout and
  flux cuts, and that the pair radius is not currently the binding constraint.

**Important caveat:** sources are injected *into the catalogue*, so there is no
detection-efficiency term. This measures pairing completeness conditional on detection —
it is an upper bound on the full pipeline, not an end-to-end sensitivity.

### The implication for a search

Signal recovery 68%, background pass-rate 46%. The ratio is ~1.5:1, so single-night
pairing still cannot separate TNOs from chance. **Multi-night linking is mandatory**,
and the honest estimate for it:

- chance of a random pair matching at one further night, ρ π r² with ρ = 34,000 deg⁻² and
  r = 2″: **0.033**
- requiring a third and fourth night: 0.033² ≈ **1.1 × 10⁻³**, then 3.6 × 10⁻⁵

So each additional night suppresses chance by ~30×. Three nights of consistency should take
the background from "millions" to "thousands" per cell, which orbit fitting can then clean.
That is the experiment worth running next, and it is cheap: it needs per-night detections,
which we already know how to extract in 36 s per cell.

---

## 12. Day 3c: the three-night linker, and why tracklet Priors fail

Built the linker the previous section called for: per-night tracklets carrying a rate and
position angle, then three-night chains requiring position prediction plus rate/angle
agreement. Tested on a representative cell (785,901 detections, 42 nights, 60 usable
night-triples). **[verified]**

| Quantity | Value |
| --- | --- |
| Per-night tracklets | 294,402 |
| Night triples used | 12 |
| Seeds tested | 18,000 (1,500 per triple) |
| **Background three-night chains** | **4,518 (25% of seeds)** |
| Injected objects forming 3-night tracklets | 157 / 200 |
| **Injected objects recovered** | **0 / 3,000** |

A 25% false-chain rate with zero signal recovery is a total failure, and the diagnosis is
specific.

### The cause: single-night position angle is noise-dominated

I traced one injected object (true rate 1.62″/hr) through three nights:

| Night | Predicted from night 1 | Actual | Residual |
| --- | --- | --- | --- |
| 2 (10 d later) | linear extrapolation | — | **205″** |
| 3 (14 d later) | linear extrapolation | — | **286″** |

The actual displacement was almost purely south (392″ over 10 days). The night-1 tracklet
reported position angle 244.6° — west-and-south. Over a ~0.2 hr exposure pair a TNO moves
about 0.5″, against ~0.15″ astrometric noise, so the measured direction carries roughly
±30–60° of error. **The tracklet's angle is not a measurement; it is noise with a direction.**

Adding Earth's reflex motion properly (distance grid 20–140 au, velocity-corrected) did not
help: residuals stayed at 209–292″. The model was right; the seed direction was wrong.

### What this rules out

- Tracklet **rate/angle priors** cannot anchor a TNO link from PS1 data. The intra-night
  baseline is too short.
- The 25% background chain rate is a direct consequence: with no reliable direction, nearly
  any three positions can be connected within tolerance.

### What it leaves

**Position-only linking with an explicit orbit/distance search** — the Cerati-style multi-year
linker, which recovers ~36% on comparable data. That is the only remaining approach, and it
is expensive: it replaces a cheap geometric prior with a search over orbital elements.

This is the same conclusion the November results implied and that I had been trying to avoid:
there is no shortcut around the orbit search.

---

## 13. Final check: was the strip actually searched?

The pivot rested on one unverified assumption — that PS1 had already searched our sky at this
depth. VizieR is still down, so I checked it directly against the MPC observation database:
for each of the 36 benchmark objects, how many times did PS1 (observatory code **F51**)
detect it? **[verified]**

| Result | Value |
| --- | --- |
| Benchmark objects queried | 36 |
| Observed by PS1 (F51) | **28 / 36 (78%)** |
| Median F51 detections per object | **69** |
| Maximum | **323** |

Examples: (471196) 2010 PK66 — 323 PS1 detections; (523722) 2014 LV28 — 308;
(90568) Goibniu — 244; (470308) 2007 JH43 — 191.

The eight without F51 detections are almost all **2025–2026 discoveries** (2025 MY349,
2025 MX351, 2025 MD398, 2025 OE344). PS1's 3π survey ended in 2014, so those could not
appear in it — they are not evidence of a gap.

**Conclusion: the strip was searched, thoroughly.** These objects were detected dozens to
hundreds of times by PS1 and linked by its own pipeline. A re-search there can at best
reproduce known objects.

### Track A is closed

Three independent measurements now agree:

1. **36 detectable objects** in 1,756 deg², all already known (propagation + Horizons).
2. **46% background** and **25% false-chain** rates with **0% injected recovery** — the
   catalogue-level discriminator does not exist at these densities and baselines.
3. **28/36 already observed by PS1**, median 69 detections each — the sky is not unsearched.

There is no version of Track A, at this depth and in this band, that produces a new object.
The honest outputs are the calibrated null and the difference-imaging proposal for the plane.

---

## Orbit linker prototype

The three-night linker failed because a 0.2-hour exposure pair gives a TNO's position angle
tens of degrees of error. This drops the angle prior entirely and enumerates distance instead.

**Model.** Over a multi-year baseline the apparent position is

```
r(t) = r(t0) + mu (t - t0) - (E(t) - E(t0)) / d
```

with `mu` the object's own angular velocity and `E` the Earth's heliocentric position. Given
two detections and a trial distance `d`, `mu` is determined and the model predicts every other
night.

**Controlled test.** Synthetic field: 600 background sources per night plus 60 injected
circular orbits at 25–90 au, 8 nights over 5 years, 2°×2°.

| Distance grid | Chains | From injected seeds | From background | Correct distance |
| --- | --- | --- | --- | --- |
| 20 points | 3 | 3 | **0** | 1 |
| 60 points | 9 | 3 | 6 | 3 |

A coarse grid is clean but incomplete; a finer grid recovers more and admits false chains. At
15″ tolerance and 3 confirming nights, completeness is roughly 3–10% of injected seeds. That
is the same order as Cerati's 36% with full orbit fitting, which is the obvious next step —
the grid is a crude substitute for solving for `d` continuously.

**A bug worth recording.** The first version generated an orbit at one sky position and then
translated the whole track to a random field position. That breaks the parallax geometry: the
translation is not a rotation, so the east/north components of the same physical displacement
change. Residuals were degrees, and the linker recovered nothing. The fix is to place the
object along the actual line of sight, `P = d * n_hat`, so no translation is needed.

### Orbit-fit integration: partial

The standalone fit works. Fitting injected orbits from their own positions, starting at the
true distance:

| Result | Value |
| --- | --- |
| Orbits recovered with rms < 1″ | 8 / 12 |
| Best residuals | 0.08″ |
| Worst | 7.2″ (nearest objects, d ≈ 28 au) |

Wiring it into the linker as a hard veto does not yet work. With three confirming nights and
a 15″ tolerance the grid produces almost no chains (1 background chain in the test field), and
the fit veto rejects that one. Raising the veto to 60″ still leaves zero. So the complete
chain — grid → collect observations → fit → accept — is not validated.

Two likely causes, neither diagnosed: the propagation step (6 days) is too coarse for the
nearest objects, and the matched observations fed to the fit include mis-associated points
that the fit cannot absorb.

Status: the fit is usable, the integration is not. Next session should fix the tolerance and
the fit's initial guess before any real-cell run.

### The geometry bug that mattered

The initial state for the orbit fit was built as `P = E + d * n_hat`, using the heliocentric
distance `d` as if it were the range from Earth. It is not: the object sits at heliocentric
distance `d`, so the range Δ must be solved from

```
|E + Delta n_hat| = d   ->   Delta = -E.n + sqrt((E.n)^2 - |E|^2 + d^2)
```

With the wrong construction, |P| came out as 27.2 au for a d = 27.9 au object, and predictions
drifted to over 1000″ after five years. With the fix, |P| = d exactly and the drift falls to
50″ over the same baseline. That single error invalidated every linkage test before it.

### Where the integration stands

- Standalone orbit fit, correct geometry: 5 of 12 injected orbits recovered at rms < 1″;
  best 0.15″, failures concentrated at the nearest objects (25–40 au), which look like local
  minima in the six-parameter fit.
- End-to-end linker: still returns zero chains. The remaining flaw is structural — the
  iterative linker builds its initial state from an arbitrary source on the second night
  rather than searching candidates, so it almost never starts from the right pair. Fixing that
  means enumerating candidate pairs within a plausible angular window, which is the
  combinatorial core of the problem and the part Cerati solved with kd-trees and a 6° cap.

Status: geometry correct, fit working, linker still unproven. The next step is candidate-pair
enumeration, not more tuning.

## OrbitSift on this machine, and the query that looked like a network problem

We stopped building a linker and installed Gioele Cerati's (github.com/gioelecerati/OrbitSift;
arXiv:2612.01499, doi:10.5281/zenodo.24568670, BSD-3-Clause, sole author).
It reproduces its own benchmark on this laptop: tile 018-08 in 8.5 s, the known TNO 2014 QX441
found blind at 0.0″, the chance alignment vetoed as a cosmic-ray trail. Two setup requirements:
`SSL_CERT_FILE` must point at certifi (otherwise the JPL identification step fails silently, with
a certificate error buried in the retry loop) and `ORBITSIFT_CONTACT` must be set (the archives
want a User-Agent).

### The first 200-tile run was 55% timeouts, and it was not the network

Per-tile wall time looked like a bandwidth problem. It is not: a tile's orphan catalogue is
2–3 MB. Measured against Data Lab on 2026-12-05, one 1 deg² tile of NSC DR2 single-night objects:

| query | server time | bytes | rows |
|---|---|---|---|
| objects, 15 columns, no joins | 8.6 s | 2.4 MB | 17,985 |
| + `LEFT JOIN` Gaia DR3 crossmatch | 274 s | — | 17,985 |
| + both crossmatch joins | > 800 s, gateway disconnect | — | — |
| Gaia crossmatch by position, alone | 4.8 s | 0.25 MB | 7,860 |
| LS DR10 crossmatch by position, alone | 9.0 s | 1.7 MB | 55,825 |

The joins add no rows (the crossmatch is 1:1 for our sources) but Data Lab will not push the
tile's spatial predicate through them, so it scans the crossmatch tables instead of using the
index. The gateway then kills the query at ~600 s with a 502/504. Those "network timeouts" were
five-to-thirteen-minute server-side queries.

Fetching the three tables separately and joining in memory is exact — verified on a 0.25 deg²
box against the original query: 1,288 rows, same ids, 0 differing static flags — and takes
~30 s instead of 274–800 s.

The second cost was `nsc_dr2.exposure`: one row per CCD per exposure, no usable index, 2–89 s
per tile for 251 rows. Exposures depend only on the sky, so the strip is fetched once (24,884
rows, 174 s, 2 MB) and filtered locally.

A tile now takes ~35 s, of which 0.5–2 s is the linking. Same result per tile, and it is
kinder to a shared service than the 600 s queries were.

### Vetting the first candidate

Tile 200-21 produced a link at RA 200.50, Dec −20.04, V 23.3: 5 nights, 11 NSC measurements,
2014-04 to 2015-04, rms 0.079″, bound, a 56 au, e 0.22, i 128°. The orbit is retrograde, which
two oppositions over 358 days can produce from noise, so the candidate needed the vetoes run in
the right order.

- `known-check`: 9,535 MPC orbits screened, 10 joint fits converged, no match. The "possible"
  list is ten objects the 358-day arc cannot separate, not identifications.
- `precover`: 6 tiles of NSC DR2 along the orbit cloud, 60,671 single-night objects, 7 inside
  the cloud, expected 11.9 real detections, found 0. No earlier or later NSC detection.
- `confirm` (independent forced photometry on images the link was never found on) needs the
  local exposure tables; building them.

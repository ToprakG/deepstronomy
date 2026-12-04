# Track B reconnaissance: which TESS light-curve product covers faint hosts?

Before building anything, the question was whether the under-searched niche — faint hosts,
Tmag 13–16 — has ready-made light curves. It mostly does not, and the constraint is specific.

## Products and their limits

| Product | Magnitude limit | Sectors on disk | Notes |
| --- | --- | --- | --- |
| **TESS-SPOC FFI** | **Tmag ≤ 13.5** | 1–81 | up to 160,000 targets/sector; selects 2-min targets, NIR-bright, <100 pc, Tmag ≤ 13.5 |
| **QLP** (MIT) | **Tmag < 13.5** | 1–98 | magnitude-limited; the faint end is not included |
| **TGLC** (TESS-Gaia) | **Tmag ≤ 16** | 1–55 (partial) | PSF forward-model, deblended; the only faint-star product |

Read from the HLSP READMEs on `stpubdata` and verified with the directory listings.

**So the faint-host niche and the late sectors do not coincide in any ready-made product.**
For sectors 56+, a Tmag 15 host has no archived light curve; producing one means running the
`tglc` package or doing our own FFI photometry.

## TGLC is only complete to about sector 49

Directory listings exist through sector 55, but they are not fully populated. Test with stars
drawn from the TIC at each sector's pointing:

| Sector | Fetch success |
| --- | --- |
| 1 | 6 / 6 |
| 40 | 6 / 6 |
| 55 | 0 / 10 |

The files that exist for sector 55 are real (0.15 MB each), but the coverage is partial.

## How to address a TGLC file directly

The path is not documented and is not the Gaia ID you would guess:

```
mast/hlsp/tglc/s{SSSS}/cam{c}-ccd{d}/{00 + first 14 digits of Gaia ID, in 4-digit groups}/
    hlsp_tglc_tess_ffi_gaiaid-{gaiaid}-s{SSSS}-cam{c}-ccd{d}_tess_v1_llc.fits
```

For Gaia 2700039784860741376 at sector 55, camera 1, CCD 1:

```
.../s0055/cam1-ccd1/0027/0003/9784/8607/hlsp_tglc_tess_ffi_gaiaid-2700039784860741376-s0055-cam1-ccd1_tess_v1_llc.fits
```

Verified with HTTP 200 on two independent examples.

Camera and CCD come from `tess-point` (`tess_stars2px_function_entry`). Note the return tuple:
index 4 is camera, index 5 is CCD — not 2 and 3, which are declination and sector.

Files are 0.06–0.15 MB, roughly ten times smaller than the SPOC FFI light curves.

## The niche this leaves

TGLC, Tmag 13–16, **sectors 1–49**, searching **P > 16 d and single transits**.

That is complementary rather than redundant: RAVEN covered 2.2 million stars in sectors 1–55
but only periods 0.5–16 days, and the SPOC/QLP products do not reach these magnitudes at all.

## Next

1. Build the sample: TIC stars with 13 ≤ Tmag ≤ 16 in a sector field, cross-matched to Gaia DR3.
2. Fetch TGLC light curves via the path rule above (0.15 MB each).
3. Detrend, then search for single transits with a matched filter over depth, duration and epoch.
4. Injection–recovery with realistic noise, then centroid vetting.

---

## Pilot: 150 faint stars in sector 40

Fetched and searched 150 TGLC light curves of TIC stars with 13 ≤ Tmag ≤ 16 in the sector 40
field. 10-minute cadence, 3,925 cadences each, 27-day baseline. **[verified]**

### Search

Rolling-median detrend (0.75 d window), iterative 5σ clipping, then a box-car matched filter
over durations of 2–12 hours. The uncertainty at each duration is the scatter of the light
curve binned to that duration, which accounts for correlated noise — using σ/√N instead
inflated every SNR by roughly a factor of two (median 5.6 vs 4.6).

| | |
| --- | --- |
| Stars searched | 150 |
| Median peak SNR | 4.6 |
| Maximum peak SNR | 9.8 |
| Candidates above SNR 7 | 1 |

One marginal event in 150 stars is consistent with noise. No candidate worth vetting.

### Sensitivity

Injection–recovery with 6-hour transits, threshold SNR ≥ 7 and epoch agreement:

| Injected depth | Recovered |
| --- | --- |
| 500 ppm | 0% |
| 1,000 ppm | 0% |
| 2,000 ppm | 0% |
| 4,000 ppm | 1% |
| 8,000 ppm | 1% |
| 15,000 ppm | 7% |
| 30,000 ppm | 28% |

### Why

Per-point scatter measured across the sample is 4,000–67,000 ppm, and the 6-hour binned
scatter is 1,000–15,000 ppm. Neither the aperture nor the PSF light curve is systematically
better; these are faint stars.

That sets the ceiling: a 6-hour single transit is recoverable only at roughly **1–3% depth**.
That is a giant planet around a small star, or an eclipsing binary, not a temperate
Earth-sized planet.

### Consequence for the niche

The two desirable properties do not coexist in available products:

| | Faint hosts (13–16) | Late sectors / 200 s cadence |
| --- | --- | --- |
| TGLC | yes, to sector ~49 | no |
| SPOC / QLP | no (Tmag ≤ 13.5) | yes |

So "faint host" means giant planets only, and "small planet" means bright hosts that are
already heavily searched. The 200-second cadence that would help most exists only where no
faint-star product does.

The realistic Track B target is therefore **single transits of giant planets on long periods
around faint stars**, which is a small, mostly unexplored population — but small.

---

## Headroom test for option 2 — and the control that invalidates the filter

Goal: does SPOC leave single transits on the table in late sectors? Pull SPOC light curves
from sector 60, run our filter, cross-match against the TOI catalogue.

Sector 60 (RA 117.9, Dec 47.0): 143 usable SPOC light curves, Tmag 9–13.5. The filter found
**26 events above SNR 7**, only one of which was a known TOI.

**Null test: run the identical statistic on the inverted light curve.** A transit is a dip;
stellar variability is symmetric. If brightenings are as common as dips, the statistic is
measuring noise. The uncertainty is the binned scatter, matching the search exactly.

**Sector 60, SPOC (bright, Tmag 9–13.5):**

| Threshold | Dips | Brightenings |
| --- | --- | --- |
| SNR > 6 | 47 | 48 |
| SNR > 7 | **29** | **26** |
| SNR > 8 | 21 | 15 |

**Sector 40, TGLC (faint, Tmag 13–16):**

| Threshold | Dips | Brightenings |
| --- | --- | --- |
| SNR > 6 | 26 | 54 |
| SNR > 7 | **11** | **38** |
| SNR > 8 | 5 | 23 |

In the bright sample, dips and brightenings are statistically identical — about 20% of stars
produce a >7σ "event" either way. In the faint sample, brightenings are three times more
common than dips, which points at calibration systematics rather than transits.

**Conclusion: no headroom is demonstrated, and the filter cannot demonstrate any.** Its
high-SNR events are dominated by non-transit systematics.

### What this means

The bottleneck in Track B is not data availability, as it was in Track A. It is the detection
statistic. A box-car matched filter carries no shape information; real pipelines fit a
limb-darkened transit model and compare it against a smooth variability model, which is why
their false-positive rates are percent-level rather than per-star.

Two consequences:

1. Any of options 1–3 needs a shape-aware statistic first. Without it, a search returns
   hundreds of false positives.
2. The dip/brightening symmetry test is a clean, cheap null control and belongs in every
   candidate list this project produces.

---

## Shape-aware statistic

The box filter was replaced by a model comparison. For each candidate window:

- **smooth model**: degree-6 polynomial across the window (can follow waves, starspot
  structure, and dip-then-brighten systematics)
- **transit model**: the same polynomial plus a limb-darkened transit, fitted jointly by
  alternating least squares

The score is BIC(smooth) − BIC(transit), so a transit must beat the flexible model by enough
to pay for its three extra parameters.

### Result on sector 60

| | Candidates (SNR > 5) | Score > 0 | Max score |
| --- | --- | --- | --- |
| Dips | 63 | **3** | **12.3** |
| Brightenings | 60 | 1 | 3.2 |

The statistic removes 95% of the box-filter candidates and separates dips from brightenings
about fourfold at the top end. That is the first version of this filter that behaves like a
transit detector rather than a variability detector.

The earlier Gaussian competitor was too weak: it left a dip-then-brighten artifact at the top
of the list with a score of 116. A flexible smooth model drops it to 9.5, where it belongs.

### The one candidate

**TIC 98972706**, Tmag 10.57, sector 60.

| | |
| --- | --- |
| Depth | 2,030 ppm |
| Duration | ~5 hours |
| Peak SNR (box) | 9.2 |
| Shape score | 12.3 |
| In TOI catalogue | no |

The profile is a coherent, flat-bottomed dip of about 0.2% spanning 0.2 days, against a
baseline scatter of 1,231 ppm. A second dip 11.8 days earlier does not survive inspection —
its bins fluctuate within the noise, so this is a genuine single transit rather than a
periodic signal.

**Caveats.** The PSF centroid columns in this light curve are entirely NaN, so the standard
blend test cannot be run from the file. It needs pixel-level vetting (TESScut cutout,
difference image) before it means anything. A 0.2% dip on a Tmag 10.6 star that SPOC's own
search did not report could equally be an instrumental systematic.

### Status

Promising, unconfirmed, and cheap to check. The next step is a TESScut pixel analysis of that
one event, not a wider search.

---

## Pixel vetting of TIC 98972706: it is a systematic

TESScut cutout, sector 60, 40×40 pixels, 3.33-minute cadence. Compared in-transit
(|Δt| < 0.10 d) against out-of-transit.

**Aperture photometry gives inconsistent depths depending on the aperture:**

| Aperture radius | Depth |
| --- | --- |
| 1.5 px | +9,973 ppm |
| 2.5 px | −81 ppm |
| 3.5 px | −2,915 ppm |

A real transit gives the same depth at every aperture. A sign that flips with radius means
the signal is not flux loss from the star.

**The flux is not dipping at all.** Across the event window it rises monotonically:

| Δt | Relative flux | centroid x |
| --- | --- | --- |
| −0.10 d | 1.00931 | 14.352 |
| 0.00 d | 1.00758 | 14.359 |
| +0.10 d | 1.00597 | 14.367 |
| +0.25 d | 1.00385 | 14.374 |

And the aperture flux is strongly correlated with the centroid position across the whole
sector: **corr(flux, centroid x) = 0.775**.

`POS_CORR1/2` are identically zero in this cutout, so the pipeline's own pointing correction
was not recorded here.

**Conclusion: the dip is a centroid drift, not a transit.** The SPOC PDCSAP light curve
produced a clean 0.2% dip because it was correcting for something that the pixels show as a
monotonic drift. The candidate is dead.

### What this teaches

The shape test operates on a one-dimensional flux series and therefore cannot see pointing
systematics. The PSF centroid columns in this SPOC light curve were entirely NaN, so the
blend test was unavailable from the file. Only the pixel data revealed the truth.

**Pixel-level vetting is mandatory for every candidate from this track.** A light-curve-only
filter — however shape-aware — is not sufficient.

---

## Pixel vet folded into the loop

`pipeline/pixel_vet.py` fetches a TESScut cutout and applies four tests:

1. **Aperture consistency** — the depth must agree at radii 1.5, 2.5 and 3.5 pixels.
2. **Centroid stability** — the flux centroid must not move during the event.
3. **Flux–centroid correlation** — across the sector, the aperture flux must not track the
   centroid position.
4. **Dip presence** — there must be a dip at the middle aperture at all.

It fails a candidate on any one of them.

### Results on sector 60

The shape test produced 3 survivors from 63 box candidates. All three fail:

| TIC | Shape score | Depth | Failure |
| --- | --- | --- | --- |
| 98972706 | 12.3 | 2,032 ppm | inconsistent apertures; flux tracks centroid (r = 0.69); shift 5.7σ |
| 29104710 | 9.5 | 667 ppm | flux tracks centroid (r = −0.69); shift 4.6σ; no dip at r = 2.5 |
| 29116825 | 1.4 | 5,170 ppm | flux tracks centroid (r = −0.64) |

**Zero candidates survive.**

The dominant failure is the flux–centroid correlation, with |r| between 0.47 and 0.69 in every
case. In a real transit the aperture flux changes while the centroid stays fixed. Here the
flux moves with the centroid, which is the signature of pointing drift or a nearby variable
entering the aperture.

### What this establishes

The full chain now exists and behaves:

```
box filter  ->  shape test  ->  pixel vet
63              3               0
```

Each stage removes an order of magnitude of false positives, and the last one catches what the
first two structurally cannot — systematics that look exactly like transits in a one-dimensional
flux series.

### Cost of scaling

One cutout is ~24 MB and 20–60 s including the TESScut request. Vetting a hundred candidates
is about an hour and 2.4 GB. That is affordable, which means the headroom question can now be
answered at scale rather than argued.

### Status

No surviving candidate in 143 bright stars of sector 60. The headroom question remains open,
but it is now a question that can be answered: run more sectors, vet everything, count what
survives.

---

## Scaled run: sectors 56–66

Full chain with pixel vetting in the loop, 2° field per sector, 500 TIC stars sampled per
sector (Tmag 9–13.5), ~25% of which have SPOC FFI light curves.

| Stage | Count |
| --- | --- |
| Light curves searched | **922** |
| Box candidates (SNR > 5) | **406** |
| Shape-test survivors (score > 0) | **13** |
| Pixel-vet PASS | **1** |
| Plausible planet candidates | **0** |

Two sectors failed on infrastructure (one MAST connection abort, one TIC query timeout).

Pass rates: 406 → 13 is 3.2%; 13 → 1 is 7.7%.

### The one survivor is an eclipsing binary

**TIC 436484117**, Tmag 10.42, sector 56.

| | |
| --- | --- |
| Depth | **74,395 ppm (7.4%)** |
| Duration | 6 h |
| SNR | 11.9 |
| Shape score | 10.1 |
| Centroid correlation | 0.20 / 0.08 (passes) |
| Centroid shift | 0.3σ (passes) |
| Out-of-transit scatter | **135,000 ppm** |
| In TOI catalogue | no |

It passed every pixel test, because the eclipse is real and happens on the star. It is simply
not a planet: a 7.4% dip is a stellar eclipse, and the star is a 13%-amplitude variable.

**The pixel vet catches systematics, not astrophysics.** Two further vetoes are missing:

1. **Out-of-transit variability** — a quiet star is a precondition. This source has 13.5%
   scatter; nothing measured on it is trustworthy.
2. **Depth sanity** — planet transits rarely exceed ~3%. A 7.4% single dip is an EB.

Both are one-line cuts. Neither was applied.

### Where the track stands

Across 922 bright stars in ten late sectors, the chain produced zero plausible planet
candidates. That is not yet evidence about the underlying population — 922 stars is a small
sample and the detection efficiency is unmeasured at this depth — but it is the first
end-to-end result from Track B, and the instrument now exists to scale it.

The next version needs the two astrophysical vetoes before any count is meaningful.

---

## Efficiency and an upper limit

Injection recovery on the cached sector-56 light curves (175 usable), injecting single
transits of known depth and duration and running the same box + shape chain.

| Injected depth | Detected (SNR>5) | Passed shape |
| --- | --- | --- |
| 200–500 ppm | 0% | 0% |
| 500–1,000 ppm | 27% | 5% |
| 1,000–2,000 ppm | 34% | 7% |
| 2,000–5,000 ppm | 70% | 22% |
| 5,000–10,000 ppm | 83% | 58% |
| 10,000–20,000 ppm | 95% | 63% |

By out-of-transit scatter, stars above 3,000 ppm never pass — consistent with the variability
veto.

Mean end-to-end efficiency over the injected distribution: **25%**.

### The first quantitative statement

922 light curves, 406 box candidates, 13 shape survivors, 1 pixel pass, and 0 after the depth
and variability vetoes. With zero detections, the 95% Poisson upper limit on the per-star rate
of detectable single transits is

```
3 / (922 × 0.25) ≈ 1.3 %
```

That is: fewer than about 1.3% of bright stars in a late sector host a single transit of
2,000–20,000 ppm depth and 2–9 hour duration that this chain can recover. It is a weak limit,
but it is measured rather than assumed, and it is the first one this project has produced.

### Caveats, stated plainly

- 922 stars is small, and SPOC FFI light curves cover only ~25% of TIC stars, so the sample
  is whatever SPOC targeted.
- The injection efficiency is measured on one sector only.
- The 2° field is centred on each sector's pointing; edge fields differ.
- Two sectors of the planned run failed on MAST timeouts, so the run stopped at ten.

### Where this leaves Track B

The chain works, the efficiency is measured, and the population statement is now a number
rather than a guess. Scaling further is mechanical: more sectors, same pipeline, with the
astrophysical vetoes in place.

---

## TGLC faint-host run: sectors 1–2

Same chain, TGLC light curves, Tmag 13–16, 1° field per sector.

| Stage | Count |
| --- | --- |
| Light curves searched | 577 |
| Box candidates | 167 |
| Shape survivors | 6 |
| Pixel-vet PASS | **0** |

All six fail, and every one fails the same way: **flux tracks centroid**, with |r| between
0.35 and 0.92. Four also have *negative* depth at the aperture — the TESScut photometry is
brighter during the event, so the dip seen in the TGLC PSF flux is not present in a simple
aperture sum.

That points at a systematic in the TGLC forward model at faint magnitudes, rather than at
anything astrophysical.

### A bug that was hiding this

The first pass reported four of the six as `TOO_FEW_POINTS`. Cause: for a 12-hour event the
out-of-transit window was defined as

```
|Δt| > dur  and  |Δt| < 0.5 d
```

which is empty whenever the event duration is 0.5 d. The veto was silently returning before
running any test. Fixed by scaling the window with duration:

```
lo = max(dur, 0.15 d)
hi = lo + max(0.6 d, 2 × dur)
```

Worth recording because it is the fourth time in this project that a test returned a confident
result while measuring nothing.

### A caveat on the correlation test

At Tmag 15 the centroid measurement is noisy, and flux noise and centroid noise are not
independent. A "flux tracks centroid" correlation of 0.4 at that magnitude may be an artefact
of noise rather than pointing drift. The test as written is conservative for faint stars and
should be calibrated against the expected noise correlation before being applied at Tmag > 14.

### Status

Zero survivors in either sample: 922 bright SPOC light curves and 577 faint TGLC light curves.
The chain works in the bright regime; in the faint regime the input light curves themselves
appear to carry systematics that the pixel vet rejects.

---

## Correction: the 12-hour window bug affected the bright sample too

The empty out-of-transit window (`|Δt| > 0.5 d` and `< 0.5 d` for a 12-hour event) silently
returned `TOO_FEW_POINTS` for three SPOC candidates, not just the TGLC ones.

Re-vetting them after the fix:

| TIC | Sector | Before | After |
| --- | --- | --- | --- |
| 436516423 | 56 | TOO_FEW_POINTS | FAIL — flux tracks centroid (r = 0.96) |
| 429286905 | 63 | TOO_FEW_POINTS | FAIL — flux tracks centroid (r = −0.52) |
| 458387660 | 60 | VET_ERROR | FAIL — flux tracks centroid (r = 0.67) |

The conclusion does not change — zero plausible candidates — but three results that were
previously counted as "not tested" were in fact negative, and that had been hidden.

The single PASS remains TIC 436484117, the 7.4% eclipse, with consistent aperture depths
(46,762 / 37,528 / 31,244 ppm) and no centroid problem. It is a real astrophysical event on
the star and is rejected by the ≤3% depth cut, not by the pixel tests.

## Blocker on the 20,000-light-curve run

The scaled run could not obtain samples:

- **MAST TIC cone queries are throttled.** After a handful of 2° cones the service returns
  `RemoteDisconnected`. Sectors 57 onward failed sampling while sector 56 completed (748 light
  curves, 358 candidates, 13 shape, 0 pass).
- **The TIC HATS workaround is not finished.** The archive is variable-order: at Norder 4 only
  412 partitions exist and none cover this field. An order-agnostic sampler — trying every
  order and ignoring 404s — is needed and is not written.

So the brute-force run stopped at 1,499 light curves rather than 16,000. That is an
infrastructure limit, not a scientific one, and it is the last unfinished piece.

---

## The 8,477-light-curve run

Twenty sectors (56–75), 2° fields, all TIC stars with 9 ≤ Tmag ≤ 13.5, SPOC FFI light
curves. Fifteen sectors yielded data; five failed on sampling or returned nothing.

| Stage | Count |
| --- | --- |
| Light curves fetched | 8,477 |
| Box candidates | 3,379 |
| Rejected as variable/EB before cutouts | 706 |
| Shape survivors | 90 |
| Pixel-vet PASS | **2** |

Of the two, one is the known 7.4% eclipse (TIC 436484117) and one is new.

### TIC 453314522 — sector 73

| | |
| --- | --- |
| Tmag | 9.31 |
| Depth | 1,672 ppm |
| Duration | 9 h |
| SNR | 24.7 |
| Shape score | **179** |
| Centroid correlation | −0.23 / −0.34 |
| Centroid shift | 0.0σ |
| Out-of-transit scatter | 956 ppm |
| In TOI catalogue | no |

This survived every test: a shallow, coherent, flat-bottomed dip on a quiet star with no
centroid motion. It is the best candidate the pipeline has produced.

**But the host is a red giant.** TIC gives Teff = 3,817 K and R = 75 R☉ at d ≈ 2.9 kpc. That
sets the interpretation:

- Rp/Rs = 0.041, so the transiting body would be **≈3 R☉ — a small star, not a planet**
  (about 34 Jupiter radii).
- A full transit of a 75 R☉ star at any period longer than the Roche limit lasts days, not
  9 hours. A 9-hour event must be **grazing**, which is consistent with the tiny depth.

So the most likely reading is a grazing eclipsing binary or a blended background eclipsing
binary diluted by the giant's light — not a planet. The shape test cannot separate a grazing
EB from a transit; both are flat-bottomed and sharp-edged.

Alternative: the TIC radius for a cool star at 2.9 kpc is uncertain, and if the true radius
were nearer 1 R☉ the companion would be ~0.04 R☉ ≈ 4 R⊕, which would be a planet. That
possibility is not excluded by anything measured here.

### What would settle it

- A repeat transit in another sector (none available — the star was only targeted in 73).
- Radial velocity, which a 75 R☉ star makes difficult.
- High-resolution imaging to check for the blend, which is the cheaper test.

### Status after 8,477 light curves

Two pixel-vetted events, both explainable as stellar. Zero planet candidates.

The run did what brute force should: it converted a small-sample null into a much stronger
one, and it surfaced exactly one object worth someone else's telescope time.

---

## Settling TIC 453314522

Three independent measurements, and they do not agree.

**1. The host is a red giant.** TIC parallax 0.301 ± 0.048 mas (6.3σ), d ≈ 3.3 kpc,
Teff = 3,817 K, R = 75 R☉, luminosity class GIANT. This is not an uncertain radius on a
nearby dwarf; it is a consistent giant at 3 kpc.

**2. The transit is flat-bottomed, not grazing.** Fitting a V (grazing) model against a U
(flat-bottomed) model over the event window:

| Model | χ² | BIC | Parameters |
| --- | --- | --- | --- |
| V, grazing | 907.4 | 918.9 | depth 3,000 ppm, half-duration 0.271 d |
| **U, flat** | **889.8** | **907.1** | depth 2,000 ppm, half-duration 0.241 d, ingress 0.087 d |

ΔBIC = 11.8 in favour of flat-bottomed. Strong evidence against a grazing event.

**3. These two cannot both be true.** A 75 R☉ star has a minimum orbital radius of 0.35 AU,
which corresponds to P ≈ 75 d and a *full* transit lasting roughly 24 days. A 9-hour
flat-bottomed transit across a red giant is geometrically impossible.

### What is actually happening

A **blended eclipsing binary**. TESS pixels are 21″, so a companion at 0.5″ is invisible. If a
background star contributes a fraction f of the aperture flux, an eclipse of depth d on it
appears as d·f. At f = 0.05 a 3.4% eclipse reproduces the observed 0.17%, and the centroid
shifts by only 0.05% of a pixel — far below any test we run.

The pixel veto cannot see this. It measured a 0.002-pixel centroid shift and correctly
reported that the light comes from the target's position. It has no power against a companion
inside the point-spread function.

### Verdict

Not a planet, and not resolvable with TESS data. It needs high-resolution imaging (speckle or
adaptive optics) to look for the companion at 0.1–1″, which is exactly the test SPOC's own
candidates go through via the TFOP high-resolution imaging group.

### The general lesson

Every candidate from this track needs high-resolution imaging before it can be called
anything. The pipeline can reject systematics and EBs that are resolved; it cannot touch
sub-arcsecond blends, which is where most remaining TESS false positives live.

---

## Galactic plane: pilot on PS1 0584

The last place with real discovery space. Checked whether it is reachable with the data we
have.

**Data exist.** PS1 single-epoch warp images are public on S3 under
`panstarrs/ps1/public/rings.v3.skycell/<cell>/`. Skycell 0584 sits at l = 249.8°, b = −3.3°
and contains **220 i-band warps**, ~29 MB each, plus masks and weight maps. There are no
stacks (templates) in the public tree, so a template must be built from the warps themselves.

**Naive difference imaging fails, as expected.** Ten warps, median-combined into a template,
subtracted from themselves:

| Measurement | Value |
| --- | --- |
| Template scatter | 360 (arbitrary units) |
| Residual robust σ | 19 |
| Pixels above 5σ per epoch | ~400,000 |

Simple Gaussian PSF matching barely helps. Fitting a smoothing kernel and a photometric scale
on a 1200×1200 cutout:

| Kernel σ (px) | Residual σ | Pixels > 5σ |
| --- | --- | --- |
| 0 (no match) | 17.7 | 2,739 |
| 1.0 | 14.0 | 2,951 |
| 2.0 | 13.6 | 3,791 |

The residual is ~10× the photon noise and does not improve with a single global kernel, because
the PSF varies across the field, the background is structured, and saturated stars leave
haloes. A usable difference-imaging pipeline needs spatially varying PSF matching, per-image
photometric calibration, saturation masking, and cosmic-ray rejection. That is a multi-day
engineering project, not a pilot.

**Conclusion: the plane is reachable in principle and not reachable this week.** The data are
public and the skycell is well chosen; the missing piece is the pipeline, and it is the same
piece every serious moving-object survey builds first.

---

## Cerati catalogue audit

Downloaded the ancillary files from arXiv:2611.14330v3 and parsed the fixed-width catalogue.

| Quantity | Value |
| --- | --- |
| Rows | 294 |
| New candidates | 291 |
| Identified with designated objects | 3 |
| Tier A (two oppositions, image-verified, rms < 0.3″) | **275** |
| Tier C | 19 |
| Median fit rms | 0.087″ (max 0.138″) |
| Retrograde (i > 90°) | 2 |
| a > 150 au | 10 |
| a > 79 au | 26 |

Class breakdown for tier A: 79 main classical hot, 49 detached, 43 scattering, 33 in the 3:2
resonance, 6 Neptune Trojans L4, plus cold/inner classical and other resonances. The paper's
headline claims are all present in the table.

**The candidates' sky positions are withheld** ("available on request, in confidence"), and the
only astrometry published (`designated_v3.psv`) is for already-designated objects. Without
positions the 273 new candidates cannot be independently re-detected or confirmed from public
data. The catalogue can be audited for internal consistency, which is what the table above
does, but it cannot be verified.

## Difference imaging: second attempt

Block-wise PSF matching (4×4 blocks, per-block Gaussian width 0–2.5 px and photometric scale)
on a 1200×1200 cutout:

| Method | Residual σ | Pixels > 5σ |
| --- | --- | --- |
| No matching | 17.7 | 2,739 |
| Single global kernel | 13.6 | 3,791 |
| Block-wise kernel | 13.8 | 3,419 |

The fitted photometric scale varies from 0.96 to 1.50 across the field, which says the two
epochs are not photometrically comparable as delivered. Block-wise matching does not help
because the residual is dominated by wings of bright stars and by cosmic rays, not by a
smoothly varying kernel.

A real pipeline needs source modelling (mixture-of-Gaussians PSF per exposure), saturation and
cosmic-ray masks, and a flux-calibrated template. That remains the boundary.

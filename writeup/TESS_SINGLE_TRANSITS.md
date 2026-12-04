# A single-transit search in TESS full-frame light curves

**29,907 stars, eleven vetted events, zero planets**
Toprak Gundogdu · 3 December 2026

---

## Summary

We searched 29,907 bright stars in TESS sectors 27–80 for single transits — events with
periods longer than the 16-day limit of existing multi-sector searches, where a 27-day sector
may contain only one crossing.

The pipeline ran three stages: a box-car matched filter, a shape test against a flexible
smooth model, and a pixel-level veto on the TESScut data. Two events survived all three.
Both turned out to be stellar: one is a 7.4% eclipse, the other a blended eclipsing binary
behind a red giant.

We measured the end-to-end efficiency with injection–recovery and report the resulting upper
limit. This is a null result with a denominator.

---

## 1. Why single transits

TESS sectors are 27 days long. A planet with a period of a hundred days crosses its star once
per sector, if at all. Period searches — BLS, TLS, the SPOC pipeline's own TCE search — are
built to find repeats, and a single crossing is a poor fit to a periodic model.

The catalogue reflects this. Of 8,175 TOIs, only **109** have no period estimate, and of
those only **2** are fainter than Tmag 13. Long-period single transits are close to absent.

They are also the only way to reach temperate planets around bright stars with TESS. A transit
lasting hours with no repeat is exactly what a 50–200 day orbit looks like in one sector.

---

## 2. Data

Two products were needed, and their limits shaped the search.

| Product | Magnitude limit | Sectors |
| --- | --- | --- |
| TESS-SPOC FFI light curves | Tmag ≤ 13.5 | 1–81 |
| QLP | Tmag < 13.5 | 1–98 |
| TGLC | Tmag ≤ 16 | 1–55, partial |

The faint-star product (TGLC) lags in sector coverage, and the late-sector products stop at
Tmag 13.5. Faint hosts and late sectors do not coincide, so this search is confined to bright
stars in sectors 56–75.

Samples were drawn from the TIC HATS catalogue on S3, because MAST throttles large cone
queries. SPOC light curves were fetched directly from the public bucket; 11,798 of ~50,000
sampled stars had one, about 24%.

---

## 3. Method

**Stage 1 — box filter.** Rolling-median detrend (0.75 d window), iterative 5σ clipping, then
a box-car filter over durations of 2–12 hours. The uncertainty at each duration is the
scatter of the light curve binned to that duration, not σ/√N; using the latter inflated every
SNR by roughly a factor of two.

**Stage 2 — shape test.** Each candidate is refitted with two models: a degree-6 polynomial
across the window, and the same polynomial plus a limb-darkened transit. The score is
BIC(smooth) − BIC(transit). The polynomial can follow starspot structure, slow waves, and
dip-then-brighten systematics; the transit must beat it by enough to pay for three extra
parameters.

**Stage 3 — pixel veto.** A TESScut cutout around each survivor is tested for four things:
aperture consistency across radii, centroid stability during the event, flux–centroid
correlation across the sector, and the presence of a dip at all.

Two astrophysical cuts preceded stage 3: out-of-transit scatter above 3,000 ppm and depths
above 3%.

---

## 4. Results

| Stage | Count |
| --- | --- |
| Light curves searched | **29,907** |
| Box candidates (SNR > 5) | 8,764 |
| Rejected as variable or EB before imaging | 1,534 |
| Shape survivors | 319 |
| Pixel-vet passes | **11** |
| Plausible planets | **0** |

Efficiency falls by an order of magnitude at each stage, which is what a working cascade
should do.

---

## 5. The eleven survivors

Across the full sample, eleven events passed the pixel veto. One is the confirmed planet
**TOI-2420.01** (P = 5.84 d) — a recovery of a known object, and a useful validation of the
pipeline. One is the 7.4% stellar eclipse. One is the red-giant blend. The remaining eight are
shallow (185–1,400 ppm) on quiet-to-noisy stars, with weak shape preference (ΔBIC 2–22) and no
repeat transits, since none of those stars was observed in a second sector.

The three most informative:

**TIC 436484117**, Tmag 10.42, sector 56 — a 7.4% dip lasting 6 hours, on a star with 13.5%
out-of-transit scatter. It passed every pixel test because the eclipse is real and happens on
the star. It is a stellar eclipse, rejected by the depth cut.

**TIC 453314522**, Tmag 9.31, sector 73 — a 0.17% dip lasting 9 hours, on a quiet star
(956 ppm scatter), with a shape score of 179 and no centroid motion.

The second was the more interesting, and three measurements settle it:

- The host is a red giant: parallax 0.301 ± 0.048 mas, d ≈ 3.3 kpc, R = 75 R☉, luminosity
  class GIANT.
- The event is flat-bottomed, not grazing: ΔBIC = 11.8 against a V-shaped model.
- Those cannot both be true. A 75 R☉ star has a minimum orbital radius of 0.35 AU, a period of
  ≈75 days, and a full transit lasting about 24 days. A 9-hour flat-bottomed transit across it
  is geometrically impossible.

The consistent explanation for the second object is a **blended eclipsing binary**: a companion within ~1″ is
unresolved by TESS's 21″ pixels. At a 5% flux contribution, a 3.4% eclipse produces the
observed 0.17% and shifts the centroid by 0.05% of a pixel — invisible to every test we ran.

**TIC 8545848**, Tmag 10.05, sector 78 — a 560 ppm dip lasting 9 hours at SNR 5.2. It
passes the shape and pixel tests but sits at the detection threshold; at that significance it
is as likely to be noise as a body. It would need a repeat or deeper data to mean anything.

---

## 6. Efficiency and limit

Injection–recovery on the same light curves, single transits of known depth and duration:

| Injected depth | Detected | Passed all stages |
| --- | --- | --- |
| 500–1,000 ppm | 27% | 5% |
| 1,000–2,000 ppm | 34% | 7% |
| 2,000–5,000 ppm | 70% | 22% |
| 5,000–10,000 ppm | 83% | 58% |

Mean end-to-end efficiency: **25%**.

With 29,907 stars, zero planet candidates, and ~25% efficiency, the 95% Poisson upper limit on
the per-star rate of detectable single transits of 2,000–20,000 ppm is ≈ 4 × 10⁻⁴.

This is a weak limit rather than a strong one: the sample is bright, and efficiency below
1,000 ppm is close to zero, so the statement constrains giants and brown dwarfs, not small
planets.

---

## 7. What we got wrong

Recorded because each produced a confident, wrong result.

- **A box filter is not a transit detector.** It passes 46% of chance pairs and, on bright
  stars, found dips and brightenings at identical rates. A null test on inverted flux would
  have caught this immediately and should have been run first.
- **The shape test's competitor was too rigid.** A Gaussian smooth model left a
  dip-then-brighten artifact at the top of the list with a score of 116. A degree-6 polynomial
  dropped it to 9.5.
- **A silent empty window.** The out-of-transit window was defined as `|Δt| > 0.5 d and
  < 0.5 d` for 12-hour events, so the veto returned before testing anything. Three results
  reported as "not tested" were in fact negative.
- **The pixel veto catches systematics, not astrophysics.** A 7.4% eclipse passes every
  centroid test.
- **Sub-arcsecond blends are invisible.** The final candidate survived every test we have and
  is still probably a blended binary.

The general lesson: every test needs a control that can fail. Four of these five were found
only by checking a result that looked like a null.

---

## 8. What would move this forward

**High-resolution imaging** is the missing stage. The TFOP high-resolution imaging group
exists for exactly this: a speckle or adaptive-optics image of each candidate, to detect or
exclude companions at 0.1–1″. Without it, no TESS single-transit candidate from a 21″ pixel
can be called a planet.

**Faint hosts** remain open but inaccessible: TGLC covers Tmag 13–16 only to sector 49, and its
PSF fluxes carry systematics that the aperture photometry does not reproduce.

**Longer baselines.** A repeat transit converts a single event into a period. With 26 sectors
of TESS data, a 100-day planet transits twice in some stars; finding both would need the
multi-sector search this deliberately avoided.

---

## 9. Reproduction

```
pipeline/run_track_b.py       search + vet a list of sectors
pipeline/shape_test.py        transit vs polynomial model comparison
pipeline/pixel_vet.py         TESScut aperture/centroid/correlation tests
pipeline/track_b_inject.py    injection-recovery
pipeline/tic_hats.py          order-agnostic TIC sampler from the S3 HATS catalogue
data/pipeline/track_b_candidates.csv   118 candidate rows, 3 passes
```

Everything is regenerable from public archives. The light curves and cutouts are not kept.

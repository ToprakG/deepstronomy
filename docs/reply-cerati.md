# Reply to Gioele

**To:** gioele@cerati.org
**Subject:** Re: Asking for a few candidate positions (to check independently)

---

Hi Gioele,

Thanks for the reply, and yes — anything you send stays private. Not published, not submitted to
the MPC, not circulated, and nothing derived from it released before you've done that yourself.
Same rule I'd want for my own.

You asked what the check would be, so concretely: I'd re-measure each position in the DECam image
myself with my own centroiding, refit the orbit from my measurements alone, and send you the
residual table — my position minus yours, per exposure, with the orbit I get and its uncertainty.

I wouldn't compare my orbit to yours directly, because I tried the cheap version of that first and
it doesn't work. I took the 19 objects in `designated_v3.psv` that have designations (352 of the 370
positions) and asked JPL Horizons where each one was at your observation times. One agrees: 2026 DS78,
0.41" median over your 38 positions — and that one means something, because the MPC orbit has 742
observations from 2025–2026 behind it, so it isn't fitted to your archival positions. The other
eighteen come back 16" to 15,600" out, but that residual is the orbit, not the astrometry: their
designations rest on arcs of 22 to 119 days, and I'm extrapolating them back to 2013–2019. So the
test only works where the published orbit is good, which is one object in nineteen. Hence the pixels.

Two things from that pass. Your machine-readable catalogue has 29 rows with Status D, but
`designated_v3.psv` carries 20 objects — are the other nine in a later ancillary file, or not
released yet? And your registry says 38 are with the MPC and none designated, so I read the "42"
as those 38 plus four since. If it's a different list, I'd rather work from the right one. If you
can send the 42 as a CSV of designation, epoch, RA/Dec and magnitude, that's all I need.

I also installed OrbitSift, and it's good. It reproduced your 018-08 result on this laptop exactly:
2014 QX441 found blind at 0.0" in 8.5 s, the chance alignment vetoed as a cosmic-ray trail. I then
ran it over 400 deg² of the ecliptic strip (RA 200–340, Dec −30 to −20) — 10,639 links vetted, 27
survivors, and eight of the MPC's own objects recovered at 0.01–7" as a sanity check. Two things
about it you might want:

The per-tile fetch is much faster if the Gaia and Legacy Survey crossmatches are joined in memory
rather than in ADQL. Data Lab won't push the tile's spatial cut through those LEFT JOINs, so one
tile costs 4–13 minutes server-side and sometimes dies at the gateway; fetched separately it's about
35 seconds for the whole tile, identical rows and identical static flags.

And on the single-tile path the 30,000 objects/deg² density cut isn't applied — it's only in
`block_orphans`. Thirty-eight of my 400 tiles were above it and produced 80% of all the links and
none of the survivors, including one tile with 151,293 single-night objects that burned 27 minutes.
Both fixes are small; I can send them as a diff or open a PR if you'd like.

On what I'd take on: five objects done properly beats a promise about all of them. If the public 42
are unencumbered I'll start there, and if you'd trust me with a few of the private ones I'd start
with the shortest arcs, since that's where an independent measurement either confirms the link or
breaks it. If any of them show up in older public imaging — PS1 2009–2014, ZTF — extending the arc
is the obvious next step, and it's the part where I'd actually add something rather than repeat you.

The repo is here: [repo link]. Fair warning, it's mostly null results with measured limits — a PS1
re-search, a TESS single-transit search — plus the survey above. The multi-year linker in it is
superseded by yours, and I'd rather use yours.

Best,
Toprak

---

## Before you send

- **Push the repo first, or delete that sentence.** A 404 link in a first reply is worse than no link.
- Keep the two OrbitSift fixes in. They're specific, checkable, and cost you nothing — they're the
  reason this reads as a colleague's email rather than a request.
- If he sends the private positions, reply with a one-line acknowledgement of the confidentiality
  terms before anything else, then do the work and send residuals in one batch. No drip-feed.
- Don't send a residuals table you haven't looked at yourself. The 0.41" on 2026 DS78 is the number
  to beat; if a short-arc object comes back at degrees, check your own centroiding before writing.

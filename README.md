# Discovering space

Looking for things nobody has found yet, in data that is already public.

Sometimes that means writing down where the boundaries are.

**[Searching public sky data for new objects](writeup/SEARCHING_PUBLIC_SKY.md)** — two null results and a measured boundary. December 2026.

---

### The Galactic plane, where the objects are and the method fails

![Pan-STARRS1 field in the Galactic plane](docs/img/plane_field.png)

A single Pan-STARRS1 exposure at l = 250°, b = −3.3°. Thousands of stars per square degree, which is why catalogue-level moving-object searches break down here: at |b| ≈ 5°, 82% of sources have an unrelated neighbour within three arcseconds.

### The same catalogue as a sky map

![PS1 detection density](docs/img/ps1_density.png)

All 45,718 cells of the PS1 single-epoch detection catalogue, coloured by source density. The bright diagonal is the Galactic plane. We measured it cell by cell rather than trusting the archive's own size metadata, which is off by a factor of 1,000.

### The best candidate we found

![TESS light curve of TIC 453314522](docs/img/tess_event.png)

TIC 453314522: a 1,672 ppm dip lasting nine hours in TESS sector 73, on a quiet star, with no centroid motion. It passed every test we had. It is not a planet — the host is a 75 R☉ red giant, and a nine-hour flat-bottomed transit across a star that size is geometrically impossible. The consistent explanation is a blended eclipsing binary within an arcsecond, invisible at TESS's 21″ pixels.

### The one that needs a telescope

![Predicted position of OS-232 in March 2027](docs/img/os232_finder.png)

Thirteen detections over five nights in May 2015, moving 1.4′ a day at V 22.1, and it is not in the MPC. A second epoch in 2017 puts it at 43 au; a different one in 2014 puts it at 57 au, and the two orbits miss each other by 37″. The uncertainty is almost entirely along the track, so each is a strip a few arcminutes wide and several degrees long. One night on a 1–2 m telescope decides which — [the request](docs/observing-proposal.md).

---

Longer accounts:

- [No new trans-Neptunian objects from re-linking the Pan-STARRS1 catalogue](writeup/NULL_RESULT.md)
- [A single-transit search in TESS full-frame light curves](writeup/TESS_SINGLE_TRANSITS.md)
- [Four hundred square degrees of ecliptic](docs/ecliptic-survey.md)
- [Recovering OS-232: the observing request](docs/observing-proposal.md)

Code lives in `pipeline/`. It streams survey cells, searches light curves, vets candidates,
and measures its own efficiency.

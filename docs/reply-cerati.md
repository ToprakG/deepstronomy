# Reply to Gioele

**To:** gioele@cerati.org
**Subject:** Re: Asking for a few candidate positions (to check independently)

---

Hi Gioele,

Thanks — happy to be specific, and thanks for the offer of the public ones.

What I want to do is an independent check of the *links*: take a candidate, re-measure its
positions in the public DECam and PS1 images myself, refit the orbit from scratch, and see
whether I land on your residuals or on something different. Not precovery hunting, not looking
for them in other archives, not looking for new objects — just whether an independent set of
measurements reproduces the orbit. If my fit disagrees with yours, that's the interesting
result either way, and it's worth knowing.

On confidentiality: understood and agreed. The private positions stay private, nothing gets
published, nothing goes to the MPC, and nothing derived from them gets circulated before you've
done that yourself.

I'll start with the public ones. I already have `designated_v3.psv` from the ancillary files —
20 objects and 370 positions — so if the 42 include others from the preprints I'd take those
too, but I'd rather show you a finished check on a handful than a promise about all of them.

The project is here: [repo link]. It's two null results with measured limits — a re-search of
the PS1 detection catalogue, and a single-transit search over about 30,000 TESS light curves —
plus the pipeline that produced both. One honest caveat: the multi-year orbit linker is still
in development, so a check on your objects right now would be a two-body fit against my own
image measurements rather than the full pipeline. That's enough to test whether the links are
real; it isn't yet a general TNO finder.

If it's useful I'll send you the residuals table for the first few when they're done, and you
can tell me whether the method looks worth extending before either of us spends more time on
it.

Thanks for being open to this.

Best,
Toprak

---

## Before you send

- **Push the repo first.** He asked for it, and the link 404s until `gh auth login` and the
  push happen. If it can't go public today, say so and offer to send it later rather than
  sending a dead link.
- Confirm the 20 vs 42 discrepancy in your own words — his 42 may come from several preprints.
- Keep the caveat about the linker. He'll find it either way, and volunteering it is worth
  more than a claim that later gets tested.

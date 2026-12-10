# Permanent editing rules

Rules from storyboard notes marked **permanent rule** (`workflows/storyboard/`). Read this file before every edit, on
every job, together with CLAUDE.md and the job's NOTES.md. A rule here beats a preset default; the user's own words in
the current request beat a rule here. One-time fixes are not recorded here (they live in the job's review.json/NOTES.md).

- No text in a plain box. Applies to the house presets and to anything the editor designs on its own (hook cards,
  titles, graphics): use type with its own outline/shadow over the footage. **Exempt:** captions (the locked explainer
  caption style, white on a black box, stays as it is) and the four reference presets in `presets/styles/` (hormozi,
  nick-saraev, graphic-heavy, minolee), which keep their own look, boxes included: picking one means that look is wanted.  
  _(from the hey-cleaners-most-website · v1 storyboard review, hook card, 2026-12-10)_
  - **Disclaimers and legal lines are always exempt**, in every preset, like captions.
  - **Product screen recreations are fine**: dashboards, websites, forms and other recreated app screens count as
    screens, not text boxes.
  - **The FirstGen brand kit (`brand/firstgen/`) is TEMPORARILY exempt** for FirstGen jobs: its card family stays until
    the cleaning-ad hook test is done, then it gets a redesign to follow this rule (`TODO.md` → FirstGen card redesign).  
  _(user decisions, 2026-12-10)_
- Hook card and title text must be a complete thought, in EVERY preset, the four reference presets included. Never cut
  it off mid-sentence: use a short version that reads complete on its own (e.g. "Most website companies take six
  weeks."); if none fits, no hook card / title + a storyboard flag.  
  _(from the hey-cleaners-most-website · v1 storyboard review, hook card, 2026-12-10)_
- Brand names are always spelled exactly as in `presets/brand-terms.json` (it starts with **FirstGen**: one word,
  capital G, never "First gen" / "first-gen"). The transcript is corrected against that list before captions, titles or
  graphics are built; add every new brand/product name to it.  
  _(from the hey-cleaners-most-website storyboard review, captions, 2026-12-10)_
- **Never crop the head on a cutout.** A cut-out speaker always shows the full head and hair: no straight-line clip from a
  box, mask or band edge, and never off the top of the frame. Captions and graphics keep a small gap above the head (move
  them up or nudge the speaker down). Check every cut-out shot frame by frame (count matte pixels clipped in the head
  area / at the top edge) before review.  
  _(from the hey-cleaners-most-website style comparison, nick-saraev box shots, 2026-12-10)_

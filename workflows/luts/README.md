# workflows/luts — applying a look LUT to footage

`.cube` files here are gitignored (third-party or large). Kept locally: `hlg-to-sdr709.cube`, `luttie-faded-kodak.cube`
(Luttie, luttie.app — free for personal and commercial use) and `faded-kodak-40.cube` (that LUT pre-blended at 40%, the
face-cam look Lance picked on 2026-12-12).

## `apply_lut.py`: the reference applier

```
uv run workflows/luts/apply_lut.py frame <video> <t> <out.png>                 # Rec.709-decoded RGB frame
uv run workflows/luts/apply_lut.py apply <in.png> <lut> <strength> <out.png>   # Hald PNG or .cube, blended at 0..1
```

Float numpy lookup, trilinear, red-fastest lattice (`.cube` and Hald CLUT store the same order). Use it to make review
stills and as the ground truth that any ffmpeg render is checked against.

## What went wrong the first time (meta-ads-ai-customers-2027), and the rules that came out of it

1. **Never put `format=gbrp` in front of ffmpeg's `haldclut`.** On planar input it mixes up the channels: an identity
   LUT came out up to 139 levels off (teal → green, skin → purple), and every LUT looked alike.
2. **Decode with the matrix spelled out.** `scale=in_color_matrix=bt709:in_range=tv:out_range=full`. ffmpeg's implicit
   yuv→rgb differed from it by up to 16 levels on Rec.709-tagged footage.
3. **Don't use `haldclutsrc` as an identity reference.** It isn't a linear identity (2nd step 253 vs 458 of 65535).
   Build the identity in numpy instead.
4. **Pillow drops 48-bit PNGs to 8 bit.** Hald PNGs are read through ffmpeg as `rgb48le`.
5. **Prove the path before trusting a grid:** an identity Hald (16-bit) and an identity `.cube` must give 0 changed
   pixels, and a red-only LUT must keep R exactly and zero G/B.

## Strength and rendering

- A blend at strength s is itself a LUT: `identity + s·(lut − identity)` evaluated on the lattice equals blending after
  interpolation (the identity interpolates exactly). Bake it into one `.cube`, then render with plain `lut3d`.
- ffmpeg path that matches the reference to ±1–2 levels: `scale=in_color_matrix=bt709:in_range=tv:out_range=full,
  format=gbrp16le,lut3d=file=<cube>:interp=trilinear,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,
  setparams=…bt709…`. (`lut3d` on 8- or 16-bit RGB is fine; only `haldclut` + gbrp was broken.)
- Long cuts: `LUT=<cube> VBITRATE=20M .claude/skills/rough-cut/scripts/render-chunks.py <job>` grades straight from the
  raw into `outputs/<job>.graded.mp4`. Check stills across the timeline against `apply_lut.py` before using it.
- Pick a strength by measuring, not by eye alone: white b* (tint), black p1 (lift = "milky"), skin L/a/b, % clipped.
  Faded Kodak on a bright white room: 40% rolls the blown whites off 255 with a faint cream; at 50%+ it reads milky.

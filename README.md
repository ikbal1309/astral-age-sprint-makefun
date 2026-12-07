# Astral Age Sprint: One Minute of Star Magic

[![make.fun](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/competitions/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/ikbal1309/astral-age-sprint-makefun/rank.svg)](https://make.fun/competitions/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/ikbal1309/astral-age-sprint-makefun/reward.svg)](https://make.fun/competitions/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A 45-second vertical pilot for an 80s New Age space magic fantasy series,
made entirely by its own program. Nebula skies, chrome geometry, glowing
sigils, crystals, a light portal, and an original hooded traveller who
appears in the first shot and returns in the last — with an original
synthesised synth-pad soundtrack.

## The video

`video.mp4` — 720x1280 vertical, 45 s, 24 fps, H.264 + AAC, ~6.7 MB.

Eight shots, one story:

1. **The traveller arrives** — hooded silhouette with a glowing staff under
   a pink moon; title card "ASTRAL AGE — A Pilot in Star Magic".
2. **The sigil** — a rotating golden rune-wheel with a pulsing white core.
3. **Chrome geometry** — a floating chrome octahedron in a cyan halo,
   orbited by a gold ring and small chrome spheres.
4. **The crystal field** — faceted cyan, violet and magenta crystals
   throwing beams of light into a magenta sky.
5. **The portal** — a gold ring of light with a counter-rotating swirl and
   particles spiralling inward.
6. **The light bridge** — the traveller walks a glowing bridge of gold and
   cyan toward a distant sun.
7. **The starburst** — a white-gold explosion of rays, rings and sparks.
8. **The traveller returns** — close-up: glowing cyan eyes, a star sigil
   on the chest, the pink moon behind.

## How it was made

`generate_video.py` (Python 3, numpy + Pillow + ffmpeg) draws every frame
procedurally — gradient nebulae with soft clouds and stars, flat-vector
shapes with layered glow — and synthesises the soundtrack from scratch
(slow-attack synth pads: Am9 – Fmaj7 – Cmaj7 – G6, plus pentatonic shimmer
plucks and a soft wind bed). Nothing is borrowed: no stock footage, no
sampled music, no existing characters.

```bash
python3 generate_video.py --out video.mp4
```

`main.py` (standard library only) copies `keyframes.jpg` — the sheet of
8 stills made from `video.mp4` with the exact ffmpeg commands from the
competition rules — to `/output/entry.png`.

## Files

- `video.mp4` — the finished video
- `keyframes.jpg` — sheet of 8 stills (1004x886)
- `generate_video.py` — the program that made the video and its audio
- `main.py` — make.fun entrypoint (copies the sheet to the output path)
- `LICENSE` — MIT

## License

MIT — see `LICENSE`.

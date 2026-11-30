# Splits

[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

A Claude skill that turns your Strava year into an Instagram carousel. It compares this year with last and gives your top sports, best efforts, streak and photos their own slides, with one orange route line running through all of them.

I built it for my own 2025 recap, then made it work with anyone's Strava.

<p align="center">
<img src=".github/assets/ridge.jpg" width="100%" alt="Ridge style: total distance in giant serif type over a night mountain skyline, then the year's totals">
<img src=".github/assets/coast.jpg" width="100%" alt="Coast style: 52 weeks, not one missed, in condensed caps on a blue sea, then totals and a bike slide">
<img src=".github/assets/topo.jpg" width="100%" alt="Topo style: a light contour map with the athlete's routes, then totals">
</p>

<sub>Made from a test athlete. The beige boxes are the photo slots, which you fill with your own photos.</sub>

## Install

```bash
npx skills add CorpseReviver02/splits-recap
```

Or in Claude Code:

```text
/plugin marketplace add CorpseReviver02/splits-recap
/plugin install splits-recap@splits-recap
```

Or copy `skills/splits-recap` into `~/.claude/skills/`.

## Use

Connect Strava in Claude, start a new session and ask:

```text
/splits-recap make my 2025 recap
```

Claude pulls your data, asks a few short questions (which year, which styles, what goes on the last slide), then renders the carousel. You choose the photos and the crops. Nothing gets posted for you.

## What you get

Ten slides at 1080 × 1350 in three styles: ridge (dark, mountains), coast (bright, sea and sand) and topo (a light contour map). You also get the same slides as 1080 × 1920 Story frames, and a 25-second reel if you have Node. The backdrops come from real elevation data, so the mountains or the coastline can be yours.

## Needs

- The Strava connector in Claude, which needs a Strava subscription
- Python 3.11 with [requirements.txt](skills/splits-recap/requirements.txt), plus `playwright install chromium`
- Node 20+ for the reel only

Setup steps are in [the skill's README](skills/splits-recap/README.md).

## Credits

- Terrain: [Mapzen Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) on AWS, with USGS 3DEP in the US
- Cut-outs: [rembg](https://github.com/danielgatis/rembg)
- Reel: [Remotion](https://www.remotion.dev), which is free for individuals and teams of up to 3 ([license](https://www.remotion.dev/license))
- Fonts: Fraunces, Outfit, Oswald, Rubik and Jost, under the SIL Open Font License

Splits isn't made or endorsed by Strava. It uses no Strava logos, colours or names.

## License

MIT. The fonts are under the SIL Open Font License, and each font's licence file sits beside it.

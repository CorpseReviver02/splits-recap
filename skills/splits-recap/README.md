# splits-recap

![Ridge style, slides 1 to 4](../../.github/assets/ridge.jpg)

Your Strava year as an Instagram carousel, built from your own data.

```bash
npx skills add CorpseReviver02/splits-recap
```

## What it does

It reads this year and last year from the Strava connector, picks your top 3 sports by time and gives each one a slide with a photo and four numbers. Then it renders 10 slides in three styles, plus Story frames and an optional reel, and checks every render for text that's cut off or overlapping.

## Setup

```bash
cd ~/.claude/skills/splits-recap
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt   # Windows: .venv\Scripts\python.exe
.venv/bin/python -m playwright install chromium
```

For the reel, install Node 20+. The first reel installs Remotion into `reel/project/` by itself.

## Try it

```text
/splits-recap make my 2025 recap
/splits-recap just the ridge style, metric units
/splits-recap add my photos from ./media and show me the crops
```

## Good to know

- Photos stay on your computer. Person cut-outs run locally.
- If you log strength sets, your lift PRs come from Strava. If not, Claude asks for them.
- Run `python tests/test_pipeline.py` after changing a script. It renders a made-up cyclist.

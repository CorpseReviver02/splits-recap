---
name: splits-recap
description: Make a year-in-review Instagram carousel ("Splits") from the athlete's own Strava data - this year vs last year, top sports, best efforts, streak, a heatmap of their routes, and their photos - in three styles (ridge, coast, topo) with one orange route line running through every slide. Use when someone asks for a Strava recap, year in sport, wrapped-style fitness post, "my year in miles", or a yearly stats carousel.
---

# Splits: a year recap from your own Strava

Ten slides at 1080 × 1350 (plus 1080 × 1920 Story frames and an optional reel), built from the athlete's own Strava data through the Strava connector. One continuous route line runs across every slide. The template has three styles:

| Style | Look | Hook (slides 1–2) | Backdrop |
|---|---|---|---|
| `ridge` | dark editorial, serif numbers | total distance in giant type across the seam | a mountain skyline from real elevation data |
| `coast` | saturated sea and sand, condensed caps | the week strip, "52 weeks. Not one missed." | a real shoreline |
| `topo` | light survey map | "How far did <year> go?", answered by their heatmap | contour lines and their routes |

Every style shows: totals with ghost bars (last year as a faint bar behind this year), the top 3 sports by time, each with a photo, a sport tape (its icon and name, repeated) and a four-number card (pace or speed, moving time, climbing, longest; lift PRs and hours lifted for Lift), a best-efforts table for running or cycling, the streak or year highs, and a closer.

## Rules that keep it legal and true
- **Never use** Strava's logo, wordmark or chevron, the "Year in Sport" name, Spotify's "Wrapped", Strava's orange `#FC4C02`, or the wording "TOP SPORT". See [references/brand-and-rights.md](references/brand-and-rights.md).
- **Data:** only the athlete's own data, pulled with their own Strava connector. Nothing is uploaded or shared by the template.
- **Numbers:** every number comes from `data/recap.json`. Never type a number into a slide by hand, and never invent a highlight. If a stat is missing, leave its slide element out.
- **Photos:** use the athlete's own photos, or ones they have a licence for. Race photographers' shots need a licence, and every slot has a credit field.

## Workflow

Project folder: `projects/<YYYY> Splits Recap/` (inside a video project) or any folder the user names. Call it `$P` below. Scripts live in this skill's `scripts/`.

1. **Check the connector.** Call `eligibility`, then `get_athlete_profile`, and save the profile as `$P/data/profile.json`.
2. **Interview, short.** Ask about:
   - the year (default: last full year), and say when the post will go out;
   - the styles they want (all three is fine);
   - the closer: their next goal (pre-filled from the profile's training focus) or "make your own";
   - the backdrop for ridge and coast: their own mountains, coast or city (step 6), or their own panorama.

   Save the answers in `$P/data/config.json`: `{"year": 2025, "closer": "goal"|"share", "ask": "Link in bio." (the closer's call to action; match the caption's ask), "goal": "...", "units": "imperial"|"metric", "through": "2026-11-29" (optional: year to date, both years cut at that day), "backdrop": {"image": "media/pano.jpg"}}`.
3. **Pull activities** for the year and the year before. Use `list_activities` with `range_start`/`range_end`, `ordering: StartDateLocalAsc`, `first: 100`, `include_polyline: true` and `include_tags: true`, and page with `after` until `has_next_page` is false.
   - Large pages are saved to a file by the harness. Copy each one into `$P/data/pages/`.
   - A page that comes back inline: save it verbatim with Write as `$P/data/pages/<year>_<n>.json`. Never retype it.
   - Then run `python ingest.py $P $P/data/pages`. It merges sessions that were logged twice.
4. **Best efforts and streak.**
   - Call `get_athlete_best_efforts` with `years: [year, year-1]` and `use_preferred_units: true`. Save it as `$P/data/efforts.json`.
   - Call `get_active_streak` and save it as `$P/data/streak.json`.
4b. **Lift PRs (only when Lift is a top sport).** Call `get_strength_workout_details` with the year's WeightTraining/Crossfit ids (batch them). If any sets come back, write `data/lifts.json` as `[{"lift": "Deadlift", "value": "315 lb"}]` with the heaviest weight per exercise, top 4. If every set list is empty (most people don't log sets), ask the athlete for up to 4 PRs and save them as `"lifts"` in `data/config.json`. Never guess a weight; with neither, the Lift card shows days, per session, longest and top month.
5. **Name the vague types.** Run `python aggregate.py $P`.
   - **Exit code 3** means some activities are generic ("Workout"). It prints their count, typical length, places and sample names. Show that to the athlete and ask once what each one is and what unit to count it in (rounds, sessions, classes). Save the answer as `$P/data/sport_map.json`, for example `{"Workout": {"name": "Disc golf", "unit": "rounds"}}`, and rerun.
   - Short generic sessions on a swim, ride or run day become triathlon transitions automatically, and they are not counted as a sport.
6. **Backdrops (optional, asks first).** These need public elevation tiles from AWS Terrain Tiles, a few MB. Ask before downloading, and say which area is fetched.
   - Ridge: `python fetch_terrain.py $P 10 <lat_min> <lat_max> <lon_min> <lon_max>` around the range. Then `python terrain.py $P skyline <view_lat> <view_lon> <az_from> <az_to> "Peak=lat,lon" ...` from a public viewpoint in their city (never their home), then `python basemap.py $P ridge` renders the moonlit telephoto view (`ridge.jpg`).
   - Coast: pick a coast the athlete actually trained on this year (look for activities near water in `activities.json`, and say which trip it is). `python fetch_terrain.py $P 12 ...` around it, then `python basemap.py $P coast <lat_n> <lat_s> <lon_w> <lon_e>` (a road map; their routes there become the streets). Put `places` ([name, lat, lon, town|park|land|water]) and `coast_label` in config.json for labels. A WARNING line means the strip runs off the tiles: fetch more.
   - Topo: `python basemap.py $P topo [zoom]` after fetching z10 tiles around home: real contours, turned along their home routes. zoom < 1 shows more area.
   - No download, or no mountains or coast: the style uses its stand-in. The user's own panorama goes in `config.backdrop.image`.
7. **Render.** Run `python make.py $P` (all styles) or `python make.py $P ridge`; add `--format story` for 1080 × 1920 Story frames. Ten slides: hook (1–2), totals (3), top sports and best efforts (4–7), extras (8), the race against last year (9), closer with the athlete's type labels (10). Look at each `out/<style>_carousel/preview.jpg`, then at two frames at full size, and fix anything overlapping before showing it.
8. **Photos.** Tell the athlete which slots exist. Each style's `out/<style>_carousel/slots.json` gives every slot's shape and a suggested photo, and [references/photo-slots.md](references/photo-slots.md) has the sizes.
   - They add files to `$P/media/` and map them in `$P/photos.json`: `{"s1": {"file": "media/run.jpg", "credit": "Photo: ..."}, "hook": {"file": "media/me.jpg", "cutout": "media/me_cut.png"}}`.
   - Cut-out slots (`hook`): `.venv/Scripts/python.exe scripts/cutout.py $P media/<photo>` (local, no upload) and put the printed `"cutout"` path in photos.json. It keeps only the largest person; if someone overlaps them, use a different photo. It also converts .heic to .jpg.
   - Photo slots are 3:4 portrait or 1:1 square, so phone photos fit without heavy crops.
   - Run `python crops.py $P ridge_carousel` and show each `crops/<slot>.jpg`. The athlete picks A, B or C, and you write that option's `focus`/`zoom` into `photos.json`. Re-render.
   - Cut-outs need a transparent PNG of the person. Never generate or alter a person.
9. **Stop for the athlete** at three points: picking the style, picking crops, and the caption. Write the caption in the athlete's voice (use a caption or humanizer skill if one is installed).
10. **Reel (optional).** `python reel.py $P <style>` renders a 25 s silent 1080 × 1920 reel with Remotion (needs the Story backdrop; see `reel/README.md`). `--stills 70,250,450` previews frames first. Music is added in Instagram from its licensed library.
11. **Posting is the athlete's.** The carousel is a folder of 10 PNGs. Never post unless they type "post it" for that exact set.

## Files
- `scripts/ingest.py`, `scripts/aggregate.py`: data
- `scripts/core.py`: the shared slide engine
- `styles/*.py`: one file per style
- `scripts/make.py`: render
- `scripts/traits.py`: athlete-type labels (each trait has a threshold, two wordings and an evidence line; `python traits.py` self-checks). To add one: plain words, 2–4 words, no animals, heroes or puns, and a number behind it
- `scripts/reel.py`, `reel/SplitsReel.tsx`: the animated reel
- `scripts/crops.py`: crop choices
- `scripts/cutout.py`: person cut-outs with rembg (local; downloads its model on first run)
- Setup: `python -m venv .venv`, then `pip install -r requirements.txt` and `playwright install chromium` with that venv's Python (`.venv/Scripts/python.exe` on Windows, `.venv/bin/python` on macOS and Linux)
- `scripts/check.py`: after every render, `.venv/Scripts/python.exe scripts/check.py $P` must print OK for each style (text cut by a seam, text near an edge, overlaps)
- `scripts/fetch_terrain.py`, `scripts/terrain.py`, `scripts/basemap.py`: backdrops (basemap renders the three real backdrops)
- `photos.json` keys: `hook s1 s2 s3 added end`; `"hook@coast"` overrides `hook` for one style
- `tests/test_pipeline.py`: an end-to-end run on a made-up metric cyclist. Run it after changing any script.
- [references/sport-table.md](references/sport-table.md): how each sport is counted and which best efforts it shows.

## Not built yet
- Real street data (OpenStreetMap) for the coast map: today the athlete's own routes stand in for streets.
- Music for the reel: left to Instagram's licensed library on purpose.

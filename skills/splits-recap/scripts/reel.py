"""Render the Splits reel (1080x1920, 25 s, silent) with Remotion from recap.json and one style's Story backdrop.
Usage: python reel.py <project> [ridge|coast|topo] [--remotion <path to a Remotion project>] [--stills 60,200,400]
Needs: make.py/basemap.py already run with --format story for that style; a Remotion 4 project (default: the bundled reel/project, installed on first run). Copies reel/SplitsReel.tsx into <remotion>/src/splits/ and renders
<project>/out/reel_<style>.mp4. Add music in Instagram (licensed audio) when posting."""
import datetime as dt, json, os, re, shutil, subprocess, sys
from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__)); SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from core import Ctx, n, pct, t

LOOK = {
    "ridge": dict(colors=dict(bg="oklch(0.17 0.025 255)", ink="oklch(0.96 0.012 80)", ink2="oklch(0.80 0.02 250)", accent="oklch(0.70 0.19 45)",
                              ghost="rgb(255 255 255 / .45)", panel="oklch(0.15 0.025 255 / .74)"), fonts=dict(num="Fraunces", sans="Outfit", numWeight=560, caps=False)),
    "coast": dict(colors=dict(bg="oklch(0.84 0.075 232)", ink="oklch(0.27 0.075 255)", ink2="oklch(0.38 0.06 252)", accent="oklch(0.70 0.19 45)",
                              ghost="oklch(0.27 0.075 255 / .45)", panel="oklch(0.97 0.012 230 / .88)"), fonts=dict(num="Oswald", sans="Rubik", numWeight=700, caps=True)),
    "topo": dict(colors=dict(bg="oklch(0.965 0.014 115)", ink="oklch(0.24 0.025 250)", ink2="oklch(0.45 0.03 250)", accent="oklch(0.66 0.20 42)",
                             ghost="oklch(0.24 0.025 250 / .4)", panel="oklch(0.975 0.012 115 / .88)"), fonts=dict(num="Jost", sans="Jost", numWeight=500, caps=False)),
}
BACKDROP = {"ridge": "ridge", "coast": "coast_map", "topo": "topo_map"}

def main(proj, style, remotion, stills=None):
    c = Ctx(proj, "story"); c.style = style; R, U = c.R, c.U; T, P = R["totals"]["cur"], R["totals"]["prev"]
    pub = os.path.abspath(os.path.join(proj, "out", f"reel_public_{style}")); shutil.rmtree(pub, ignore_errors=True); os.makedirs(os.path.join(pub, "fonts"))
    for fam in {LOOK[style]["fonts"]["num"], LOOK[style]["fonts"]["sans"]}:
        shutil.copy(os.path.join(SKILL, "assets", "fonts", f"{fam}.ttf"), os.path.join(pub, "fonts", f"{fam}.ttf"))
    bj = c.backdrop(BACKDROP[style])
    assert bj, f"run basemap.py {style} --format story first"
    shutil.copy(os.path.join(proj, "data", bj["image"]), os.path.join(pub, "backdrop.jpg"))
    def ph(slot, key, name, box):
        e = c.photos.get(f"{slot}@{style}") or c.photos.get(slot)
        if not e or not e.get(key): return None
        im = ImageOps.exif_transpose(Image.open(os.path.join(proj, e[key]))); im.thumbnail(box)
        out = name + (".png" if im.mode == "RGBA" else ".jpg"); im.save(os.path.join(pub, out)); return out
    r = R["race"]; rows = []
    for e in R["efforts"]:
        if e["unit"] == "seconds":
            d = "" if e["prev"] is None else (f"−{t(e['prev'] - e['cur'])}" if e["cur"] <= e["prev"] else f"+{t(e['cur'] - e['prev'])}")
            rows.append(dict(label=e["label"], value=t(e["cur"]), delta=d, before="new this year" if e["prev"] is None else f"{R['prev']}: {t(e['prev'])}"))
        else:
            rows.append(dict(label=e["label"], value=f"{e['cur']} W", delta="" if e["prev"] is None else pct(e["cur"], e["prev"]), before="new this year" if e["prev"] is None else f"{R['prev']}: {e['prev']} W"))
    pd = r.get("passed")
    passed = dict(day=pd["day"], label=f"Passed {R['prev']}’s {n(r['cum_prev'][-1])} {U['dist']} on {dt.date.fromisoformat(pd['date']):%b} {dt.date.fromisoformat(pd['date']).day}") if pd else None
    share = R["closer"] == "share" or not R.get("goal")
    hook = ph("hook", "cutout", "hook", (1200, 1600))
    al = Image.open(os.path.join(pub, hook)).getchannel("A") if hook else None
    cut = al is not None and sum(1 for v in al.crop((0, al.height - 1, al.width, al.height)).getdata() if v > 128) > 40  # body runs off the photo's bottom
    html = open(os.path.join(proj, "out", f"{style}_story", "set.html"), encoding="utf-8").read()  # the same route line the Story frames draw
    css = lambda k, d: (re.search(rf"--{k}:([^;}}]+)", html) or [None, d])[1].strip()
    route = dict(d=re.search(r'<path class="line" d="([^"]+)"', html)[1], w=c.W, h=c.FH, color=css("route", "oklch(0.70 0.19 45)"), case=css("case", "transparent"))
    props = dict(**LOOK[style], route=route, backdrop="backdrop.jpg", hook=hook, hookCropped=bool(cut), end=ph("end", "file", "end", (1200, 1600)),
                 year=R["year"], prev=R["prev"], through=R.get("through"), unitWord=U["dist_word"], unit=U["dist"], total=T["dist"], prevTotal=P["dist"], pct=pct(T["dist"], P["dist"]),
                 months={k: v for k, v in r["months"].items() if v[-1] >= 1}, cumCur=r["cum_cur"][::3], cumPrev=r["cum_prev"][::3], passed=passed,
                 efforts=rows, types=R.get("types", []),
                 closer=dict(title="Your year is a route too" if share else f"Next: {R['year'] + 1}",
                             lead=f"Make yours with the free template. {R['ask']}" if share else R["goal"][:110]))
    pj = os.path.join(pub, "props.json"); json.dump(props, open(pj, "w", encoding="utf-8"), ensure_ascii=False)
    os.makedirs(os.path.join(remotion, "src", "splits"), exist_ok=True)
    shutil.copy(os.path.join(SKILL, "reel", "SplitsReel.tsx"), os.path.join(remotion, "src", "splits", "SplitsReel.tsx"))
    root = open(os.path.join(remotion, "src", "Root.tsx"), encoding="utf-8").read()
    assert "SplitsReel" in root, "register the composition once: see reel/README.md"
    if stills:  # quick look: single frames instead of the whole video
        for fr in stills:
            png = os.path.abspath(os.path.join(proj, "out", f"reel_{style}_f{fr:03d}.png"))
            subprocess.run(f'npx remotion still SplitsReel "{png}" --frame={fr} --props="{pj}" --public-dir="{pub}"', cwd=remotion, shell=True, check=True, capture_output=True)
            print("still ->", png)
        return
    mp4 = os.path.abspath(os.path.join(proj, "out", f"reel_{style}.mp4"))
    subprocess.run(f'npx remotion render SplitsReel "{mp4}" --props="{pj}" --public-dir="{pub}"', cwd=remotion, shell=True, check=True)
    print("reel ->", mp4)

if __name__ == "__main__":
    a = sys.argv[1:]; rem = a[a.index("--remotion") + 1] if "--remotion" in a else os.path.join(SKILL, "reel", "project")
    if not os.path.isdir(os.path.join(rem, "node_modules")): subprocess.run("npm install", cwd=rem, shell=True, check=True)  # first run of the bundled project
    st = [int(v) for v in a[a.index("--stills") + 1].split(",")] if "--stills" in a else None
    a = [x for x in a if x not in ("--remotion", rem, "--stills") and not (st and x == a[a.index("--stills") + 1])]
    main(a[0], a[1] if len(a) > 1 else "ridge", os.path.abspath(rem), st)

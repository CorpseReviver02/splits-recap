"""Layout check with Playwright: opens each built set.html and reports
  - text cut by a seam (text must never cross between slides) or closer than 10 px to a slide edge,
  - text blocks that overlap each other, a photo, or a sport tape (the tilted band, not its box),
  - a photo slot crossing a seam,
  - on Stories (9:16), text or photos under Instagram's top and bottom bars.
Usage: .venv/Scripts/python.exe scripts/check.py <project> [ridge coast topo] [--format carousel|story]
Exit 1 when anything is found."""
import os, sys
from playwright.sync_api import sync_playwright

JS = r"""() => {
  const fw = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--fw'));
  const fh = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--fh'));
  const out = [];
  for (const el of document.querySelectorAll('.at')) {
    const photo = el.matches('.ph,.ph-real'); const inset = el.matches('.inset,.heat,.place') || el.querySelector('svg.heat');  // map labels count as map
    // text boxes: measure the text itself (a Range), not the block, so wide blocks with short lines don't false-alarm
    let r;
    if (photo || inset) r = el.getBoundingClientRect();
    else { const rg = document.createRange(); rg.selectNodeContents(el); r = rg.getBoundingClientRect(); }
    if (!r.width || !r.height) continue;
    if (!photo && !inset && !el.innerText.trim()) continue;  // shapes (week squares) may cross seams by design
    if (el.matches('.cutimg')) continue;  // a cut-out's box is mostly transparent: judge it by eye
    out.push({kind: photo ? 'photo' : inset ? 'map' : 'text', cls: el.className.replace('at ', ''), txt: el.innerText.replace(/\s+/g, ' ').slice(0, 40),
              x0: r.left, y0: r.top, x1: r.right, y1: r.bottom, fw, fh});
  }
  for (const el of document.querySelectorAll('.rib')) {  // tapes are rotated: report the band's centre line and angle
    const r = el.getBoundingClientRect(), clip = el.parentElement.getBoundingClientRect();
    const a = parseFloat((el.style.transform.match(/rotate\((-?[\d.]+)deg/) || [0, 0])[1]) * Math.PI / 180;
    out.push({kind: 'tape', cx: (r.left + r.right) / 2, cy: (r.top + r.bottom) / 2, a, hh: el.offsetHeight / 2, x0: clip.left, x1: clip.right, fw, fh, txt: ''});
  }
  return out;
}"""

def check(page, path):
    page.goto("file:///" + os.path.abspath(path).replace("\\", "/")); page.wait_for_timeout(600)
    els = page.evaluate(JS); bad = []
    tapes = [e for e in els if e["kind"] == "tape"]; els = [e for e in els if e["kind"] != "tape"]
    for e in els:
        fw = e["fw"]; f0, f1 = int(e["x0"] // fw), int((e["x1"] - .5) // fw)
        name = f'{e["kind"]} "{e["txt"]}" (slide {f0 + 1})'
        if e["kind"] == "photo" and "cutimg" not in e["cls"] and f0 != f1: bad.append(f"{name} crosses a seam")
        if e["kind"] == "text":
            if f0 != f1: bad.append(f"{name} is cut by the seam")
            elif e["x0"] - f0 * fw < 10 or (f0 + 1) * fw - e["x1"] < 10: bad.append(f"{name} is within 10 px of the slide edge")
        if e["fh"] > 600 and e["kind"] != "map" and (e["y0"] < 96 or e["y1"] > 640):  # Story: Instagram's bars cover the top ~96 and bottom ~128 px
            bad.append(f"{name} sits under Instagram's Story bars (y {e['y0']:.0f}-{e['y1']:.0f})")
    import math
    for e in els:
        if e["kind"] != "text": continue
        for t in tapes:
            if not (t["x0"] <= (e["x0"] + e["x1"]) / 2 < t["x1"]): continue
            pts = [(x, y) for x in (e["x0"], (e["x0"] + e["x1"]) / 2, e["x1"]) for y in (e["y0"], e["y1"])]
            if any(abs(-(x - t["cx"]) * math.sin(t["a"]) + (y - t["cy"]) * math.cos(t["a"])) < t["hh"] + 2 for x, y in pts):
                bad.append(f'text "{e["txt"]}" runs under the sport tape (slide {int(t["x0"] // t["fw"]) + 1})')
    for i, a in enumerate(els):
        for b in els[i + 1:]:
            if a["kind"] != "text" and b["kind"] != "text": continue
            ox = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"]); oy = min(a["y1"], b["y1"]) - max(a["y0"], b["y0"])
            if ox > 4 and oy > 4: bad.append(f'{a["kind"]} "{a["txt"]}" overlaps {b["kind"]} "{b["txt"]}" (slide {int(max(a["x0"], b["x0"]) // a["fw"]) + 1})')
    return bad

if __name__ == "__main__":
    a = sys.argv[1:]; fmt = a[a.index("--format") + 1] if "--format" in a else "carousel"
    a = [x for x in a if x not in ("--format", fmt)]
    proj, styles = a[0], a[1:] or ["ridge", "coast", "topo"]
    found = 0
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 4000, "height": 800})
        for s in styles:
            path = os.path.join(proj, "out", f"{s}_{fmt}", "set.html")
            if not os.path.exists(path): continue
            issues = check(pg, path); found += len(issues)
            print(f"{s}: {'OK' if not issues else str(len(issues)) + ' issue(s)'}")
            for i in issues: print("  -", i)
        b.close()
    sys.stdout.flush(); os._exit(1 if found else 0)  # shortcut: skip interpreter teardown, which crashes after Playwright on Windows

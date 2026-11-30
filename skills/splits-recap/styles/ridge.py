"""Style A · Ridge night: dark editorial, serif numbers. The route rides a mountain skyline.
Backdrop: data/backdrops/skyline.json (scripts/terrain.py skyline ...) or a stand-in range."""
import re
from core import *

PLAN = """style: ridge (dark editorial)
hook: giant headline across slides 1-2 (total distance | unit word)
move: the route rides the ridge
levers: specificity, curiosity gap (seam 1|2), isolation (one orange line), goal-gradient (route start -> end), peak-end"""

CSS = """
:root{--bg0:oklch(0.17 0.025 255);--ink:oklch(0.96 0.012 80);--ink2:oklch(0.78 0.02 250);--route:oklch(0.70 0.19 45);
--num:Fraunces;--sans:Outfit;--numw:560;--track:rgb(255 255 255 / .09);--bar:var(--ink);--ghost:rgb(255 255 255 / .5);
--phbg:oklch(0.30 0.03 250);--phline:rgb(255 255 255 / .07);--phedge:rgb(255 255 255 / .22);--phink:oklch(0.9 0.015 80);
--ribbg:oklch(0.95 0.012 80);--ribink:oklch(0.20 0.03 255);--ribfont:600 17px Outfit;--statfont:560 26px/1 Fraunces;--case:oklch(0.12 0.02 252)}
.frame{background:var(--bg0)}
.gb .gd,.lead,.note,.pr .p,.peak,.stats div,.stats b{text-shadow:0 1px 10px oklch(0.14 0.03 255 / .9),0 0 2px oklch(0.14 0.03 255 / .8)}
.pr .row{padding:7px 0}
.big{font-family:Fraunces;font-weight:560;line-height:.9;color:var(--ink);letter-spacing:-.035em;font-variation-settings:"opsz" 144,"SOFT" 30;white-space:nowrap}
.big i{font-style:italic;font-weight:420}
.eb{font:500 15px Outfit;color:var(--ink2)}
.h{font-family:Fraunces;font-weight:520;font-size:42px;line-height:1.02;color:var(--ink);letter-spacing:-.02em;font-variation-settings:"opsz" 72}
.h em{font-style:italic;font-weight:420;color:var(--route)}
.lead{font:400 18px/1.4 Outfit;color:var(--ink2)}.lead b{color:var(--ink);font-weight:600}
.peak{width:120px;text-align:center;font:italic 400 12px Fraunces;color:var(--ink2);opacity:.85}
.hl div{font:400 16px/1.3 Outfit;color:var(--ink2);padding:10px 0}.hl b{display:block;font:560 38px/1 Fraunces;color:var(--ink)}
.types div{font:400 13px/1.3 Outfit;color:var(--ink2);padding:6px 0}.types b{display:block;font:500 21px/1.1 Fraunces;color:var(--ink);margin-bottom:2px}
"""

def mountains(c, keys, seed, hmin=18, hmax=70):
    rnd = random.Random(seed); base = dict(profile(c, keys, 0, seed, step=4)); peaks, x = [], -60
    while x < c.W + 60: peaks.append((x, rnd.uniform(hmin, hmax), rnd.uniform(40, 110))); x += rnd.uniform(45, 120)
    return [(x, base[x] - max(ph * max(0.0, 1 - abs(x - cc) / w) ** 1.25 for cc, ph, w in peaks)) for x in range(-20, c.W + 21, 4)]

def fit(word, width, size): return min(size, int(width / (len(word) * .5)))

def build(c):
    R, U = c.R, c.U; T, P = R["totals"]["cur"], R["totals"]["prev"]
    rj, labels, pano, cards = c.backdrop("ridge"), [], pano_image(c, "ridge"), []
    if rj and pano:  # the night render from basemap.py: its own crest lines, in CSS px
        m = len(rj["near"]) - 1; at_x = lambda arr, x: arr[min(max(int(x), 0), m)]
        near = [(x, at_x(rj["near"], x)) for x in range(-20, c.W + 21, 4)]; far = [(x, at_x(rj["far"], x)) for x in range(-20, c.W + 21, 4)]
        for name, px in rj.get("peaks", []):
            top = min(at_x(rj["far"], px + d) for d in range(-40, 41, 4))
            labels.append(f'<div class="at peak" style="--f:1;--x:{px - 60:.0f}px;--y:{top - 26:.0f}px">{name}</div>')
    else:
        sky = c.data("backdrops/skyline.json")
        if sky:  # real skyline, always fitted into the band y 375-500
            lo, hi, m = min(sky["near"]), max(sky["far"]), len(sky["far"]); k = 125 / (hi - lo)
            lay = lambda arr: [(x, 500 - (arr[round((x + 20) / (c.W + 40) * (m - 1))] - lo) * k) for x in range(-20, c.W + 21, 4)]
            far, near = lay(sky["far"]), lay(sky["near"]); fd = dict(far)
            for name, az in sky.get("peaks", []):
                px = (az - sky["az"][0]) / (sky["az"][1] - sky["az"][0]) * (c.W + 40) - 20
                if 40 < px < c.W - 40:
                    top = min(fd[int(px) // 4 * 4 + d] for d in range(-40, 41, 4))
                    labels.append(f'<div class="at peak" style="--f:1;--x:{px - 60:.0f}px;--y:{top - 26:.0f}px">{name}</div>')
        else:
            keys = [430, 432, 400, 446, 410, 446, 446, 400, 420]
            near, far = mountains(c, keys, 7), mountains(c, [k - 60 for k in keys], 19, 30, 95)
        pano = pano or f'''<svg class="pano" viewBox="0 0 {c.W} {c.FH}" width="{c.W}" height="{c.FH}">
    <defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="oklch(0.15 0.025 258)"/><stop offset=".7" stop-color="oklch(0.26 0.045 248)"/><stop offset="1" stop-color="oklch(0.34 0.05 240)"/></linearGradient></defs>
    <rect width="{c.W}" height="{c.FH}" fill="url(#sky)"/>
    <path d="M{" L".join(f"{x},{y:.1f}" for x, y in far)} L{c.W + 20},{c.FH} L-20,{c.FH} Z" fill="oklch(0.29 0.045 246)"/>
    <path d="M{" L".join(f"{x},{y:.1f}" for x, y in near)} L{c.W + 20},{c.FH} L-20,{c.FH} Z" fill="oklch(0.12 0.02 252)"/></svg>'''
    nd = dict(near)  # the route traverses the foothill faces, below their crest, so the skyline above stays clear
    drop = 34 if rj and pano else -4
    crest = [(x, sum(nd.get(min(max(x + d, -20), c.W + 20) // 4 * 4, nd[x]) for d in range(-48, 49, 4)) / 25 + drop) for x in range(-20, c.W + 21, 12)]
    b = [pano, route(c, crest, "a", [(c.X(2, 250), c.X(2, 420))])]
    # 1-2 hook
    num, unit = n(T["dist"]), U["dist_word"] + "."
    b.append(at(c, 1, 32, 34, f"Splits · {R['year']} vs {R['prev']}" + (f" · to {R['through']}" if R.get('through') else ""), "eb"))
    b.append(at(c, 1, 26, 92, num, "big", f"font-size:{fit(num, 400, 146)}px"))
    b.append(at(c, 1, 32, 334, "Jan 1", "note"))
    b.append(at(c, 2, 14, 92, f"<i>{unit}</i>", "big", f"font-size:{fit(unit, 400, 146)}px"))
    b.append(at(c, 2, 22, 250, f"<b>{pct(T['dist'], P['dist'])}</b> on {R['prev']}<br>({n(P['dist'])} {U['dist_word']})", "lead"))
    b.append(photo(c, "hook", 2, 250, 176, 170, 280, "cutout", "You, full body, side-on, mid-stride. Plain sky behind. The line runs behind you, then over your feet."))
    # 3 totals
    b.append(at(c, 3, 32, 40, "More of <em>everything</em>" if T["h"] > P["h"] and T["elev"] > P["elev"] else "The <em>whole</em> year", "h"))
    b.append(ghost(c, 3, 32, 92, 368, "Hours moving", T["h"], P["h"], " hrs", big=42))
    b.append(ghost(c, 3, 32, 212, 368, "Elevation climbed", T["elev"], P["elev"], f" {U['elev']}", big=42))
    # 4-7 sports, efforts or highlights
    for i, (kind, s) in enumerate(sequence(c)):
        f = 4 + i
        if kind == "sport":
            d = tell(c, c.sp[s]); slot = f"s{R['top'].index(s) + 1}"
            b.append(at(c, f, 32, 40, f"{d['num']} {d['unit']}<br><em>{d['tail']}</em>", "h"))
            b.append(ghost(c, f, 32, 150, 190, d["label"], d["cur"], d["prev"], d["u"], big=0))
            b.append(card(c, f, 32, 246, 190, d["card"]))
            cards.append((c.X(f, 0) + 32, 0, c.X(f, 0) + 222, 0))
            b.append(photo(c, slot, f, 240, 136, 168, 236, "frame", guide(s)))
            b.append(ribbon(c, f, 384, -2 if i % 2 == 0 else 2, d["name"]))
        elif kind == "efforts":
            a1, a2, a3 = effort_title(c)
            b.append(at(c, f, 32, 40, f"{a1} <em>{a2}</em><br>{a3}", "h"))
            b.append(at(c, f, 32, 128, effort_rows(c), "pr", "width:368px"))
        else:
            b.append(at(c, f, 32, 40, "Year <em>highs</em>", "h"))
            b.append(at(c, f, 32, 104, "".join(f"<div><b>{h['big']}</b>{h['small']}</div>" for h in R["highlights"][:3]), "hl"))
    # 8 streak + heatmap
    wa, wk = T["weeks_active"], T["weeks"]
    b.append(at(c, 8, 32, 40, "Didn’t miss<br><em>a week</em>" if wa >= wk else f"{wa} weeks<br><em>on the move</em>", "h"))
    streak = f"<br>Streak: <b>{R['streak_weeks']} weeks</b>." if (R.get("streak_weeks") or 0) > wk else ""
    b.append(at(c, 8, 32, 150, f"<b>{wa} of {wk}</b> weeks<br>active. {n(T['kudos'])} kudos<br>({n(P['kudos'])} in {R['prev']}).{streak}", "lead"))
    b.append(at(c, 8, 226, 60, heatmap(c, 190, 230, "oklch(0.96 0.012 80)", .2)))
    b.append(at(c, 8, 232, 296, f"Every {R['year']} route around home", "note"))
    # 9 the race: this year's total against last year's
    (h1, h2), lead = race_words(c)
    b.append(at(c, c.N - 1, 32, 40, f"{h1}<br><em>{h2}</em>", "h"))
    b.append(at(c, c.N - 1, 32, 140, race_chart(c, 368, 160, "oklch(0.96 0.012 80)", "rgb(255 255 255 / .45)", "var(--route)", "Outfit")))
    b.append(at(c, c.N - 1, 32, 316, lead, "lead", "width:368px;font-size:15px"))
    # 10 closer
    if R["closer"] == "share" or not R.get("goal"):
        b.append(at(c, c.N, 32, 40, "Your year<br>is <em>a route</em> too", "h"))
        b.append(at(c, c.N, 32, 150, f"Make yours with the free template.<br><b>{R['ask']}</b>", "lead", "width:180px"))
    else:
        b.append(at(c, c.N, 32, 40, f"Next:<br><em>{R['year'] + 1}</em>", "h"))
        b.append(at(c, c.N, 32, 150, f"<b>{R['goal'][:110]}</b>", "lead", "width:360px"))
    b.append(photo(c, "end", c.N, 236, 134, 168, 224, "frame", "Your finish line of the year: a race, a summit, the last day."))
    b.append(at(c, c.N, 360, 366, R.get("through") or "Dec 31", "note"))
    b.append(at(c, c.N, 32, 236, types_block(c), "types", "width:190px"))
    clear = lambda l: not any(x0 - 130 < float(re.search(r"--x:(-?[\d.]+)px", l)[1]) < x1 + 10 for x0, y0, x1, y1 in c.rects + cards)
    b += [l for l in labels if clear(l)]  # peak names only where no photo or stat card sits
    return page(c, "Ridge night", PLAN, CSS, "".join(b))

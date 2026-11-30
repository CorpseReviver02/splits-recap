"""Style C · Topo: a light survey map. The hook is the athlete's own heatmap; every number sits on the map."""
from core import *

PLAN = """style: topo (light map)
hook: a question, answered by the heatmap across slides 1-2
move: every number sits on the map
levers: curiosity gap (slide 1), mental simulation (your own streets), specificity, peak-end"""

CSS = """
:root{--paper:oklch(0.965 0.014 115);--ink:oklch(0.24 0.025 250);--ink2:oklch(0.45 0.03 250);--route:oklch(0.66 0.20 42);
--contour:oklch(0.60 0.07 62);--case:#fff;--bg0:#fff;--num:Jost;--numw:500;--sans:Jost;
--track:oklch(0.24 0.025 250 / .08);--bar:var(--ink);--ghost:oklch(0.24 0.025 250 / .5);
--phbg:oklch(0.92 0.02 115);--phline:oklch(0.24 0.025 250 / .06);--phedge:oklch(0.24 0.025 250 / .25);--phink:var(--ink);
--ribbg:var(--ink);--ribink:var(--paper);--ribfont:500 17px Jost;--statfont:500 28px/1 Jost}
.frame{background:var(--paper)}
.q{font:500 60px/1 Jost;color:var(--ink);letter-spacing:-.02em}.q i{font-style:italic;font-weight:400;color:var(--route)}
.ans{font:500 112px/.9 Jost;color:var(--ink);letter-spacing:-.03em;white-space:nowrap}
.h{font:500 40px/1.02 Jost;color:var(--ink);letter-spacing:-.015em}.h i{font-weight:400;color:var(--route)}
.lead{font:400 18px/1.4 Jost;color:var(--ink2)}.lead b{color:var(--ink);font-weight:600}
.lab{font:italic 400 14px Jost;color:var(--ink2)}
.lead,.lab,.gb .gd,.gb .gl,.pr .p,.pr .k,.firsts div,.note,.stats div{text-shadow:0 0 2px var(--paper),0 0 6px var(--paper),0 0 10px var(--paper)}
.q,.ans,.h,.gb .gn,.pr .v,.firsts b,.stats b{text-shadow:0 0 3px var(--paper),0 0 12px var(--paper)}
.inset{background:oklch(0.975 0.01 115 / .92);box-shadow:0 0 0 1px oklch(0.24 0.025 250 / .25),0 8px 20px -10px oklch(0.24 0.025 250 / .4);border-radius:6px;overflow:hidden}
.inset .cap{position:absolute;left:8px;bottom:6px;font:italic 400 11px Jost;color:var(--ink2)}
.trails{position:absolute;left:0;top:0;z-index:1;pointer-events:none}
.firsts div{font:400 16px/1.3 Jost;color:var(--ink2);padding:12px 0}.firsts b{display:block;font:500 40px/1 Jost;color:var(--ink)}
.types div{font:400 13px/1.3 Jost;color:var(--ink2);padding:6px 0}.types b{display:block;font:500 22px/1.1 Jost;color:var(--ink)}
"""

def build(c):
    R, U = c.R, c.U; T, P = R["totals"]["cur"], R["totals"]["prev"]
    rnd = random.Random(11); rings = []
    for cx, cy, r0, k in [(c.X(3, 300), 560, 60, 9), (c.X(5, 120), 60, 40, 8), (c.X(6, 330), 500, 50, 8), (c.X(8, 140), 40, 70, 7), (c.X(9, 300), 480, 40, 8), (c.X(4, 260), 300, 30, 4)]:
        ph = rnd.uniform(0, 6)
        for i in range(k):
            r = r0 + i * 22
            pts = [(cx + r * (1 + .13 * math.sin(3 * a + ph) + .06 * math.sin(5 * a + i * .3)) * math.cos(a),
                    cy + r * .78 * (1 + .13 * math.sin(3 * a + ph) + .06 * math.sin(4 * a)) * math.sin(a)) for a in [j * math.pi / 40 for j in range(81)]]
            rings.append(f'<path d="{smooth(pts)}" stroke-width="{1.4 if i % 4 == 0 else .7}"/>')
    pano = pano_image(c, "topo_map") or f'''<svg class="pano" viewBox="0 0 {c.W} {c.FH}" width="{c.W}" height="{c.FH}"><rect width="{c.W}" height="{c.FH}" fill="var(--paper)"/>
<g fill="none" stroke="var(--contour)" stroke-opacity=".5">{"".join(rings)}</g></svg>'''
    tm, trails = c.backdrop("topo_map"), ""
    if tm and "topo_map" in pano:  # every route of the year on the real map, one path each so repeats darken
        d = "".join(f'<path d="{p}"/>' for p in map_paths(Proj.load(tm["proj"]), [decode(a["poly"]) for a in (c.data("heat.json") or [])], 1.2))
        trails = (f'<svg class="trails" viewBox="0 0 {c.W} {c.FH}" width="{c.W}" height="{c.FH}"><g fill="none" stroke="oklch(0.24 0.025 250)" '
                  f'stroke-opacity=".16" stroke-width="1.2" stroke-linejoin="round" stroke-linecap="round">{d}</g></svg>')
    b = [pano, trails, route(c, profile(c, [k + c.oy for k in [488, 500, 490, 470, 500, 478, 500, 488, 470]], 9, 5), "c", [])]
    # 1-2 hook
    b.append(at(c, 1, 284, 20, heatmap(c, 280, 190, "oklch(0.24 0.025 250)", .2)))
    b.append(at(c, 1, 32, 40, f"How far<br>did {R['year']}<br><i>go?</i>", "q"))
    b.append(at(c, 1, 32, 260, f"Every route I logged<br>around home in {R['year']}", "lab"))
    num = n(T["dist"])
    b.append(at(c, 2, 32, 250, num, "ans", f"font-size:{min(140, int(360 / (len(num) * .55)))}px"))
    b.append(at(c, 2, 36, 410, f"{U['dist_word']}. <b>{pct(T['dist'], P['dist'])}</b> on {R['prev']} ({n(P['dist'])})", "lead", "font-size:20px;width:360px"))
    # 3 legend
    b.append(at(c, 3, 32, 40, "And the <i>rest</i>", "h"))
    b.append(ghost(c, 3, 32, 100, 368, "Hours moving", T["h"], P["h"], " hrs", big=38))
    b.append(ghost(c, 3, 32, 226, 368, "Climbed", T["elev"], P["elev"], f" {U['elev']}", big=38))
    b.append(ghost(c, 3, 32, 352, 368, "Active days", T["days"], P["days"], "", big=38))
    for i, (kind, s) in enumerate(sequence(c)):
        f = 4 + i
        if kind == "sport":
            d = tell(c, c.sp[s]); slot = f"s{R['top'].index(s) + 1}"
            hd = f"{d['num']} {d['unit']} {d['past']}"
            b.append(at(c, f, 32, 40, f"{d['num']} {d['unit']} <i>{d['past']}</i>", "h", f"width:380px;white-space:nowrap;font-size:{min(40, int(376 / (len(hd) * .5)))}px"))
            b.append(ghost(c, f, 32, 120, 196, d["label"], d["cur"], d["prev"], d["u"], big=0))
            b.append(card(c, f, 32, 212, 196, d["card"]))
            b.append(photo(c, slot, f, 244, 96, 168, 224, "frame", guide(s)))
            b.append(ribbon(c, f, 362, -4 if i % 2 == 0 else 4, d["name"]))
        elif kind == "efforts":
            a1, a2, a3 = effort_title(c)
            b.append(at(c, f, 32, 40, f"{a1} <i>{a2}</i> {a3}", "h", "width:368px"))
            b.append(at(c, f, 32, 150, effort_rows(c), "pr", "width:368px"))
        else:
            b.append(at(c, f, 32, 40, "Year highs", "h"))
            b.append(at(c, f, 32, 96, "".join(f"<div><b>{h['big']}</b>{h['small']}</div>" for h in R["highlights"][:3]), "firsts"))
    # 8 highs (4 max) incl. the added sports
    extra = [dict(big=f"{a['n']}", small=f"{added_word(a)}, none in {R['prev']}") for a in R["added"][:1]]
    sp = [a for a in R["added"] if not a["name"].endswith(" day")]
    if extra and R["added"][0]["n"] < 3 and len(sp) >= 2:  # one-off tries read better as a count than as "1 pickleball"
        extra = [dict(big=f"{len(sp)} new sports", small=", ".join(a["name"].lower() for a in sp[:4]))]
    b.append(at(c, 8, 32, 40, "Year highs", "h"))
    b.append(at(c, 8, 32, 96, "".join(f"<div><b>{h['big']}</b>{h['small']}</div>" for h in (R["highlights"] + extra)[:4]), "firsts"))
    # 9 the race
    (h1, h2), lead = race_words(c)
    b.append(at(c, c.N - 1, 32, 40, f"{h1} <i>{h2}</i>", "h", "white-space:nowrap"))
    b.append(at(c, c.N - 1, 32, 120, race_chart(c, 368, 200, "var(--ink)", "oklch(0.24 0.025 250 / .45)", "var(--route)", "Jost")))
    b.append(at(c, c.N - 1, 32, 340, lead, "lead", "width:368px;font-size:16px"))
    # 10 closer
    if R["closer"] == "share" or not R.get("goal"):
        b.append(at(c, c.N, 32, 40, "Make <i>your</i><br>map", "q", "font-size:56px"))
        b.append(at(c, c.N, 32, 170, f"Free template, your own Strava.<br><b>{R['ask']}</b>", "lead", "width:190px"))
        b.append(photo(c, "end", c.N, 236, 176, 176, 234, "frame", "Your finish line of the year: a race, a summit, the last day."))
    else:
        b.append(at(c, c.N, 32, 40, f"Next: <i>{R['year'] + 1}</i>", "q", "font-size:56px"))
        b.append(at(c, c.N, 32, 120, f"<b>{R['goal'][:110]}</b>", "lead", "width:368px"))
    b.append(at(c, c.N, 32, 250, types_block(c), "types", "width:190px"))
    return page(c, "Topo", PLAN, CSS, "".join(b))

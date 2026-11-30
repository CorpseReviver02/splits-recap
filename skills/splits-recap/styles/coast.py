"""Style B · Coast loud: a road map of the coast the athlete trained on, condensed navy caps, race tape.
Backdrop: data/backdrops/coast_map.json (scripts/basemap.py coast ...): real water, sand and shaded hills; the athlete's own
routes there are drawn as the roads. Without it, a stand-in sea and sand curve."""
from core import *

PLAN = """style: coast (saturated sport)
hook: the week strip crossing slides 1-2
move: the shoreline is the route
levers: streak (1-2), isolation (tape only on sport names), specificity, goal-gradient (week strip), peak-end"""

CSS = """
:root{--sea:oklch(0.50 0.165 245);--sand:oklch(0.93 0.045 88);--navy:oklch(0.25 0.08 252);--tape:oklch(0.90 0.17 100);
--ink:oklch(0.27 0.075 255);--ink2:oklch(0.38 0.06 252);--route:oklch(0.70 0.19 45);--case:#fff;--bg0:#fff;--num:Oswald;--numw:700;--sans:Rubik;
--track:oklch(0.27 0.075 255 / .13);--bar:var(--ink);--ghost:oklch(0.27 0.075 255 / .6);--halo:oklch(0.97 0.01 230 / .85);
--phbg:oklch(0.86 0.06 88);--phline:rgb(30 40 80 / .08);--phedge:rgb(30 40 80 / .25);--phink:var(--navy);
--ribbg:var(--tape);--ribink:var(--navy);--ribfont:700 20px Oswald;--statfont:700 30px/1 Oswald}
.frame{background:var(--sea)}
.mega{font:700 128px/0.86 Oswald;color:var(--ink);text-transform:uppercase}
.h{font:700 54px/0.92 Oswald;color:var(--ink);text-transform:uppercase}
.lead{font:400 18px/1.4 Rubik;color:var(--ink2)}.lead b{color:var(--ink);font-weight:600}.lead.dark{color:var(--navy)}
.lead,.gb .gd,.gb .gl,.pr .p,.pr .k,.new div,.hl div,.note,.stats div{text-shadow:0 0 2px var(--halo),0 0 6px var(--halo)}
.place{font:500 12px/1.1 Rubik;color:oklch(0.45 0.02 250);text-shadow:0 0 2px #fff,0 0 4px #fff;white-space:nowrap;transform:translate(-50%,-50%);z-index:1}
.place.town{font-size:13px;color:oklch(0.35 0.02 250)}.place.park{color:oklch(0.42 0.09 150)}
.place.water{font-style:italic;color:oklch(0.45 0.08 240);text-shadow:none}
.mega,.h,.gb .gn,.pr .v,.new b,.hl b,.stats b{-webkit-text-stroke:7px oklch(0.97 0.012 230 / .9);paint-order:stroke fill}
.roads{position:absolute;left:0;top:0;z-index:1;pointer-events:none}
.wk{display:grid;grid-template-columns:repeat(26,22px);gap:6px}
.wk i{display:block;height:22px;border-radius:5px;background:var(--tape);box-shadow:inset 0 0 0 1px oklch(0.27 0.075 255 / .25)}.wk i.off{background:oklch(0.27 0.075 255 / .15)}
.new{display:grid;grid-template-columns:1fr 1fr;gap:14px 18px}
.new div{font:400 15px Rubik;color:var(--ink2)}.new b{display:block;font:700 34px/1 Oswald;color:var(--ink)}
.pr.tight .row{padding:5px 0}.pr.tight .v{font-size:32px}
.hl div{font:400 15px/1.3 Rubik;color:var(--ink2);padding:8px 0}.hl b{display:block;font:700 40px/1 Oswald;color:var(--ink)}
.types div{font:400 13px/1.3 Rubik;color:var(--ink2);padding:5px 0}.types b{display:block;font:700 22px/1.05 Oswald;color:var(--ink);text-transform:uppercase}
"""

def build(c):
    R, U = c.R, c.U; T, P = R["totals"]["cur"], R["totals"]["prev"]
    cm, extra, labels = c.backdrop("coast_map"), [], []
    pano = pano_image(c, "coast_map")
    if cm and pano:  # real map: the route follows the open-sea shore, the athlete's routes there are the roads
        sh = cm["shore"]; m = len(sh) - 1; MP = Proj.load(cm["proj"])
        xs = list(range(-20, c.W + 21, 4)); ys = [sh[min(max(x, 0), m)] for x in xs]
        good = [i for i, y in enumerate(ys) if 24 < y < c.FH - 8]  # columns with no land in view (a harbour) carry no shore
        ys = [ys[min(good, key=lambda g: abs(g - i))] for i in range(len(ys))]
        med = [sorted(ys[max(0, i - 15):i + 16])[len(ys[max(0, i - 15):i + 16]) // 2] for i in range(len(ys))]  # drop piers and inlets
        coast = [(x, sum(med[max(0, i - 8):i + 9]) / len(med[max(0, i - 8):i + 9]) + 22) for i, x in enumerate(xs)]
        la0, la1, lo0, lo1 = cm["box"]
        acts = [decode(a["poly"]) for a in (c.data("activities.json") or []) if a.get("poly")]
        roads = map_paths(MP, [r for r in acts if la1 - .05 < r[0][0] < la0 + .05 and lo0 < r[0][1] < lo1 + .1], 1.5)
        d = "".join(f'<path d="{p}"/>' for p in roads)
        extra.append(f'<svg class="roads" viewBox="0 0 {c.W} {c.FH}" width="{c.W}" height="{c.FH}"><g fill="none" stroke-linecap="round" stroke-linejoin="round">'
                     f'<g stroke="oklch(0.74 0.012 250)" stroke-width="5.5">{d}</g><g stroke="#fff" stroke-width="3.5">{d}</g></g></svg>')
        for name, la, lo, kind in (c.data("config.json") or {}).get("places", []):
            x, y = MP.xy(la, lo)
            if 30 < x < c.W - 30 and 12 < y < c.FH * .42 and int(x) % c.FW > 50 and int(x) % c.FW < c.FW - 50:  # labels stay in the upper band, clear of the type
                labels.append((x, y, f'<div class="at place {kind}" style="--f:1;--x:{x:.0f}px;--y:{y:.0f}px">{name}</div>'))
    else:
        keys = [150, 170, 110, 250, 140, 236, 200, 280, 200]
        cj = c.data("backdrops/coast.json")
        if cj:  # real shoreline detail over the layout's broad curve, spikes (harbour mouths) filtered
            lon = cj["lon"]; m = len(lon)
            sm = [sum(lon[max(0, i - 25):i + 26]) / len(lon[max(0, i - 25):i + 26]) for i in range(m)]
            med = [sorted(lon[max(0, i - 4):i + 5])[len(lon[max(0, i - 4):i + 5]) // 2] for i in range(m)]
            pxdeg = 90.8 * c.W / 20.6 * .5
            det = lambda x: max(-40, min(40, (sm[i := round((x + 20) / (c.W + 40) * (m - 1))] - med[i]) * pxdeg * .5))
            coast = [(x, y + det(x)) for x, y in profile(c, keys, 0, 3, step=4)]
        else:
            coast = profile(c, keys, 12, 3)
        pano = pano_image(c) or f'''<svg class="pano" viewBox="0 0 {c.W} {c.FH}" width="{c.W}" height="{c.FH}"><rect width="{c.W}" height="{c.FH}" fill="var(--sea)"/>
    <path d="{smooth([(x, y - 16) for x, y in coast])} L{c.W + 20},-20 L-20,-20 Z" fill="oklch(0.80 0.08 205)" opacity=".5"/>
    <path d="{smooth([(x, y - 30) for x, y in coast])} L{c.W + 20},-20 L-20,-20 Z" fill="var(--sand)"/></svg>'''
        coast = [(x, y - 22) for x, y in coast]
    b = [pano] + extra + [route(c, coast, "b", [] if cm and pano else [(c.X(2, 230), c.X(2, 420))])]
    shore = lambda f: max(y for x, y in coast if c.X(f, 0) <= x <= c.X(f, c.FW))  # lowest shoreline point on slide f
    # 1-2 hook: one square per week, crossing the seam
    wa, wk = T["weeks_active"], T["weeks"]
    b.append(at(c, 1, 30, 196, "".join("<i></i>" if i < wa else '<i class="off"></i>' for i in range(wk)), "wk", "width:800px"))
    b.append(at(c, 1, 30, 270, f"{wa}<br>weeks.", "mega"))
    b.append(at(c, 2, 30, 300, "Not one<br>missed." if wa >= wk else f"Out of<br>{wk}.", "h"))
    b.append(at(c, 2, 30, 420, f"Every week of {R['year']} had at least one activity. <b>{n(T['activities'])} in all.</b>" if wa >= wk
                else f"<b>{n(T['activities'])} activities</b> in {R['year']}.", "lead", "width:205px"))
    b.append(photo(c, "hook", 2, 244, c.FH - c.oy - 290, 176, 290, "cutout",  # stands on the slide's bottom edge in every format
                    "You on the sand, full body. Line runs behind, then over your feet."))
    # 3 totals on the sea
    b.append(ghost(c, 3, 32, 120, 368, U["dist_word"].capitalize(), T["dist"], P["dist"], f" {U['dist']}", big=50))
    b.append(ghost(c, 3, 32, 252, 368, "Hours", T["h"], P["h"], " hrs", big=50))
    b.append(ghost(c, 3, 32, 384, 368, "Climbed", T["elev"], P["elev"], f" {U['elev']}", big=50))
    for i, (kind, s) in enumerate(sequence(c)):
        f = 4 + i
        if kind == "sport":
            d = tell(c, c.sp[s]); slot = f"s{R['top'].index(s) + 1}"
            b.append(photo(c, slot, f, 236, 16, 176, 234, "frame", guide(s)))
            b.append(ribbon(c, f, 244, 5 if i % 2 == 0 else -3, d["name"]))
            lines = [d["num"], f"{d['unit']} {d['past']}"] if len(f"{d['unit']} {d['past']}") <= 14 else [f"{d['num']} {d['unit']}", d["past"]]
            b.append(at(c, f, 32, 304, "<br>".join(lines), "h", f"font-size:{min(54, int(368 / (max(map(len, lines)) * .48)))}px"))
            b.append(at(c, f, 32, 422, (f"<b>{pct(d['cur'], d['prev'])}</b> vs {R['prev']} ({n(d['prev'])}{d['u']})" if d['prev'] >= d['cur'] * .1 else f"<b>Up from {n(d['prev'])}{d['u']}</b> in {R['prev']}") + (f" · {d['label']}" if c.sp[s]["metric"] != "n" else ""), "lead", "font-size:16px;width:368px"))
            b.append(card(c, f, 32, 460, 368, d["card"], cols=4))
        elif kind == "efforts":
            a1, a2, a3 = effort_title(c)
            top = 104
            b.append(at(c, f, 32, top, f"{a1} {a2} {a3}", "h", "font-size:32px;white-space:nowrap"))
            b.append(at(c, f, 32, top + 40, effort_rows(c), "pr tight", "width:368px"))
        else:
            b.append(at(c, f, 32, 150, "Year highs", "h"))
            b.append(at(c, f, 32, 216, "".join(f"<div><b>{h['big']}</b>{h['small']}</div>" for h in R["highlights"][:3]), "hl"))
    # 8 added + heat
    b.append(photo(c, "added", 8, 250, 16, 160, 160, "frame", "Something new this year: first open-water swim, first race."))
    if R["added"]:
        b.append(at(c, 8, 32, 300, f"Added in {R['year']}", "h", "font-size:40px"))
        b.append(at(c, 8, 32, 356, "".join(f"<div><b>{a['n']}</b>{added_word(a)}</div>" for a in R["added"][:4]), "new", "width:330px"))
        b.append(at(c, 8, 32, 500, f"None of these in {R['prev']}.", "lead", "font-size:14px"))
    else:
        b.append(at(c, 8, 32, 300, "Year highs", "h", "font-size:40px"))
        b.append(at(c, 8, 32, 356, "".join(f"<div><b>{h['big']}</b>{h['small']}</div>" for h in R["highlights"][:2]), "hl"))
    b.append(photo(c, "end", c.N, 250, 16, 160, 160, "frame", "Your finish line of the year: a race, a summit, the last day."))
    b.append(at(c, c.N, 32, 24, types_block(c), "types", "width:205px"))
    lbl = (c.data("config.json") or {}).get("coast_label")
    if lbl and cm and pano: b.append(at(c, 1, 30, 20, f"Map: {lbl}", "note", "font-size:13px;color:var(--ink)"))
    # 9 the race
    (h1, h2), lead = race_words(c)
    b.append(at(c, c.N - 1, 32, 236, f"{h1}<br>{h2}.", "h", "font-size:50px"))
    b.append(at(c, c.N - 1, 32, 350, race_chart(c, 368, 120, "var(--ink)", "oklch(0.27 0.075 255 / .5)", "var(--route)", "Rubik")))
    b.append(at(c, c.N - 1, 32, 486, lead, "lead", "width:368px;font-size:14px"))
    # 10 closer
    if R["closer"] == "share" or not R.get("goal"):
        b.append(at(c, c.N, 32, 236, "Your<br>turn.", "mega"))
        b.append(at(c, c.N, 32, 506, f"Free template. <b>{R['ask']}</b>", "lead"))
    else:
        b.append(at(c, c.N, 32, 214, f"Next:<br>{R['year'] + 1}.", "mega", "font-size:100px"))
        b.append(at(c, c.N, 32, 448, f"<b>{R['goal'][:90]}</b>", "lead", "width:368px"))
    b += [h for x, y, h in labels if not any(x0 - 70 < x < x1 + 70 and y0 - 12 < y < y1 + 12 for x0, y0, x1, y1 in c.rects)]  # no label under a photo
    return page(c, "Coast loud", PLAN, CSS, "".join(b))

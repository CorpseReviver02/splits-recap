"""Shared slide engine for every style: geometry, the one route line, ghost bars, sport tape, photo slots, heatmap.
A strip is N frames side by side in strip coordinates, rendered once and sliced (render.py)."""
import datetime as dt, json, math, os, random
from pathlib import Path

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_URL = Path(SKILL, "assets", "fonts").as_uri()  # percent-encoded: paths with spaces break url()
SLIDES = 10  # hook 1-2, totals 3, sports and bests 4-7, extras 8, the race 9, closer 10
FORMATS = {"carousel": (432, 540), "story": (432, 768)}  # CSS px; x2.5 = 1080x1350 (4:5) and 1080x1920 (9:16)

class Ctx:
    """Everything a style needs: the recap numbers, the project folder and the frame geometry."""
    def __init__(self, proj, fmt="carousel", n=SLIDES):
        self.proj, self.fmt, self.N = proj, fmt, n
        self.FW, self.FH = FORMATS[fmt]
        self.oy = 0 if fmt == "carousel" else 104  # Story: Instagram's top bar and reply bar cover ~104 px top and ~132 px bottom, so the carousel layout moves into the middle
        self.W = self.FW * n
        self.R = json.load(open(os.path.join(proj, "data", "recap.json"), encoding="utf-8"))
        self.U = self.R["units"]
        p = os.path.join(proj, "photos.json")
        self.photos = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
        self.sp = {s["name"]: s for s in self.R["sports"]}
        self.style = ""  # set by make.py
        self.slots = {}
        self.rects = []  # strip-px boxes of every photo, so labels can stay clear of them  # slot id -> [w, h, kind] in CSS px, written to slots.json for crops.py
    def X(self, f, x): return (f - 1) * self.FW + x
    def sy(self, y): return y * self.FH / 540  # scale a carousel y onto this format's height
    def data(self, name):
        p = os.path.join(self.proj, "data", name)
        return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None
    def backdrop(self, name): return self.data(f"backdrops/{name}{'' if self.fmt == 'carousel' else '_' + self.fmt}.json")
    def media(self, rel): return Path(os.path.abspath(os.path.join(self.proj, rel))).as_uri()

# ---- numbers and words ----
def n(v): return f"{round(v):,}"
def pct(a, b): d = round((a - b) / b * 100); return f"+{d}%" if d >= 0 else f"−{abs(d)}%"
def t(s):
    s = int(s); h, m, s = s // 3600, s % 3600 // 60, s % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

def tell(c, s):
    """The headline pieces for one sport: number, unit word, and the numbers for its ghost bar."""
    U = c.U
    if s["metric"] == "dist":
        num, unit, cur, prev, u = n(s["dist"]), U["dist_word"], s["dist"], s["prev"]["dist"], f" {U['dist']}"
        label = f"{int(s['n'])} {s['noun']}"
    elif s["metric"] == "h":
        num, unit, cur, prev, u = n(s["h"]), "hours", s["h"], s["prev"]["h"], " hrs"
        label = f"{int(s['n'])} {s['noun']}"
    else:
        num, unit, cur, prev, u = n(s["n"]), s["noun"], s["n"], s["prev"]["n"], f" {s['noun']}"
        label = f"{s['noun'].capitalize()} in {c.R['year']}"
    return dict(num=num, unit=unit, cur=cur, prev=prev, u=u, label=label, tail=s["tail"], past=s["past"], name=s["name"],
                card=s.get("card", []))

def card(c, f, x, y, w, items, cols=2):
    """The sport's numbers the headline doesn't show (aggregate.sport_card): value large, what it is small."""
    cells = "".join(f"<div><b>{i['v']}</b>{i['k']}</div>" for i in items)
    return at(c, f, x, y, cells, "stats", f"width:{w}px;grid-template-columns:repeat({cols},1fr)")

def race_chart(c, w, h, ink, ghost, dot, font):
    """This year's running distance total against last year's, Jan 1 to Dec 31, with the day it passed last year's total."""
    r = c.R["race"]; cur, prev = r["cum_cur"], r["cum_prev"]; top = max(cur[-1], prev[-1], 1)
    X = lambda i, n: 6 + i / (n - 1) * (w - 70); Y = lambda v: 8 + (1 - v / top) * (h - 34)
    line = lambda arr: "M" + " L".join(f"{X(i, len(arr)):.1f},{Y(v):.1f}" for i, v in list(enumerate(arr))[::3] + [(len(arr) - 1, arr[-1])])
    mon = "".join(f'<text x="{X(dt.date(c.R["year"], m, 1).timetuple().tm_yday - 1, len(cur)):.0f}" y="{h - 4}">{"JFMAMJJASOND"[m - 1]}</text>' for m in range(1, 13) if dt.date(c.R["year"], m, 1).timetuple().tm_yday <= len(cur))
    u = c.U["dist"]; mark = ""
    if r.get("passed"):
        i = r["passed"]["day"]; mark = (f'<line x1="{X(i, len(cur)):.1f}" y1="{Y(prev[-1]):.1f}" x2="{w - 64}" y2="{Y(prev[-1]):.1f}" stroke="{ghost}" stroke-width="1"/>'
                                         f'<circle cx="{X(i, len(cur)):.1f}" cy="{Y(cur[i]):.1f}" r="6" fill="{dot}"/>')
    return (f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" style="overflow:visible;font:500 11px {font};fill:{ghost}">'
            f'<path d="{line(prev)}" fill="none" stroke="{ghost}" stroke-width="2"/><path d="{line(cur)}" fill="none" stroke="{ink}" stroke-width="3.5" stroke-linejoin="round"/>{mark}'
            f'<text x="{w - 58}" y="{Y(cur[-1]) + 4:.0f}" style="font:600 15px {font};fill:{ink}">{n(cur[-1])} {u}</text>'
            f'<text x="{w - 58}" y="{Y(prev[-1]) + 16:.0f}" style="font:500 13px {font}">{c.R["prev"]}: {n(prev[-1])}</text>{mon}</svg>')

def race_words(c):
    """(headline bits, lead) for the race slide: when this year passed last year's whole total, or how close it came."""
    r = c.R["race"]; R = c.R
    if r.get("passed"):
        d = dt.date.fromisoformat(r["passed"]["date"]); left = len(r["cum_cur"]) - 1 - r["passed"]["day"]
        whole = f"{R['prev']} through {R['through']}" if R.get("through") else f"{R['prev']}’s whole year"
        return (f"Past {R['prev']}", f"by {d:%b} {d.day}"), f"{whole}: {n(r['cum_prev'][-1])} {c.U['dist_word']}. {R['year']} passed it on {d:%B} {d.day}, with {left} days {'to spare' if R.get('through') else 'to go'}."
    p = round(r["cum_cur"][-1] / max(r["cum_prev"][-1], 1) * 100)
    return (f"{p}% of {R['prev']}", "and counting"), f"{n(r['cum_cur'][-1])} of {R['prev']}’s {n(r['cum_prev'][-1])} {c.U['dist_word']}" + (f" through {R['through']}." if R.get("through") else ".")

def types_block(c, k=2):
    """The athlete-type labels with the number behind each."""
    return "".join(f'<div><b>{t["label"]}</b>{t["evidence"]}</div>' for t in (c.R.get("types") or [])[:k])

def added_word(a):
    """What to call a new sport's count: "swims", "golf rounds" (rounds alone could be disc golf), "kayaking"."""
    if a["n"] == 1 and a["noun"] in ("sessions", "days"): return a["name"].lower()
    if a["noun"] in ("rounds", "sessions", "games"): return f"{a['name'].lower()} {a['noun']}"
    return a["noun"]

GUIDE = {"Run": "Your best run or race photo of the year.", "Bike": "You on the bike, side-on. Trainer shots work too.",
         "Lift": "Mid-lift, bar in frame.", "Swim": "In the water, or on the pool deck.", "Hike": "On the trail, the view behind you.",
         "Walk": "Out walking, wide shot.", "Ski": "On snow, mid-turn.", "Yoga": "Mid-pose, side-on.", "Row": "On the water or the erg."}
def guide(name): return GUIDE.get(name, f"You doing {name.lower()}, mid-action.")

# ---- geometry ----
def smooth(pts):
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d

def profile(c, keys, wobble, seed, step=12):
    """y(x) through one key height per frame centre, with optional terrain-like wobble."""
    rnd = random.Random(seed); ph = [rnd.uniform(0, 6.28) for _ in range(3)]
    keys = (list(keys) * 2)[:c.N]  # one key per slide, whatever the slide count
    xs = [0] + [c.X(i + 1, c.FW / 2) for i in range(c.N)] + [c.W]
    ys = [keys[0]] + list(keys) + [keys[-1]]
    out = []
    for x in range(-20, c.W + 21, step):
        xc = min(max(x, 0), c.W)
        j = min(max(i for i in range(len(xs)) if xs[i] <= xc), len(xs) - 2)
        u = (xc - xs[j]) / (xs[j + 1] - xs[j]); u = u * u * (3 - 2 * u)
        y = ys[j] + (ys[j + 1] - ys[j]) * u
        y += wobble * (math.sin(x / 37 + ph[0]) * .5 + math.sin(x / 13 + ph[1]) * .3 + math.sin(x / 5.3 + ph[2]) * .2)
        out.append((x, y))
    return out

def decode(s):
    i = lat = lng = 0; out = []
    while i < len(s):
        for k in (0, 1):
            r = sh = 0
            while True:
                b = ord(s[i]) - 63; i += 1; r |= (b & 31) << sh; sh += 5
                if b < 32: break
            dv = ~(r >> 1) if r & 1 else r >> 1
            if k == 0: lat += dv
            else: lng += dv
        out.append((lat / 1e5, lng / 1e5))
    return out

class Proj:
    """A rotated map laid over the strip: centre lat/lon, the compass bearing of the strip's +x, metres per CSS px.
    Strip +y (down) is bearing + 90. Shared by basemap.py (the raster) and the styles (routes, labels)."""
    def __init__(self, lat, lon, bearing, mpp, W, H):
        self.lat, self.lon, self.b, self.mpp, self.W, self.H = lat, lon, bearing, mpp, W, H
        self.kx = 111320 * math.cos(math.radians(lat))
    def xy(self, lat, lon):
        e, nn = (lon - self.lon) * self.kx, (lat - self.lat) * 111320
        b = math.radians(self.b)
        return (self.W / 2 + (e * math.sin(b) + nn * math.cos(b)) / self.mpp, self.H / 2 + (e * math.cos(b) - nn * math.sin(b)) / self.mpp)
    @classmethod
    def load(cls, d): return cls(d["lat"], d["lon"], d["bearing"], d["mpp"], d["W"], d["H"])

def map_paths(P, routes, simplify=1.0):
    """Polylines (lists of lat/lon) -> SVG path data in strip px, skipping points closer than `simplify` px."""
    out = []
    for r in routes:
        pts, last = [], None
        for la, lo in r:
            x, y = P.xy(la, lo)
            if last is None or abs(x - last[0]) + abs(y - last[1]) >= simplify: pts.append((x, y)); last = (x, y)
        if len(pts) > 1 and any(-50 < x < P.W + 50 and -50 < y < P.H + 50 for x, y in pts):
            out.append("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts))
    return out

def heatmap(c, w, h, stroke, alpha, width=1.6, fit=.5, sport=None):
    """Every route of the year around home, one path per route so repeats build up. Home = median start.
    The box fits `fit` of all routes whole; longer routes run off the edge."""
    routes = [decode(a["poly"]) for a in (c.data("heat.json") or []) if sport is None or a.get("family") == sport]
    routes = [r for r in routes if len(r) > 1]
    if not routes: return ""
    st = sorted(r[0] for r in routes)
    home = (sorted(p[0] for p in st)[len(st) // 2], sorted(p[1] for p in st)[len(st) // 2])
    kx = math.cos(math.radians(home[0]))
    dist = lambda p: math.hypot(p[0] - home[0], (p[1] - home[1]) * kx)
    routes = [r for r in routes if dist(r[0]) < .25]
    if sport:  # one sport: zoom on the place it happens most (the course, the loop), not the middle of all of them
        home = max((r[0] for r in routes), key=lambda p: sum(dist2 < .012 ** 2 for dist2 in ((q[0][0] - p[0]) ** 2 + ((q[0][1] - p[1]) * kx) ** 2 for q in routes)))
        routes = [r for r in routes if dist(r[0]) < .02]
    rad = sorted(max(dist(p) for p in r) for r in routes)
    rad = rad[int(fit * (len(rad) - 1))] * 1.15
    s = min(w, h) / (2 * rad)
    paths = "".join('<path d="M' + " L".join(f"{w / 2 + (p[1] - home[1]) * kx * s:.1f},{h / 2 - (p[0] - home[0]) * s:.1f}" for p in r) + '"/>' for r in routes)
    return (f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" class="heat" style="overflow:hidden"><g fill="none" stroke="{stroke}" '
            f'stroke-opacity="{alpha}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round">{paths}</g></svg>')

# ---- components ----
def at(c, f, x, y, html, cls="", style=""):
    return f'<div class="at {cls}" style="--f:{f};--x:{x}px;--y:{y + c.oy:.0f}px;{style}">{html}</div>'

def ghost(c, f, x, y, w, label, cur, prev, unit="", big=56, fmt=n):
    """This year's number large; last year as a faint outlined bar behind this year's bar."""
    top = max(cur, prev, 1e-9); a, b = cur / top * 100, prev / top * 100
    if prev < cur * .1:  # a % off a near-zero year is noise: say it plainly
        d = (f'<b class="up">Up from {fmt(prev)}{unit}</b> in {c.R["prev"]}' if prev >= .5 else f'<b class="up">New this year</b>'); b = max(b, 1.5)
    else:
        d = f'<b>{pct(cur, prev)}</b> vs {c.R["prev"]} · {fmt(prev)}{unit}'
    num = f'<div class="gn" style="font-size:{big}px">{fmt(cur)}<small>{unit}</small></div>' if big else '<div style="height:10px"></div>'  # big=0: headline already shows the number
    return at(c, f, x, y, f'''<div class="gl">{label}</div>{num}
<div class="gt"><i class="g24" style="width:{b:.1f}%"></i><i class="g25" style="width:{a:.1f}%"></i></div><div class="gd">{d}</div>''', "gb", f"width:{w}px")

def effort_rows(c):
    out = []
    for r in c.R["efforts"]:
        if r["unit"] == "seconds":
            v = t(r["cur"]); d = "" if r["prev"] is None else (f"−{t(r['prev'] - r['cur'])}" if r["cur"] <= r["prev"] else f"+{t(r['cur'] - r['prev'])}")
            p = "new this year" if r["prev"] is None else f"{c.R['prev']}: {t(r['prev'])}"
        else:
            v = f"{r['cur']} W"; d = "" if r["prev"] is None else pct(r["cur"], r["prev"])
            p = "new this year" if r["prev"] is None else f"{c.R['prev']}: {r['prev']} W"
        out.append(f'<div class="row"><span class="k">{r["label"]}</span><span class="v">{v}</span><span class="d">{d}</span><span class="p">{p}</span></div>')
    return "".join(out)

def effort_title(c):
    rs = c.R["efforts"]
    better = sum(1 for r in rs if r["prev"] is not None and ((r["cur"] < r["prev"]) if r["unit"] == "seconds" else (r["cur"] > r["prev"])))
    if c.R["effort_sport"] == "Run": return ("Faster at", "every", "distance") if better == len(rs) else ("New", "run", "bests")
    return ("Power,", "measured", "") if better < len(rs) else ("More", "power", "everywhere")

def photo(c, slot, f, x, y, w, h, kind, guide_text):
    """A photo slot. With a photo in photos.json it shows that photo at the user's chosen crop (focus %, zoom);
    without one it is a placeholder stating the slot's shape and the minimum size for a sharp crop."""
    shape = "cut" if kind == "cutout" else "win"
    c.slots[slot] = [w, h, kind, guide_text]; c.rects.append((c.X(f, x), y + c.oy, c.X(f, x + w), y + h + c.oy))
    ph = c.photos.get(f"{slot}@{c.style}") or c.photos.get(slot)  # "hook@coast" overrides "hook" for one style
    if ph and ph.get("file"):
        fx, fy = ph.get("focus", [50, 50]); z = ph.get("zoom", 1)
        cred = f'<span class="cred">{ph["credit"]}</span>' if ph.get("credit") else ""
        if kind == "cutout" and ph.get("cutout"):
            img = f'<img src="{c.media(ph["cutout"])}" style="position:absolute;left:0;bottom:0;width:100%;height:100%;object-fit:contain;object-position:{fx}% 100%">'
            return at(c, f, x, y, img + cred, "ph-real cutimg", f"width:{w}px;height:{h}px")
        img = (f'<img src="{c.media(ph["file"])}" style="width:100%;height:100%;object-fit:cover;object-position:{fx}% {fy}%;'
               f'transform:scale({z});transform-origin:{fx}% {fy}%">')
        return at(c, f, x, y, img + cred, "ph-real win", f"width:{w}px;height:{h}px")
    g = math.gcd(round(w), round(h)); rw, rh = round(w) // g, round(h) // g
    if rw > 9 or rh > 9:
        r = w / h; rw, rh = min(((a, b) for a in range(1, 10) for b in range(1, 10)), key=lambda ab: abs(ab[0] / ab[1] - r))
    spec = (f"Any shape, you ≥ {round(h * 5, -1):,.0f} px tall" if kind == "cutout"
            else f"{rw}:{rh} · min {round(w * 5, -1):,.0f}×{round(h * 5, -1):,.0f} px · any orientation, you pick the crop")
    tag = "Cut-out photo" if kind == "cutout" else "Photo"
    return at(c, f, x, y, f'<span class="ph-k">{tag} · {slot}</span><span class="ph-g">{guide_text}</span><span class="ph-s">{spec}</span>',
              f"ph {shape}", f"width:{w}px;height:{h}px")

ICONS = {  # 24px line icons, drawn for the tape (stroke follows the tape text)
    "Run": '<path d="M3 17h11.5c2.5 0 4.5.8 6.5 2v1H3z"/><path d="M5 17l1.5-7 4 1 1.5 3.5 3 1.2"/><path d="M8 12.5l2 .5M8.6 14.6l2 .4"/>',
    "Bike": '<circle cx="6" cy="16" r="3.5"/><circle cx="18" cy="16" r="3.5"/><path d="M6 16l4-7h5l3 7M10 9 8.5 6H7M15 9l-2.5 7H6"/>',
    "Swim": '<circle cx="16" cy="6" r="2"/><path d="M3 12l5-3 4 3 3-2M2 17c2 0 2 1.5 4 1.5S8 17 10 17s2 1.5 4 1.5 2-1.5 4-1.5 2 1.5 4 1.5"/>',
    "Lift": '<path d="M6 7v10M18 7v10M3 10v4M21 10v4M6 12h12"/>',
    "Walk": '<circle cx="13" cy="4.5" r="2"/><path d="M11 21l2-6-2.5-2.5 1-5 3.5 3 3 1M10.5 7.5 7 10l-1 3M13 15l3 6"/>',
    "Hike": '<path d="M3 20l6-10 4 6 3-4 5 8z"/>',
    "Disc golf": '<ellipse cx="12" cy="12" rx="9" ry="4"/><path d="M3 12c0 2.2 4 4 9 4s9-1.8 9-4"/>',
}
ICONS["Golf"] = '<path d="M7 21V3l9 4-9 4"/><path d="M4 21h8"/>'

def icon(name):
    p = ICONS.get(name, '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l3 2M10 2h4"/>')  # unknown sport: a stopwatch
    return f'<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{p}</svg>'

def ribbon(c, f, y, angle, name):
    """Race tape across a photo: the sport's icon and name, repeated like printed course tape."""
    unit = f'<b>{icon(name)}{name.upper()}</b>'
    return (f'<div class="ribclip" style="left:{c.X(f, 0)}px"><div class="rib" style="top:{y - 21 + c.oy:.0f}px;transform:rotate({angle}deg)">'
            f'<span>{unit * 8}</span></div></div>')

def route(c, pts, cls, fronts):
    """The one route line through every seam, drawn behind the photos and again in front inside `fronts` (strip-x ranges)."""
    d = smooth(pts)
    clips = "".join(f'<rect x="{a}" y="0" width="{b - a}" height="{c.FH}"/>' for a, b in fronts)
    st, en = pts[2], pts[-3]
    return f'''<svg class="route back" viewBox="0 0 {c.W} {c.FH}" width="{c.W}" height="{c.FH}"><path class="case" d="{d}"/><path class="line" d="{d}"/>
<circle class="dot" cx="{st[0]}" cy="{st[1]:.1f}" r="9"/><circle class="dot end" cx="{en[0]}" cy="{en[1]:.1f}" r="9"/></svg>
<svg class="route front" viewBox="0 0 {c.W} {c.FH}" width="{c.W}" height="{c.FH}"><defs><clipPath id="fr-{cls}">{clips}</clipPath></defs>
<g clip-path="url(#fr-{cls})"><path class="case" d="{d}"/><path class="line" d="{d}"/></g></svg>'''

def pano_image(c, rendered=None):
    """The backdrop image across the whole strip: the user's own panorama (config backdrop {"image": "media/pano.jpg"}),
    else the one basemap.py rendered for this style (data/backdrops/<rendered>.json), else "" (the style draws a stand-in)."""
    cfg = c.data("config.json") or {}
    img = (cfg.get("backdrop") or {}).get("image") if isinstance(cfg.get("backdrop"), dict) else None
    if img: return f'<img class="pano" src="{c.media(img)}" style="width:{c.W}px;height:{c.FH}px;object-fit:cover">'
    j = c.backdrop(rendered) if rendered else None
    if j and os.path.exists(os.path.join(c.proj, "data", j["image"])):
        return f'<img class="pano" src="{c.media(os.path.join("data", j["image"]))}" style="width:{c.W}px;height:{c.FH}px">'
    return ""

def sequence(c):
    """Slides 4-7: the top three sports, with the best-efforts slide right after the sport it belongs to.
    No best efforts (no run/ride with data) -> highlights take that place."""
    top = c.R["top"][:3]
    seq = []
    for s in top:
        seq.append(("sport", s))
        if s == c.R["effort_sport"]: seq.append(("efforts", s))
    if not c.R["effort_sport"]: seq.insert(1, ("highlights", None))
    while len(seq) < 4: seq.append(("highlights", None))
    return seq[:4]

FONTS = "".join(f"@font-face{{font-family:{fam};src:url('{FONT_URL}/{fn}');font-weight:100 900{';font-style:italic' if 'Italic' in fn else ''}}}"
                for fam, fn in [("Fraunces", "Fraunces.ttf"), ("Outfit", "Outfit.ttf"), ("Oswald", "Oswald.ttf"), ("Rubik", "Rubik.ttf"),
                                ("Jost", "Jost.ttf"), ("Jost", "Jost-Italic.ttf")])
COMMON = """
html,body{margin:0;background:#000;-webkit-font-smoothing:antialiased}
.strip{position:relative;display:flex;width:max-content;height:var(--fh);overflow:hidden;isolation:isolate}
.frame{position:relative;width:var(--fw);height:var(--fh);flex:none}
.at{position:absolute;left:calc((var(--f,1) - 1)*var(--fw) + var(--x,0px));top:var(--y,0px);z-index:6}
.pano,.route{position:absolute;left:0;top:0;pointer-events:none}
.pano{z-index:0}.route.back{z-index:2}.ph,.ph-real{z-index:3}.route.front{z-index:4}
.route path{fill:none;stroke-linecap:round;stroke-linejoin:round}
.route .line{stroke:var(--route);stroke-width:8}.route .case{stroke:var(--case,transparent);stroke-width:14}
.route .dot{fill:var(--route);stroke:var(--case,transparent);stroke-width:4}.route .dot.end{fill:var(--bg0,#fff);stroke:var(--route);stroke-width:5}
.gb .gl{font:500 15px/1.2 var(--sans);color:var(--ink2)}
.gb .gn{font-family:var(--num);font-weight:var(--numw,600);line-height:1;color:var(--ink);margin:4px 0 10px;font-variant-numeric:tabular-nums lining-nums;letter-spacing:-.01em}
.gb .gn small{font:500 18px var(--sans);margin-left:6px;color:var(--ink2);letter-spacing:0}
.gb .gt{position:relative;height:10px;border-radius:5px;background:var(--track)}
.gb .gt i{position:absolute;left:0;top:0;bottom:0;border-radius:5px}.gb .g25{background:var(--bar)}
.gb .g24{box-shadow:inset 0 0 0 1.5px var(--ghost);top:-4px;bottom:-4px;border-radius:7px;z-index:1}
.gb .gd{font:400 15px/1.3 var(--sans);color:var(--ink2);margin-top:9px;font-variant-numeric:tabular-nums}.gb .gd b{font-weight:600;color:var(--ink)}
.ph{display:flex;flex-direction:column;justify-content:flex-end;gap:4px;padding:14px;box-sizing:border-box;
  background:var(--phbg) repeating-linear-gradient(135deg,transparent 0 9px,var(--phline) 9px 10px);box-shadow:inset 0 0 0 1px var(--phedge)}
.ph.win,.ph-real.win{border-radius:18px;overflow:hidden}.ph.cut{border-radius:999px 999px 6px 6px}
.ph-real .cred{position:absolute;left:10px;bottom:8px;font:500 11px var(--sans);color:#fff;text-shadow:0 1px 3px rgb(0 0 0 / .6)}
.ph-k{font:600 13px var(--sans);color:var(--phink)}.ph-g{font:400 12px/1.35 var(--sans);color:var(--phink);opacity:.8}
.ph-s{font:600 11px/1.3 var(--sans);color:var(--phink);margin-top:2px}
.ribclip{position:absolute;top:0;width:var(--fw);height:var(--fh);overflow:hidden;z-index:5;pointer-events:none}
.rib{position:absolute;left:-40px;width:calc(var(--fw) + 80px);height:42px;overflow:hidden;display:flex;align-items:center;
  background:var(--ribbg);transform-origin:center;box-shadow:0 10px 24px -12px rgb(0 0 0 / .5)}
.rib span{white-space:nowrap;font:var(--ribfont);color:var(--ribink);letter-spacing:.06em;display:flex;flex-wrap:wrap;align-items:center;
  height:42px;overflow:hidden;margin-left:54px;width:calc(var(--fw) - 28px)}  /* only whole items show: one that doesn't fit wraps out of sight */
.rib b{height:42px}
.rib b{font-weight:inherit;display:inline-flex;align-items:center;gap:7px;margin-right:34px}
.stats{display:grid;gap:12px 18px}.stats div{font:400 14px/1.25 var(--sans);color:var(--ink2)}.stats b{display:block;font:var(--statfont);color:var(--ink);margin-bottom:3px;white-space:nowrap;font-variant-numeric:tabular-nums lining-nums}.rib i{font-style:normal;padding:0 10px;opacity:.6}
.rib .ico{width:1.15em;height:1.15em;flex:none}
.note{font:400 12px/1.35 var(--sans);color:var(--ink2)}
.pr .row{display:grid;grid-template-columns:110px 1fr auto;align-items:baseline;gap:12px;padding:10px 0}
.pr .k{font:500 15px var(--sans);color:var(--ink2)}
.pr .v{font-family:var(--num);font-weight:var(--numw,600);font-size:40px;line-height:1;color:var(--ink);font-variant-numeric:tabular-nums lining-nums}
.pr .d{font:600 15px var(--sans);color:var(--ink);font-variant-numeric:tabular-nums}.pr .p{grid-column:2/4;font:400 14px var(--sans);color:var(--ink2);margin-top:-2px}
.heat{display:block}
"""

def page(c, title, plan, css, body):
    frames = "".join(f'<section class="frame"></section>' for _ in range(c.N))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><!--
{plan}
--><title>{title}</title><style>{FONTS}:root{{--fw:{c.FW}px;--fh:{c.FH}px}}{COMMON}{css}</style></head>
<body><div class="strip">{frames}{body}</div></body></html>"""

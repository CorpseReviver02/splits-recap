"""Turn <project>/data/activities.json (+ profile, efforts, streak, sport_map, config) into <project>/data/recap.json.
Usage: python aggregate.py <project>
Exit code 3 = the athlete has vague activity types with no name yet: it prints what it knows about each one
(count, typical length, places, sample names) so Claude can ask the athlete once and write data/sport_map.json."""
from traits import traits, pick
import collections, datetime as dt, json, os, re, sys

MI, FT, KM = 1609.344, 0.3048, 1000.0
VAGUE = {"Workout"}  # Strava's catch-all; meaning differs per athlete (disc golf, tri transitions, gym...)
FAMILY = {**{k: "Bike" for k in ("Ride", "VirtualRide", "MountainBikeRide", "GravelRide", "EBikeRide", "EMountainBikeRide", "Velomobile", "Handcycle")},
          **{k: "Run" for k in ("Run", "TrailRun", "VirtualRun")}, **{k: "Lift" for k in ("WeightTraining", "Crossfit")},
          **{k: "Yoga" for k in ("Yoga", "Pilates")}, **{k: "Ski" for k in ("AlpineSki", "BackcountrySki", "NordicSki", "Snowboard")},
          **{k: "Row" for k in ("Rowing", "VirtualRow")}, "Walk": "Walk", "Hike": "Hike", "Swim": "Swim", "Golf": "Golf"}
VIRTUAL = {"VirtualRide", "VirtualRun", "VirtualRow"}
# How each family is told. metric: the slide's headline number. tail/past: phrasing per style (see styles/*.py).
TELL = {"Run": ("dist", "on foot", "ran", "runs"), "Bike": ("dist", "on two wheels", "ridden", "rides"),
        "Walk": ("dist", "on walks", "walked", "walks"), "Hike": ("dist", "on trails", "hiked", "hikes"),
        "Swim": ("dist", "in the water", "swum", "swims"), "Row": ("dist", "on the water", "rowed", "rows"),
        "Lift": ("h", "under the bar", "lifted", "sessions"), "Yoga": ("h", "on the mat", "on the mat", "sessions"),
        "Ski": ("h", "on snow", "skied", "days"), "Golf": ("n", "of golf", "played", "rounds")}
EFFORT_ORDER = {"Run": [("FastestMile", "Mile"), ("Fastest5k", "5K"), ("Fastest10k", "10K"), ("FastestHalfMarathon", "Half"), ("FastestMarathon", "Marathon")],
                "Bike": [("GreatestPower20min", "20 min power"), ("GreatestPower5min", "5 min power"), ("GreatestPower1hr", "1 hr power"),
                         ("GreatestPower1min", "1 min power"), ("GreatestPower5s", "5 s power")]}
EFFORT_SPORT = {"Run": "Run", "Ride": "Bike", "VirtualRide": "Bike", "MountainBikeRide": "Bike", "GravelRide": "Bike", "TrailRun": "Run"}

def jload(proj, name, default=None):
    p = os.path.join(proj, "data", name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default

def words(s): return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", s)

def classify(acts, smap):
    """Give every activity a family. Short vague sessions next to a swim/ride/run are triathlon transitions."""
    for a in acts:
        t0 = dt.datetime.fromisoformat(a["start"]); nm = a["name"].lower()
        if a["sport"] in VAGUE:
            near = any(b is not a and b["sport"] in ("Swim", "Ride", "VirtualRide", "Run") and b["start"][:10] == a["start"][:10]
                       and abs((dt.datetime.fromisoformat(b["start"]) - t0).total_seconds()) < 4 * 3600 for b in acts)
            if re.match(r"(t1|t2)\b", nm) or "transition" in nm or (a["moving"] < 20 * 60 and near):
                a["family"] = "Transition"; continue
            if a["moving"] < 3 * 60:
                a["family"] = "Fragment"; continue
        m = smap.get(a["sport"])
        a["family"] = (m["name"] if isinstance(m, dict) else m) if m else FAMILY.get(a["sport"], words(a["sport"]))

def vague_report(acts, smap):
    rows = []
    for t in sorted({a["sport"] for a in acts} & VAGUE - set(smap)):
        A = [a for a in acts if a["sport"] == t and a.get("family") not in ("Transition", "Fragment")]
        if not A: continue
        mins = sorted(a["moving"] / 60 for a in A)
        rows.append(dict(type=t, count=len(A), median_min=round(mins[len(mins) // 2]), with_gps=sum(a["dist"] > 300 for a in A),
                         places=collections.Counter(a["loc"] for a in A if a["loc"]).most_common(4),
                         names=collections.Counter(a["name"] for a in A).most_common(4)))
    return rows

def iso_weeks(y): return dt.date(y, 12, 28).isocalendar()[1]

def end_of(y, md): return dt.date(y, *map(int, md.split("-"))) if md else dt.date(y, 12, 31)

def year_stats(acts, y, U, md=None):
    A = [a for a in acts if a["start"][:4] == str(y)]
    fam = collections.defaultdict(lambda: dict(n=0, h=0.0, dist=0.0, elev=0.0))
    for a in A:
        if a["family"] in ("Transition", "Fragment"): continue
        f = fam[a["family"]]; f["n"] += 1; f["h"] += a["moving"] / 3600; f["dist"] += a["dist"] / U["kd"]; f["elev"] += a["elev"] / U["ke"]
    wk = {dt.date.fromisoformat(a["start"][:10]).isocalendar()[:2] for a in A}
    return A, dict(activities=len(A), days=len({a["start"][:10] for a in A}), h=sum(a["moving"] for a in A) / 3600,
                   dist=sum(a["dist"] for a in A) / U["kd"], elev=sum(a["elev"] for a in A) / U["ke"],
                   kudos=sum(a["kudos"] for a in A), weeks_active=sum(1 for w in wk if w[0] == y),
                   weeks=end_of(y, md).isocalendar()[1] if md else iso_weeks(y), span=end_of(y, md).timetuple().tm_yday), dict(fam)

def sport_card(acts, name, metric, U, lifts=None):
    """Four checkable numbers for a sport's slide that its headline and bar don't already show.
    Lift: the athlete's lift PRs when there are any (Strava exercise sets, or config "lifts"); never made up."""
    if not acts: return []
    days = len({a["start"][:10] for a in acts}); h = sum(a["moving"] for a in acts) / 3600
    def mins(m): return f"{round(m)} min"
    mon = collections.Counter(a["start"][5:7] for a in acts).most_common(1)[0][0]
    busiest = dict(v=f"{dt.date(2000, int(mon), 1):%b}", k="top month")
    if name == "Lift" and lifts:  # fewer than 4 PRs: fill with hours lifted, top month, longest session (days lifted repeats the session count above it)
        fill = [dict(v=f"{round(h)} hrs", k="lifted"), busiest, dict(v=mins(max(a["moving"] for a in acts) / 60), k="longest session")]
        return [dict(v=l["value"], k=l["lift"]) for l in lifts[:4]] + fill[:max(0, 4 - len(lifts))]
    elev = sum(a["elev"] for a in acts) / U["ke"]; dist = sum(a["dist"] for a in acts) / U["kd"]
    D = dict(v=f"{days}", k="days active"); T = dict(v=f"{round(h)} hrs", k="moving time")
    if metric == "dist":
        lo = max(a["dist"] for a in acts) / U["kd"]
        one = {"runs": "run", "rides": "ride", "swims": "swim", "walks": "walk", "hikes": "hike", "rows": "row"}
        L = dict(v=(f"{lo:.1f}" if lo < 100 else f"{round(lo)}") + f" {U['dist']}", k=f"longest {one.get(TELL.get(name, ('', '', '', 'session'))[3], 'session')}")
        third = dict(v=f"{round(elev):,}", k=f"{U['elev']} climbed") if elev >= 100 else busiest
        m = sum(a["dist"] for a in acts); s_ = sum(a["moving"] for a in acts)  # headline already counts the sessions, so pace replaces days active
        if not m or not s_: P = D  # no distance or time logged: fall back to days active
        elif name == "Bike": P = dict(v=f"{m / U['kd'] / (s_ / 3600):.1f}", k=f"{'mph' if U['dist'] == 'mi' else 'km/h'} average")
        else:
            per, lab = ((91.44, "100 yd") if U["dist"] == "mi" else (100, "100 m")) if name == "Swim" else (U["kd"], "mile" if U["dist"] == "mi" else "km")
            sec = round(s_ / (m / per)); P = dict(v=f"{sec // 60}:{sec % 60:02d}", k=f"per {lab}")  # unit in the label keeps the value as narrow as its neighbours
        return [P, T, third, L]
    if metric == "n":
        out = [T, D]
        if dist >= 1: out.append(dict(v=f"{round(dist):,}", k=f"{U['dist']} covered"))
        if elev >= 100: out.append(dict(v=f"{round(elev):,}", k=f"{U['elev']} climbed"))
        return (out + [busiest])[:4]
    return [D, dict(v=mins(h * 60 / len(acts)), k="per session"), dict(v=mins(max(a["moving"] for a in acts) / 60), k="longest session"), busiest]

def decode1(s):
    """First point of an encoded polyline (lat, lon)."""
    out, i = [], 0
    for _ in (0, 1):
        r = sh = 0
        while True:
            b = ord(s[i]) - 63; i += 1; r |= (b & 31) << sh; sh += 5
            if b < 32: break
        out.append((~(r >> 1) if r & 1 else r >> 1) / 1e5)
    return out

def race_data(acts, cur, prev, U, names, md=None):
    """The year as a race: cumulative distance per day (this year vs last) and cumulative hours per month for the top sports."""
    def cum(y):
        days = (end_of(y, md) - dt.date(y, 1, 1)).days + 1; per = [0.0] * days
        for a in acts:
            if a["start"][:4] == str(y):  # every activity, like the year totals
                per[(dt.date.fromisoformat(a["start"][:10]) - dt.date(y, 1, 1)).days] += a["dist"] / U["kd"]
        out, t = [], 0.0
        for v in per: t += v; out.append(round(t, 1))
        return out
    c, p = cum(cur), cum(prev)
    hit = next((i for i, v in enumerate(c) if v > p[-1]), None) if p[-1] > 0 else None
    months = {}
    for n in names:
        h = [0.0] * 12
        for a in acts:
            if a["start"][:4] == str(cur) and a["family"] == n: h[int(a["start"][5:7]) - 1] += a["moving"] / 3600
        t, cm = 0.0, []
        for v in h: t += v; cm.append(round(t, 1))
        months[n] = cm
    return dict(cum_cur=c, cum_prev=p, months=months,
                passed=None if hit is None else dict(day=hit, date=(dt.date(cur, 1, 1) + dt.timedelta(days=hit)).isoformat()))

def efforts_for(fam, raw, cur, prev):
    rows = []
    for key, label in EFFORT_ORDER.get(fam, []):
        v = {e["year"]: e for e in raw if EFFORT_SPORT.get(e["sport"]) == fam and e["best_effort_type"] == key}
        if cur in v:
            rows.append(dict(label=label, cur=v[cur]["value"], prev=v[prev]["value"] if prev in v else None,
                             unit=v[cur]["unit"], date=v[cur].get("date")))
    rows.sort(key=lambda r: r["prev"] is None)  # rows with a comparison first
    return rows[:3]

def main(proj):
    cfg = jload(proj, "config.json", {})
    prof = jload(proj, "profile.json", {})
    imperial = (cfg.get("units") or prof.get("measurement_preference", "Imperial")).lower().startswith("imp")
    U = dict(kd=MI, ke=FT, dist="mi", dist_word="miles", elev="ft") if imperial else dict(kd=KM, ke=1, dist="km", dist_word="kilometres", elev="m")
    acts = jload(proj, "activities.json")
    smap = jload(proj, "sport_map.json", {})
    classify(acts, smap)
    vr = vague_report(acts, smap)
    if vr:
        print(json.dumps(vr, indent=1)); print("ASK: name each type above (and the unit you count it in), save data/sport_map.json, rerun.")
        sys.exit(3)
    md = (cfg.get("through") or "")[5:10] or None  # "2026-11-29": year to date, both years cut at the same day
    if md: acts = [a for a in acts if a["start"][5:10] <= md]
    cur = int(cfg.get("year") or max(a["start"][:4] for a in acts)); prev = cur - 1
    A, tc, fc = year_stats(acts, cur, U, md)
    _, tp, fp = year_stats(acts, prev, U, md)
    lifts = jload(proj, "lifts.json") or cfg.get("lifts")  # [{"lift": "Deadlift", "value": "315 lb"}]: from Strava sets, else typed in
    sports = []
    for name, d in sorted(fc.items(), key=lambda kv: -kv[1]["h"]):
        custom = next((m for m in smap.values() if isinstance(m, dict) and m.get("name") == name), None)
        metric, tail, past, noun = TELL.get(name, ("n", f"of {name.lower()}", "played", custom.get("unit", "sessions")) if custom else ("h", f"of {name.lower()}", "logged", "sessions"))
        if custom: metric, noun = "n", custom.get("unit", noun)
        p = fp.get(name, dict(n=0, h=0, dist=0, elev=0))
        sports.append(dict(name=name, metric=metric, tail=tail, past=past, noun=noun, **{k: round(v, 1) for k, v in d.items()},
                           prev={k: round(v, 1) for k, v in p.items()}, card=sport_card([a for a in A if a["family"] == name], name, metric, U, lifts)))
    top = [s for s in sports if s["h"] >= 1][:3]
    raw = jload(proj, "efforts.json", {})
    raw = raw.get("efforts", raw) if isinstance(raw, dict) else raw
    eff_sport = next((s["name"] for s in top if efforts_for(s["name"], raw, cur, prev)), None)
    # highlights: each one true and checkable from the data
    hl = []
    early = [a for a in A if a["start"][11:13] >= "03"]
    if early:
        e = min(early, key=lambda a: a["start"][11:]); h, m = int(e["start"][11:13]), e["start"][14:16]
        hl.append(dict(key="earliest", big=f"{(h - 1) % 12 + 1}:{m} {'am' if h < 12 else 'pm'}", small=f"earliest start, {dt.date.fromisoformat(e['start'][:10]):%b} {int(e['start'][8:10])}"))
    c = max(A, key=lambda a: a["elev"])
    if c["elev"] > 0:
        hl.append(dict(key="climb", big=f"{round(c['elev'] / U['ke']):,} {U['elev']}", small=f"biggest climb{' (virtual)' if c['sport'] in VIRTUAL else ''}, {dt.date.fromisoformat(c['start'][:10]):%b} {int(c['start'][8:10])}"))
    days = collections.defaultdict(set)
    for a in A: days[a["start"][:10]].add(a["family"])
    multi = sorted(d for d, f in days.items() if "Transition" in f and {"Swim", "Bike", "Run"} <= f)
    if multi:
        d = dt.date.fromisoformat(multi[0]); hl.append(dict(key="multisport", big=f"{d:%b} {d.day}", small="swim, bike and run in one day" + (f" (+{len(multi) - 1} more)" if len(multi) > 1 else "")))
    temps = [a for a in A if a["temp_c"] is not None]
    if temps:
        cold = min(temps, key=lambda a: a["temp_c"]); t = cold["temp_c"] * 9 / 5 + 32 if imperial else cold["temp_c"]
        hl.append(dict(key="coldest", big=f"{round(t)}°{'F' if imperial else 'C'}", small=f"coldest start, {dt.date.fromisoformat(cold['start'][:10]):%b} {int(cold['start'][8:10])}"))
    added = [dict(name=s["name"], n=int(s["n"]), noun=s["noun"]) for s in sports if s["prev"]["n"] == 0 and s["n"] >= 1]
    if multi: added.append(dict(name="Swim-bike-run day", n=len(multi), noun="days"))
    added.sort(key=lambda a: -a["n"])
    streak = jload(proj, "streak.json", {})
    goal = cfg.get("goal") or (prof.get("current_focus") or {}).get("open_text")
    heat = [dict(sport=a["sport"], family=a.get("family", a["sport"]), poly=a["poly"]) for a in A if a["poly"] and a["sport"] not in VIRTUAL]
    json.dump(heat, open(os.path.join(proj, "data", "heat.json"), "w"))
    recap = dict(year=cur, prev=prev, name=prof.get("first_name"), units=U, closer=cfg.get("closer", "goal"), ask=cfg.get("ask", "Link in bio."), goal=goal,
                 totals=dict(cur={k: round(v, 1) for k, v in tc.items()}, prev={k: round(v, 1) for k, v in tp.items()}),
                 streak_weeks=streak.get("length"), sports=sports, top=[s["name"] for s in top],
                 effort_sport=eff_sport, efforts=efforts_for(eff_sport, raw, cur, prev) if eff_sport else [],
                 highlights=hl, added=added, heat_routes=len(heat),
                 types=pick(traits(dict(A=A, tc=tc, tp=tp, U=U, prev=prev, sports=sports, added=added, streak=streak.get("length"),
                                        efforts=efforts_for(eff_sport, raw, cur, prev) if eff_sport else [], multi_days=len(multi),
                                        places=len({(round(decode1(a["poly"])[0]), round(decode1(a["poly"])[1])) for a in A if a["poly"] and a["sport"] not in VIRTUAL}))), 3),  # ~100 km regions, virtual worlds excluded
                 race=race_data(acts, cur, prev, U, [x["name"] for x in sports if x["h"] >= 1][:6], md),
                 through=f"{end_of(cur, md):%b} {end_of(cur, md).day}" if md else None)
    json.dump(recap, open(os.path.join(proj, "data", "recap.json"), "w"), indent=1)
    print(f"{cur} vs {prev}: {tc['dist']:,.0f} vs {tp['dist']:,.0f} {U['dist']}; top {recap['top']}; efforts: {eff_sport}; "
          f"{len(hl)} highlights; added {[a['name'] for a in added]}; {len(heat)} routes for the heatmap")

if __name__ == "__main__":
    main(sys.argv[1])

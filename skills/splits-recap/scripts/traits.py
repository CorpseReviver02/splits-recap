"""Athlete-type labels: plain words, each one backed by a number from the athlete's own year.
A trait scores strength = measured / threshold (>= 1 qualifies); the label gets stronger wording at the second tier.
pick() returns the strongest traits from different groups, so two labels never say the same thing twice.
Rules for adding labels: describe what the data shows, two to four words, no animals, heroes or puns,
and every label must carry its evidence line."""
import datetime as dt, math, statistics

def _h(a): return int(a["start"][11:13])
def _wd(a): return dt.date.fromisoformat(a["start"][:10]).weekday()

def traits(x):
    """x: dict(A=this year's activities, tc/tp=totals, sports, streak, efforts, added, U, multi_days, home)."""
    A, tc, tp, U = x["A"], x["tc"], x["tp"], x["U"]
    N = max(len(A), 1); out = []
    def add(id, group, strength, tiers, evidence):
        if strength >= 1: out.append(dict(id=id, group=group, strength=round(strength, 2), label=tiers[1] if strength >= 1.8 and len(tiers) > 1 else tiers[0], evidence=evidence))
    sh = lambda f: sum(1 for a in A if f(a)) / N
    # when
    e = sh(lambda a: _h(a) < 7); add("early", "time", e / .25, ["Early starter", "Before-work athlete"], f"{round(e * 100)}% of starts before 7 am")
    l = sh(lambda a: _h(a) >= 19); add("late", "time", l / .25, ["After-work athlete", "Night sessions"], f"{round(l * 100)}% of starts after 7 pm")
    m = sh(lambda a: 11 <= _h(a) < 14); add("lunch", "time", m / .3, ["Lunch-break regular"], f"{round(m * 100)}% of starts between 11 and 2")
    w = sh(lambda a: _wd(a) >= 5)
    add("weekend", "days", w / .45, ["Weekend-heavy", "Weekend athlete"], f"{round(w * 100)}% of sessions on Saturday or Sunday")
    add("weekday", "days", (.18 / w) if w else 3, ["Weekday regular"], f"only {round(w * 100)}% of sessions on weekends")
    # consistency
    wa, wk = tc["weeks_active"], tc["weeks"]
    add("every_week", "steady", 2 if wa >= wk else (wa / wk) / .92, ["Rarely skips a week", "Every single week"], f"{wa} of {wk} weeks active")
    st = x.get("streak") or 0
    if st >= 104: add("streak", "steady", 2.5, [f"{st // 52} years without a missed week"], f"{st}-week streak")
    d, sp = tc["days"], tc.get("span", 365); add("days", "freq", d / (200 * sp / 365), ["Most days of the year", "Almost every day"], f"active {d} of {sp} days")
    per_wk = len(A) / max(wk, 1); add("freq", "freq", per_wk / 6, ["Almost daily", "Twice-a-day weeks"], f"{per_wk:.1f} sessions a week")
    # trend
    if tp["h"] > 0:
        g = tc["h"] / tp["h"] - 1; add("more", "trend", g / .3, ["Building year", "Breakout year"], f"{round(g * 100):+d}% hours on {x['prev']}")
    if tp["dist"] > 0:
        g = tc["dist"] / tp["dist"] - 1; add("miles", "trend", g / .25 * .95, ["More miles", "Distance year"], f"{round(g * 100):+d}% {U['dist_word']} on {x['prev']}")
    k = len(x["added"]); add("new", "new", k / 3, ["New-sport year", "Tried everything"], f"{k} sports new this year")
    # mix
    sp = x["sports"]; tot = sum(s["h"] for s in sp) or 1
    if sp:
        top = sp[0]; share = top["h"] / tot
        first = {"Lift": "Strength first", "Run": "Runner first", "Bike": "Rider first", "Swim": "Swimmer first", "Walk": "Walker first", "Hike": "Trail first"}
        if top["name"] in first: add("first", "mix", 1 + share, [first[top["name"]]], f"{top['name'].lower()} led with {round(top['h'])} hours")
        big = [s for s in sp if s["h"] / tot >= .1]
        add("mix", "mix", len(big) / 3, ["All-rounder", f"{len(big)}-sport year"], f"{len(big)} sports with 10%+ of the hours")
    n = {s["name"]: s["n"] for s in sp}
    tri = min(n.get("Swim", 0), n.get("Bike", 0), n.get("Run", 0))
    add("tri", "mix", tri / 6 + (.6 if x.get("multi_days") else 0), ["Triathlon-built", "Swim, bike, run"], f"{n.get('Swim', 0)} swims, {n.get('Bike', 0)} rides, {n.get('Run', 0)} runs")
    # terrain and sessions
    if tc["dist"] > 50:
        per = tc["elev"] / tc["dist"]; hill = 100 if U["elev"] == "ft" else 19
        add("climb", "terrain", per / hill, ["Hill seeker", "Climber"], f"{round(per)} {U['elev']} up per {U['dist'][:-1] if U['dist'].endswith('s') else U['dist']}")
    mins = [a["moving"] / 60 for a in A if a["moving"] > 0]
    if mins:
        med = statistics.median(mins)
        add("long", "session", med / 75, ["Long sessions", "Long days out"], f"half of sessions ran past {round(med)} min")
        if len(mins) >= 200: add("short", "session", 35 / med, ["Short and often"], f"median session {round(med)} min, {len(mins)} sessions")
    rides = [a for a in A if a["family"] == "Bike"]
    if len(rides) >= 20:
        v = sum(1 for a in rides if a["sport"] in ("VirtualRide",) or a.get("trainer")) / len(rides)
        add("indoor", "terrain", v / .6, ["Trainer-first rider"], f"{round(v * 100)}% of rides indoors")
    cold = sum(1 for a in A if a.get("temp_c") is not None and a["temp_c"] <= 0)
    add("cold", "weather", cold / 8, ["Cold-weather regular"], f"{cold} starts at or below freezing")
    if x.get("places") is not None:
        p = x["places"]; add("travel", "place", p / 6, ["On the road", "Trains anywhere"], f"sessions logged in {p} regions")
    if x.get("efforts"):
        r = x["efforts"]; up = sum(1 for e in r if e["prev"] is not None and ((e["cur"] < e["prev"]) if e["unit"] == "seconds" else (e["cur"] > e["prev"])))
        if up and up == sum(1 for e in r if e["prev"] is not None): add("faster", "speed", 1 + up / 3, ["Getting faster"], f"better at all {up} tracked bests")
    return sorted(out, key=lambda t: -t["strength"])

def pick(ts, k=2):
    seen, out = set(), []
    for t in ts:
        if t["group"] in seen: continue
        seen.add(t["group"]); out.append(t)
        if len(out) == k: break
    return out

if __name__ == "__main__":  # self-check on a made-up year
    A = [dict(start=f"2025-{1 + i % 12:02d}-{1 + i % 27:02d}T05:{i % 60:02d}:00", moving=3600, family="Run", sport="Run", temp_c=-2 if i < 10 else 10) for i in range(300)]
    tc = dict(h=300, dist=2000, elev=90000, days=280, weeks_active=52, weeks=52); tp = dict(h=150, dist=1500)
    ts = traits(dict(A=A, tc=tc, tp=tp, U=dict(dist="mi", dist_word="miles", elev="ft"), prev=2024, sports=[dict(name="Run", h=300, n=300)],
                     added=[], streak=60, efforts=[], multi_days=0, places=2))
    ids = [t["id"] for t in ts]
    assert {"early", "every_week", "more"} <= set(ids), ids
    assert all(t["evidence"] for t in ts) and len(pick(ts)) == 2 and len({t["group"] for t in pick(ts)}) == 2
    print("OK", [(t["label"], t["evidence"]) for t in pick(ts, 3)])

"""End-to-end check on a made-up athlete (metric, cycling-first, no vague types): ingest -> aggregate -> all 3 styles.
Run: python tests/test_pipeline.py   (renders with Chrome; ~1 min). Test data only; never post these frames."""
import json, math, os, random, shutil, subprocess, sys, datetime as dt

SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = os.path.join(SK, "tests", "_tmp_cyclist")

def enc(pts):
    out, plat, plng = [], 0, 0
    for lat, lng in pts:
        for v, p in ((round(lat * 1e5), plat), (round(lng * 1e5), plng)):
            d = v - p; d = ~(d << 1) if d < 0 else d << 1
            while d >= 0x20: out.append(chr((0x20 | (d & 0x1f)) + 63)); d >>= 5
            out.append(chr(d + 63))
        plat, plng = round(lat * 1e5), round(lng * 1e5)
    return "".join(out)

def fake_year(y, rnd, scale):
    acts, d = [], dt.datetime(y, 1, 1, 7)
    home = (45.50, -73.57)  # a city grid nobody's home is on record for: test only
    while d.year == y:
        kind = rnd.choices(["Ride", "VirtualRide", "Run", "Swim"], [5, 3, 2, 1 if y > 2024 else 0])[0]
        dist = {"Ride": 45000, "VirtualRide": 30000, "Run": 8000, "Swim": 1800}[kind] * rnd.uniform(.6, 1.6) * scale
        spd = {"Ride": 7.5, "VirtualRide": 8, "Run": 3, "Swim": .8}[kind]
        loop = [(home[0] + .03 * math.sin(a) * rnd.uniform(.5, 1.5), home[1] + .04 * math.cos(a)) for a in [i * 2 * math.pi / 20 for i in range(21)]]
        acts.append(dict(id=f"{y}{len(acts)}", name=f"Morning {kind}", sport_type=kind, start_local=d.isoformat(),
                         summary=dict(distance=dist, moving_time=int(dist / spd), elevation_gain=dist / 100 * rnd.random(), kudos_count=rnd.randint(0, 9)),
                         reduced_polyline=None if kind in ("VirtualRide", "Swim") else enc(loop)))
        d += dt.timedelta(days=rnd.choice([1, 2, 2, 3]))
    return acts

def run(*a): subprocess.run([sys.executable, *a], check=True)

if __name__ == "__main__":
    shutil.rmtree(TMP, ignore_errors=True); os.makedirs(os.path.join(TMP, "data", "pages"))
    rnd = random.Random(4)
    for y, sc in ((2024, .9), (2025, 1.1)):
        json.dump(dict(activities=fake_year(y, rnd, sc), value_units={"distance": "meters", "elevation_gain": "meters"}),
                  open(os.path.join(TMP, "data", "pages", f"{y}.json"), "w"))
    D = os.path.join(TMP, "data")
    json.dump({"first_name": "Test", "measurement_preference": "Metric", "current_focus": {"open_text": "First 200 km ride"}}, open(os.path.join(D, "profile.json"), "w"))
    json.dump({"length": 70}, open(os.path.join(D, "streak.json"), "w"))
    json.dump({"efforts": [dict(sport="Ride", best_effort_type=t, value=v, unit="watts", year=y) for t, v, y in
               [("GreatestPower20min", 260, 2025), ("GreatestPower20min", 245, 2024), ("GreatestPower5min", 310, 2025), ("GreatestPower1hr", 230, 2025), ("GreatestPower1hr", 236, 2024)]]},
              open(os.path.join(D, "efforts.json"), "w"))
    json.dump({"year": 2025, "closer": "goal"}, open(os.path.join(D, "config.json"), "w"))
    S = os.path.join(SK, "scripts"); sys.path.insert(0, S); from core import SLIDES
    run(os.path.join(S, "ingest.py"), TMP, os.path.join(D, "pages"))
    run(os.path.join(S, "aggregate.py"), TMP)
    R = json.load(open(os.path.join(D, "recap.json")))
    assert R["units"]["dist"] == "km", R["units"]
    assert R["top"][0] == "Bike" and R["effort_sport"] == "Bike", (R["top"], R["effort_sport"])
    assert any(a["name"] == "Swim" for a in R["added"]), R["added"]          # swims only in 2025
    assert [e["label"] for e in R["efforts"]][:1] == ["20 min power"], R["efforts"]
    run(os.path.join(S, "make.py"), TMP)
    for st in ("ridge", "coast", "topo"):
        o = os.path.join(TMP, "out", f"{st}_carousel")
        html = open(os.path.join(o, "set.html"), encoding="utf-8").read()
        assert "kilometres" in html or " km" in html, st
        assert "First 200 km ride" in html, f"{st}: goal closer missing"
        assert len(os.listdir(os.path.join(o, "frames"))) == SLIDES, st
        assert "Past 2024" in html or "% of 2024" in html, f"{st}: race slide missing"
        assert R["types"] and R["types"][0]["label"] in html, f"{st}: type labels missing"
        assert "Disc golf" not in html and "miles" not in html, f"{st}: leaked the author's data or units"
    # year to date: both years cut at Jun 30
    json.dump({"year": 2025, "closer": "goal", "through": "2025-06-30"}, open(os.path.join(D, "config.json"), "w"))
    run(os.path.join(S, "aggregate.py"), TMP); Y = json.load(open(os.path.join(D, "recap.json")))
    assert Y["through"] == "Jun 30" and len(Y["race"]["cum_cur"]) == 181 and Y["totals"]["cur"]["weeks"] == 27, (Y["through"], Y["totals"]["cur"])
    assert Y["totals"]["cur"]["dist"] < R["totals"]["cur"]["dist"] * .6, "year-to-date total not cut"
    print("PASS: metric cyclist ->", R["top"], "efforts", R["effort_sport"], "| frames in", TMP)

"""Normalize Strava connector pages into <project>/data/activities.json (SI units, one record per real session).

Inputs: every *.json / *.txt file in the folders given, each one list_activities or search_activities result
(the connector's own JSON, whether the harness saved it to a file or Claude saved it with Write).
Usage: python ingest.py <project> <pages_dir> [<pages_dir> ...]

Fixes the two things that skew totals:
  - a session logged twice (bike computer + watch): same sport, starts < 120 s apart -> merged, longer distance/time kept
  - unit mix: pages fetched with use_preferred_units are converted back to metres via value_units"""
import glob, json, os, sys, datetime as dt

MI, FT = 1609.344, 0.3048

def load_pages(dirs):
    acts = {}
    for d in dirs:
        for f in sorted(glob.glob(os.path.join(d, "*.json")) + glob.glob(os.path.join(d, "*.txt"))):
            try:
                j = json.load(open(f, encoding="utf-8"))
            except (ValueError, UnicodeDecodeError):
                continue
            if not isinstance(j, dict) or "activities" not in j:
                continue
            u = j.get("value_units", {})
            kd = MI if u.get("distance") == "miles" else 1
            ke = FT if u.get("elevation_gain") == "feet" else 1
            for a in j["activities"]:
                s = a.get("summary", {})
                w = a.get("weather") or {}
                temp = w.get("temperature")
                if temp is not None and u.get("weather.temperature") == "fahrenheit":
                    temp = (temp - 32) * 5 / 9
                acts[a["id"]] = dict(id=a["id"], start=a["start_local"], sport=a["sport_type"], name=a.get("name", ""),
                                     dist=s.get("distance", 0) * kd, moving=s.get("moving_time", 0), elev=s.get("elevation_gain", 0) * ke,
                                     kudos=s.get("kudos_count", 0), prs=s.get("pr_count", 0), loc=a.get("location_summary"),
                                     trainer=a.get("is_trainer"), temp_c=temp, poly=a.get("reduced_polyline"))
    return sorted(acts.values(), key=lambda a: a["start"])

def merge_doubles(acts):
    out = []
    for a in acts:
        p = out[-1] if out else None
        if p and p["sport"] == a["sport"] and abs((dt.datetime.fromisoformat(a["start"]) - dt.datetime.fromisoformat(p["start"])).total_seconds()) < 120:
            p["dist"], p["moving"] = max(p["dist"], a["dist"]), max(p["moving"], a["moving"])
            p["poly"] = p["poly"] or a["poly"]; p["kudos"] += a["kudos"]
            continue
        out.append(dict(a))
    return out

if __name__ == "__main__":
    proj, dirs = sys.argv[1], sys.argv[2:]
    raw = load_pages(dirs)
    acts = merge_doubles(raw)
    os.makedirs(os.path.join(proj, "data"), exist_ok=True)
    json.dump(acts, open(os.path.join(proj, "data", "activities.json"), "w"), indent=0)
    years = sorted({a["start"][:4] for a in acts})
    print(f"{len(raw)} fetched, {len(raw) - len(acts)} double-logged merged, {len(acts)} kept;",
          ", ".join(f"{y}: {sum(a['start'][:4] == y for a in acts)}" for y in years))

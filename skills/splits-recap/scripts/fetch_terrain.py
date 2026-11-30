"""Fetch Terrarium elevation tiles (AWS Open Data 'Terrain Tiles', no key) for a lat/lon box into data/terrain_tiles/z/x/y.png.
Usage: python fetch_terrain.py <project> <zoom> <lat_min> <lat_max> <lon_min> <lon_max>
One zoom per backdrop: skyline z10 (~150 m), coast z12 (~38 m). Keep each backdrop in its own project."""
import math, os, sys, urllib.request
z, la0, la1, lo0, lo1 = int(sys.argv[2]), *map(float, sys.argv[3:7])
OUT = os.path.join(sys.argv[1], "data", "terrain_tiles")
def tx(lon): return int((lon + 180) / 360 * 2 ** z)
def ty(lat): r = math.radians(lat); return int((1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * 2 ** z)
n = 0
for x in range(tx(lo0), tx(lo1) + 1):
    for y in range(ty(la1), ty(la0) + 1):
        p = os.path.join(OUT, str(z), str(x), f"{y}.png")
        if os.path.exists(p): continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        req = urllib.request.Request(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png", headers={"User-Agent": "terrain-fetch/1.0"})
        data = urllib.request.urlopen(req, timeout=30).read()
        assert data[:8] == b"\x89PNG\r\n\x1a\n", f"not a PNG: {z}/{x}/{y}"
        open(p, "wb").write(data); n += len(data)
print(f"z{z}: {n // 1024} KB new")

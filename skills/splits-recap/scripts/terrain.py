"""Turn Terrarium tiles into the two real backdrops the storyboards use.
  skyline: what the mountains look like from a viewpoint, azimuth by azimuth (max elevation angle along each ray).
  coast:   where land meets sea along a stretch of coast, sampled north to south.
Writes data/backdrops/{skyline,coast}.json. Elevation: AWS Terrain Tiles (Mapzen terrarium; US data from USGS 3DEP).
Usage: python terrain.py <project> skyline <lat> <lon> <az_from> <az_to> [Peak Name=lat,lon ...]
       python terrain.py <project> coast <lat_north> <lat_south> <lon_west> <lon_east>   (sea to the west; flip sides for east coasts)"""
import glob, json, math, os
from PIL import Image

import sys
PROJ = sys.argv[1] if len(sys.argv) > 1 else "."
TILES = os.path.join(PROJ, "data", "terrain_tiles")
OUT = os.path.join(PROJ, "data", "backdrops")

class DEM:
    def __init__(self, z):
        self.z, self.cache = z, {}
    def tile(self, x, y):
        k = (x, y)
        if k not in self.cache:
            p = os.path.join(TILES, str(self.z), str(x), f"{y}.png")
            self.cache[k] = Image.open(p).convert("RGB").load() if os.path.exists(p) else None
        return self.cache[k]
    def h(self, lat, lon):
        n = 2 ** self.z
        fx = (lon + 180) / 360 * n
        r = math.radians(lat); fy = (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * n
        t = self.tile(int(fx), int(fy))
        if t is None: return None
        R, G, B = t[int((fx % 1) * 256), int((fy % 1) * 256)]
        return R * 256 + G + B / 256 - 32768

def skyline(dem, lat0, lon0, az0, az1, n, dmin=3, dmax=140, near_km=45):
    """Max elevation angle per azimuth: 'far' over the whole ray, 'near' only within near_km (foothills layer)."""
    h0 = 1600.0  # viewpoint ground (Denver ~1,600 m); rays start on the plains east of the tiles
    far, near = [], []
    for i in range(n):
        az = math.radians(az0 + (az1 - az0) * i / (n - 1))
        best = bestn = -1.0
        d = dmin
        while d <= dmax:
            lat = lat0 + d / 111.32 * math.cos(az)
            lon = lon0 + d / (111.32 * math.cos(math.radians(lat0))) * math.sin(az)
            e = dem.h(lat, lon)
            if e is not None:
                ang = math.degrees(math.atan2(e - h0 - (d * 1000) ** 2 / (2 * 6371000 * 1.15), d * 1000))  # earth curve + refraction
                best = max(best, ang)
                if d <= near_km: bestn = max(bestn, ang)
            d += 0.25 if d < 30 else 0.5
        far.append(round(best, 4)); near.append(round(bestn, 4))
    return far, near

def peaks_az(lat0, lon0, peaks):
    out = []
    for name, la, lo in peaks:
        dy = la - lat0; dx = (lo - lon0) * math.cos(math.radians(lat0))
        out.append((name, (math.degrees(math.atan2(dx, dy)) + 360) % 360))
    return out

def coast(dem, lat_n, lat_s, lon_w, lon_e, n):
    """For each latitude row (north -> south), the westmost land longitude (sea lies to the west on this coast)."""
    out = []
    for i in range(n):
        lat = lat_n + (lat_s - lat_n) * i / (n - 1)
        lon, step, hit = lon_w, 0.0004, None
        while lon < lon_e:
            e = dem.h(lat, lon)
            if e is not None and e > 0.5: hit = lon; break
            lon += step
        out.append(hit)
    return out

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    mode, a = sys.argv[2], sys.argv[3:]
    if mode == "skyline":
        lat, lon, az0, az1 = map(float, a[:4])
        peaks = [(p.split("=")[0], *map(float, p.split("=")[1].split(","))) for p in a[4:]]
        z = 10  # fetch_terrain.py <project> 10 ...
        far, near = skyline(DEM(z), lat, lon, az0, az1, 650)
        json.dump(dict(source="AWS Terrain Tiles (USGS 3DEP in the US)", view=[lat, lon], az=[az0, az1], far=far, near=near,
                       peaks=peaks_az(lat, lon, peaks)), open(os.path.join(OUT, "skyline.json"), "w"))
        print("skyline deg", min(near), max(far))
    else:
        la_n, la_s, lo_w, lo_e = map(float, a[:4])
        z = 12  # fetch_terrain.py <project> 12 ...
        c = coast(DEM(z), la_n, la_s, lo_w, lo_e, 700)
        assert all(v is not None for v in c), "coast scan hit no land on some rows: widen lon_east or check tiles"
        json.dump(dict(source="AWS Terrain Tiles", lon=c), open(os.path.join(OUT, "coast.json"), "w"))
        print("coast lon", min(c), max(c))

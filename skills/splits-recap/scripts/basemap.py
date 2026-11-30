"""Real backdrops rendered from the elevation tiles in data/terrain_tiles (AWS Terrain Tiles; US data from USGS 3DEP, public domain).
  ridge  a night view of the athlete's mountains, ray-cast from a viewpoint          -> backdrops/ridge.jpg + ridge.json
  coast  a road-map style coast (water, sand, shaded green hills), laid along the strip -> backdrops/coast_map.jpg + coast_map.json
  topo   a contour map of home, turned to run along the athlete's own routes            -> backdrops/topo_map.jpg + topo_map.json
Usage: python basemap.py <project> ridge                      (view and azimuths from backdrops/skyline.json)
       python basemap.py <project> coast <lat_n> <lat_s> <lon_w> <lon_e>   (sea to the west; tiles from fetch_terrain.py at z12)
       python basemap.py <project> topo [zoom]                 (routes from data/heat.json; tiles at z10 around home)
       add --format story for 9:16. Nothing here downloads; fetch_terrain.py does that, after asking."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import FORMATS, SLIDES, Proj, decode

S = 2.5  # export px per CSS px, as make.py
def nm(base, fmt): return base if fmt == "carousel" else f"{base}_{fmt}"  # carousel and Story backdrops live side by side
SEA = 3.5  # metres: the ocean fill in the tiles reads 0-3 m near the shore, so land starts above this

def oklch(L, C, H):
    """OKLCH -> linear sRGB (numpy-friendly)."""
    a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
    l, m, s = (L + .3963377774 * a + .2158037573 * b) ** 3, (L - .1055613458 * a - .0638541728 * b) ** 3, (L - .0894841775 * a - 1.291485548 * b) ** 3
    return np.array([4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s,
                     -.0041960863 * l - .7034186147 * m + 1.707614701 * s], np.float32).clip(0, 1)

def to_srgb(lin, grain=0.0, seed=1):
    v = np.where(lin <= .0031308, lin * 12.92, 1.055 * np.power(np.clip(lin, 0, 1), 1 / 2.4) - .055)
    if grain: v = v + np.random.default_rng(seed).normal(0, grain, v.shape).astype(np.float32)
    return Image.fromarray((np.clip(v, 0, 1) * 255 + .5).astype(np.uint8))

def smoothstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

class Grid:
    """All tiles of one zoom stitched into one elevation array (metres), upsampled `up` times with bicubic."""
    def __init__(self, proj, z, up=4):
        d = os.path.join(proj, "data", "terrain_tiles", str(z))
        xs = sorted(int(v) for v in os.listdir(d)); ys = sorted({int(f[:-4]) for x in xs for f in os.listdir(os.path.join(d, str(x)))})
        a = np.zeros((len(ys) * 256, len(xs) * 256), np.float32)
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                p = os.path.join(d, str(x), f"{y}.png")
                if os.path.exists(p):
                    t = np.asarray(Image.open(p).convert("RGB"), np.float32)
                    a[j * 256:(j + 1) * 256, i * 256:(i + 1) * 256] = t[..., 0] * 256 + t[..., 1] + t[..., 2] / 256 - 32768
        if up > 1: a = np.asarray(Image.fromarray(a, "F").resize((a.shape[1] * up, a.shape[0] * up), Image.BICUBIC)).copy()
        self.a, self.z, self.x0, self.y0, self.up = a, z, xs[0], ys[0], up
        self.n = 2 ** z * 256 * up
        lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (ys[0] + len(ys) / 2) / 2 ** z))))
        self.m = 40075016.686 * math.cos(math.radians(lat)) / self.n  # metres per grid px
    def px(self, lat, lon):
        r = np.radians(lat)
        return ((lon + 180) / 360 * self.n - self.x0 * 256 * self.up - .5,
                (1 - np.log(np.tan(r) + 1 / np.cos(r)) / np.pi) / 2 * self.n - self.y0 * 256 * self.up - .5)
    def sample(self, arr, lat, lon):
        x, y = self.px(lat, lon); h, w = arr.shape
        x = np.clip(x, 0, w - 1.001); y = np.clip(y, 0, h - 1.001); x0 = x.astype(np.int32); y0 = y.astype(np.int32); fx = x - x0; fy = y - y0
        return (arr[y0, x0] * (1 - fx) * (1 - fy) + arr[y0, x0 + 1] * fx * (1 - fy) + arr[y0 + 1, x0] * (1 - fx) * fy + arr[y0 + 1, x0 + 1] * fx * fy)
    def smooth(self, r, passes=3):
        """Box blur (r grid px, repeated ~ Gaussian): the tiles step at cliffs, and shading turns steps into stairs."""
        a = self.a
        for _ in range(passes):
            for ax in (0, 1):
                c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], mode="edge"), axis=ax, dtype=np.float64)
                a = ((np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)).astype(np.float32)
        self.a = a
    def slopes(self):
        gy, gx = np.gradient(self.a, self.m)
        return gx.astype(np.float32), (-gy).astype(np.float32)  # dh/d(east), dh/d(north)

def fbm(shape, seed, waves, amps):
    """Fractal noise: one random grid per wavelength (in grid px), bicubic-upsampled and summed."""
    rng, out = np.random.default_rng(seed), np.zeros(shape, np.float32)
    for wl, amp in zip(waves, amps):
        g = rng.normal(0, 1, (max(2, int(shape[0] / wl)), max(2, int(shape[1] / wl)))).astype(np.float32)
        out += amp * np.asarray(Image.fromarray(g, "F").resize((shape[1], shape[0]), Image.BICUBIC))
    return out

def latlon_grid(P, W, H, rows):
    """lat/lon of export pixels for a block of rows, through the strip projection."""
    xc = (np.arange(W, dtype=np.float32) + .5) / S - P.W / 2
    yc = (rows.astype(np.float32) + .5) / S - P.H / 2
    X, Y = np.meshgrid(xc * P.mpp, yc * P.mpp); b = math.radians(P.b)
    e, nn = X * math.sin(b) + Y * math.cos(b), X * math.cos(b) - Y * math.sin(b)
    return P.lat + nn / 111320, P.lon + e / P.kx

def shade(gx, gy, az, alt, zx=1.0):
    nx, ny, nz = -gx * zx, -gy * zx, np.ones_like(gx); k = 1 / np.sqrt(nx * nx + ny * ny + 1)
    L = (math.sin(math.radians(az)) * math.cos(math.radians(alt)), math.cos(math.radians(az)) * math.cos(math.radians(alt)), math.sin(math.radians(alt)))
    return np.clip((nx * L[0] + ny * L[1] + nz * L[2]) * k, 0, 1)

# ---------------------------------------------------------------- ridge
def ridge(proj, fmt, span=5.1 * SLIDES):  # ~5 degrees of skyline per slide keeps the long-lens look
    sky = json.load(open(os.path.join(proj, "data", "backdrops", "skyline.json")))
    lat0, lon0 = sky["view"]; A0, A1 = sky["az"]
    # telephoto: the `span` degrees of skyline.json with the highest mountains, so they fill the frame like a long-lens photo
    far = np.array(sky["far"]); m = len(far); k = max(2, int(span / (A1 - A0) * m))
    best = int(np.argmax(np.convolve(far, np.ones(k) / k, "valid"))) if k < m else 0
    az0 = A0 + (A1 - A0) * best / (m - 1); az1 = min(A1, az0 + span)
    fw, fh = FORMATS[fmt]; W, H = int(fw * SLIDES * S), int(fh * S)
    G = Grid(proj, 10, 4)
    rel = smoothstep(1900, 2700, G.a)  # detail only where there are mountains
    G.a += rel * fbm(G.a.shape, 7, [64, 32, 16, 8, 4, 2], [55, 34, 20, 11, 6, 3])
    gx, gy = G.slopes()
    tex = fbm(G.a.shape, 11, [10, 5], [1, .45])  # tree and scree texture, sampled where each ray lands
    cam = float(G.sample(G.a, np.array([lat0]), np.array([lon0]))[0]) + 90
    d = [0.6]
    while d[-1] < 150: d.append(d[-1] + max(.008, d[-1] * .0013))
    d = np.array(d, np.float32); D = len(d); near_k = int(np.searchsorted(d, 45))
    ppd, exag = W / (az1 - az0), 1.3
    cols = np.arange(W)
    def angles(ci):
        az = np.radians(az0 + (az1 - az0) * (ci + .5) / W)[:, None]
        la = lat0 + d[None] * np.cos(az) / 111.32; lo = lon0 + d[None] * np.sin(az) / (111.32 * math.cos(math.radians(lat0)))
        h = G.sample(G.a, la, lo)
        ang = np.degrees(np.arctan2(h - cam - (d[None] * 1000) ** 2 / (2 * 6371000 * 1.15), d[None] * 1000))
        return la, lo, h, ang
    probe = np.maximum.accumulate(angles(cols[::40])[3], axis=1)
    top_deg = float(probe[:, -1].max())
    hz = .58 * H + top_deg * ppd * exag  # highest summit lands 42% up from the bottom
    rows_deg = (hz - (np.arange(H) + .5)) / (ppd * exag)
    sky_t = np.clip(1 - (np.arange(H) + .5) / hz, 0, 1)[:, None]  # 0 at horizon, 1 at top
    c_top, c_hz, c_glow = oklch(.15, .03, 258), oklch(.33, .05, 245), oklch(.40, .045, 235)
    img = np.zeros((H, W, 3), np.float32)
    far_y, near_y = np.zeros(W), np.zeros(W)
    moon, amb = oklch(.88, .04, 250) * 1.9, oklch(.40, .05, 255) * .42
    for c0 in range(0, W, 600):
        ci = cols[c0:c0 + 600]; la, lo, h, ang = angles(ci)
        cm = np.maximum.accumulate(ang, axis=1)
        far_y[ci] = hz - cm[:, -1] * ppd * exag; near_y[ci] = hz - cm[:, near_k] * ppd * exag
        k = np.stack([np.searchsorted(cm[j], rows_deg[::-1])[::-1] for j in range(len(ci))], axis=1)  # (H, cols): first sample at/above each row
        hit = k < D; kk = np.minimum(k, D - 1); jj = np.broadcast_to(np.arange(len(ci))[None], k.shape)
        hla, hlo, hh, hd = la[jj, kk], lo[jj, kk], h[jj, kk], d[kk]
        sx, sy = G.sample(gx, hla, hlo), G.sample(gy, hla, hlo); slope = np.hypot(sx, sy)
        lam = shade(sx, sy, 128, 22) ** 1.6  # moon behind the viewer's left shoulder; harder light reads as a photo
        tx = G.sample(tex, hla, hlo)
        snow = smoothstep(3330, 3700, hh + tx * 110) * (1 - smoothstep(.55, 1.0, slope))
        rock = smoothstep(3200, 3500, hh)
        forest = smoothstep(1850, 2150, hh) * (1 - rock)
        alb = (oklch(.30, .01, 250)[None, None] * (1 - forest[..., None]) + oklch(.17, .02, 170)[None, None] * forest[..., None])
        speck = np.random.default_rng(c0).normal(0, 1, hh.shape).astype(np.float32)  # sub-pixel trees: speckle, not blobs
        alb = alb * np.clip(1 + tx * .2 + speck * (.28 * forest + .08) * np.exp(-hd / 60), .3, 1.8)[..., None]
        alb = alb * (1 - rock[..., None]) + oklch(.42, .012, 250)[None, None] * rock[..., None]
        alb = alb * (1 - snow[..., None]) + oklch(.93, .02, 250)[None, None] * snow[..., None]
        col = alb * (moon[None, None] * lam[..., None] + amb[None, None])
        haze = (1 - np.exp(-hd / 75))[..., None] * .75
        col = col * (1 - haze) + c_hz[None, None] * haze * .9
        skyc = c_hz * (1 - sky_t) + c_top * sky_t
        skyc = skyc + (c_glow - c_hz) * np.exp(-sky_t * 9)  # a little light along the horizon
        skyc = np.broadcast_to(skyc[:, None, :], col.shape)
        # soften the silhouette: blend the top terrain pixel with the sky by sub-row coverage
        edge = np.clip((cm[:, -1][None] - rows_deg[:, None]) * ppd * exag + .5, 0, 1)
        a = np.where(hit, np.where(edge < 1, edge, 1), 0)[..., None]
        img[:, c0:c0 + len(ci)] = col * a + skyc * (1 - a)
    out = os.path.join(proj, "data", "backdrops")
    to_srgb(img, 1.2 / 255, 3).save(os.path.join(out, nm("ridge", fmt) + ".jpg"), quality=90)
    css = lambda arr: [round(float(arr[min(W - 1, int(x * S))]) / S, 1) for x in range(fw * SLIDES + 1)]
    peaks = [[nm, round((az - az0) / (az1 - az0) * fw * SLIDES, 1)] for nm, az in sky.get("peaks", [])]
    peaks = [p for p in peaks if 30 < p[1] < fw * SLIDES - 30]
    json.dump(dict(source="Rendered from AWS Terrain Tiles (USGS 3DEP)", view=[lat0, lon0], az=[az0, az1], image="backdrops/" + nm("ridge", fmt) + ".jpg",
                   far=css(far_y), near=css(near_y), peaks=peaks), open(os.path.join(out, nm("ridge", fmt) + ".json"), "w"))
    print("ridge", W, H, "summit deg", round(top_deg, 2))

# ---------------------------------------------------------------- road-map coast
def coast(proj, fmt, lat_n, lat_s, lon_w, lon_e):
    fw, fh = FORMATS[fmt]; Wc, Hc = fw * SLIDES, fh; W, H = int(Wc * S), int(Hc * S)
    G = Grid(proj, 12, 4); G.smooth(4)
    # shore = every land cell touching water inside the box; the strip runs along their best-fit line, sea at the bottom
    mid, kx = (lat_n + lat_s) / 2, 111320 * math.cos(math.radians((lat_n + lat_s) / 2))
    lats = np.linspace(lat_n, lat_s, 700); lons = np.linspace(lon_w, lon_e, int(700 * (lon_e - lon_w) * kx / ((lat_n - lat_s) * 111320)) + 2)
    LA, LO = np.meshgrid(lats, lons, indexing="ij"); land = G.sample(G.a, LA, LO) > SEA
    edge = land & ~(np.roll(land, 1, 0) & np.roll(land, -1, 0) & np.roll(land, 1, 1) & np.roll(land, -1, 1))
    edge[[0, -1]] = False; edge[:, [0, -1]] = False
    cen = np.array([(lon_w + lon_e) / 2, mid])
    to_m = lambda lo, la: np.stack([(lo - cen[0]) * kx, (la - cen[1]) * 111320], 1)
    EN, WAT = to_m(LO[edge], LA[edge]), to_m(LO[~land], LA[~land])
    ev, vec = np.linalg.eigh(np.cov(EN.T)); u = vec[:, 1]  # best-fit line through the shore
    perp = np.array([u[1], -u[0]])  # strip +y
    if (WAT @ perp).mean() < (EN @ perp).mean(): u, perp = -u, -perp  # turn the strip so the sea lies below
    bearing = math.degrees(math.atan2(u[0], u[1]))
    along = EN @ u; mpp = float(np.percentile(along, 99) - np.percentile(along, 1)) / Wc
    dev = EN @ perp
    spread = float(np.percentile(dev, 97) - np.percentile(dev, 3)) / mpp
    ca = float(np.percentile(along, 99) + np.percentile(along, 1)) / 2
    off = float(np.percentile(dev, 50)) + (Hc / 2 - Hc * .34) * mpp  # the median shore sits 34% down; the sea takes the rest
    cE, cN = ca * u[0] + off * perp[0], ca * u[1] + off * perp[1]
    clat, clon = mid + cN / 111320, cen[0] + cE / kx
    print("shore spread", round(spread), "css px at", round(mpp, 2), "m/px, bearing", round(bearing))
    Pc = Proj(clat, clon, bearing, mpp, Wc, Hc)
    for x, y in [(0, 0), (Wc, 0), (0, Hc), (Wc, Hc)]:  # warn when a corner of the strip falls off the downloaded tiles
        e, nn = (x - Wc / 2) * mpp * math.sin(math.radians(bearing)) + (y - Hc / 2) * mpp * math.cos(math.radians(bearing)),                 (x - Wc / 2) * mpp * math.cos(math.radians(bearing)) - (y - Hc / 2) * mpp * math.sin(math.radians(bearing))
        gx_, gy_ = G.px(np.array(clat + nn / 111320), np.array(clon + e / Pc.kx))
        if not (0 <= gx_ < G.a.shape[1] and 0 <= gy_ < G.a.shape[0]):
            print(f"WARNING: strip corner {x},{y} is off the tiles: fetch more z12 tiles around {clat + nn / 111320:.3f},{clon + e / Pc.kx:.3f}")
    P = Proj(clat, clon, bearing, mpp, Wc, Hc)
    gx, gy = G.slopes()
    img = np.zeros((H, W, 3), np.float32); water_a = np.zeros((H, W), np.float32)
    for r0 in range(0, H, 270):
        rows = np.arange(r0, min(H, r0 + 270)); la, lo = latlon_grid(P, W, H, rows)
        h = G.sample(G.a, la, lo); sx, sy = G.sample(gx, la, lo), G.sample(gy, la, lo)
        g = np.hypot(sx, sy) * mpp / S + 1e-3  # metres of rise per export px
        water_a[rows] = 1 - np.clip((h - SEA) / g + .5, 0, 1)
        hs = shade(sx, sy, 315, 45, 2.2) / shade(np.zeros(1), np.zeros(1), 315, 45)
        veg = smoothstep(12, 45, h) * .9 + smoothstep(.06, .2, np.hypot(sx, sy)) * .1
        base = oklch(.968, .006, 95)[None, None] * (1 - veg[..., None]) + oklch(.915, .05, 138)[None, None] * veg[..., None]
        img[rows] = base * np.clip(.80 + .2 * hs, .6, 1.08)[..., None]
    # keep only water joined to the open sea along the bottom edge (low farmland under SEA isn't a lake)
    small = np.asarray(Image.fromarray((water_a * 255).astype(np.uint8)).resize((W // 8, H // 8), Image.BILINEAR)) > 127
    sea = np.zeros_like(small); sea[-1] = small[-1]
    for _ in range(4000):
        grown = sea | (small & (np.roll(sea, 1, 0) | np.roll(sea, -1, 0) | np.roll(sea, 1, 1) | np.roll(sea, -1, 1)))
        if (grown == sea).all(): break
        sea = grown
    keep = np.asarray(Image.fromarray((sea * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).resize((W, H), Image.BILINEAR), np.float32) / 255
    water_a = water_a * keep
    # the tiles' 30 m grid gives a stair-stepped shore: blur ~45 m and re-cut it for a smooth, map-like edge (drops specks too)
    r = 45 / (mpp / S)
    wb = np.asarray(Image.fromarray((water_a * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
                    .filter(ImageFilter.GaussianBlur(r / 4)).resize((W, H), Image.BICUBIC), np.float32) / 255
    water_a = np.clip((wb - .5) * r * .9 + .5, 0, 1)
    wm = Image.fromarray((water_a * 255).astype(np.uint8))
    nearw = np.asarray(wm.filter(ImageFilter.GaussianBlur(30 / (mpp / S)))).astype(np.float32) / 255  # within ~30 m of water
    hrows = []
    for r0 in range(0, H, 270):
        rows = np.arange(r0, min(H, r0 + 270)); la, lo = latlon_grid(P, W, H, rows); hrows.append(G.sample(G.a, la, lo))
    hh = np.concatenate(hrows)
    sand = smoothstep(.10, .30, nearw) * (1 - smoothstep(5, 9, hh)) * (1 - water_a)
    img = img * (1 - sand[..., None]) + oklch(.94, .045, 88)[None, None] * sand[..., None]
    img = img * (1 - water_a[..., None]) + oklch(.84, .075, 232)[None, None] * water_a[..., None]
    out = os.path.join(proj, "data", "backdrops")
    to_srgb(img).save(os.path.join(out, nm("coast_map", fmt) + ".jpg"), quality=92)
    # the open-sea shoreline per CSS x: the lowest land pixel in that column
    landc = water_a < .5
    sh = [float(Hc) if not landc[:, min(W - 1, int(x * S))].any() else
          round((H - 1 - int(np.argmax(landc[::-1, min(W - 1, int(x * S))]))) / S, 1) for x in range(Wc + 1)]
    json.dump(dict(source="Rendered from AWS Terrain Tiles", image="backdrops/" + nm("coast_map", fmt) + ".jpg", shore=sh,
                   proj=dict(lat=clat, lon=clon, bearing=bearing, mpp=mpp, W=Wc, H=Hc), box=[lat_n, lat_s, lon_w, lon_e]),
              open(os.path.join(out, nm("coast_map", fmt) + ".json"), "w"))
    print("coast map bearing", round(bearing, 1), "m/px", round(mpp, 2))

# ---------------------------------------------------------------- topo
def topo(proj, fmt, zoom=1.0):
    fw, fh = FORMATS[fmt]; Wc, Hc = fw * SLIDES, fh; W, H = int(Wc * S), int(Hc * S)
    routes = [decode(a["poly"]) for a in json.load(open(os.path.join(proj, "data", "heat.json")))]
    pts = np.array([p for r in routes for p in r], np.float64)
    st = np.array([r[0] for r in routes if r]); home = np.median(st, axis=0)
    kx = 111320 * math.cos(math.radians(home[0]))
    XY = np.stack([(pts[:, 1] - home[1]) * kx, (pts[:, 0] - home[0]) * 111320], 1)
    XY = XY[np.hypot(*XY.T) < 25000]  # the home area, not the long rides out of it
    # centre on the densest square kilometre of route points, turn the strip along the routes near it
    H2, ex, ey = np.histogram2d(XY[:, 0], XY[:, 1], bins=50, range=[[-25000, 25000], [-25000, 25000]])
    K = np.ones((3, 3)); H2s = sum(np.roll(np.roll(H2, i, 0), j, 1) for i in (-1, 0, 1) for j in (-1, 0, 1))
    i, j = np.unravel_index(np.argmax(H2s), H2s.shape); core = np.array([(ex[i] + ex[i + 1]) / 2, (ey[j] + ey[j + 1]) / 2])
    near = XY[np.hypot(*(XY - core).T) < 8000]
    ev, vec = np.linalg.eigh(np.cov(XY[np.hypot(*(XY - core).T) < 3500].T)); u = vec[:, 1]  # the strip runs along the routes at home
    if abs(u[0]) >= abs(u[1]): u = u if u[0] > 0 else -u  # mostly east-west: read west -> east
    else: u = u if u[1] < 0 else -u  # mostly north-south: north on the left, like the coast
    bearing = math.degrees(math.atan2(u[0], u[1]))
    p_ = (near - core) @ np.array([u[1], -u[0]])
    a_ = (near - core) @ u
    mpp = float(np.percentile(a_, 98) - np.percentile(a_, 2)) / Wc / zoom  # home's routes run end to end; side trips leave the frame
    core = core + u * float(np.percentile(a_, 98) + np.percentile(a_, 2)) / 2  # centre the routes along the strip
    ce, cn = core
    P = Proj(home[0] + cn / 111320, home[1] + ce / kx, bearing, mpp, Wc, Hc)
    G = Grid(proj, 10, 4); G.smooth(3); gx, gy = G.slopes()
    paper, ink = oklch(.965, .014, 115), oklch(.60, .07, 62)
    hs_all, lines = [], []
    vals = []
    for r0 in range(0, H, 270):
        rows = np.arange(r0, min(H, r0 + 270)); la, lo = latlon_grid(P, W, H, rows); vals.append(G.sample(G.a, la, lo))
    hh = np.concatenate(vals)
    rng_ = float(np.percentile(hh, 98) - np.percentile(hh, 2))
    I = min([2, 5, 10, 20, 25, 50, 100], key=lambda v: abs(rng_ / v - 28))
    img = np.zeros((H, W, 3), np.float32)
    for r0 in range(0, H, 270):
        rows = np.arange(r0, min(H, r0 + 270)); la, lo = latlon_grid(P, W, H, rows)
        h = hh[rows]; sx, sy = G.sample(gx, la, lo), G.sample(gy, la, lo)
        g = np.hypot(sx, sy) * mpp / S + 1e-4
        f = h / I; dist = np.abs(f - np.round(f)) * I / g
        idx = (np.round(f).astype(np.int64) % 5 == 0)
        wdt = np.where(idx, 2.0, 1.1)
        line = np.clip(1 - dist / wdt + .5, 0, 1) * np.where(idx, .85, .58)
        hs = shade(sx, sy, 315, 40, 3) / shade(np.zeros(1), np.zeros(1), 315, 40)
        base = paper[None, None] * np.clip(.90 + .10 * hs, .80, 1.04)[..., None]
        img[rows] = base * (1 - line[..., None]) + ink[None, None] * line[..., None]
    out = os.path.join(proj, "data", "backdrops")
    to_srgb(img).save(os.path.join(out, nm("topo_map", fmt) + ".jpg"), quality=92)
    json.dump(dict(source="Rendered from AWS Terrain Tiles", image="backdrops/" + nm("topo_map", fmt) + ".jpg", interval_m=I,
                   proj=dict(lat=P.lat, lon=P.lon, bearing=bearing, mpp=mpp, W=Wc, H=Hc)), open(os.path.join(out, nm("topo_map", fmt) + ".json"), "w"))
    print("topo bearing", round(bearing, 1), "m/px", round(mpp, 2), "contour", I, "m")

if __name__ == "__main__":
    a = sys.argv[1:]
    fmt = a[a.index("--format") + 1] if "--format" in a else "carousel"
    a = [x for x in a if x not in ("--format", fmt)]
    proj, mode = a[0], a[1]
    os.makedirs(os.path.join(proj, "data", "backdrops"), exist_ok=True)
    if mode == "ridge": ridge(proj, fmt, *map(float, a[2:3]))
    elif mode == "coast": coast(proj, fmt, *map(float, a[2:6]))
    else: topo(proj, fmt, float(a[2]) if len(a) > 2 else 1.0)

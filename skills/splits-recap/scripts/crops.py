"""Show 3 crop options for every photo the user has added, per slot, so they pick (A, B or C) instead of Claude guessing.
Usage: python crops.py <project> <style>_<format>     e.g. ridge_carousel
Reads <project>/photos.json ({"s1": {"file": "media/run.jpg"}, ...}) and out/<style>_<format>/slots.json.
Writes out/<style>_<format>/crops/<slot>.jpg. Picked option -> write its focus/zoom back into photos.json."""
import json, os, sys
from PIL import Image, ImageDraw, ImageOps

def options(iw, ih, sw, sh):
    """Three focus/zoom choices that differ where the photo has room to move."""
    pa, sa = iw / ih, sw / sh
    if pa > sa * 1.08:  return [("A", [20, 50], 1), ("B", [50, 50], 1), ("C", [80, 50], 1)]   # wider photo: slide left/right
    if pa < sa / 1.08:  return [("A", [50, 15], 1), ("B", [50, 40], 1), ("C", [50, 70], 1)]   # taller photo: slide up/down
    return [("A", [50, 50], 1), ("B", [50, 40], 1.25), ("C", [50, 35], 1.5)]                    # same shape: zoom in

def crop(im, sw, sh, focus, zoom):
    iw, ih = im.size
    s = max(sw / iw, sh / ih) * zoom
    w, h = sw / s, sh / s
    x = (iw - w) * focus[0] / 100; y = (ih - h) * focus[1] / 100
    return im.crop((int(x), int(y), int(x + w), int(y + h))).resize((sw, sh), Image.LANCZOS)

if __name__ == "__main__":
    proj, sf = sys.argv[1], sys.argv[2]
    photos = json.load(open(os.path.join(proj, "photos.json")))
    slots = json.load(open(os.path.join(proj, "out", sf, "slots.json")))
    od = os.path.join(proj, "out", sf, "crops"); os.makedirs(od, exist_ok=True)
    for slot, (w, h, kind, _) in slots.items():
        p = photos.get(slot, {})
        if not p.get("file") or kind == "cutout": continue
        im = ImageOps.exif_transpose(Image.open(os.path.join(proj, p["file"]))).convert("RGB")
        sw, sh = int(w * 2.5), int(h * 2.5)
        warn = min(im.width / sw, im.height / sh) < 1.3
        opts = options(im.width, im.height, sw, sh)
        sheet = Image.new("RGB", (sw * 3 + 80, sh + 90), "white"); d = ImageDraw.Draw(sheet)
        for i, (lab, foc, z) in enumerate(opts):
            sheet.paste(crop(im, sw, sh, foc, z), (20 + i * (sw + 20), 20))
            d.text((20 + i * (sw + 20), sh + 34), f"{lab}: focus {foc}, zoom {z}", fill="black")
        if warn: d.text((20, sh + 58), f"Photo is small for this slot ({im.width}x{im.height}); it may look soft.", fill="red")
        sheet.save(os.path.join(od, f"{slot}.jpg"), quality=85)
        print(slot, os.path.join(od, f"{slot}.jpg"), [o[:3] for o in opts], "SMALL" if warn else "")

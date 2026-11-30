"""Cut the person out of a photo for a cut-out slot (runs locally with rembg; first run downloads the model, ~170 MB).
Usage: .venv/Scripts/python.exe scripts/cutout.py <project> <media/photo.jpg> [more photos...]
Writes <project>/media/cutouts/<name>.png (transparent, trimmed to the person) and prints the photos.json line to use.
Also converts .heic to .jpg next to the original so the browser renderer can show it."""
import os, sys
from collections import deque
import numpy as np
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener
from rembg import new_session, remove

register_heif_opener()

def main_person(alpha):
    """1 inside the largest connected blob of the mask, 0 elsewhere: drops other runners and crowd fragments."""
    small = np.asarray(alpha.resize((alpha.width // 6, alpha.height // 6))) > 100
    lab = np.zeros(small.shape, np.int32); best, size, k = 0, 0, 0
    for y0, x0 in zip(*np.nonzero(small)):
        if lab[y0, x0]: continue
        k += 1; q = deque([(y0, x0)]); lab[y0, x0] = k; n = 0
        while q:
            y, x = q.popleft(); n += 1
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < small.shape[0] and 0 <= xx < small.shape[1] and small[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = k; q.append((yy, xx))
        if n > size: best, size = k, n
    keep = Image.fromarray(((lab == best) * 255).astype(np.uint8)).resize(alpha.size, Image.BILINEAR)
    return (np.asarray(keep.filter(__import__("PIL.ImageFilter", fromlist=["x"]).MaxFilter(9))) > 0).astype(np.float32)
proj, files = sys.argv[1], sys.argv[2:]
session = None
for rel in files:
    src = os.path.join(proj, rel)
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    if rel.lower().endswith(".heic"):
        jpg = os.path.splitext(src)[0] + ".jpg"; im.save(jpg, quality=92); print("converted", jpg)
        continue
    session = session or new_session("u2net_human_seg")
    im.thumbnail((2400, 2400))
    out = remove(im, session=session, post_process_mask=True)
    out.putalpha(Image.fromarray((np.asarray(out.getchannel("A")) * main_person(out.getchannel("A"))).astype(np.uint8)))
    bb = out.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
    assert bb, f"no person found in {rel}"
    out = out.crop(bb)
    dst = os.path.join(proj, "media", "cutouts", os.path.splitext(os.path.basename(rel))[0] + ".png")
    os.makedirs(os.path.dirname(dst), exist_ok=True); out.save(dst)
    print(f'{rel}: {out.size[0]}x{out.size[1]} -> "cutout": "{os.path.relpath(dst, proj).replace(os.sep, "/")}"')

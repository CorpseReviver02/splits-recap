"""Build and render styles for a project.
Usage: python make.py <project> [ridge coast topo] [--format carousel|story]
Writes <project>/out/<style>_<format>/: set.html, strip.png, frames/01.png..09.png (1080 wide), preview.jpg.
shortcut: renders with the Chrome CLI (no Playwright needed); seam checks are by eye unless Playwright is installed."""
import tempfile, importlib, json, os, subprocess, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "styles")]
from core import Ctx

CHROMES = [r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
           "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium"]
SCALE = 2.5

def render(html_path, w, h):
    chrome = next(p for p in CHROMES if os.path.exists(p))
    png = os.path.join(os.path.dirname(html_path), "strip.png")
    # own profile: sharing the user's open Chrome profile can leave headless Chrome running after the screenshot
    with tempfile.TemporaryDirectory() as prof:
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        f"--user-data-dir={prof}", "--no-first-run", "--no-default-browser-check",
                        f"--force-device-scale-factor={SCALE}", f"--window-size={w},{h}", "--virtual-time-budget=5000",
                        f"--screenshot={png}", "file:///" + html_path.replace("\\", "/")], check=True, capture_output=True, timeout=180)
    return png

def make(proj, style, fmt):
    c = Ctx(proj, fmt); c.style = style
    html = importlib.import_module(style).build(c)
    out = os.path.join(proj, "out", f"{style}_{fmt}"); os.makedirs(os.path.join(out, "frames"), exist_ok=True)
    hp = os.path.abspath(os.path.join(out, "set.html")); open(hp, "w", encoding="utf-8").write(html)
    json.dump(c.slots, open(os.path.join(out, "slots.json"), "w"), indent=1)
    im = Image.open(render(hp, c.W, c.FH)).convert("RGB")
    fw, fh = int(c.FW * SCALE), int(c.FH * SCALE)
    assert im.size == (fw * c.N, fh), f"render size {im.size}, expected {(fw * c.N, fh)}"
    for i in range(c.N):
        im.crop((i * fw, 0, (i + 1) * fw, fh)).save(os.path.join(out, "frames", f"{i + 1:02d}.png"))
    im.resize((im.width // 4, im.height // 4), Image.LANCZOS).save(os.path.join(out, "preview.jpg"), quality=88)
    print(f"{style} {fmt}: {c.N} frames {fw}x{fh} -> {out}")

if __name__ == "__main__":
    args = sys.argv[1:]
    fmt = args[args.index("--format") + 1] if "--format" in args else "carousel"
    args = [a for a in args if a not in ("--format", fmt)]
    proj, styles = args[0], args[1:] or ["ridge", "coast", "topo"]
    for s in styles: make(proj, s, fmt)

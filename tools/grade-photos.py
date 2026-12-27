"""Builds the website's in-game photos from the stills shoot.

    python3 tools/grade-photos.py

tools/photo-picks.json names, for every slot on the site, which raw still fills it. The raw stills (3200x1800 PNG,
shaders on, HUD hidden) come from BattleTown-HQ/film-lab/stills.py and stay outside this repo (see "raw" in the picks
file). Each pick is graded with a gentler version of tools/grade-art.py's cinematic pass (the shader already did the
lighting) and saved as WebP:

  assets/img/photos/classes/<class>-<view>.webp   1920x1080, and -thumb 640x360   views: hero armor weapon pad
  (every 1920 photo also gets -xl 2560x1440 when its still or crop is at least 2560 wide: Retina, phones, lightbox)
  assets/img/photos/maps/<map>.webp               1920x1080, and -thumb 640x360
  assets/img/photos/hub/<place>.webp              1920x1080, and -thumb 640x360
  assets/img/photos/classes/<class>-tile.webp     720x960 portrait, and -tile-sm 360x480   (home page class carousel)
  assets/img/photos/classes/<class>-chip.webp     480x300, upper body from the tile's still   (class picker, hall strip)

A pick may be "name" or {"src": "name", "crop": [x, y, w, h] (fractions of the frame, kept 16:9), "accent": "#hex"}.
A "tiles" pick is "name" or {"src": "name", "cx": 0.5, "zoom": 1.0}: a 3:4 cut of the full frame height (divided by
zoom), centred on cx. Keep the figure's head and weapon in the top two thirds: the tile's name and motto cover the rest.
    python3 tools/grade-photos.py tiles     grades only the tiles and chips (quick)
Re-run after changing a pick, then run tools/generate-pages.py and tools/make-share-cards.py.
"""
import importlib.util
import json
import os

import numpy as np
from PIL import Image, ImageFilter

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(SITE, "assets", "img", "photos")
PICKS = os.path.join(SITE, "tools", "photo-picks.json")

spec = importlib.util.spec_from_file_location("ga", os.path.join(SITE, "tools", "grade-art.py"))
ga = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ga)

LUM = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def grade(im, accent, sat=1.12, leak=0.2, lift=1.04):
    """grade-art.py's pass with softer saturation and light leak: contrast curve, split tone, bloom, leak, vignette."""
    a = np.asarray(im).astype(np.float32) / 255
    h, w, _ = a.shape
    a = np.clip(a * lift + 0.008, 0, 1)
    s = a * a * (3 - 2 * a)
    a = a * 0.65 + s * 0.35
    lum = (a @ LUM)[..., None]
    a = lum + (a - lum) * sat
    a += (1 - lum) * np.array([-0.012, 0.008, 0.03], dtype=np.float32)
    a += lum * np.array([0.04, 0.02, -0.025], dtype=np.float32)
    a = np.clip(a, 0, 1)
    lum = (a @ LUM)[..., None]
    bright = np.clip((lum - 0.6) / 0.4, 0, 1) * a
    b8 = Image.fromarray((bright * 255).astype(np.uint8))
    glow = (np.asarray(b8.filter(ImageFilter.GaussianBlur(w / 160))).astype(np.float32) * 0.45
            + np.asarray(b8.filter(ImageFilter.GaussianBlur(w / 40))).astype(np.float32) * 0.55) / 255
    a = 1 - (1 - a) * (1 - np.clip(glow, 0, 1))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    if accent:
        lk = np.exp(-(((xx - w * 0.5) / (w * 0.45)) ** 2 + ((yy + h * 0.1) / (h * 0.6)) ** 2))[..., None]
        a = 1 - (1 - a) * (1 - lk * ga.hex_rgb(accent) * leak)
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)[..., None]
    a *= 1 - 0.42 * np.clip(r - 0.4, 0, 1) ** 1.4
    out = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return out.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))


def load(raw, pick):
    p = pick if isinstance(pick, dict) else {"src": pick}
    im = Image.open(os.path.join(raw, p["src"] + ".png")).convert("RGB")
    if "crop" in p:
        x, y, w, h = p["crop"]
        im = im.crop((round(x * im.width), round(y * im.height), round((x + w) * im.width), round((y + h) * im.height)))
    big = im.width >= XL[0]   # a 2560 version only when the still (or its crop) really has those pixels
    return ga.crop_to(im, *(XL if big else (1920, 1080))), p.get("accent")


XL = (2560, 1440)


# Photos that also sit dimmed behind a page title (PAGE_ART and the Store in generate-pages.py).
HEADERS = {("maps", "atlantis"), ("maps", "fantasy"), ("hub", "champions"), ("hub", "square")}


def export(im, folder, name):
    os.makedirs(os.path.join(OUT, folder), exist_ok=True)
    xl = os.path.join(OUT, folder, name + "-xl.webp")
    if im.width >= XL[0]:
        im.save(xl, quality=80, method=6)
        im = im.resize((1920, 1080), Image.LANCZOS)
    elif os.path.exists(xl):
        os.remove(xl)
    im.save(os.path.join(OUT, folder, name + ".webp"), quality=82, method=6)
    # 1280: what a ~520-640px card needs on a Retina screen, so it doesn't fetch the 1920
    im.resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, folder, name + "-md.webp"), quality=80, method=6)
    if (folder, name) in HEADERS:   # half the weight; at a third of full strength the difference can't be seen
        im.resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, folder, name + "-dim.webp"), quality=40, method=6)
    im.resize((640, 360), Image.LANCZOS).save(os.path.join(OUT, folder, name + "-thumb.webp"), quality=78, method=6)


CHIP_HEIGHT = 0.72   # the chip is a 16:10 cut of the top 72% of the frame: helmet, chest and weapon


def chip(raw, pick):
    p = pick if isinstance(pick, dict) else {"src": pick}
    im = Image.open(os.path.join(raw, p["src"] + ".png")).convert("RGB")
    h = round(im.height * CHIP_HEIGHT)
    w = round(h * 1.6)
    x = min(max(round(p.get("cx", 0.5) * im.width) - w // 2, 0), im.width - w)
    return im.crop((x, 0, x + w, h)).resize((960, 600), Image.LANCZOS)


def tile(raw, pick):
    p = pick if isinstance(pick, dict) else {"src": pick}
    im = Image.open(os.path.join(raw, p["src"] + ".png")).convert("RGB")
    h = round(im.height / p.get("zoom", 1.0))
    w = h * 3 // 4
    cx = round(p.get("cx", 0.5) * im.width)
    x = min(max(cx - w // 2, 0), im.width - w)
    y = round(p.get("cy", 0.5) * im.height - h / 2)
    y = min(max(y, 0), im.height - h)
    return im.crop((x, y, x + w, y + h)).resize((1080, 1440), Image.LANCZOS), p.get("accent")


def export_tile(im, name):
    im = im.resize((720, 960), Image.LANCZOS)
    im.save(os.path.join(OUT, "classes", name + "-tile.webp"), quality=80, method=6)
    im.resize((360, 480), Image.LANCZOS).save(os.path.join(OUT, "classes", name + "-tile-sm.webp"), quality=78, method=6)


def main(only=None):
    picks = json.load(open(PICKS))
    if only == "tiles":
        picks = {"raw": picks["raw"], "tiles": picks.get("tiles", {})}
    raw = os.path.expanduser(picks["raw"])
    accents = {k: v[1] for k, v in ga.PICKS.items()}
    done = 0
    for cid, views in picks.get("classes", {}).items():
        for view, pick in views.items():
            im, accent = load(raw, pick)
            export(grade(im, accent or accents.get(cid)), "classes", f"{cid}-{view}")
            done += 1
        print("graded", cid, ", ".join(views))
    for cid, pick in picks.get("tiles", {}).items():
        im, accent = tile(raw, pick)
        export_tile(grade(im, accent or accents.get(cid)), cid)
        grade(chip(raw, pick), accent or accents.get(cid)).resize((480, 300), Image.LANCZOS).save(
            os.path.join(OUT, "classes", cid + "-chip.webp"), quality=80, method=6)
        done += 1
        print("graded tile", cid)
    for group in ("maps", "hub"):
        for name, pick in picks.get(group, {}).items():
            im, accent = load(raw, pick)
            export(grade(im, accent, sat=1.1, leak=0.12 if accent else 0), group, name)
            done += 1
            print("graded", group, name)
    print(done, "photos")


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else None)

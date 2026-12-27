"""Link-preview cards (Open Graph / X / Discord / iMessage): the picture a link shows when it is shared.

    python3 tools/make-share-cards.py

Writes 2400x1260 JPEGs (1.91:1, twice the 1200x630 minimum, so they stay sharp on Retina phones) into
assets/img/share/: home.jpg (the brand card), one per class, and one per page. tools/generate-pages.py points each
page's og:image at its card. Rules kept from the site's art: the crowned logo is never redrawn or recoloured (its 4K PNG
has a black background, so it is blended with "lighter" over dark areas), titles use the site's gold lettering.
Cards are built to be read small: Discord shows them about 400 px wide, so text is big and there is little of it.
"""
import importlib.util
import json
import os

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(SITE, "assets", "img", "share")
FONT = os.path.join(SITE, "assets", "fonts", "lilita-one-latin.woff2")
LOGO = os.path.expanduser("~/Documents/BattleTown-Plugin/assets/battletown-logo-4k-transparent.png")
PHOTOS = os.path.join(SITE, "assets", "img", "photos")
W, H = 2400, 1260
GOLD = (255, 205, 80)
CREAM = (244, 239, 228)

spec = importlib.util.spec_from_file_location("ga", os.path.join(SITE, "tools", "grade-art.py"))
ga = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ga)
_gp = importlib.util.spec_from_file_location("gp", os.path.join(SITE, "tools", "grade-photos.py"))
gp = importlib.util.module_from_spec(_gp)
_gp.loader.exec_module(gp)


def font(size):
    return ImageFont.truetype(FONT, size)


def logo(size):
    return Image.open(LOGO).convert("RGB").resize((size, size), Image.LANCZOS)


def put_logo(card, size, x, y):
    """The logo exactly as drawn: 'lighter' keeps every logo pixel over a dark background."""
    region = card.crop((x, y, x + size, y + size)).convert("RGB")
    card.paste(ImageChops.lighter(region, logo(size)), (x, y))


def glow(card, cx, cy, rx, ry, colour, strength):
    yy, xx = np.mgrid[0:card.height, 0:card.width].astype(np.float32)
    g = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))[..., None] * strength
    a = np.asarray(card.convert("RGB")).astype(np.float32) / 255
    a = 1 - (1 - a) * (1 - g * (np.array(colour, dtype=np.float32) / 255))
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert("RGBA")


def embers(card, n=140, seed=7):
    """A few gold sparks, as the site's hero has."""
    rng = np.random.default_rng(seed)
    layer = Image.new("RGBA", card.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x, y = rng.uniform(0, card.width), rng.uniform(0, card.height)
        r = rng.uniform(1.5, 5.5)
        a = int(rng.uniform(60, 200))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 196 + int(rng.uniform(-30, 30)), 90, a))
    soft = layer.filter(ImageFilter.GaussianBlur(3))
    card.alpha_composite(soft)
    card.alpha_composite(layer)
    return card


def pill(card, text, x, y, size=78, outline=(245, 184, 46), fill=(10, 10, 14, 235), colour=(255, 212, 92)):
    f = font(size)
    box = f.getbbox(text)
    w, h = box[2] - box[0], box[3] - box[1]
    pad_x, pad_y = int(size * 0.55), int(size * 0.38)
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([x, y, x + w + pad_x * 2, y + h + pad_y * 2], int(size * 0.32), outline=outline, width=6, fill=fill)
    d.text((x + pad_x - box[0], y + pad_y - box[1]), text, font=f, fill=colour)
    return x + w + pad_x * 2, y + h + pad_y * 2


def text(card, s, x, y, size, colour=CREAM, spacing=0, shadow=True, anchor="la"):
    d = ImageDraw.Draw(card)
    f = font(size)
    if spacing:   # letter-spaced caps
        for ch in s:
            if shadow:
                d.text((x + 4, y + 5), ch, font=f, fill=(0, 0, 0, 200))
            d.text((x, y), ch, font=f, fill=colour)
            x += f.getlength(ch) + spacing
        return x
    if shadow:
        d.text((x + 4, y + 5), s, font=f, fill=(0, 0, 0, 200), anchor=anchor)
    d.text((x, y), s, font=f, fill=colour, anchor=anchor)
    return x + f.getlength(s)


def photo_back(im, darken_left=True, strength=1.0):
    """A graded photo, darkened toward the text side so the words read."""
    im = ga.crop_to(im, W, H)
    a = np.asarray(im).astype(np.float32)
    if darken_left:
        ramp = np.clip(np.linspace(0.10, 1.25, W), 0.10, 1.0)[None, :, None] ** 1.4
        a *= ramp * strength + (1 - strength)
    bottom = np.clip(np.linspace(1.0, 0.55, H), 0, 1)[:, None, None]
    a *= bottom
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


def save(card, name):
    os.makedirs(OUT, exist_ok=True)
    write_jpeg(card.convert("RGB"), os.path.join(OUT, name + ".jpg"))
    print("built", name)


def write_jpeg(im, path, most=500_000):
    """The best quality that stays under 500 KB: WhatsApp shows no picture for a card over 600 KB."""
    for quality in range(88, 60, -2):
        im.save(path, quality=quality, optimize=True, progressive=True)
        if os.path.getsize(path) <= most:
            return


# ------------------------------------------------------------------ the brand card (home page, Discord, anything else)
def brand_card():
    card = Image.new("RGBA", (W, H), (4, 4, 6, 255))
    card = glow(card, 760, 640, 640, 560, (255, 160, 30), 0.30)
    card = glow(card, 760, 600, 320, 320, (255, 214, 120), 0.16)
    card = glow(card, 2100, 1260, 900, 380, (190, 30, 40), 0.18)   # a ruby ember from below right, the site's accent
    card = embers(card)
    put_logo(card, 1080, 220, 90)
    title = ga.gold_title("BATTLETOWN", 300, 1180)
    card.alpha_composite(title, (1140, 250))
    text(card, "CLASS-BASED PVP ARENAS", 1215, 640, 84, CREAM, spacing=6)
    text(card, "16 classes  ·  4 modes  ·  player-built Maps", 1215, 765, 56, (215, 205, 190))
    pill(card, "play.battletown.store", 1205, 880, 92)
    save(card, "home")


def title_img(words, size, max_w=1500):
    """Gold lettering trimmed to what is drawn (gold_title centres it in a wide canvas), shrunk to fit max_w."""
    t = ga.gold_title(words, size, max_w + 400)
    t = t.crop(t.getbbox())
    if t.width > max_w:
        t = t.resize((max_w, round(t.height * max_w / t.width)), Image.LANCZOS)
    return t


def stack(card, eyebrow, title, line, title_size):
    """Words laid out from the bottom up, so a tall title never pushes the line into the pill:
    pill, then the line above it, then the title, then the small eyebrow over the title."""
    pill(card, "play.battletown.store", 140, 1050, 70)
    line_y = 935
    text(card, line, 150, line_y, 70, CREAM)
    t = title_img(title, title_size)
    solid = t.getchannel("A").point(lambda v: 255 if v > 200 else 0).getbbox()   # the letters, not their glow
    top = line_y - 40 - t.height
    card.alpha_composite(t, (150 - solid[0], top))
    if eyebrow:
        text(card, eyebrow, 150, top - 80, 56, (230, 222, 210), spacing=3)


def page_card(name, title, line, photo, title_size=240):
    card = photo_back(photo)
    put_logo(card, 300, 110, 70)
    stack(card, None, title, line, title_size)
    save(card, name)


def class_card(c, photo):
    accent = c["accent"]
    card = photo_back(photo, strength=0.95)
    # an accent wash from the left edge so each class card has its own colour
    card = glow(card, -200, H * 0.55, 1300, 900, ga.hex_rgb(accent) * 255, 0.30)
    put_logo(card, 280, 110, 70)
    stack(card, f"{c['hall'].upper()}  ·  {c['role'].upper()}", c["name"].upper(), c["tagline"], 270)
    save(card, "class-" + c["id"])


def source(group, name, accent):
    """The picture behind a card: the full-size raw still named in tools/photo-picks.json, graded like the site's
    photos; or, on a machine without the raw stills, the graded web photo. None when neither exists."""
    picks = json.load(open(os.path.join(SITE, "tools", "photo-picks.json")))
    raw = os.path.expanduser(picks["raw"])
    if group == "classes":
        cid, view = name.rsplit("-", 1)
        pick = picks["classes"].get(cid, {}).get(view)
    else:
        pick = picks.get(group, {}).get(name)
    if pick:
        p = pick if isinstance(pick, dict) else {"src": pick}
        path = os.path.join(raw, p["src"] + ".png")
        if os.path.exists(path):
            im = Image.open(path).convert("RGB")
            if "crop" in p:
                x, y, w, h = p["crop"]
                im = im.crop((round(x * im.width), round(y * im.height), round((x + w) * im.width), round((y + h) * im.height)))
            return gp.grade(ga.crop_to(im, W, H), p.get("accent") or accent)
    web = os.path.join(PHOTOS, group, name + ".webp")
    return Image.open(web).convert("RGB") if os.path.exists(web) else None


if __name__ == "__main__":
    brand_card()
    meta = os.path.join(SITE, "tools", "share-cards.json")   # written by generate-pages.py
    if os.path.exists(meta):
        spec = json.load(open(meta))
        for c in spec.get("classes", []):
            im = source(*c["photo"], c["accent"])
            if im is not None:
                class_card(c, im)
        for p in spec.get("pages", []):
            im = source(*p["photo"], p.get("accent"))
            if im is not None:
                page_card(p["name"], p["title"], p["line"], im)

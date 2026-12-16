"""Art for the BattleTown Discord server, which the website cannot set: a discord.gg link previews the server's own
icon, banner and invite background. Upload these in Discord: Server Settings > Server Profile (icon, banner) and
Server Settings > Invite Background (needs Boost Level 1; the banner needs Level 2).

    python3 tools/make-discord-art.py [OUT_DIR]

Writes icon.png (1024x1024; Discord crops it to a circle, so the crowned logo stays inside it), banner.png and
invite-background.png (1920x1080 each; the invite background must be exactly that size). Built from the same
helpers and raw stills as tools/make-share-cards.py.
"""
import importlib.util
import os
import sys

from PIL import Image

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("cards", os.path.join(SITE, "tools", "make-share-cards.py"))
cards = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cards)
ga = cards.ga


def icon(out):
    s = 1024
    im = Image.new("RGBA", (s, s), (4, 4, 6, 255))
    im = cards.glow(im, s / 2, s * 0.56, s * 0.42, s * 0.40, (255, 160, 30), 0.34)
    im = cards.glow(im, s / 2, s * 0.52, s * 0.22, s * 0.22, (255, 214, 120), 0.16)
    im = cards.embers(im, n=40, seed=3)
    cards.put_logo(im, 760, (s - 760) // 2, (s - 760) // 2 + 10)   # inside the circle Discord shows
    im.convert("RGB").save(os.path.join(out, "icon.png"), optimize=True)


def shade(im, cx, cy, rx, ry, strength):
    """A soft dark pool: the logo is blended 'lighter' (its file has a black backing), so it needs dark behind it."""
    import numpy as np
    yy, xx = np.mgrid[0:im.height, 0:im.width].astype(np.float32)
    g = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))[..., None] * strength
    a = np.asarray(im.convert("RGB")).astype(np.float32) * (1 - g)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")


def scene(group, name, accent, w=1920, h=1080):
    photo = cards.source(group, name, accent)
    return ga.crop_to(photo, w, h)


def banner(out):
    """Shown small above the channel list, with the server name over its top edge: one picture, the logo, no text."""
    im = scene("hub", "square", "#F5B82E").convert("RGBA")
    im = Image.alpha_composite(im, Image.new("RGBA", im.size, (0, 0, 0, 120)))
    im = shade(im, 960, 600, 520, 420, 0.92)
    im = cards.glow(im, 960, 620, 360, 300, (255, 160, 30), 0.26)
    cards.put_logo(im, 560, (1920 - 560) // 2, 330)
    im.convert("RGB").save(os.path.join(out, "banner.png"), optimize=True)


def invite_background(out):
    """Fills the screen behind the invite pop-up, which covers the middle: the Castle, with the logo kept off-centre."""
    im = scene("maps", "castle", None).convert("RGBA")
    im = Image.alpha_composite(im, Image.new("RGBA", im.size, (0, 0, 0, 70)))
    im = shade(im, 210, 210, 330, 300, 0.94)
    im = cards.glow(im, 210, 220, 200, 180, (255, 160, 30), 0.22)
    cards.put_logo(im, 300, 60, 60)
    im.convert("RGB").save(os.path.join(out, "invite-background.png"), optimize=True)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Documents/Minecraft/BattleTown/Discord-Art")
    os.makedirs(out, exist_ok=True)
    icon(out)
    banner(out)
    invite_background(out)
    for n in ("icon.png", "banner.png", "invite-background.png"):
        print(n, Image.open(os.path.join(out, n)).size)

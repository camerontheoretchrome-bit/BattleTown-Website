#!/usr/bin/env python3
"""Web-sized copies of the Tebex store's product pictures.

Tebex serves each package picture as the PNG uploaded to the panel, about 2 MB each, so the store page
pulled 30+ MB of pictures. This downloads every package picture once and saves two WebP sizes in
assets/img/store/ (480 and 960 px wide), named by a hash of the Tebex URL. tools/store-art.json maps each
Tebex URL to its copies; generate-pages.py hands that map to the store page, and store.js uses a copy when
the URL matches. A picture changed in the Tebex panel has a new URL, so the page falls back to Tebex's own
file until this is run again.

Run after changing a package picture in Tebex:  /usr/bin/python3 tools/store-art.py
"""
import concurrent.futures
import hashlib
import io
import json
import os
import re
import subprocess
import sys

from PIL import Image

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(SITE, "assets", "img", "store")
INDEX = os.path.join(SITE, "tools", "store-art.json")
WIDTHS = (480, 960)


def fetch(url, timeout=180):
    return subprocess.run(["curl", "-sSfL", "--max-time", str(timeout), "-A", "battletown-site-build", url],
                          check=True, capture_output=True).stdout


def token():
    src = open(os.path.join(SITE, "assets", "js", "config.js")).read()
    return re.search(r'tebexWebstoreToken:\s*"([^"]+)"', src).group(1)


def one(url):
    key = hashlib.sha1(url.encode()).hexdigest()[:12]
    names = {w: f"{key}-{w}.webp" for w in WIDTHS}
    if all(os.path.exists(os.path.join(OUT, n)) for n in names.values()):
        im = Image.open(os.path.join(OUT, names[WIDTHS[-1]]))
        return url, key, im.size
    im = Image.open(io.BytesIO(fetch(url)))
    im.load()
    im = im.convert("RGBA")
    for w, n in names.items():
        h = round(im.height * w / im.width)
        im.resize((w, h), Image.LANCZOS).save(os.path.join(OUT, n), "WEBP", quality=82, method=6)
    return url, key, (WIDTHS[-1], round(im.height * WIDTHS[-1] / im.width))


def main():
    os.makedirs(OUT, exist_ok=True)
    cats = json.loads(fetch(f"https://headless.tebex.io/api/accounts/{token()}/categories?includePackages=1", 30))["data"]
    names = {p["image"]: (p["name"], p.get("total_price")) for c in cats for p in c.get("packages", []) if p.get("image")}
    urls = sorted(names)
    index = {}
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        for fut in concurrent.futures.as_completed([pool.submit(one, u) for u in urls]):
            try:
                url, key, (w, h) = fut.result()
            except Exception as e:  # one slow picture must not stop the rest; the page uses Tebex's file for it
                print("skipped:", e, file=sys.stderr)
                continue
            index[url] = {"sm": f"/assets/img/store/{key}-{WIDTHS[0]}.webp",
                          "lg": f"/assets/img/store/{key}-{WIDTHS[1]}.webp", "w": w, "h": h,
                          "name": names[url][0], "price": names[url][1]}
    # Drop copies no package uses any more.
    keep = {os.path.basename(v[k]) for v in index.values() for k in ("sm", "lg")}
    for f in os.listdir(OUT):
        if f.endswith(".webp") and f not in keep:
            os.remove(os.path.join(OUT, f))
    with open(INDEX, "w") as f:
        json.dump(dict(sorted(index.items())), f, indent=1)
    # The category banners (painted titles) get a phone size next to the full one.
    for f in os.listdir(os.path.join(SITE, "assets", "img", "art")):
        if f.startswith("cat-") and f.endswith(".webp") and not f.endswith("-sm.webp"):
            src = os.path.join(SITE, "assets", "img", "art", f)
            im = Image.open(src)
            im.resize((840, round(im.height * 840 / im.width)), Image.LANCZOS).save(src[:-5] + "-sm.webp", "WEBP", quality=80, method=6)
    size = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
    print(f"{len(index)} of {len(urls)} pictures, {size // 1024} KB in assets/img/store")


if __name__ == "__main__":
    main()

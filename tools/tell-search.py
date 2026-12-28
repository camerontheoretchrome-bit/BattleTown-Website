"""Tells Bing and the other IndexNow search engines which pages changed. Free, no account. Google reads sitemap.xml by itself.

    python3 tools/tell-search.py        after a push, once the pages are live
"""
import glob
import json
import os
import re
import urllib.request

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
key = next(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(SITE, "*.txt")) if re.fullmatch(r"[0-9a-f]{32}\.txt", os.path.basename(p)))
urls = re.findall(r"<loc>([^<]+)", open(os.path.join(SITE, "sitemap.xml")).read())
body = json.dumps({"host": "battletown.store", "key": key, "urlList": urls}).encode()
req = urllib.request.Request("https://api.indexnow.org/indexnow", body, {"Content-Type": "application/json; charset=utf-8"})
with urllib.request.urlopen(req, timeout=20) as r:
    print(r.status, len(urls), "pages sent")

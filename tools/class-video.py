"""Puts a class's showcase on its page. Only for a video that is already public (BattleTown Art/POSTS/READY/NN-class/results.json says live).

    python3 tools/class-video.py acrobat warden        encodes assets/video/<class>-1080.mp4, -720.mp4 and the poster
    python3 tools/generate-pages.py                    the page finds them by name
"""
import glob
import json
import os
import subprocess
import sys

from PIL import Image

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
READY = os.path.join(os.path.dirname(SITE), "BattleTown Art/POSTS/READY")
OUT = os.path.join(SITE, "assets/video")
X264 = ["-c:v", "libx264", "-preset", "slow", "-crf", "28", "-tune", "film", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-movflags", "+faststart"]

os.makedirs(OUT, exist_ok=True)
for name in sys.argv[1:]:
    folder = next(d for box in (READY, READY.replace("READY", "PUBLISHED")) for d in glob.glob(os.path.join(box, "[0-9][0-9]-" + name)))
    results = json.load(open(os.path.join(folder, "results.json")))
    if not any(isinstance(r, dict) and r.get("live") for r in results.values()):
        sys.exit(name + " is not public yet: nothing done")
    src = os.path.join(folder, name + "-wide.mp4")
    ff = ["nice", "-n", "10", "ffmpeg", "-v", "error", "-y", "-i", src]
    subprocess.run(ff + X264 + ["-b:a", "112k", os.path.join(OUT, name + "-1080.mp4")], check=True)
    subprocess.run(ff + ["-vf", "scale=1280:720:flags=lanczos"] + X264 + ["-b:a", "96k", os.path.join(OUT, name + "-720.mp4")], check=True)
    Image.open(os.path.join(folder, name + "-wide-cover.jpg")).convert("RGB").save(os.path.join(OUT, name + "-poster.webp"), quality=80)
    seconds = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True, check=True).stdout
    public = [r for r in results.values() if isinstance(r, dict) and r.get("live")]
    title = next(w for r in results.values() if isinstance(r, dict) for w in r.get("was") or [] if w)
    # What Google's video search is told.
    json.dump({"title": title, "date": min(r["scheduled_for"] for r in public)[:10], "seconds": round(float(seconds))},
              open(os.path.join(OUT, name + ".json"), "w"), ensure_ascii=False)
    print(name, *["%.1f MB" % (os.path.getsize(p) / 1e6) for p in sorted(glob.glob(os.path.join(OUT, name + "-*.mp4")))])

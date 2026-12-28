# Website video: recipe and rules

The homepage can show one gameplay video under the hero (`WATCH_VIDEO` in `generate-pages.py`, off by default).
A Knight showcase went up on 16 Dec 2026 and came down the same day: the showcase format is still being improved,
so **only a final, approved cut goes on the site**. Socials need their own approval.

## Rules
- Only a cut Cameron has approved for the website, by name and version.
- Honest caption: say it was filmed in the test lab with bot fighters if it was; never imply human players.
  Copy the honesty facts from the cut's `EDIT.md` (real speed, nothing reordered, nothing shown twice).
- Watch the whole cut before publishing (see the showcase self-review list in the film-lab PLAYBOOK).
- Use the 16:9 cut for the site; the 9:16 one is for Shorts/Reels.

## Encode (source: the cut's `clip-16x9.mp4`, 1080p60)
Run at normal priority only when nothing is filming; otherwise `nice -n 15 taskpolicy -b` (much slower).

    ffmpeg -i clip-16x9.mp4 -c:v libx264 -preset slow -crf 28 -tune film -profile:v high -pix_fmt yuv420p \
      -r 30 -c:a aac -b:a 112k -movflags +faststart assets/video/<name>-1080.mp4
    ffmpeg -i clip-16x9.mp4 -c:v libx264 -preset slow -crf 28 -tune film -profile:v high -pix_fmt yuv420p \
      -vf scale=1280:720:flags=lanczos -r 30 -c:a aac -b:a 96k -movflags +faststart assets/video/<name>-720.mp4

CRF 28 at 30 fps looked the same as CRF 25-26 on the HUD text and pixel art (25 s: about 12 MB and 7 MB).
Poster: one action frame, `ffmpeg -ss <t> -i clip-16x9.mp4 -frames:v 1`, saved as 1920 webp q80 (~100 KB).
Avoid frames where the cut's own gold "payoff" border is on screen if the page frame already has one.

## Player (already in site.js / site.css, inert until the section exists)
- Nothing downloads until the section scrolls near; 1080p for screens >= 1400 device px, 720p for phones and Save-Data.
- Plays muted while >= 35% on screen, pauses off screen; reduced motion gets a play button instead.
- "Sound on" unmutes and pauses the site soundtrack (events `bt:quiet` / `bt:music`).

## Class showcases (28 Dec 2026)
- `python3 tools/class-video.py <class>` then `generate-pages.py`: the video appears on that class's page. It refuses a class whose video isn't public yet.
- The homepage plays the Acrobat (`WATCH_VIDEO`). Every showcase ends on "Which class are you?", so the button under it is the quiz.
- No "test bots" line (Cameron, 13 Dec), and never call the fighters real players.

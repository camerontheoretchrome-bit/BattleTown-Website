# BattleTown website

The public website at **https://battletown.store**, served by GitHub Pages from the `main` branch of this repo. It is a plain static site: no build step, no cookies, no secrets. Visits are counted with cookieless GoatCounter (page paths only).

## Pages

| URL | File | What it shows |
|---|---|---|
| `/` | `index.html` | Logo, `play.battletown.store` with a copy button, Java 26.3 or newer, alpha date, Discord |
| `/classes/` | `classes/index.html` | The 16 classes |
| `/quiz/`, `/quiz/<class>/` | `quiz/` + `assets/js/quiz.js` | Which class are you? Three taps; each result has its own link preview. Questions: `QUIZ` in the generator |
| `/join/`, `/play/`, `/discord/` | Short addresses to say in a video. They only send you on. |
| `/vs/?NAME` | A player's invite. The game's COPY INVITE LINK makes it. |
| `/modes/` | `modes/index.html` | Duel, Free For All, Team Deathmatch, Last Alive |
| `/maps/` | `maps/index.html` | Official Maps, building your own Map, Map sizes |
| `/store/` | `store/index.html` + `assets/js/store.js` | Live Tebex Headless store: packages, basket, checkout on Tebex |
| `/store/thanks/` | `store/thanks/index.html` | Where Tebex sends buyers after paying |
| `/rules/` | `rules/index.html` | Server Rules (`#rules`), Terms (`#terms`), Privacy (`#privacy`) |
| 404 | `404.html` | Page not found |

## Look and feel (4 Nov redesign)

- **Type and colour:** gold block headings in Lilita One (self-hosted in `assets/fonts/`, OFL licence) with a stepped brown extrusion that echoes the logo, on near-black with ruby accents.
- **Art:** `assets/img/classes/` are graded crops of Cameron's in-game class shrine shots from the Warriors Hall and Mages Hall (`~/Documents/BattleTown Art/IG POSTS/<Class>/`), and `assets/img/art/cat-bundles.webp` is a Battle Bundles banner built from his Deals and Winterfest art. Both come from `tools/grade-art.py` (contrast, saturation, split tone, bloom, a light leak in the class colour, vignette, sharpening); re-run it after changing a pick. `assets/img/art/` holds his store banners and category art (`STORE BACKGROUNDS`, `DEALS`, `COLLECTIONS`, `XP BOOSTS`). The `CONCEPT ART` folder is screenshots of another server and must not be used.
- **In-game photos (`assets/img/photos/`):** shader stills (Complementary Reimagined, HUD hidden, 3200x1800) shot in the private Film Lab copy of the server with `BattleTown-HQ/film-lab/stills.py` (a spectator camera client that teleports by RCON and screenshots). The raw stills stay outside the repo in `BT-film-lab/stills-<date>/raw/`; `tools/photo-picks.json` says which still fills each slot (four views per class: up close, armour, weapons, class pad; one per Map; one per Hub place). `tools/grade-photos.py` grades them and writes 1920 px and 640 px WebP copies. Pages fall back to the older art for any photo not made yet. On the Classes page the armour, weapons and pad views sit in the right of the slide (`img.is-side`) because they are framed on the stand.
- **Link previews (`assets/img/share/`):** every page has its own 2400x1260 card for Discord, iMessage, X and the rest: `home.jpg` is the brand card (crowned logo on black with gold glow), and each class, Classes, Modes, Maps, Store and Leaderboards get a photo card. `tools/make-share-cards.py` builds them from the raw stills named in the picks, reading the titles from `tools/share-cards.json`, which `generate-pages.py` writes. Order after new photos: `grade-photos.py`, `generate-pages.py`, `make-share-cards.py`, then `generate-pages.py` again so pages point at the new cards. Discord caches a link's preview for a while, so an old card can show for a day.
- **Discord art:** a discord.gg link previews the Discord server's own icon, banner and invite background, not the website. `tools/make-discord-art.py` builds them (icon 1024x1024 kept inside Discord's circle, banner and invite background 1920x1080) into `~/Documents/Minecraft/BattleTown/Discord-Art/` for upload in Discord's Server Settings (invite background needs Boost Level 1, banner Level 2).
- **Motion (`assets/js/site.js`):** rising ember particles, a crossfading class-hall slideshow behind the hero, scroll reveals, pointer tilt on cards, a scroll progress bar, page-to-page view transitions, and a coin burst on Copy. Everything turns off for visitors who ask their system for reduced motion.
- **Live bits:** a server status pill (the plugin feed when it answers, else public `api.mcsrvstat.us`). The status, online list, totals, podium and recent matches re-read every minute while the tab is visible (`BT_every` in `site.js`); the Discord count every 5 minutes. Leaderboard tables and profiles load once per visit.
- **Music:** four BattleTown Hub tracks in `assets/audio/`. They play only after the visitor taps the player, and keep playing across pages within the same visit.
- **Classes page (`assets/js/classes.js`):** a showcase that shows one class at a time, recolours to its accent, and supports arrows, keys, swipe and `#class` links. Without JavaScript the classes stack.
- **Store:** category banners, a coin that flies into the basket, and a basket button on phones.
- **Phones:** the nav becomes a full-screen menu.

## Changing a page

Every HTML page is written by `tools/generate-pages.py`. Edit the words there, then run:

```bash
python3 tools/generate-pages.py
```

Commit the script and the HTML together. Do not hand-edit the HTML files, or the next run will overwrite your change.

Game words are read from the game itself: the class cards (motto, role, weapons, abilities, Warriors Hall / Mages Hall) from `ClassCards.java`, hearts from the live `classes.yml`, and the Rules, Terms and Privacy text from the plugin's `RulesDocuments.java` (`~/Documents/BattleTown-Plugin/src/main/java/me/camerontheoret/battletown/hub/rules/`). When any of those change in game, run the script again so the website matches. It also writes `sitemap.xml` and `robots.txt` and adds a content hash to every CSS/JS link. `tools/grade-art.py` builds the graded images, the Battle Bundles banner, and `favicon.ico` (link previews now come from `tools/make-share-cards.py`).

**Words to use (from the game):** Warriors Hall (Warriors & Hunters) and Mages Hall (Mages & Specialists), never "Class Hall 1/2"; Map, never plot; Community Map for an approved player Map; BattleBucks (currency) and Money (everyday word); `/store` opens the store in game; Battle Plaza, Cosmetic Shop, Creative Shop, Leaderboards, Sky Spirals, Hub Guide.

Styles are in `assets/css/site.css`. The shared script (effects, copy button, menu, status, music) is `assets/js/site.js`.

## Logo

`assets/img/logo-*` are straight resizes of `BattleTown-Plugin/assets/battletown-logo-4k-transparent.png`. That art has a black background, so the page shows it with `mix-blend-mode: lighten` on a black hero. Never redraw or recolour the logo.

## Later phases

`assets/js/config.js` holds the settings the next phases need. Everything in it is public.

- **Phase 2, store (Tebex Headless): live.** `tebexWebstoreToken` holds the store's *public* token. `assets/js/store.js` reads packages from `https://headless.tebex.io/api/accounts/{token}/categories?includePackages=1`, creates a basket for the buyer's Minecraft name (Tebex checks the name and attaches the UUID), adds packages (quantity 1 each), and sends the buyer to the basket's `links.checkout` on `pay.tebex.io`. Tebex stays merchant of record and runs the same package commands as an in-game purchase. Products, prices, images and descriptions all come from the Tebex panel, so editing a package there changes the site. The basket is remembered in the browser's localStorage (`bt-store-basket`). In-game BUY buttons open `/store/?name=PLAYER&add=PACKAGE`: the store makes the basket for that name, adds the package, cleans the link and shows the basket ready for checkout (plugin `money-store.yml` `website-checkout`). The Tebex private key never goes in this repo. If the token is emptied, the page falls back to "buy in game with /store".
- **Phase 3, live stats.** The plugin serves a read-only JSON feed on an HTTPS address (for example `https://api.battletown.store/stats.json` behind Bloom's reverse proxy). Put it in `statsFeedUrl`, add a `stats/` page and `assets/js/stats.js` that read it. GitHub Pages is HTTPS, so the feed must be HTTPS too.

## Domain

DNS is at Namecheap (Advanced DNS) for `battletown.store`:

| Type | Host | Value |
|---|---|---|
| A | `@` | 185.199.108.153 |
| A | `@` | 185.199.109.153 |
| A | `@` | 185.199.110.153 |
| A | `@` | 185.199.111.153 |
| AAAA | `@` | 2606:50c0:8000::153 |
| AAAA | `@` | 2606:50c0:8001::153 |
| AAAA | `@` | 2606:50c0:8002::153 |
| AAAA | `@` | 2606:50c0:8003::153 |
| CNAME | `www` | `camerontheoretchrome-bit.github.io.` |
| A | `play` | 204.77.5.104 (the Minecraft server on Bloom; not part of the website) |

The `CNAME` file in this repo tells GitHub Pages the site's domain.

## Preview on the Mac

```bash
python3 -m http.server 8765
```

Then open http://127.0.0.1:8765/. The store works from the preview too, but Tebex sends you back to 127.0.0.1 after checkout.

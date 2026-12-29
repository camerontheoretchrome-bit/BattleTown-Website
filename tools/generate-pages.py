"""Writes every HTML page of the BattleTown website.

The pages are plain HTML, so GitHub Pages serves them as they are. This
script is their source: change the words here, run it, and commit both.

    python3 tools/generate-pages.py

Game words are read straight from the game, so the website always says
what the game says. Run this again whenever one of these changes:

  RulesDocuments.java  the Rules, Terms and Privacy text (/rules)
  ClassCards.java      every class card: motto, role, weapons, abilities, hall
                       (read from class-facts.json instead when it exists; see CLASS_FACTS_CANDIDATES)
  classes.yml          max health (the live server config)

It also writes sitemap.xml and robots.txt, and stamps every CSS/JS link
with a content hash so visitors get changes straight away.
"""
import hashlib
import time
import html
import json
import os
import re

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN_SRC = os.path.expanduser("~/Documents/BattleTown-Plugin/src/main/java/me/camerontheoret/battletown")
RULES_JAVA = os.path.join(PLUGIN_SRC, "hub/rules/RulesDocuments.java")
CLASS_CARDS_JAVA = os.path.join(PLUGIN_SRC, "classhall/ClassCards.java")
CLASS_COMBOS_JAVA = os.path.join(PLUGIN_SRC, "classhall/ClassCombos.java")
COUNTER_TIPS_JAVA = os.path.join(PLUGIN_SRC, "presentation/CounterTips.java")
RATINGS_PY = os.path.expanduser("~/Documents/Minecraft/BattleTown/BattleTown-HQ/film-lab/classreel/ratings.py")
CLASSES_YML = os.path.expanduser("~/Documents/BattleTown-Server/plugins/BattleTown/classes.yml")
SITE_URL = "https://battletown.store"
MAPS_YML = os.path.expanduser("~/Documents/BattleTown-Server/plugins/BattleTown/maps.yml")
PAGES = []

# Visitor stats (GoatCounter: free, no cookies). Paste the site code from
# goatcounter.com here (for https://battletown.goatcounter.com, "battletown")
# and run this script. Empty = no visitor stats at all.
GOATCOUNTER_CODE = "battletown"

NAV = [("/", "Home"), ("/classes/", "Classes"), ("/modes/", "Game modes"),
       ("/maps/", "Maps"), ("/leaderboards/", "Leaderboards"), ("/store/", "Store"), ("/rules/", "Rules")]

DISCORD = "https://discord.gg/trSB8HCrTM"
ADDRESS = "play.battletown.store"

# Official accounts, in the order they show. Icons are Simple Icons (CC0) in assets/img/social/.
# Discord uses the public invite: a discord.com/channels/... link only opens for people already in the server.
SOCIALS = [
    dict(name="Discord", url=DISCORD, icon="discord", handle="discord.gg/trSB8HCrTM", cta="Join the server",
         blurb="Chat with players, find a squad, get help and hear news first."),
    dict(name="YouTube", url="https://www.youtube.com/@battletowntm", icon="youtube", handle="@battletowntm", cta="Subscribe",
         blurb="Trailers, guides and the best fights."),
    dict(name="TikTok", url="https://www.tiktok.com/@battletowntm", icon="tiktok", handle="@battletowntm", cta="Follow",
         blurb="Quick clips straight from the arenas."),
    dict(name="Instagram", url="https://www.instagram.com/battletowntm/", icon="instagram", handle="@battletowntm", cta="Follow",
         blurb="Class art, sneak peeks and screenshots."),
    dict(name="X", url="https://x.com/BattleTowntm", icon="x", handle="@BattleTowntm", cta="Follow",
         blurb="Updates, patch notes and server news."),
    dict(name="Reddit", url="https://www.reddit.com/user/BattleTownTM/", icon="reddit", handle="u/BattleTownTM", cta="Follow",
         blurb="Posts, feedback and discussion."),
]


def asset(path):
    """A site path with ?v=<content hash>, so browsers fetch changed files."""
    with open(os.path.join(SITE, path.lstrip("/")), "rb") as f:
        return path + "?v=" + hashlib.sha1(f.read()).hexdigest()[:8]


JSON_LD = """<script type="application/ld+json">{"@context":"https://schema.org","@type":"VideoGame","name":"BattleTown","url":"https://battletown.store/","description":"Class-based PvP arenas for Minecraft: Java Edition 26.3 or newer, with 16 classes, four game modes and player-built Maps.","image":"https://battletown.store/assets/img/share/home.jpg","gamePlatform":"Minecraft: Java Edition","genre":["PvP","Arena"],"playMode":"MultiPlayer","sameAs":SAME_AS}</script>"""


JSON_LD = JSON_LD.replace("SAME_AS", "[" + ",".join(f'"{s["url"]}"' for s in SOCIALS) + "]")
JSON_LD += ('<script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization","name":"BattleTown",'
            '"url":"https://battletown.store/","logo":"https://battletown.store/assets/img/icon-192.png",'
            '"email":"support@battletown.store","sameAs":[' + ",".join(f'"{s["url"]}"' for s in SOCIALS) + ']}</script>')


def social_icon(icon):
    with open(os.path.join(SITE, "assets", "img", "social", icon + ".svg")) as f:
        path = re.search(r'<path d="([^"]+)"', f.read()).group(1)
    return f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{path}"/></svg>'


def social_links(label="BattleTown on social media"):
    """A compact row of icon links (the footer); each lights up in its brand colour."""
    links = "".join(f'<a class="is-{s["icon"]}" href="{s["url"]}" aria-label="BattleTown on {s["name"]}" title="{s["name"]}" '
                    f'target="_blank" rel="noopener me">{social_icon(s["icon"])}</a>' for s in SOCIALS)
    return f'<nav class="socials" aria-label="{label}">{links}</nav>'


def social_cards():
    """The home page's community wall: one big branded card per account."""
    cards = []
    for i, s in enumerate(SOCIALS):
        live = ' <span class="social-live" data-discord-live hidden></span>' if s["icon"] == "discord" else ""
        cards.append(f'''          <a class="social-card is-{s["icon"]} tilt reveal" style="--delay: {i * 0.07:.2f}s" href="{s["url"]}" target="_blank" rel="noopener me">
            <span class="social-mark" aria-hidden="true">{social_icon(s["icon"])}</span>
            <span class="social-icon">{social_icon(s["icon"])}</span>
            <span class="social-name">{s["name"]}</span>
            <span class="social-handle">{s["handle"]}{live}</span>
            <span class="social-blurb">{s["blurb"]}</span>
            <span class="social-cta">{s["cta"]} <span aria-hidden="true">→</span></span>
          </a>''')
    return "\n".join(cards)


# A player's name must never reach the visitor counter: the Privacy Policy promises it. Left alone, count.js sends the live
# title, the referrer and everything after the ?, which hold the name on a profile (/player/?name=NAME) and an in-game BUY
# (/store/?name=NAME&add=ID). So each page gives its own fixed path and title (the 404 page too, whatever was typed), this
# site is never the referrer, and another site is cut to its home address. Our own utm tags are all it may see of a link:
# if there's anything else after the ?, BT_count sends the visit instead of count.js, with the tags and without the rest.
# (The head's referrer tag is what browsers do today; it stops an old one sending the whole address.)
GOATCOUNTER_JS = r"""var BT_TAGS = (location.search.match(/[?&]utm_\w+=[\w.%+-]*/g) || []).join("");
    window.goatcounter = {
      path: PAGE_PATH, title: PAGE_TITLE,
      referrer: function (r) { r = r.split("/", 3).join("/"); return r === location.origin ? "" : r && r + "/"; },
      no_onload: BT_TAGS !== location.search
    };
    function BT_count() {
      var g = window.goatcounter;
      if (!g.no_onload || !g.filter || g.filter()) { return; }
      if (document.hidden) { document.addEventListener("visibilitychange", BT_count, { once: true }); return; }
      navigator.sendBeacon(g.url().split("&").filter(function (part) { return /(^|\?)(p|t|r|s|b|rnd)=/.test(part); }).join("&") +
        (BT_TAGS && "&q=" + encodeURIComponent("?" + BT_TAGS.slice(1))));
    }"""


def goatcounter_tag(path, title):
    if not GOATCOUNTER_CODE:
        return ""
    js = GOATCOUNTER_JS.replace("PAGE_PATH", json.dumps(path)).replace("PAGE_TITLE", json.dumps(title, ensure_ascii=False))
    return (f'  <script>\n    {js}\n  </script>\n'
            f'  <script data-goatcounter="https://{GOATCOUNTER_CODE}.goatcounter.com/count" async src="https://gc.zgo.at/count.js" onload="BT_count()"></script>\n')


SOCIAL_CARD = "https://battletown.store/assets/img/share/home.jpg"
# Every card is 2400x1260 (tools/make-share-cards.py). Size, type and alt text let Discord, X, iMessage and others
# show the big card at once instead of a small thumbnail.
def share_meta(image, alt):
    if "/assets/img/share/" not in image:
        return f"""
  <meta name="twitter:image" content="{image}">"""
    return f"""
  <meta property="og:image:secure_url" content="{image}">
  <meta property="og:image:width" content="2400">
  <meta property="og:image:height" content="1260">
  <meta property="og:image:type" content="image/jpeg">
  <meta property="og:image:alt" content="{html.escape(alt)}">
  <meta name="twitter:image" content="{image}">
  <meta name="twitter:image:alt" content="{html.escape(alt)}">"""


def page(path, title, description, body, scripts=(), canonical=None, share_title=None, image=SOCIAL_CARD, image_alt="BattleTown: class-based PvP arenas for Minecraft Java. play.battletown.store"):
    if path not in ("/404", "/store/thanks/", "/player/") and not canonical:
        PAGES.append(path)
    nav = "\n".join(f'        <a href="{href}">{label}</a>' for href, label in NAV)
    extra_scripts = "".join(f'  <script src="{asset(src)}"></script>\n' for src in scripts)
    # Phones: Play sits beside the menu button. Not on the home page, where it would point at the page you're on.
    play = "" if path == "/" else '      <div class="header-play"><a class="btn btn-small" href="/#join">Play</a></div>\n'
    full_title = "BattleTown · Class-based PvP Minecraft Server" if title is None else f"{title} · BattleTown"
    out = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <title>{full_title}</title>
  <meta name="description" content="{html.escape(description)}">
  <meta name="theme-color" content="#07070a">
  <meta name="referrer" content="strict-origin-when-cross-origin">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{html.escape(share_title or full_title)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:image" content="{image}">{share_meta(image, image_alt)}
  <meta property="og:url" content="https://battletown.store{path}">
  <meta property="og:site_name" content="BattleTown">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:site" content="@BattleTowntm">
  <meta name="twitter:title" content="{html.escape(share_title or full_title)}">
  <meta name="twitter:description" content="{html.escape(description)}">
{'' if path == '/404' else f'  <link rel="canonical" href="https://battletown.store{canonical or path}">'}
  <link rel="icon" href="/favicon.ico" sizes="any">
  <link rel="icon" href="/assets/img/icon-32.png" sizes="32x32">
  <link rel="apple-touch-icon" href="/assets/img/icon-180.png">
  <link rel="manifest" href="/site.webmanifest">
  <link rel="preload" href="/assets/fonts/lilita-one-latin.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="{asset('/assets/css/site.css')}">
  <script>document.documentElement.classList.add("js");setTimeout(function(){{if(!window.BT_READY)document.documentElement.classList.remove("js")}},4000);</script>
  {JSON_LD if path == "/" else ""}
</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <div class="progress" aria-hidden="true"></div>
  <header class="site-header">
    <div class="wrap">
      <a class="brand" href="/"><img src="/assets/img/icon-96.webp" alt="" width="38" height="38">BattleTown</a>
{play}      <button class="menu-btn" type="button" aria-expanded="false" aria-controls="main-nav" aria-label="Menu"><span></span><span></span><span></span></button>
      <nav class="nav" id="main-nav" aria-label="Main">
{nav}
        <a class="nav-play" href="/#join">Play now</a>
      </nav>
    </div>
  </header>

  <main id="main">
{body}
  </main>

  <footer class="site-footer">
    <div class="wrap">
      <div class="footer-brand">
        <img src="/assets/img/icon-96.webp" alt="" width="52" height="52" loading="lazy">
        <p><strong>BattleTown</strong><br><code>{ADDRESS}</code> · Minecraft Java 26.3 or newer</p>
      </div>
      {social_links()}
      <nav aria-label="Footer">
        <a href="{DISCORD}">Discord</a>
        <a href="/leaderboards/">Leaderboards</a>
        <a href="/store/">Store</a>
        <a href="/rules/">Server Rules</a>
        <a href="/rules/#terms">Terms</a>
        <a href="/rules/#privacy">Privacy</a>
        <a href="/whats-new/">What's new</a>
        <a href="mailto:support@battletown.store">Contact</a>
      </nav>
      <p>Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft.</p>
    </div>
  </footer>

  <script src="{asset('/assets/js/config.js')}"></script>
  <script src="{asset('/assets/js/site.js')}"></script>
{goatcounter_tag(path, full_title)}
{extra_scripts}</body>
</html>
"""
    dest = os.path.join(SITE, path.strip("/"), "index.html") if path != "/404" else os.path.join(SITE, "404.html")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "w") as f:
        f.write(out)


def ip_box():
    return f"""<div class="ip-box">
          <code>{ADDRESS}</code>
          <button class="copy-btn" type="button" data-copy="{ADDRESS}" aria-label="Copy the server address">Copy</button>
        </div>
        <button class="btn btn-ghost send-pc" type="button" data-send-pc hidden>Send to my computer</button>"""


# ---------------------------------------------------------------- Classes
# Read from the game itself: ClassCards.java (the Class Hall card for every
# class) and classes.yml (max health).

HALLS = {"Warriors Hall": "Warriors & Hunters", "Mages Hall": "Mages & Specialists"}


def _balanced(text, i):
    """Index just past the ")" that closes the "(" at text[i], skipping strings."""
    depth, j, in_str = 0, i, False
    while j < len(text):
        c = text[j]
        if in_str:
            if c == "\\":
                j += 1
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    raise ValueError("unbalanced parentheses")


def _strings(text):
    return [java_string(m) for m in re.findall(r'"((?:[^"\\]|\\.)*)"', text)]


# Card placeholders ({counter}, {backstab}, ...) filled exactly as the game's
# ClassCardNumbers does: classes.yml HP x the live combat.damage-multiplier,
# printed as hearts (AbilityNumbers.hearts).
CONFIG_YML = os.path.expanduser("~/Documents/BattleTown-Server/plugins/BattleTown/config.yml")
CARD_NUMBERS = {
    "counter": ("duelist", ["counter", "damage"], 8.5),
    "backstab": ("assassin", ["backstab", "bonus-damage"], 5.0),
    "combustion": ("pyromancer", ["combustion", "damage", "amount"], 4.4),
    "thrust": ("lancer", ["counterthrust", "damage"], 4.0),
    "thrust_counter": ("lancer", ["counterthrust", "counter-damage"], 6.5),
    "meteor": ("acrobat", ["meteor-strike", "primary", "fixed-bonus-damage"], 2.0),
    "vanish": ("assassin", ["vanish", "duration-seconds"], 6.0),
}
CARD_SECONDS = {"vanish"}  # durations: printed as seconds, no damage dial (AbilityNumbers.seconds)


def _seconds(value):
    number = ("%.1f" % max(0.0, value)).rstrip("0").rstrip(".")
    return "1 second" if number == "1" else number + " seconds"


def _hearts(hp):
    hearts = max(0.0, hp) / 2.0
    quarters = hearts * 4.0
    if abs(quarters - round(quarters)) < 1e-6:
        number = ("%.2f" % (round(quarters) / 4.0)).rstrip("0").rstrip(".")
    else:
        number = ("%.1f" % hearts).rstrip("0").rstrip(".")
    return "1 heart" if number == "1" else number + " hearts"


def fill_card_numbers(text):
    import yaml
    classes = yaml.safe_load(open(CLASSES_YML))["classes"]
    dial = float(yaml.safe_load(open(CONFIG_YML))["combat"]["damage-multiplier"])

    def one(match):
        key = match.group(1)
        if key not in CARD_NUMBERS:
            raise ValueError("card placeholder the website can't fill: {%s}" % key)
        cls, path, default = CARD_NUMBERS[key]
        node = classes[cls]["abilities"]
        for part in path:
            node = node.get(part) if isinstance(node, dict) else None
        value = default if node is None else float(node)
        return _seconds(value) if key in CARD_SECONDS else _hearts(value * dial)

    return re.sub(r"\{([a-z_]+)\}", one, text)


def parse_class_combos():
    """What each class's abilities do when they meet another's: the COMBOS part of the class page in game."""
    src = open(CLASS_COMBOS_JAVA).read()
    return {m.group(1): [java_string(x) for x in _strings(m.group(2))]
            for m in re.finditer(r'"([a-z]+)", List\.of\((.*?)\)(?=,\s*"[a-z]+", List|\s*\);)', src, re.S)}


def parse_class_cards():
    src = open(CLASS_CARDS_JAVA).read()
    body = src[src.index("private static Map<String, ClassCard> build()"):]
    halls = [(m.start(), m.group(1)) for m in re.finditer(r"//[^\n]*\((Warriors Hall|Mages Hall)\)", body)]
    cards = []
    for m in re.finditer(r"\bput\(\s*cards,", body):
        open_at = body.index("(", m.start())
        block = body[open_at + 1:_balanced(body, open_at) - 1]
        lists = []
        for lm in re.finditer(r"List\.of\(", block):
            if any(a <= lm.start() < b for a, b in lists):
                continue
            o = lm.end() - 1
            lists.append((lm.start(), _balanced(block, o)))
        head = _strings(block[:lists[0][0]])
        weapons = _strings(block[lists[0][0]:lists[0][1]])
        supplies = _strings(block[lists[1][0]:lists[1][1]])
        abilities = re.findall(r'new Ability\(\s*"((?:[^"\\]|\\.)*)",\s*"((?:[^"\\]|\\.)*)"\s*\)', block[lists[2][0]:lists[2][1]])
        colour = "#" + re.search(r"0x([0-9A-Fa-f]{6})", block[lists[2][1]:]).group(1).upper()
        hall = [h for at, h in halls if at < m.start()][-1]
        cid, name, tagline, role, playstyle = head[:5]
        cards.append({
            "id": cid, "name": name, "tagline": tagline, "role": role, "playstyle": playstyle,
            "weapons": weapons, "supplies": supplies,
            "abilities": [(java_string(a), fill_card_numbers(java_string(b))) for a, b in abilities],
            "colour": colour, "hall": hall,
        })
    return cards


def parse_hearts():
    hearts, current = {}, None
    for line in open(CLASSES_YML):
        top = re.match(r"^  ([a-z_]+):\s*$", line)
        if top:
            current = top.group(1)
            continue
        health = re.match(r"^\s+max-health:\s*([0-9.]+)", line)
        if health and current and current not in hearts:
            hearts[current] = float(health.group(1)) / 2
    return hearts


def java_string(s):
    return s.replace('\\"', '"').replace("\\\\", "\\")


# class-facts.json, exported by the plugin (./gradlew classFacts -PclassFactsOut=...), is the one source of
# class text with live numbers already filled in. Used when present: $BT_CLASS_FACTS, then tools/class-facts.json,
# then the plugin's build/class-facts.json. Without it, the ClassCards.java parse above is used as before.
CLASS_FACTS_CANDIDATES = [os.environ.get("BT_CLASS_FACTS"),
                          os.path.join(SITE, "tools", "class-facts.json"),
                          os.path.expanduser("~/Documents/BattleTown-Plugin/build/class-facts.json")]
# The site's class order (as ClassCards.java lists them); unknown ids go last in export order.
CARD_ORDER = ["knight", "berserker", "guardian", "ranger", "lancer", "duelist", "assassin", "poseidon",
              "warden", "frostborn", "pyromancer", "alchemist", "stormcaller", "necromancer", "geomancer", "acrobat"]


def load_class_facts():
    path = next((p for p in CLASS_FACTS_CANDIDATES if p and os.path.isfile(p)), None)
    if not path:
        return None
    facts = json.load(open(path))["classes"]
    rank = {cid: i for i, cid in enumerate(CARD_ORDER)}
    facts.sort(key=lambda c: rank.get(c["id"], len(CARD_ORDER)))
    return [{"id": c["id"], "name": c["name"], "tagline": c["motto"], "role": c["role"],
             "playstyle": c["playstyle"], "weapons": c.get("guide_weapons") or c["weapons"], "supplies": c["supplies"],
             "abilities": [(a["name"], a["text"]) for a in c["abilities"]],
             # key and live cooldown per ability (cooldown None: the plugin gives it none)
             "ability_meta": [(a.get("key"), a.get("effective_cooldown_s")) for a in c["abilities"]],
             "passives": [p["name"] for p in c.get("passives", []) if p.get("name")],
             "colour": c["colour"].upper(), "hall": c["hall"]} for c in facts]


CARDS = load_class_facts() or parse_class_cards()
HEARTS = parse_hearts()
assert len(CARDS) == 16, len(CARDS)


def hearts_text(cid):
    h = HEARTS.get(cid, 10)
    return f"{h:g} hearts"


def weapon_name(w):
    """"Oathkeeper [Iron Sword]" -> ("Oathkeeper", "Iron Sword")."""
    m = re.match(r"(.*?)\s*\[(.*)\]$", w)
    return (m.group(1), m.group(2)) if m else (w, "")


def accent(card):
    # Ranger's dark green needs a lighter tint to read on black.
    return "#5FAE5D" if card["id"] == "ranger" else card["colour"]


# ---------------------------------------------------------------- In-game photos (tools/grade-photos.py)
PHOTO_DIR = os.path.join(SITE, "assets", "img", "photos")
SHARE_DIR = os.path.join(SITE, "assets", "img", "share")


def photo(group, name, thumb=False):
    """URL of a graded in-game photo, or None when it has not been made yet (pages then fall back)."""
    rel = f"/assets/img/photos/{group}/{name}{'-thumb' if thumb else ''}.webp"
    return rel if os.path.exists(os.path.join(SITE, rel.lstrip("/"))) else None


def widths(thumb, full):
    """srcset for a card photo: the 640 thumb, the 1280 middle size (when made) and the 1920 full photo."""
    md = full[:-5] + "-md.webp" if full else None
    mid = f", {md} 1280w" if md and os.path.exists(os.path.join(SITE, md.lstrip("/"))) else ""
    return f"{thumb} 640w{mid}, {full} 1920w"


def srcset(group, name):
    """A thumb (640w), a middle size and the full photo (1920w): sharp on Retina without loading 1920 for a card."""
    return f'src="{photo(group, name)}" srcset="{widths(photo(group, name, True), photo(group, name))}"'


def xl(url):
    """The 2560 version of a 1920 photo or shrine art URL, when it exists (tools/grade-photos.py, grade-art.py)."""
    if not url:
        return None
    rel = url[:-5] + "-xl.webp"
    return rel if os.path.exists(os.path.join(SITE, rel.lstrip("/"))) else None


def big(url, attr="src", width=1920, middle=False):
    """src/srcset for a photo shown large: the 1920 (or 1600 art) file plus its 2560 version for Retina screens.
    middle adds the 1280 version, for a photo a phone shows at card size."""
    pre = "data-" if attr == "data-src" else ""
    md = url[:-5] + "-md.webp"
    sizes = [(md, 1280)] if middle and os.path.exists(os.path.join(SITE, md.lstrip("/"))) else []
    sizes += [(url, width)] + ([(xl(url), 2560)] if xl(url) else [])
    return f'{pre}src="{url}"' + (f' {pre}srcset="{", ".join(f"{u} {w}w" for u, w in sizes)}"' if len(sizes) > 1 else "")


def banner(url, dim=False):
    """A page banner: every size that exists (640, 1280, 1920, 2560), so a phone takes a small one.
    dim: the photo shows at a third of its strength behind a page title, so phones take the lighter -dim copy."""
    found = []
    light = dim and os.path.exists(os.path.join(SITE, (url[:-5] + "-dim.webp").lstrip("/")))
    for suffix, w in (("-thumb", 640), ("-dim" if light else "-md", 1280), ("", 1920), ("-xl", 2560)):
        u = url[:-5] + suffix + ".webp"
        if os.path.exists(os.path.join(SITE, u.lstrip("/"))):
            found.append(f"{u} {w}w")
    return f'src="{url}"' + (f' srcset="{", ".join(found)}"' if len(found) > 1 else "")


def bg(url):
    """The attributes of a dim background photo: the 2560 version on Retina screens, the 1280 one on phones."""
    x, md = xl(url), url[:-5] + "-md.webp"
    style = f"background-image: url('{url}')" + (f"; background-image: image-set(url('{url}') 1x, url('{x}') 2x)" if x else "")
    phone = f""" data-bg-phone="background-image: url('{md}')\"""" if os.path.exists(os.path.join(SITE, md.lstrip("/"))) else ""
    return f'data-bg-style="{style}"{phone}'


def share(name):
    """A page's link-preview card (tools/make-share-cards.py), or the brand card."""
    rel = f"/assets/img/share/{name}.jpg"
    return SITE_URL + (rel if os.path.exists(os.path.join(SITE, rel.lstrip("/"))) else "/assets/img/share/home.jpg")


# The views of each class, in carousel order: (photo view, label). The shrine art (Cameron's own shot) comes last.
CLASS_VIEWS = [("hero", "Up close"), ("armor", "Armour"), ("weapon", "Weapons"), ("pad", "Class pad")]


def class_views(c):
    """[(full URL, thumb URL, label, alt)] for one class: the in-game photos that exist, then its shrine art."""
    out = []
    for view, label in CLASS_VIEWS:
        full = photo("classes", f"{c['id']}-{view}")
        if full:
            alt = {"hero": f"The {c['name']} armour stand up close in the {c['hall']}",
                   "armor": f"The {c['name']}'s armour",
                   "weapon": f"The {c['name']}'s weapons",
                   "pad": f"The {c['name']} class pad and shrine in the {c['hall']}"}[view]
            out.append((full, photo("classes", f"{c['id']}-{view}", True), label, alt))
    out.append((f"/assets/img/classes/{c['id']}.webp", f"/assets/img/classes/{c['id']}-thumb.webp", "Shrine",
                f"The {c['name']} shrine in the {c['hall']}"))
    return out


# Which photo goes where (each falls back to the older art when its photo has not been made).
PAGE_ART = {
    "modes": photo("maps", "fantasy") or "/assets/img/classes/knight.webp",
    "maps": photo("maps", "atlantis") or "/assets/img/art/header.webp",
    "leaderboards": photo("hub", "champions") or "/assets/img/classes/stormcaller.webp",
}
MODE_ART = {"Duel": "volcano", "Free For All": "fantasy", "Team Deathmatch": "castle", "Last Alive": "end"}
PLACE_ART = {"Battle Plaza": "battle_plaza", "Warriors Hall": "warriors_hall", "Mages Hall": "mages_hall",
             "Cosmetic Shop": "cosmetic_shop", "Creative Shop": "creative_shop", "Leaderboards": "champions",
             "Sky Spirals": "sky_spirals"}
CREATIVE_ART = photo("maps", "skytemple") or "/assets/img/classes/stormcaller.webp"


def motto(card):
    return card["tagline"].capitalize()


def class_tiles():
    tiles = []
    for c in CARDS:
        tiles.append(f"""          <a class="class-tile tilt" href="/classes/#{c['id']}" style="--accent: {accent(c)}" draggable="false">
            <img src="/assets/img/photos/classes/{c['id']}-tile.webp" srcset="/assets/img/photos/classes/{c['id']}-tile-sm.webp 360w, /assets/img/photos/classes/{c['id']}-tile.webp 720w" sizes="290px" alt="" loading="lazy" width="720" height="960">
            <span class="tile-text"><span class="tile-hall">{c['hall']}</span><span class="tile-name">{c['name']}</span><span class="tile-motto">{html.escape(c['tagline'])}</span><span class="tile-cta">Meet the {c['name']} <span aria-hidden="true">→</span></span></span>
          </a>""")
    return "\n".join(tiles)


def class_slides():
    slides = []
    for i, c in enumerate(CARDS):
        weapons = "".join(
            f"<li><strong>{html.escape(n)}</strong>{(' · ' + html.escape(k)) if k else ''}</li>"
            for n, k in map(weapon_name, c["weapons"]))
        supplies = "".join(f"<li>{html.escape(x)}</li>" for x in c["supplies"])
        abilities = "".join(
            f'<li><strong>{html.escape(n)}</strong><span>{html.escape(e)}</span></li>' for n, e in c["abilities"])
        views = class_views(c)
        # only the first class's first view loads with the page; classes.js fills in data-src as each class is shown
        # the close-ups (armour, weapons, pad) are framed on the stand, so they sit in the right of the slide, clear of
        # the text; the "Up close" shot and the shrine art are framed for the text already and fill it
        def cls(v, label):
            names = (["is-on"] if v == 0 else []) + (["is-side"] if label in ("Armour", "Weapons", "Class pad") else [])
            return f' class="{" ".join(names)}"' if names else ""
        media = "\n".join(
            f'              <img {big(full, "src" if (i == 0 and v == 0) else "data-src", 1600 if "/photos/" not in full else 1920, middle=True)} sizes="(max-width: 900px) 100vw, 1200px" alt="{html.escape(alt)}"'
            f'{cls(v, label)} width="1920" height="1080">'
            for v, (full, _t, label, alt) in enumerate(views))
        buttons = "".join(
            f'<button type="button" aria-pressed="{"true" if v == 0 else "false"}" aria-label="{label}">'
            f'<img data-src="{thumb}" alt="" width="640" height="360"><span>{label}</span></button>'
            for v, (_f, thumb, label, _a) in enumerate(views))
        slides.append(f"""          <article class="class-slide{' is-active' if i == 0 else ''}" id="{c['id']}" data-id="{c['id']}" style="--accent: {accent(c)}">
            <div class="slide-media">
{media}
            </div>
            <div class="slide-views" role="group" aria-label="Views of the {c['name']}">{buttons}</div>
            <div class="slide-text">
              <p class="slide-hall">{c['hall']} · {html.escape(c['role'])}</p>
              <h2 class="slide-name">{c['name']}</h2>
              <p class="slide-motto">{html.escape(c['tagline'])}</p>
              <p class="slide-line">{html.escape(c['playstyle'])}</p>
              <ul class="abilities">{abilities}</ul>
              <ul class="chips"><li>{hearts_text(c['id'])}</li>{weapons}{supplies}</ul>
              <a class="btn btn-small slide-more" href="/classes/{c['id']}/">Full {c['name']} page</a>
            </div>
          </article>""")
    return "\n".join(slides)


def class_picker():
    groups = []
    for hall, subtitle in HALLS.items():
        picks = []
        for c in CARDS:
            if c["hall"] != hall:
                continue
            first = c is CARDS[0]
            picks.append(f"""            <a href="#{c['id']}" style="--pick: {accent(c)}" aria-current="{'true' if first else 'false'}">
              <img src="/assets/img/photos/classes/{c['id']}-chip.webp" alt="" loading="lazy" width="480" height="300"><span>{c['name']}</span>
            </a>""")
        groups.append(f"""          <div class="picker-group">
            <p class="picker-hall"><strong>{hall}</strong> {subtitle}</p>
            <div class="picker">
{chr(10).join(picks)}
            </div>
          </div>""")
    return "\n".join(groups)


# ---------------------------------------------------------------- Icons (inline SVG, drawn for this site)

ICON_DUEL = """<svg class="icon" viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 10l28 28M10 10h8v8M54 10L26 38M54 10h-8v8M34 42l-6 6 6 6M30 42l6 6-6 6M20 44l-8 8M44 44l8 8"/></svg>"""
ICON_FFA = """<svg class="icon" viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M32 6l5 15 15-5-8 13 14 6-15 4 5 15-14-8-2 12-2-12-14 8 5-15-15-4 14-6-8-13 15 5z"/></svg>"""
ICON_TDM = """<svg class="icon" viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="4" stroke-linejoin="round" aria-hidden="true"><path d="M8 14l14-6 14 6v14c0 12-8 20-14 24C16 48 8 40 8 28z"/><path d="M28 18l14-6 14 6v14c0 12-8 20-14 24-3-2-6-4-8-7"/></svg>"""
ICON_LAST = """<svg class="icon" viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="4" stroke-linejoin="round" aria-hidden="true"><path d="M8 48l4-30 12 12 8-18 8 18 12-12 4 30z"/><path d="M8 56h48"/><circle cx="32" cy="38" r="3" fill="currentColor"/></svg>"""

MODES = [
    ("Duel", ICON_DUEL, "1v1", ["First to 3 rounds wins the Duel.", "Each round lasts up to 90 seconds. At time-up, more health left wins the round.", "Rounds that keep ending level go to damage dealt, then a 60-second sudden death: next hit wins."]),
    ("Free For All", ICON_FFA, "3–8", ["Everyone for themselves. You respawn after 5 seconds.", "First to 10 kills with 3–4 players, or 15 kills with 5–8. Otherwise, most kills after 6 minutes.", "No teaming."]),
    ("Team Deathmatch", ICON_TDM, "2v2 · 4v4", ["Blue team against Red team. You respawn after 5 seconds.", "First team to 10 kills (2v2) or 20 kills (4v4) wins.", "Bring your friends: party up and queue together."]),
    ("Last Alive", ICON_LAST, "4 · 8", ["One life each. The last fighter standing wins.", "A 5-minute clock: at 4:00 everyone glows, and at time-up the survivor with the most kills wins.", "Out? Watch the rest as a spectator. No teaming."]),
]


def mode_tiles(full):
    tiles = []
    for i, (name, icon, players, rules) in enumerate(MODES):
        items = "".join(f"<li>{html.escape(r)}</li>" for r in (rules if full else rules[:1]))
        art = photo("maps", MODE_ART.get(name, ""), True)
        pic = (f'<img class="mode-art" src="{art}" srcset="{widths(art, art.replace("-thumb", ""))}" '
           f'sizes="(max-width: 700px) 100vw, 520px" alt="" loading="lazy" width="640" height="360">') if art else ""
        tiles.append(f"""          <article class="card mode-tile tilt reveal{' has-art' if art else ''}" style="--delay: {i * 0.08:.2f}s">
            {pic}{icon}
            <p class="big">{players}</p>
            <h3>{name}</h3>
            <ul>{items}</ul>
          </article>""")
    return "\n".join(tiles)


# ---------------------------------------------------------------- Hub, features, FAQ

PLACES = [
    ("Battle Plaza", "Step onto a platform to queue for Quick Play, Duel, Free For All, Team Deathmatch or Last Alive."),
    ("Warriors Hall", "Warriors &amp; Hunters: Knight, Guardian, Berserker, Lancer, Duelist, Ranger, Assassin and Poseidon."),
    ("Mages Hall", "Mages &amp; Specialists: Warden, Frostborn, Pyromancer, Alchemist, Stormcaller, Necromancer, Geomancer and Acrobat."),
    ("Cosmetic Shop", "Armour and weapon looks, trails, kill and victory effects, companions, Movement and Medallions."),
    ("Creative Shop", "Buy a Map, then build your own arena in Creative."),
    ("Leaderboards", "See who's on top, from kills and wins to the best builders."),
    ("Sky Spirals", "Four parkour climbs with a timer and medals. Type <code>/sky</code>."),
]

FEATURES = [
    ("1 → 100", "Rank up", "Level up from 1 to 100 by playing. Rank rewards can't be bought; XP Boosts only speed up the climb."),
    ("16", "Hidden Relics", "Sixteen relics are hidden around the Hub. How many can you find?"),
    ("$1,000", "Map royalties", "Builders earn BattleBucks every time a public match on their Map finishes."),
    ("Weekly", "Map of the Week", "The best Community Map gets the spotlight. Type <code>/mapweek</code>."),
    ("2v2 · 4v4", "Parties", "Team up with friends with <code>/party</code> and queue Team Deathmatch, Free For All or Last Alive together."),
    ("Voice", "Proximity voice", "Talk to players near you with the Simple Voice Chat mod."),
]

FAQ = [
    ("Is BattleTown free?", "Yes, it's free to play. The store sells cosmetics, BattleBucks and XP Boosts."),
    ("Which Minecraft do I need?", "Minecraft: Java Edition 26.3 or newer. Bedrock isn't supported."),
    ("Do I need mods?", "No. The BattleTown resource pack downloads when you join. Performance mods (Sodium, Lithium, Iris), Simple Voice Chat, and the Lunar, Feather and LabyMod clients are allowed. Mods that give an advantage are not."),
    ("Is it pay-to-win?", "No. Nothing in the store changes a fight. XP Boosts only speed up rank XP, and BattleBucks buy cosmetics and Maps."),
    ("When can I play?", "Now — BattleTown is in public alpha. Add <code>play.battletown.store</code> in Minecraft Java 26.3 or newer, accept the resource pack, and jump in. Join the <a href=\"https://discord.gg/trSB8HCrTM\">Discord</a> for news and friends."),
    ("What if nobody is online?", "You still get a match, in about 30 seconds. Bots fill the empty seats."),
    ("Can I play with friends?", "Yes. Type <code>/friends</code> and press <strong>COPY INVITE LINK</strong> to bring one. Then team up with <code>/party</code>, or press <strong>DUEL</strong> to fight each other."),
    ("How old do I have to be?", "13 or older. Under 18s need a parent or guardian to agree to the <a href=\"/rules/#terms\">Terms</a>."),
    ("Where is the server?", "In the United States, hosted by Bloom.host. Players in North America get the lowest ping. Your ping shows as bars next to BattleTown in Minecraft's server list."),
]



# Homepage video: a class showcase that Cameron approved for posting and that is already public (28 Dec). None turns it off.
# Recipe and rules: tools/VIDEO.md.
WATCH_VIDEO = {"title": "See it", "class": "acrobat", "class_name": "Acrobat"}


def watch_frame(name, label):
    """One class's showcase (tools/class-video.py), or nothing if that class's video isn't on the site yet."""
    base = "/assets/video/" + name
    if not os.path.exists(os.path.join(SITE, base.lstrip("/") + "-720.mp4")):
        return ""
    about = json.load(open(os.path.join(SITE, base.lstrip("/") + ".json")))
    schema = json.dumps({"@context": "https://schema.org", "@type": "VideoObject", "name": about["title"],
                         "description": f"The {name.title()}'s abilities in a BattleTown fight. Class-based PvP for Minecraft Java.",
                         "thumbnailUrl": SITE_URL + base + "-poster.webp", "uploadDate": about["date"],
                         "duration": f"PT{about['seconds']}S", "contentUrl": SITE_URL + base + "-1080.mp4"}, ensure_ascii=False)
    return f"""<script type="application/ld+json">{schema}</script>
        <figure class="watch-frame reveal">
          <video data-watch muted playsinline loop preload="none" width="1920" height="1080"
            poster="{asset(base + "-poster.webp")}" data-hd="{asset(base + "-1080.mp4")}" data-sd="{asset(base + "-720.mp4")}"
            aria-label="{label}"></video>
          <button class="watch-play" type="button" aria-label="Play the video" hidden><span></span></button>
          <button class="watch-sound" type="button" aria-pressed="false">Sound on</button>
        </figure>"""


def watch_section():
    v = WATCH_VIDEO
    if not v:
        return ""
    return f"""
    <section class="section watch" id="watch">
      <div class="wrap">
        <h2 class="sr-only">{v["title"]}</h2>
        {watch_frame(v["class"], "The " + v["class_name"] + " in a fight")}
        <div class="btn-row reveal">
          <a class="btn" href="/quiz/">Which class are you?</a>
          <a class="btn btn-ghost" href="/classes/{v["class"]}/">Meet the {v["class_name"]}</a>
        </div>
      </div>
    </section>
"""


def places():
    return "\n".join(
        f"""          <article class="card place tilt reveal{' has-art' if photo('hub', PLACE_ART.get(name, ''), True) else ''}" style="--delay: {i * 0.05:.2f}s">
            {place_pic(name)}<h3>{name}</h3>
            <p>{text}</p>
          </article>""" for i, (name, text) in enumerate(PLACES))


def place_pic(name):
    art = photo("hub", PLACE_ART.get(name, ""), True)
    full = art.replace("-thumb", "") if art else ""
    return (f'<img class="place-art" src="{art}" srcset="{widths(art, full)}" sizes="(max-width: 700px) 100vw, 620px" '
            f'alt="" loading="lazy" width="640" height="360">') if art else ""


def features():
    return "\n".join(
        f"""          <article class="card feature tilt reveal" style="--delay: {i * 0.06:.2f}s">
            <p class="big">{big}</p>
            <h3>{name}</h3>
            <p>{text}</p>
          </article>""" for i, (big, name, text) in enumerate(FEATURES))


JOIN_STEPS = [
    ("1", "Open Minecraft Java", "On a computer, play <strong>Java Edition 26.3 or newer</strong>. Bedrock isn't supported."),
    ("2", "Add the server", "Go to <strong>Multiplayer → Add Server</strong> and type the address below."),
    ("3", "Accept the pack", "Say yes to the BattleTown resource pack when you join. It's about 21 MB. No mods needed."),
]


def join_steps():
    return "\n".join(
        f"""          <article class="card feature reveal" style="--delay: {i * 0.06:.2f}s">
            <p class="big">{big}</p>
            <h3>{name}</h3>
            <p>{text}</p>
          </article>""" for i, (big, name, text) in enumerate(JOIN_STEPS))


def faq():
    return "\n".join(
        f"""          <details>
            <summary>{q}</summary>
            <p>{a}</p>
          </details>""" for q, a in FAQ)


# ---------------------------------------------------------------- Home

# Class shrines (16 Dec stills, falling back to Cameron's shrine art) alternating with the Hub and the Maps.
HERO_SLIDES = [photo("classes", "knight-hero") or "/assets/img/classes/knight.webp", photo("hub", "square"), photo("maps", "castle"),
               photo("classes", "stormcaller-hero") or "/assets/img/classes/stormcaller.webp", photo("hub", "warriors_hall"), photo("maps", "skytemple"),
               photo("classes", "pyromancer-hero") or "/assets/img/classes/pyromancer.webp", photo("hub", "sky_spirals"), photo("hub", "battle_plaza"),
               photo("classes", "acrobat-hero") or "/assets/img/classes/acrobat.webp", photo("hub", "mages_hall"), photo("maps", "fantasy")]
HERO_SLIDES = [u for u in HERO_SLIDES if u]
# Only the first slide loads with the page; site.js fetches the rest once it has loaded.
# On a phone the photo is dimmed behind the words, so 620px (1920 on a 3x screen) is sharp enough; 178vh asked for 2560.
hero_imgs = "\n".join(
    '          <img %s sizes="(max-width: 700px) 620px, (max-aspect-ratio: 16/9) 178vh, 100vw" alt="" %s width="1920" height="1080">'
    % (big(u, "src" if i == 0 else "data-src"), 'fetchpriority="high"' if i == 0 else "")
    for i, u in enumerate(HERO_SLIDES))

TICKER_WORDS = ["16 classes", "4 game modes", "14 official Maps", "Build your own Map", "Earn royalties", "Rank 1 to 100",
                "Duel", "Free For All", "Team Deathmatch", "Last Alive", "Java 26.3 or newer", "Public alpha live"]
ticker = "".join(f"<span>{w}</span>" for w in TICKER_WORDS * 2)

HOME = f"""    <section class="hero">
      <div class="hero-bg" aria-hidden="true">
{hero_imgs}
      </div>
      <canvas class="embers" aria-hidden="true"></canvas>
      <div class="wrap hero-content">
        <div class="hero-logo-wrap">
          <picture>
            <source srcset="/assets/img/logo-1024-clear.webp" type="image/webp">
            <img class="hero-logo" src="/assets/img/logo-512-clear.png" alt="BattleTown crowned BT logo" width="400" height="400" fetchpriority="high">
          </picture>
        </div>
        <h1>BattleTown</h1>
        <p class="lead">A class-based PvP server for Minecraft Java. 16 classes, fast matches, arenas built by players.</p>

        {ip_box()}

        <div class="live-row">
          <span class="pill" data-server-status><span class="dot"></span><span class="status-text">Checking server</span></span>
          <span class="pill">Public alpha</span>
          <span class="pill"><strong>Java 26.3 or newer</strong> on a computer</span>
        </div>
        <div class="live-row live-summary" data-live-summary hidden></div>
        <div class="online-now" data-online-now hidden>
          <span class="online-label"><span class="dot is-online"></span> Online now: <span data-online-count></span></span>
          <ul></ul>
        </div>

        <div class="btn-row">
          <a class="btn" href="#join">How to join</a>
          <a class="btn btn-discord" href="{DISCORD}">Join Discord</a>
        </div>
      </div>
      <a class="scroll-cue" href="#fighters" aria-label="Scroll down"></a>
      <button class="motion-toggle" type="button" aria-pressed="false" data-motion-toggle>Pause motion</button>
    </section>

    <div class="ticker" aria-hidden="true"><div class="ticker-track">{ticker}</div></div>

{watch_section()}
    <section class="section section-tight" id="join">
      <div class="wrap">
        <div class="section-head center reveal">
          <span class="eyebrow">Play in a minute</span>
          <h2>Three steps to the Hub</h2>
          <p class="lead" data-prelaunch hidden>The public alpha opens on <strong>1 December</strong>. Until then the server is invite-only, so <a href="{DISCORD}">join the Discord</a> to hear the moment it opens.</p>
        </div>
        <div class="grid features join-steps">
{join_steps()}
        </div>
        <div class="join-address reveal">
          {ip_box()}
          <p>You'll land in the Hub. Pick a class, press FIGHT NOW, and your first match starts.</p>
        </div>
      </div>
    </section>

    <section class="section" id="fighters">
      <div class="wrap">
        <div class="section-head reveal">
          <span class="eyebrow">Choose your fighter</span>
          <h2>16 classes. One crown.</h2>
          <p class="lead">Eight Warriors &amp; Hunters. Eight Mages &amp; Specialists. Each class has its own weapons, armour and two abilities. Step on a class pad in the Warriors Hall or the Mages Hall and fight your way.</p>
        </div>
        <div class="rail-wrap reveal">
          <button class="rail-btn rail-prev" type="button" aria-label="Previous classes" disabled></button>
          <div class="rail" data-rail>
{class_tiles()}
          </div>
          <button class="rail-btn rail-next" type="button" aria-label="More classes"></button>
        </div>
        <div class="btn-row" style="justify-content: flex-start; margin-top: 8px">
          <a class="btn" href="/quiz/">Which class are you?</a>
          <a class="btn btn-ghost" href="/classes/">Meet every class</a>
        </div>
      </div>
    </section>

    <section class="section band">
      <div class="band-art" {bg(photo("hub", "battle_plaza"))}></div>
      <div class="wrap">
        <div class="section-head center reveal">
          <span class="eyebrow">Game modes</span>
          <h2>Pick your fight</h2>
          <p class="lead">Matches are quick: a Duel can be over in a minute, and most fights take a few. Vote on the Map, count down, and go.</p>
        </div>
        <div class="grid swipe-row">
{mode_tiles(False)}
        </div>
        <div class="btn-row" style="margin-top: 28px">
          <a class="btn btn-ghost" href="/modes/">All the rules</a>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="wrap split">
        <div class="art-frame tilt reveal">
          <img {banner(CREATIVE_ART)} sizes="(max-width: 860px) 100vw, 560px" alt="A BattleTown arena from above" loading="lazy" width="1920" height="1080">
        </div>
        <div class="reveal" style="--delay: 0.1s">
          <span class="eyebrow">Creative Maps</span>
          <h2>Build the arena. Earn royalties.</h2>
          <p class="lead">Buy a Map, build your own arena in Creative and send it to BattleTown. If it's approved, it joins public matches with your name on it, and you earn $1,000 BattleBucks every time a match on it finishes.</p>
          <div class="btn-row" style="justify-content: flex-start">
            <a class="btn" href="/maps/">How building works</a>
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="wrap split">
        <div class="reveal">
          <span class="eyebrow">Store</span>
          <h2>Gear up in style</h2>
          <p class="lead">BattleBucks, XP Boosts, Class Collections and bundles. Nothing you buy changes a fight.</p>
          <div class="btn-row" style="justify-content: flex-start">
            <a class="btn" href="/store/">Open the store</a>
          </div>
        </div>
        <div class="art-frame tilt reveal" style="--delay: 0.1s">
          <img src="/assets/img/art/cat-collections.webp" srcset="/assets/img/art/cat-collections-sm.webp 840w, /assets/img/art/cat-collections.webp 1672w" sizes="(max-width: 700px) 270px, 560px" alt="Class Collections" loading="lazy" width="1400" height="788">
        </div>
      </div>
    </section>

    <section class="section" data-home-podium hidden>
      <div class="wrap">
        <div class="section-head center reveal">
          <span class="eyebrow">Live from the Hub</span>
          <h2>Top of the town</h2>
          <p class="lead">The Grand Champion board, live from the Hub's hall of fame.</p>
        </div>
        <div data-podium></div>
        <div class="btn-row" style="margin-top: 28px"><a class="btn btn-ghost" href="/leaderboards/">All leaderboards</a></div>
      </div>
    </section>

    <section class="section" data-recent-matches="6" hidden>
      <div class="wrap faq-wrap">
        <div class="section-head reveal">
          <span class="eyebrow">Live from the arenas</span>
          <h2>Recent matches</h2>
        </div>
        <ol class="recent-matches"></ol>
      </div>
    </section>

    <section class="section">
      <div class="wrap">
        <div class="section-head reveal">
          <span class="eyebrow">The Hub</span>
          <h2>Welcome to BattleTown</h2>
          <p class="lead">Every visit starts in the Hub. Ask a Hub Guide to take you anywhere.</p>
        </div>
        <div class="grid places swipe-row">
{places()}
        </div>
      </div>
    </section>

    <section class="section band">
      <div class="band-art" {bg(photo("maps", "oriental"))}></div>
      <div class="wrap">
        <div class="section-head center reveal">
          <span class="eyebrow">Always something to chase</span>
          <h2>More than a match</h2>
        </div>
        <div class="grid features swipe-row">
{features()}
        </div>
      </div>
    </section>

    <section class="section community" id="community">
      <div class="wrap">
        <div class="section-head center reveal">
          <span class="eyebrow">Follow the fight</span>
          <h2>Join the community</h2>
          <p class="lead">Clips, news, sneak peeks and the people you'll be fighting. Find BattleTown everywhere.</p>
        </div>
        <div class="social-wall">
{social_cards()}
        </div>
      </div>
    </section>

    <section class="section" id="faq">
      <div class="wrap faq-wrap">
        <div class="section-head reveal">
          <span class="eyebrow">Questions</span>
          <h2>FAQ</h2>
        </div>
        <div class="faq-layout">
          <div class="faq reveal">
{faq()}
          </div>
          <aside class="card faq-help reveal" style="--delay: 0.1s">
            <h3>Still stuck?</h3>
            <p>Ask in the Discord. For anything private (payments, your account), email us.</p>
            <div class="btn-row">
              <a class="btn btn-discord" href="{DISCORD}">Ask on Discord</a>
              <a class="btn btn-ghost" href="mailto:support@battletown.store">Email support</a>
            </div>
          </aside>
        </div>
      </div>
    </section>

    <section class="cta-band" id="play">
      <div class="wrap">
        <div class="reveal">
          <span class="eyebrow">Ready?</span>
          <h2>Join the battle</h2>
          <p class="lead">Minecraft: Java Edition 26.3 or newer → Multiplayer → Add Server → type the address. Say yes to the BattleTown resource pack: the game needs it.</p>
          {ip_box()}
          <div class="btn-row" style="margin-top: 28px">
            <a class="btn btn-discord" href="{DISCORD}">Join the Discord</a>
          </div>
        </div>
      </div>
    </section>
"""

# ---------------------------------------------------------------- Classes page

CLASSES_BODY = f"""    <section class="page-head">
      <div class="wrap reveal">
        <span class="eyebrow">Choose your fighter</span>
        <h1>Classes</h1>
        <p class="lead">Sixteen classes in two halls. Walk into the <strong>Warriors Hall</strong> or the <strong>Mages Hall</strong> in the Hub and step on a class pad to pick one. Every class has its own weapons, armour and two abilities, and you can switch between matches.</p>
        <div class="btn-row" style="justify-content: flex-start"><a class="btn" href="/quiz/">Which class are you?</a></div>
      </div>
    </section>

    <section class="section-tight">
      <div class="wrap showcase">
        <div class="stage" aria-roledescription="carousel" aria-label="Classes">
{class_slides()}
          <button class="stage-arrow prev" type="button" aria-label="Previous class">‹</button>
          <button class="stage-arrow next" type="button" aria-label="Next class">›</button>
        </div>
        <nav class="pickers" aria-label="Pick a class">
{class_picker()}
        </nav>
      </div>
    </section>
"""

# ---------------------------------------------------------------- Which class are you?
# Three taps, one path to each class. (answer, class whose photo it shows, next question or class)
QUIZ = {
    "q": ("How do you start a fight?", [("Go straight in", "knight", "front"), ("Hit from far away", "ranger", "far"),
                                   ("Trick them", "assassin", "trick"), ("Control the ground", "geomancer", "ground")]),
    "front": ("Who for?", [("My team", "guardian", "team"), ("The win", "berserker", "solo")]),
    "team": ("How do you help?", [("Protect them", "guardian", "guardian"), ("Lead them", "knight", "knight")]),
    "solo": ("How do you win?", [("Pure rage", "berserker", "berserker"), ("One perfect charge", "lancer", "lancer")]),
    "far": ("Who do you aim at?", [("One target", "ranger", "one"), ("All of them", "stormcaller", "many")]),
    "one": ("Pick your weapon", [("A bow", "ranger", "ranger"), ("Dark magic", "necromancer", "necromancer")]),
    "many": ("Pick your power", [("Fire", "pyromancer", "pyromancer"), ("Lightning", "stormcaller", "stormcaller")]),
    "trick": ("How?", [("They never see me", "assassin", "unseen"), ("They fall for it", "duelist", "fooled")]),
    "unseen": ("Where do you come from?", [("Right behind them", "assassin", "assassin"), ("The sky", "acrobat", "acrobat")]),
    "fooled": ("What's the trap?", [("A fake me", "duelist", "duelist"), ("A cloud of poison", "alchemist", "alchemist")]),
    "ground": ("Move them or lock them?", [("Move them", "poseidon", "move"), ("Lock them", "frostborn", "lock")]),
    "move": ("With what?", [("Water", "poseidon", "poseidon"), ("Crystal walls", "geomancer", "geomancer")]),
    "lock": ("What do you take away?", [("Their speed", "frostborn", "frostborn"), ("Their powers", "warden", "warden")]),
}


def quiz_steps():
    ids = {c["id"] for c in CARDS}
    ends = sorted(to for _, answers in QUIZ.values() for _, _, to in answers if to not in QUIZ)
    assert ends == sorted(ids), "the quiz must reach every class exactly once"
    out = []
    for qid, (question, answers) in QUIZ.items():
        links = "".join(
            f'<a href="{"#" + to if to in QUIZ else f"/quiz/{to}/"}"><img src="/assets/img/photos/classes/{art}-hero-thumb.webp" alt="" width="640" height="360"'
            f'{"" if qid == "q" else " loading=lazy"}><span>{html.escape(answer)}</span></a>' for answer, art, to in answers)
        back = "" if qid == "q" else '<button class="btn btn-small btn-ghost quiz-back" type="button" data-quiz-back>‹ Back</button>'
        out.append(f'        <div class="quiz-step" id="{qid}"><h2 tabindex="-1">{html.escape(question)}</h2><div class="quiz-answers">{links}</div>{back}</div>')
    return "\n".join(out)


QUIZ_BODY = f"""    <section class="page-head">
      <div class="wrap reveal" style="text-align: center">
        <h1>Which class are you?</h1>
        <p class="lead" style="margin: 0 auto">Three taps.</p>
      </div>
    </section>

    <section class="section-tight" style="padding-top: 0">
      <div class="wrap" data-quiz>
{quiz_steps()}
      </div>
    </section>
"""


def quiz_result(c):
    views = class_views(c)
    url = f"https://battletown.store/quiz/{c['id']}/"
    words = f"I'm the {c['name']}. Which class are you?"
    return f"""    <div data-quiz-result>
    <section class="class-hero" style="--accent: {accent(c)}">
      <img class="class-hero-img" {big(views[0][0])} sizes="100vw" alt="{html.escape(views[0][3])}" width="1920" height="1080" fetchpriority="high">
      <div class="wrap class-hero-text reveal">
        <p class="slide-hall quiz-mine">You're the</p>
        <h1 class="slide-name">{c['name']}</h1>
        <p class="slide-motto">{html.escape(c['tagline'])}</p>
        <p class="slide-line">{html.escape(c['playstyle'])}</p>
        <div class="btn-row quiz-friend" style="justify-content: flex-start"><a class="btn" href="/quiz/">Which class are you?</a></div>
      </div>
    </section>

    <section class="section-tight" style="--accent: {accent(c)}">
      <div class="wrap">
        {class_facts_row(c)}
        <div class="btn-row" style="justify-content: flex-start">
          <a class="btn" href="/#join">Play the {c['name']}</a>
          <button class="btn btn-ghost" type="button" data-share="{html.escape(words)}" hidden>Ask a friend</button>
          <button class="btn btn-ghost" type="button" data-share-copy data-copy="{html.escape(words)} {url}">Copy for a friend</button>
          <a class="btn btn-ghost" href="/classes/{c['id']}/">See the abilities</a>
          <a class="btn btn-ghost quiz-mine" href="/quiz/">Try again</a>
        </div>
      </div>
    </section>
    </div>
"""


# ---------------------------------------------------------------- A player's invite: /vs/?NAME (the game's COPY INVITE gives this link)

VS_BODY = f"""    <section class="page-head">
      <div class="wrap reveal vs-head" id="vs">
        <img class="profile-skin" data-vs-skin alt="" width="150" height="360" hidden>
        <div>
          <h1 data-vs-title>Fight me</h1>
          <p class="lead">16 classes. Quick fights. Free to join.</p>
          {ip_box()}
          <p data-vs-friend hidden>In the Hub, type <code data-vs-command></code></p>
        </div>
      </div>
    </section>

    <section class="section-tight" style="padding-top: 0">
      <div class="wrap">
        <div class="grid features join-steps">
{join_steps().replace("the address below", "the address above")}
        </div>
        <div class="btn-row" style="justify-content: flex-start; margin-top: 24px"><a class="btn" href="/quiz/">Which class are you?</a></div>
      </div>
    </section>
"""


# ---------------------------------------------------------------- Modes page

MODES_BODY = f"""    <section class="page-head">
      <img class="page-head-art" {banner(PAGE_ART["modes"], dim=True)} sizes="100vw" alt="" width="1920" height="1080" fetchpriority="high">
      <div class="wrap reveal">
        <span class="eyebrow">Game modes</span>
        <h1>Pick your fight</h1>
        <p class="lead">Step onto a Battle Plaza platform in the Hub, or type <code>/play</code>. Quick Play puts you in whichever mode fills first. Players vote on the Map, then the fight starts.</p>
      </div>
    </section>

    <section class="section-tight">
      <div class="wrap">
        <h2 class="sr-only">The four modes</h2>
        <div class="grid grid-2">
{mode_tiles(True)}
        </div>

        <div class="callout reveal">
          <p><strong>Every finished public match pays BattleBucks and rank XP.</strong> Win, get kills and assists, and spend it on cosmetics or your own Map.</p>
        </div>
      </div>
    </section>
"""

# ---------------------------------------------------------------- Maps page

MAPS = ["Castle", "Apocalypse", "BackRooms", "Sky Temple", "Atlantis", "Volcano", "IceBound",
        "Oriental", "Mesa", "Fantasy", "Jungle", "Nether", "Aqua", "End"]
# display name -> maps.yml id (the photo is assets/img/photos/maps/<id>.webp)
MAP_IDS = {"Castle": "castle", "Apocalypse": "apocalypse", "BackRooms": "backrooms", "Sky Temple": "skytemple",
           "Atlantis": "atlantis", "Volcano": "volcano", "IceBound": "ice", "Oriental": "oriental", "Mesa": "mesa",
           "Fantasy": "fantasy", "Jungle": "jungle", "Nether": "nether", "Aqua": "underwater", "End": "end"}

# (name, side in blocks, price)
MAP_SIZES = [("Micro", 64, "$100,000"), ("Mini", 96, "$300,000"), ("Small", 144, "$1,000,000"),
             ("Medium", 216, "$5,000,000"), ("Large", 288, "$10,000,000"), ("Huge", 388, "$20,000,000")]

def map_facts():
    """{map id: (buy size, width, depth, lethal fall, big for the vote)} from maps.yml, arenas.yml and the WorldGuard
    play regions. The size word is the Map size players buy (MAP_SIZES, Micro to Huge) whose square is nearest the
    play area (the side of a square of the same area); anything past Huge is Huge. "Big for the vote" is the map
    vote's own Large (mapvote/MapSize.java: 120,000 blocks² and up), which small fights skip.
    Empty when the server files aren't on this machine; the cards then show names only."""
    import yaml
    try:
        maps = yaml.safe_load(open(MAPS_YML))["maps"]
        arenas = yaml.safe_load(open(os.path.join(os.path.dirname(MAPS_YML), "arenas.yml")))
        arenas = arenas.get("arenas", arenas)
        regions = yaml.safe_load(open(os.path.join(os.path.dirname(MAPS_YML), "..", "WorldGuard", "worlds", "battletown",
                                                    "regions.yml")))["regions"]
    except (OSError, KeyError, TypeError):
        return {}
    out = {}
    for mid, m in maps.items():
        region = regions.get((arenas.get((m.get("arenas") or [None])[0]) or {}).get("worldguard-region") or "")
        if not region or "min" not in region:
            continue
        w = region["max"]["x"] - region["min"]["x"] + 1
        d = region["max"]["z"] - region["min"]["z"] + 1
        side = (w * d) ** 0.5
        size = min(MAP_SIZES, key=lambda sz: abs(sz[1] - side))[0]
        out[mid] = (size, w, d, bool(m.get("lethal-out-of-bounds")), w * d >= 120_000)
    return out


MAP_FACTS = map_facts()


def vote_skip_line():
    """The maps small fights skip in the vote, named from the same facts, so the line can't drift from the cards."""
    big = [m for m in MAPS if (MAP_FACTS.get(MAP_IDS[m]) or (0, 0, 0, 0, False))[4]]
    if not big:
        return "."
    names = " and ".join(big) if len(big) <= 2 else ", ".join(big[:-1]) + " and " + big[-1]
    return (f". Small fights (Duels, 2v2 and lobbies of four or fewer) skip the biggest arenas, {names}, "
            "so nobody spends a round hunting for one opponent.")


def map_label(m):
    f = MAP_FACTS.get(MAP_IDS[m])
    if not f:
        return f"<span>{m}</span>"
    size, w, d, lethal, _ = f
    fall = '<i class="map-warn">Falling off is deadly</i>' if lethal else ""
    return (f'<b class="map-size is-{size.lower()}">{size}</b>{fall}'
            f'<span>{m}<em class="map-meta">{w} × {d} blocks</em></span>')


map_items = "\n".join(f'          <li class="reveal" style="--delay: {i * 0.04:.2f}s">{m}</li>' for i, m in enumerate(MAPS) if not photo("maps", MAP_IDS[m]))
map_cards = "\n".join(
    f'          <a class="map-card reveal" style="--delay: {(i % 3) * 0.06:.2f}s" href="{xl(photo("maps", MAP_IDS[m])) or photo("maps", MAP_IDS[m])}" data-lightbox="maps">'
    f'<img {srcset("maps", MAP_IDS[m])} sizes="(max-width: 700px) 100vw, 33vw" alt="The {m} Map" loading="lazy" width="1920" height="1080">'
    f'{map_label(m)}</a>'
    for i, m in enumerate(MAPS) if photo("maps", MAP_IDS[m]))
size_items = "\n".join(
    f"""          <div class="size">
            <div class="size-block" style="--s: {round(30 + side * 0.42)}; --delay: {i * 0.12:.2f}s"></div>
            <div class="size-name">{name}</div>
            <div class="size-meta">{side} × {side}<br><strong>{price}</strong></div>
          </div>""" for i, (name, side, price) in enumerate(MAP_SIZES))

MAPS_BODY = f"""    <section class="page-head">
      <img class="page-head-art" {banner(PAGE_ART["maps"], dim=True)} sizes="100vw" alt="" width="1920" height="1080" fetchpriority="high">
      <div class="wrap reveal">
        <span class="eyebrow">Maps</span>
        <h1>The arenas</h1>
        <p class="lead">Every match is played on a Map. Before a match starts, players vote on which one to fight on. BattleTown has {len(MAPS)} official Maps, and players can build more.</p>
      </div>
    </section>

    <section class="section-tight">
      <div class="wrap">
        <h2 class="reveal">Official Maps</h2>
        <p class="lead reveal" style="margin-top: 0">Each Map's size badge matches the Map sizes you can buy, from Micro to Huge{vote_skip_line()}</p>
        <div class="map-grid">
{map_cards}
        </div>
        <ul class="map-list">
{map_items}
        </ul>
      </div>
    </section>

    <section class="section">
      <div class="wrap split">
        <div class="reveal">
          <span class="eyebrow">Creative</span>
          <h2>Build your own Map</h2>
          <p class="lead">Buy a Map at the Creative Shop in the Hub and build your own arena in Creative. If BattleTown approves it, it joins public matches.</p>
        </div>
        <ol class="steps reveal" style="--delay: 0.1s">
          <li><strong>Buy a Map</strong> with in-game BattleBucks. Pick a size.</li>
          <li><strong>Build</strong> your arena in Creative. Hold right-click with the Build Wand to open its tool wheel: look at a tool, let go, and build.</li>
          <li><strong>Set Battle Spawns</strong> so a full match can play on it, then test it.</li>
          <li><strong>Send it to BattleTown.</strong> A curator plays it and decides.</li>
          <li><strong>Get approved</strong> and it becomes a Community Map in public Map votes, with your name on it.</li>
          <li><strong>Earn royalties:</strong> $1,000 BattleBucks every time a public match on your Map finishes.</li>
        </ol>
      </div>
    </section>

    <section class="section">
      <div class="wrap">
        <div class="section-head center reveal">
          <span class="eyebrow">Map sizes</span>
          <h2>Start small. Go huge.</h2>
          <p class="lead">Prices are in-game BattleBucks. You can grow a Map to a bigger size later.</p>
        </div>
        <div class="sizes reveal">
{size_items}
        </div>
      </div>
    </section>
"""

# ---------------------------------------------------------------- Store

def store_art():
    """tools/store-art.json (made by tools/store-art.py): web-sized copies of the Tebex product pictures."""
    try:
        return json.load(open(os.path.join(SITE, "tools", "store-art.json")))
    except (OSError, ValueError):
        return {}


STORE_ART = store_art()


def store_pick(name, highest=False):
    """The picture of the named package (the dearest one when several share the name)."""
    hits = sorted((v for v in STORE_ART.values() if v.get("name") == name), key=lambda v: v.get("price") or 0)
    return (hits[-1] if highest else hits[0]) if hits else None


def store_fan():
    """Three product pictures fanned beside the Store heading."""
    cards = [store_pick("Knight Collection"), store_pick("Battle Bucks", highest=True), store_pick("x10 XP Boost")]
    out = []
    for i, c in enumerate(cards, 1):
        if c:
            out.append(f'<img class="fan-card fan-{i}" src="{c["sm"]}" srcset="{c["sm"]} 480w, {c["lg"]} 960w" '
                       f'sizes="(max-width: 700px) 34vw, 280px" alt="" width="480" height="480" fetchpriority="high">')
    return "\n        ".join(out)


STORE_ART_JSON = json.dumps({u: {k: v[k] for k in ("sm", "lg", "w", "h")} for u, v in STORE_ART.items()},
                            separators=(",", ":"))

STORE_BODY = f"""    <section class="page-head store-hero">
      <img class="page-head-art" {banner(photo("hub", "square") or "/assets/img/art/header.webp", dim=True)} sizes="100vw" alt="" width="1920" height="1080" fetchpriority="high">
      <div class="wrap store-hero-grid">
        <div class="store-hero-copy reveal">
          <span class="eyebrow">Store</span>
          <h1>The BattleTown Store</h1>
          <p class="lead">BattleBucks, XP Boosts, Class Collections and bundles, delivered straight to your account on <code>{ADDRESS}</code>.</p>
          <a class="store-deal" id="store-deal" href="#store-app" hidden></a>
          <ul class="store-trust">
            <li>Secure checkout by Tebex</li>
            <li>We never see your card</li>
            <li>Delivered to your account</li>
          </ul>
        </div>
        <div class="store-fan" aria-hidden="true">
        {store_fan()}
        </div>
      </div>
    </section>

    <section class="section-tight store-section">
      <div class="wrap">
        <script type="application/json" id="store-art">{STORE_ART_JSON}</script>
        <!-- Filled by assets/js/store.js from Tebex Headless when a webstore token is set in config.js. -->
        <div id="store-app" hidden>
          <form class="store-name" id="store-name-form" autocomplete="on">
            <span class="store-head" id="store-head" aria-hidden="true"></span>
            <div class="store-name-body">
              <label for="store-name">Who's it for?</label>
              <div class="store-name-row">
                <input id="store-name" name="username" type="text" inputmode="text" autocapitalize="off" autocorrect="off" spellcheck="false" maxlength="16" placeholder="Minecraft name" required>
                <button class="copy-btn" type="submit">Use name</button>
              </div>
              <p class="store-name-status" id="store-name-status" aria-live="polite">Type the Minecraft: Java Edition name that should get the items. Buying a gift? Type your friend's name.</p>
            </div>
          </form>

          <p class="store-message" id="store-message" role="alert" hidden></p>

          <nav class="store-cats" id="store-cats" aria-label="Store sections"></nav>

          <div class="store-layout">
            <div class="store-main">
              <div id="store-shelves"><p class="store-loading">Loading the store</p></div>
            </div>

            <aside class="basket" id="basket" aria-label="Basket">
              <div class="basket-head"><h2>Basket</h2><span class="basket-count" id="basket-count">0</span></div>
              <p class="basket-for" id="basket-note"></p>
              <ul class="basket-items" id="basket-items"></ul>
              <p class="basket-save" id="basket-save" hidden></p>
              <p class="basket-total-row"><span>Total</span> <strong id="basket-total"></strong></p>
              <button class="btn basket-checkout" id="basket-checkout" type="button" disabled>Checkout</button>
              <p class="basket-note">Prices are in Canadian dollars. Taxes are added at checkout. Purchases are covered by the <a href="/rules/#terms">Terms of Service</a>.</p>
            </aside>
          </div>

          <a class="btn basket-bar" id="basket-bar" href="#basket">Basket</a>

          <dialog class="product-dialog" id="product-dialog" aria-labelledby="product-dialog-title"></dialog>
        </div>

        <div class="callout" id="store-coming-soon">
          <p><strong>Buy in game.</strong> Join <code>{ADDRESS}</code> and type <code>/store</code>. Checkout is handled by Tebex, and we never see your card details.</p>
        </div>
        <noscript><p>The store loads from Tebex, which needs JavaScript. You can also buy in game with <code>/store</code>.</p></noscript>
      </div>
    </section>
"""

THANKS_BODY = f"""    <section class="page-head">
      <canvas class="embers" aria-hidden="true"></canvas>
      <div class="wrap reveal">
        <span class="eyebrow">Thank you</span>
        <h1>You're all set!</h1>
        <p class="lead">Your purchase is on its way. Tebex emails your receipt.</p>
        <p class="thanks-for" id="thanks-for" hidden></p>
      </div>
    </section>
    <script>
      // Show who the purchase went to (the line below this section then forgets the finished basket).
      (function () {{
        try {{
          var saved = JSON.parse(localStorage.getItem("bt-store-basket") || "null");
          if (!saved || !/^[A-Za-z0-9_]{{3,16}}$/.test(saved.username || "")) {{ return; }}
          var box = document.getElementById("thanks-for");
          var img = document.createElement("img");
          img.src = "https://mc-heads.net/avatar/" + encodeURIComponent(saved.username) + "/64";
          img.alt = ""; img.width = 48; img.height = 48;
          var who = document.createElement("span");
          who.innerHTML = "Delivering to <strong></strong>";
          who.querySelector("strong").textContent = saved.username;
          box.appendChild(img); box.appendChild(who); box.hidden = false;
        }} catch (e) {{}}
      }})();
    </script>

    <section class="section-tight">
      <div class="wrap">
        <ol class="steps reveal">
          <li><strong>Join</strong> <code>{ADDRESS}</code>. Delivery can take a few minutes after payment.</li>
          <li><strong>BattleBucks</strong> go straight to your balance. <strong>XP Boosts</strong>, <strong>Collections</strong> and <strong>bundles</strong> show up in game, ready to use. Cosmetics are in your <code>/wardrobe</code>.</li>
          <li>Something missing after 15 minutes? Email <a href="mailto:support@battletown.store">support@battletown.store</a> or open a ticket on the <a href="{DISCORD}">Discord</a>.</li>
        </ol>
        <div class="btn-row" style="justify-content: flex-start; margin-top: 28px">
          <a class="btn" href="/store/">Back to the store</a>
        </div>
      </div>
    </section>
    <script>try {{ localStorage.removeItem("bt-store-basket"); }} catch (e) {{}}</script>
"""

# ---------------------------------------------------------------- Live stats (phase 3)

SEARCH_FORM = """<form class="store-name-row player-search" data-player-search role="search">
            <input type="text" name="name" placeholder="Player name" aria-label="Minecraft name" autocapitalize="off" autocorrect="off" spellcheck="false" maxlength="16" required>
            <button class="copy-btn" type="submit">Find</button>
          </form>"""

LEADERBOARDS_BODY = f"""    <section class="page-head">
      <img class="page-head-art" {banner(PAGE_ART["leaderboards"], dim=True)} sizes="100vw" alt="" width="1920" height="1080" fetchpriority="high">
      <div class="wrap reveal">
        <span class="eyebrow">Live from the Hub</span>
        <h1>Leaderboards</h1>
        <p class="lead">The same boards that stand in the Hub's halls of fame, updated about every minute. Tap a name to see their profile.</p>
        {SEARCH_FORM}
        <div class="online-now" data-online-now hidden>
          <span class="online-label"><span class="dot is-online"></span> Online now: <span data-online-count></span></span>
          <ul></ul>
        </div>
      </div>
    </section>

    <section class="section-tight">
      <div class="wrap" id="leaderboards">
        <p class="store-loading">Loading the leaderboards</p>
        <noscript><p class="lead">The leaderboards load live from the server, which needs JavaScript. Turn it on, or see them on the boards in the Hub.</p></noscript>
      </div>
    </section>

    <section class="section-tight" data-recent-matches="12" hidden>
      <div class="wrap faq-wrap">
        <h2>Recent matches</h2>
        <ol class="recent-matches"></ol>
      </div>
    </section>
"""


def classes_json():
    import json
    return json.dumps({c["id"]: {"name": c["name"], "colour": accent(c)} for c in CARDS}, separators=(",", ":"))


PLAYER_BODY = f"""    <section class="section-tight">
      <div class="wrap">
        <div class="profile-search">{SEARCH_FORM}</div>
        <div id="profile"><p class="store-loading">Loading player</p></div>
        <noscript><p class="lead">Player pages load live from the server, which needs JavaScript. Turn it on to see this player.</p></noscript>
      </div>
    </section>
    <script>window.BT_CLASSES = {classes_json()};</script>
"""

# ---------------------------------------------------------------- Map names (for recent matches)


def map_names():
    """Map id -> display name from the live maps.yml (official Maps)."""
    import json
    names, current = {}, None
    try:
        for line in open(MAPS_YML):
            top = re.match(r"^  ([a-z0-9_]+):\s*$", line)
            if top:
                current = top.group(1)
                continue
            shown = re.match(r"^    display-name:\s*(.+?)\s*$", line)
            if shown and current and current not in names:
                names[current] = shown.group(1).strip("'\"")
    except OSError:
        pass
    return json.dumps(names, separators=(",", ":"))


MAPS_SCRIPT = f"    <script>window.BT_MAPS = {map_names()};</script>\n"

# ---------------------------------------------------------------- One page per class


def class_description(c):
    """A search description of at most 155 characters that never stops mid-sentence."""
    text = f"{c['name']}: {c['role']} in BattleTown's {c['hall']}. {c['playstyle']}"
    for n, e in c["abilities"]:
        more = f"{text} {n}: {e}"
        if len(more) > 155:
            break
        text = more
    return text if len(text) <= 155 else text[:152].rsplit(" ", 1)[0] + "…"


def ability_keys(c, k):
    """Key caps for an ability: F, or Shift + F."""
    meta = c.get("ability_meta") or []
    key = meta[k][0] if k < len(meta) else None
    if not key:
        return ""
    caps = '<span class="plus">+</span>'.join(f"<kbd>{html.escape(part)}</kbd>" for part in key.split("+"))
    return f'<span class="keycaps" aria-label="Key: {html.escape(key.replace("+", " plus "))}">{caps}</span>'


def ability_cooldown(c, k):
    meta = c.get("ability_meta") or []
    cd = meta[k][1] if k < len(meta) else None
    if not cd:
        return ""
    return f'<em class="cooldown">{("%g" % cd)} sec cooldown</em>'


def class_combos(c):
    lines = COMBOS.get(c["id"], [])
    if not lines:
        return ""
    return ("\n            <h2 style=\"margin-top: 28px\">Combos</h2>\n            <ul class=\"abilities abilities-big\">"
            + "".join(f"<li><span>{html.escape(x)}</span></li>" for x in lines) + "</ul>")


COMBOS = parse_class_combos()


def parse_counter_tips():
    """The one tip the game gives you when a class beats you (CounterTips.java)."""
    src = open(COUNTER_TIPS_JAVA).read()
    return dict(re.findall(r'Map\.entry\("(\w+)", "([^"]+)"\)', src))


def parse_ratings():
    """BEST AT and WATCH OUT, word for word from the class card (HQ's ratings.py)."""
    src = open(RATINGS_PY).read()
    return {c: (good, bad) for c, good, bad in re.findall(r'"(\w+)":\s+\(\([\d, ]+\),\s+"([^"]+)",\s+"([^"]+)"\)', src)}


COUNTER_TIPS = parse_counter_tips()
RATINGS = parse_ratings()
assert set(COUNTER_TIPS) == set(RATINGS) == {c["id"] for c in CARDS}, "a class has no tip or no ratings"


def class_facts_row(c):
    good, bad = RATINGS[c["id"]]
    return (f'<ul class="quiz-facts reveal"><li><strong>Best at</strong>{html.escape(good)}</li>'
            f'<li><strong>Watch out</strong>{html.escape(bad)}</li>'
            f'<li><strong>How to beat the {c["name"]}</strong>{html.escape(COUNTER_TIPS[c["id"]])}</li></ul>')


def class_page(i, c):
    prev_c, next_c = CARDS[i - 1], CARDS[(i + 1) % len(CARDS)]
    abilities = "".join(
        f'<li>{ability_keys(c, k)}<strong>{html.escape(n)}</strong><span>{html.escape(e)}</span>{ability_cooldown(c, k)}</li>'
        for k, (n, e) in enumerate(c["abilities"]))
    passives = "".join(f'<li class="passive"><span class="keycaps"><kbd>Passive</kbd></span><strong>{html.escape(p)}</strong></li>'
                       for p in c.get("passives", []))
    weapons = "".join(
        f"<li><strong>{html.escape(n)}</strong>{(' · ' + html.escape(k)) if k else ''}</li>"
        for n, k in map(weapon_name, c["weapons"]))
    supplies = "".join(f"<li>{html.escape(x)}</li>" for x in c["supplies"])
    mates = [m for m in CARDS if m["hall"] == c["hall"] and m["id"] != c["id"]]
    views = class_views(c)
    gallery = "\n".join(
        f'          <a class="shot reveal" style="--delay: {k * 0.06:.2f}s" href="{xl(full) or full}" data-lightbox="{c["id"]}">'
        f'<img src="{thumb}" srcset="{widths(thumb, full)}" sizes="(max-width: 700px) 100vw, 50vw" alt="{html.escape(alt)}" loading="lazy" width="1920" height="1080">'
        f'<span>{label}</span></a>'
        for k, (full, thumb, label, alt) in enumerate(views))
    mate_links = "".join(
        f'<a href="/classes/{m["id"]}/" style="--pick: {accent(m)}"><img src="/assets/img/photos/classes/{m["id"]}-chip.webp" alt="" loading="lazy" width="480" height="300"><span>{m["name"]}</span></a>'
        for m in mates)
    return f"""    <section class="class-hero" style="--accent: {accent(c)}">
      <img class="class-hero-img" {big(views[0][0])} sizes="100vw" alt="{html.escape(views[0][3])}" width="1920" height="1080" fetchpriority="high">
      <div class="wrap class-hero-text reveal">
        <p class="slide-hall">{c['hall']} · {html.escape(c['role'])}</p>
        <h1 class="slide-name">{c['name']}</h1>
        <p class="slide-motto">{html.escape(c['tagline'])}</p>
        <p class="slide-line">{html.escape(c['playstyle'])}</p>
      </div>
    </section>

    <section class="section-tight" style="--accent: {accent(c)}">
      <div class="wrap">
        <div class="class-detail">
          <div class="reveal">
            <h2>Abilities</h2>
            <ul class="abilities abilities-big">{abilities}{passives}</ul>{class_combos(c)}
          </div>
          <div class="reveal" style="--delay: 0.1s">
            <h2>Kit</h2>
            <ul class="chips">{weapons}{supplies}<li>{hearts_text(c['id'])}</li></ul>
            <p class="lead" style="margin-top: 18px">Pick the {c['name']} on a class pad in the <strong>{c['hall']}</strong> in the Hub. You can switch class between matches.</p>
            <div class="btn-row" style="justify-content: flex-start">
              <a class="btn" href="/#join">Play now</a>
              <button class="btn btn-ghost" type="button" data-copy="https://battletown.store/classes/{c['id']}/">Copy link</button>
            </div>
          </div>
        </div>

        <h2 class="sr-only">Strengths and weaknesses</h2>
        {class_facts_row(c)}

        {watch_frame(c["id"], "The " + c["name"] + " in a fight")}

        <h2 class="reveal" style="margin-top: 48px">Up close</h2>
        <p class="lead reveal" style="margin-top: 0">The {c['name']}'s armour, weapons and class pad, as they stand in the {c['hall']}.</p>
        <div class="gallery">
{gallery}
        </div>

        <h2 class="reveal" style="margin-top: 48px">More in the {c['hall']}</h2>
        <div class="picker reveal">{mate_links}</div>

        <div class="class-nav">
          <a class="btn btn-small" href="/classes/{prev_c['id']}/">‹ {prev_c['name']}</a>
          <a class="btn btn-small" href="/classes/">All classes</a>
          <a class="btn btn-small" href="/classes/{next_c['id']}/">{next_c['name']} ›</a>
        </div>
      </div>
    </section>
"""


def write_calendar():
    """alpha.ics: the public alpha as a calendar event (Apple, Outlook, Google import)."""
    ics = "\r\n".join([
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//BattleTown//Website//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
        "BEGIN:VEVENT", "UID:battletown-public-alpha-2026@battletown.store", "DTSTAMP:20261104T000000Z",
        "DTSTART:20261201T050000Z", "DTEND:20261201T070000Z",
        "SUMMARY:BattleTown public alpha",
        "DESCRIPTION:BattleTown opens! Join at play.battletown.store (Minecraft: Java Edition 26.3 or newer). https://battletown.store",
        "LOCATION:play.battletown.store", "URL:https://battletown.store/",
        "BEGIN:VALARM", "TRIGGER:-PT30M", "ACTION:DISPLAY", "DESCRIPTION:BattleTown opens in 30 minutes", "END:VALARM",
        "END:VEVENT", "END:VCALENDAR", ""])
    with open(os.path.join(SITE, "alpha.ics"), "w", newline="") as f:
        f.write(ics)


# ---------------------------------------------------------------- Rules


def java_string(s):
    return s.replace('\\"', '"').replace("\\\\", "\\")


def parse_rules():
    src = open(RULES_JAVA).read()
    updated = re.search(r'UPDATED = "([^"]*)" \+ VERSION \+ "([^"]*)"', src)
    version = re.search(r"VERSION = (\d+);", src).group(1)
    updated_text = updated.group(1) + version + updated.group(2)

    def list_of(name):
        block = re.search(name + r" =\s*List\.of\((.*?)\);", src, re.S).group(1)
        return [java_string(m) for m in re.findall(r'"((?:[^"\\]|\\.)*)"', block)]

    short_rules = list_of("SHORT_RULES")
    short_punish = re.search(r'SHORT_PUNISHMENT =\s*"([^"]*)"', src).group(1)
    short_terms = list_of("SHORT_TERMS")

    docs = {}
    for name in ("RULES_PAGES", "TERMS_PAGES", "PRIVACY_PAGES"):
        start = src.index(f"List<Page> {name} =")
        end = src.index("\n            );", start)
        block = src[start:end]
        blocks = []
        for kind, text in re.findall(r'(heading|text|note)\(\s*("(?:[^"\\]|\\.)*"|UPDATED)\s*\)', block):
            text = updated_text if text == "UPDATED" else java_string(text[1:-1])
            blocks.append((kind, text))
        docs[name] = blocks
    return short_rules, short_punish, short_terms, docs


def linkify(text):
    t = html.escape(text)
    t = t.replace("support@battletown.store", '<a href="mailto:support@battletown.store">support@battletown.store</a>')
    t = t.replace("discord.gg/trSB8HCrTM", f'<a href="{DISCORD}">discord.gg/trSB8HCrTM</a>')
    t = re.sub(r"(/report)", r"<code>\1</code>", t)
    return t


def render_doc(blocks):
    out = []
    for kind, text in blocks:
        if kind == "heading":
            out.append(f"          <h3>{html.escape(text)}</h3>")
        elif kind == "note":
            out.append(f'          <p class="note">{html.escape(text)}</p>')
        else:
            out.append(f"          <p>{linkify(text)}</p>")
    return "\n".join(out)


short_rules, short_punish, short_terms, docs = parse_rules()
short_rules_html = "\n".join(f"            <li>{linkify(r)}</li>" for r in short_rules)
short_terms_html = "\n".join(f"            <li>{html.escape(t)}</li>" for t in short_terms)

GOATCOUNTER_PRIVACY = ("<p>Visitor numbers are counted with GoatCounter, which sets no cookies and keeps no personal information, only which pages are visited (never a player name) and roughly from where.</p>"
                       if GOATCOUNTER_CODE else "")

RULES_BODY = f"""    <section class="page-head">
      <div class="wrap reveal">
        <span class="eyebrow">Fair play</span>
        <h1>Rules &amp; Terms</h1>
        <p class="lead">The same Server Rules, Terms of Service and Privacy Policy you agree to in game with <code>/rules</code>.</p>
        <div class="doc-tabs">
          <a class="btn btn-small" href="#rules">Server Rules</a>
          <a class="btn btn-small" href="#terms">Terms of Service</a>
          <a class="btn btn-small" href="#privacy">Privacy Policy</a>
        </div>
      </div>
    </section>

    <section class="section-tight">
      <div class="wrap doc">
        <div class="card reveal">
          <h2>In short</h2>
          <ol class="short">
{short_rules_html}
          </ol>
          <p>{html.escape(short_punish)}</p>
          <ul>
{short_terms_html}
          </ul>
        </div>
      </div>
    </section>

    <section class="section-tight" id="rules">
      <div class="wrap doc">
        <h2>Server Rules</h2>
{render_doc(docs["RULES_PAGES"])}
      </div>
    </section>

    <section class="section-tight" id="terms">
      <div class="wrap doc">
        <h2>Terms of Service</h2>
{render_doc(docs["TERMS_PAGES"])}
      </div>
    </section>

    <section class="section-tight" id="privacy">
      <div class="wrap doc">
        <h2>Privacy Policy</h2>
{render_doc(docs["PRIVACY_PAGES"])}
        <h3>THIS WEBSITE</h3>
        <p>battletown.store is a plain website hosted on GitHub Pages. It sets no cookies and has no ads. GitHub may log your IP address when you visit, to run and protect its service.</p>
        <p>The home page asks mcsrvstat.us, a public server-status service, whether the BattleTown server is online, so your browser contacts that service when you visit it.</p>
        <p>The Store page talks to Tebex to show what's for sale and to keep your basket. It sends Tebex the Minecraft name you type there, and your browser remembers that name and your basket on your own device. Payment happens on Tebex's checkout, under Tebex's own terms and privacy policy.</p>
        <p>The Leaderboards and player pages read BattleTown's own public stats feed (api.battletown.store). Player heads and skins (on player pages, the Leaderboards, the home page's podium, player invites, and next to the name you type in the Store) are drawn by mc-heads.net, a third-party service, so your browser contacts it on those pages.</p>
        <p>The home page and Leaderboards show how many players are on the server right now, and the latest public matches. Discord buttons show the server's member count from Discord's public invite information.</p>
        {GOATCOUNTER_PRIVACY}
        <p>If you turn on the music, your browser remembers that for the rest of your visit. Music never plays until you tap it.</p>
        <p>The Blockling mini game (the little bed in the corner) keeps its best score and whether it's awake in your own browser. Nothing about it is sent anywhere.</p>
      </div>
    </section>
"""

NOT_FOUND = """    <script>
      (function () {
        // battletown.store/player/NAME, typed or from an older share, opens that player's page.
        var m = location.pathname.match(/^\\/player\\/([A-Za-z0-9_]{1,16})\\/?$/);
        if (m) { location.replace("/player/?name=" + m[1]); }
      })();
    </script>
    <section class="hero" style="min-height: 70vh">
      <canvas class="embers" aria-hidden="true"></canvas>
      <div class="wrap">
        <h1>Lost in the arena</h1>
        <p class="lead" style="margin: 0 auto 26px">That page doesn't exist, or it moved. Try one of these:</p>
        <div class="btn-row"><a class="btn" href="/">Back to the Hub</a><a class="btn btn-ghost" href="/classes/">Classes</a>
          <a class="btn btn-ghost" href="/modes/">Game modes</a><a class="btn btn-ghost" href="/maps/">Maps</a>
          <a class="btn btn-ghost" href="/leaderboards/">Leaderboards</a><a class="btn btn-ghost" href="/store/">Store</a></div>
        <p class="lead" style="margin: 26px auto 0">Looking for a player? Their page is <strong>battletown.store/player/NAME</strong>.</p>
      </div>
    </section>
"""

# ---------------------------------------------------------------- What's new
# Player-facing notes for updates that are LIVE on the server (each one shipped in a BattleTown-Bloom-Updates kit).
# Newest first. Add an entry when a kit with player-visible changes ships.
WHATS_NEW = [
    ("2026-12-29", "Necromancer, parties and loading", [
        ("Necromancer", "Works the same in every mode. Kills give Souls, you keep them until you die, and 2 Souls let you rise, once a match. A Duel no longer gives a free rise."),
        ("Parties", "Lose connection in a match and you stay in your party while your spot is held."),
        ("Loading", "Shows how much of the game has downloaded."),
        ("Ignore", "Now covers Duel offers, rematches and Respect."),
    ]),
    ("2026-12-28", "Duel a friend, and your own page", [
        ("Duel a friend", "<code>/friends</code>, pick them, DUEL. First to 3, on an official Map. Just for fun: no Money or XP. A party of two can press DUEL too."),
        ("Your page", "<code>/stats</code>, then COPY MY PAGE. Share your record with anyone."),
        ("Alchemist", "The Cauldron has a new look. It boils in the color of your last flask."),
        ("Queue", "Tells you when every Map is busy."),
    ]),
    ("2026-12-27", "First fights and invites", [
        ("Slow connections", "Duelist's Dash, Lancer's lunge and Acrobat's Meteor go their full distance on a slow connection too."),
        ("Lancer", "Counterthrust now lunges its full 5 blocks for everyone. It was falling short."),
        ("New players", "After your first class, FIGHT NOW takes you straight to a match. Can't choose? It gives you a random class."),
        ("First match", "Against bots, your first match lets you respawn, and the bots are easy."),
        ("Discord", "<code>/discord</code> gives you the link."),
        ("Invite a friend", "<code>/friends</code>, then COPY INVITE LINK. Your friend sees who asked and how to join."),
        ("Website", "<a href=\"/quiz/\">Which class are you?</a> Three taps. Every class page now says how to beat that class."),
    ]),
    ("2026-12-27", "Results, tests and fixes", [
        ("Winning kill", "Now counts in Free For All and Team Deathmatch results."),
        ("TAB", "First place is on top."),
        ("Duels", "Results and Match History show your round score."),
        ("Damage dealt", "Killing blows now count."),
        ("Stats", "<code>/stats</code> opens your Stats screen."),
        ("Map tests", "Quick Test starts in one press, with your own class. <code>/map</code> ends it."),
        ("Rematch", "Ask first and you're in when the host says yes."),
        ("Building", "Move takes frames, paintings and armour stands along. Undo hangs frames and paintings back up, and leaves a friend's work alone."),
        ("Your Maps", "Approved Maps keep their frames, paintings and biome in matches."),
    ]),
    ("2026-12-27", "Ability fixes", [
        ("Necromancer", "Reanimate brings you back with 3 hearts, not full health. Bots can Reanimate too."),
        ("Poseidon", "Undertow makes your next Rush go farther."),
        ("Frostborn", "Whiteout lasts its full 4 seconds, up from 3. Same damage."),
        ("Duelist", "No Feint while rooted."),
        ("Necromancer", "Finishing another Necromancer who is down now gives you a Soul."),
        ("Pyromancer", "Cinderbow's fire counts as yours until it goes out."),
    ]),
    ("2026-12-24", "Class balance", [
        ("Guardian", "Softer axe hits. Last Bastion comes back in 14 seconds, up from 11."),
        ("Warden", "Tougher: Protection III armour, up from I."),
        ("Geomancer", "Tougher: Protection II armour, up from I."),
        ("Ranger", "Hunter's Mark adds 35% damage, down from about 50%."),
        ("Duelist", "Perfect Form adds 30% damage, down from about 43%."),
    ]),
    ("2026-12-22", "Faster fights, class combos and settling it", [
        ("Every class hits harder", "Dashes, dives and shots are faster, and the screen kicks and flashes at the moment a big hit lands. The <a href='/classes/acrobat/'>Acrobat</a>'s Meteor Strike now comes down like a meteor."),
        ("Combos", "Abilities now react to each other. Light a poison cloud with a Fireball, shatter a chilled foe with Fault Line, or ride a Lancer's charge through a Crystal Wall. The class pages list them."),
        ("Hub sparring", "Hit another player in the Hub to spar, first to 10, no damage. Then both crouch twice to settle it in a private Duel. The game keeps the score between the two of you."),
        ("Respect", "Good fight? After a match, give one opponent Respect. It shows on their profile."),
        ("Weapon stories", "Your class weapon remembers what you did with it in public matches. Hover over it to see."),
        ("Building", "After a test, press Fight Map: the floor glows where the fighting was, red where it was busiest."),
    ]),
    ("2026-12-16", "Class reworks and smarter matches", [
        ("Duels", "Duels are now <strong>first to 3 rounds</strong>. A round that keeps ending level is settled by damage dealt, then a 60-second sudden death where the next hit wins. No more coin flips."),
        ("Free For All", "The kill target fits the lobby: 10 kills with 3–4 players, 15 with 5–8."),
        ("Map vote", "Small fights (Duels, 2v2 and lobbies of four or fewer) skip the biggest arenas. See every Map's size, Micro to Huge, on the <a href=\"/maps/\">Maps page</a>."),
        ("Parties", "Parties can now queue Free For All and Last Alive together, as well as Team Deathmatch."),
        ("Know what hit you", "A death recap shows who hurt you and with what, with a tip for beating the class that downed you. The kill feed shows team colours, the finishing move and Team Deathmatch assists, and every fighter's nameplate shows their class."),
        ("Your stats", "Profile → Stats → By Class shows your record with each class. New Duel achievement: Quick Draw, for winning a Duel in under 90 seconds."),
        ("Classes", "New abilities: the <a href=\"/classes/knight/\">Knight</a>'s War Banner, the <a href=\"/classes/assassin/\">Assassin</a>'s Shadow Step, the <a href=\"/classes/alchemist/\">Alchemist</a>'s Cauldron and the <a href=\"/classes/acrobat/\">Acrobat</a>'s reworked Meteor Strike. The Stormcaller, Warden, Geomancer and Poseidon got bigger, clearer effects, the Guardian's dome and slam are now separate abilities, and you can see the Lancer's skewer drag."),
        ("Building", "The Build Wand has a tool wheel: hold right-click, look at a tool, let go. Undo now goes back 30 labelled steps, and Build Tools and Quick Test are on the Map Menu."),
    ]),
    ("2026-12-15", "Minecraft 26.4 and smoother first joins", [
        ("26.4", "Players on Minecraft Java 26.4 can now join, as well as 26.3."),
        ("New players", "Fixes for slow resource-pack downloads, keeping your class after a reconnect, and leaving a queue with <code>/play leave</code>."),
    ]),
    ("2026-12-01", "The public alpha is open", [
        ("Open to all", "BattleTown opened to everyone at <code>play.battletown.store</code>. Thanks for playing, and tell us what you think on the <a href=\"https://discord.gg/trSB8HCrTM\">Discord</a>."),
    ]),
]


def whats_new_entries():
    out = []
    dates = [entry[0] for entry in WHATS_NEW]
    for at, (date, title, items) in enumerate(WHATS_NEW):
        later = dates[:at].count(date)  # two updates in one day need two anchors
        nice = time.strftime("%-d %B %Y", time.strptime(date, "%Y-%m-%d"))
        lis = "\n".join(f"              <li><strong class='tag'>{name}</strong> {text}</li>" for name, text in items)
        out.append(f"""        <article class="card update reveal" id="u{date}{f"-{later + 1}" if later else ""}">
          <time datetime="{date}">{nice}</time>
          <h2>{title}</h2>
          <ul>
{lis}
          </ul>
        </article>""")
    return "\n".join(out)


WHATS_NEW_BODY = f"""    <section class="page-head">
      <img class="page-head-art" {banner(PAGE_ART["modes"], dim=True)} sizes="100vw" alt="" width="1920" height="1080" fetchpriority="high">
      <div class="wrap reveal">
        <span class="eyebrow">Updates</span>
        <h1>What's new</h1>
        <p class="lead">BattleTown is in public alpha and changes fast. Here's what's new on the server, newest first.</p>
      </div>
    </section>

    <section class="section-tight">
      <div class="wrap updates">
{whats_new_entries()}
      </div>
    </section>
"""

HOME = HOME + MAPS_SCRIPT
LEADERBOARDS_BODY = LEADERBOARDS_BODY + MAPS_SCRIPT
page("/", None, "BattleTown: class-based PvP arenas for Minecraft Java 26.3 or newer. Public alpha. Join at play.battletown.store.", HOME,
     scripts=("/assets/js/stats.js",))
page("/leaderboards/", "Leaderboards", "Live BattleTown leaderboards: Champions, Records and Builders, straight from the Hub.", LEADERBOARDS_BODY,
     scripts=("/assets/js/stats.js",), image=share("leaderboards"), image_alt="BattleTown leaderboards")
page("/player/", "Player", "A BattleTown player's profile: rank, wins, kills, best classes and leaderboard places.", PLAYER_BODY,
     scripts=("/assets/js/stats.js",))
for _i, _c in enumerate(CARDS):
    page(f"/classes/{_c['id']}/", f"{_c['name']} · Minecraft PvP Class",
         class_description(_c),
         class_page(_i, _c), image=share(f"class-{_c['id']}"), image_alt=f"The {_c['name']}, {_c['role']} in BattleTown's {_c['hall']}")

page("/vs/", "Fight me", "16 classes, quick fights, free to join. Minecraft Java.", VS_BODY, scripts=("/assets/js/vs.js",), canonical="/",
     share_title="Fight me on BattleTown", image=share("modes"), image_alt="BattleTown: Duel, Free For All, Team Deathmatch and Last Alive")
page("/quiz/", "Which Minecraft PvP class are you?", "Three taps to find your BattleTown class. 16 Minecraft PvP classes, one is you.", QUIZ_BODY,
     scripts=("/assets/js/quiz.js",), image=share("classes"), image_alt="BattleTown's 16 classes", share_title="Which class are you?")
for _c in CARDS:
    page(f"/quiz/{_c['id']}/", f"{_c['name']} · Which class are you?", f"{_c['playstyle']} Three taps to find yours.", quiz_result(_c),
         scripts=("/assets/js/quiz.js",), canonical="/quiz/", share_title=f"I'm the {_c['name']}. Which class are you?",
         image=share(f"class-{_c['id']}"), image_alt=f"The {_c['name']} in BattleTown's {_c['hall']}")
page("/classes/", "Minecraft PvP classes", "Meet all 16 BattleTown classes: eight Warriors & Hunters and eight Mages & Specialists, each with its own weapons, armour and two abilities.", CLASSES_BODY, scripts=("/assets/js/classes.js",),
     image=share("classes"), image_alt="BattleTown's 16 classes")
page("/modes/", "Minecraft PvP game modes", "Four Minecraft PvP modes: Duel, Free For All, Team Deathmatch and Last Alive. Free to play on BattleTown.", MODES_BODY,
     image=share("modes"), image_alt="BattleTown game modes: Duel, Free For All, Team Deathmatch and Last Alive")
page("/maps/", "Minecraft PvP Maps", "BattleTown's official Maps, and how to build your own Map and get it into public matches.", MAPS_BODY,
     image=share("maps"), image_alt="BattleTown's official Maps")
page("/store/", "Store", "The BattleTown store: BattleBucks, XP Boosts, Class Collections and bundles, with checkout by Tebex.", STORE_BODY, scripts=("/assets/js/store.js",),
     image=share("store"), image_alt="The BattleTown store")
page("/store/thanks/", "Thank you", "Thanks for supporting BattleTown. Your purchase is on its way to your account.", THANKS_BODY)
page("/whats-new/", "What's new", "What's new on the BattleTown Minecraft server: class reworks, match rule changes, new features and fixes, newest first.", WHATS_NEW_BODY,
     image=share("modes"), image_alt="What's new on BattleTown")
page("/rules/", "Rules & Terms", "BattleTown Server Rules, Terms of Service and Privacy Policy.", RULES_BODY)
page("/404", "Page not found", "This page doesn't exist. Head back to BattleTown: class-based PvP for Minecraft Java.", NOT_FOUND)
# Addresses easy to say in a video: battletown.store/discord. Not in the sitemap; each only sends you on.
for _short, (_to, _name) in {"join": ("/#join", "How to join"), "play": ("/#join", "How to join"), "discord": (DISCORD, "Discord")}.items():
    os.makedirs(os.path.join(SITE, _short), exist_ok=True)
    with open(os.path.join(SITE, _short, "index.html"), "w") as f:
        f.write(f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_name} · BattleTown</title>
  <meta name="robots" content="noindex">
  <meta name="description" content="Class-based PvP for Minecraft Java. Join at {ADDRESS}.">
  <meta property="og:title" content="{_name} · BattleTown">
  <meta property="og:description" content="Class-based PvP for Minecraft Java. Join at {ADDRESS}.">
  <meta property="og:image" content="{SOCIAL_CARD}">{share_meta(SOCIAL_CARD, "BattleTown: class-based PvP arenas for Minecraft Java. play.battletown.store")}
  <meta name="twitter:card" content="summary_large_image">
  <meta http-equiv="refresh" content="1; url={_to}">
  <style>body{{background:#07070a;color:#fff;font:18px system-ui;display:grid;place-items:center;min-height:90vh}}a{{color:#F5B82E}}</style>
</head>
<body><a href="{_to}">{_name}</a>
{goatcounter_tag(f"/{_short}/", f"{_name} · BattleTown")}
<script>setTimeout(function(){{location.replace("{_to}")}},400)</script></body>
</html>
""")

# What tools/make-share-cards.py draws: each card names its photo by (group, name) as tools/photo-picks.json does,
# so the card script can build from the full-size raw shot. Kept in tools/, not served.
SHARE_SPEC = {
    "classes": [{"id": c["id"], "name": c["name"], "hall": c["hall"], "role": c["role"], "tagline": c["tagline"],
                 "accent": c["colour"], "photo": ["classes", f"{c['id']}-hero"]} for c in CARDS],
    "pages": [
        {"name": "classes", "title": "16 CLASSES", "line": "Warriors Hall and Mages Hall. Pick your fighter.",
         "photo": ["hub", "warriors_hall"], "accent": "#F5B82E"},
        {"name": "modes", "title": "GAME MODES", "line": "Duel · Free For All · Team Deathmatch · Last Alive",
         "photo": ["maps", "fantasy"], "accent": "#F5B82E"},
        {"name": "maps", "title": "THE MAPS", "line": "Official arenas, plus Maps built by players",
         "photo": ["maps", "atlantis"], "accent": "#3FB6E0"},
        {"name": "store", "title": "THE STORE", "line": "BattleBucks, XP Boosts and Class Collections",
         "photo": ["hub", "square"], "accent": "#C77DFF"},
        {"name": "leaderboards", "title": "LEADERBOARDS", "line": "Champions, Records and Builders, live",
         "photo": ["hub", "champions"], "accent": "#F5B82E"},
    ],
}
with open(os.path.join(SITE, "tools", "share-cards.json"), "w") as f:
    json.dump(SHARE_SPEC, f, indent=1)

with open(os.path.join(SITE, "sitemap.xml"), "w") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
    today = time.strftime("%Y-%m-%d")
    for path in PAGES:
        f.write(f"  <url><loc>{SITE_URL}{path}</loc><lastmod>{today}</lastmod></url>\n")
    f.write("</urlset>\n")

with open(os.path.join(SITE, "robots.txt"), "w") as f:
    f.write(f"User-agent: *\nAllow: /\nDisallow: /store/thanks/\n\nSitemap: {SITE_URL}/sitemap.xml\n")

print("ok", sum(len(v) for v in docs.values()), "rule blocks,", len(CARDS), "class cards,", len(PAGES), "pages in sitemap")

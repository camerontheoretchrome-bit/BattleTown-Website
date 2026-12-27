"""Runs the page generator in a copy of the site. Nothing in the real site is written.

    python3 -m unittest discover -s tools/tests
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

SITE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHARE = "https://battletown.store/assets/img/share/"


def pages(root):
    out = {}
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for name in names:
            if name.endswith(".html"):
                path = os.path.join(folder, name)
                with open(path) as f:
                    out[os.path.relpath(path, root)] = f.read()
    return out


class GeneratePages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="battletown-site-")
        copy = os.path.join(cls.tmp, "site")
        shutil.copytree(SITE, copy, ignore=shutil.ignore_patterns(".git"))
        subprocess.run([sys.executable, os.path.join(copy, "tools", "generate-pages.py")],
                       check=True, stdout=subprocess.DEVNULL)
        cls.made = pages(copy)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_published_pages_are_what_the_generator_writes(self):
        live = pages(SITE)
        self.assertEqual([], [p for p in sorted(live) if live[p] != self.made.get(p)],
                         "edit tools/generate-pages.py and run it, never the pages by hand")

    def test_every_page_has_a_link_preview_card_that_exists(self):
        """Each page points at its own card from tools/make-share-cards.py (or the brand card), and describes it."""
        self.assertGreaterEqual(len(self.made), 20)
        for path, page in self.made.items():
            m = re.search(r'property="og:image" content="([^"]+)"', page)
            self.assertIsNotNone(m, path)
            url = m.group(1)
            self.assertTrue(url.startswith(SHARE), path)
            self.assertTrue(os.path.exists(os.path.join(SITE, "assets", "img", "share", url[len(SHARE):])), url)
            for tag in ('"og:image:width" content="2400"', '"og:image:height" content="1260"',
                        '"og:image:type" content="image/jpeg"', '"og:image:alt"',
                        '"twitter:image" content="%s"' % url, '"twitter:image:alt"',
                        '"twitter:card" content="summary_large_image"'):
                self.assertIn(tag, page, path)
        self.assertIn(SHARE + "home.jpg", self.made["index.html"])
        self.assertIn(SHARE + "class-knight.jpg", self.made[os.path.join("classes", "knight", "index.html")])

    def test_visitor_counter_is_never_given_a_player_name(self):
        """The Privacy Policy promises it, so each page reports its own fixed path and title, never the live ones."""
        for path, page in self.made.items():
            address = "/404" if path == "404.html" else "/" + path[:-len("index.html")]
            title = re.search(r"<title>(.*?)</title>", page).group(1)
            self.assertIn('path: "%s", title: "%s",' % (address, title), page, path)
            self.assertIn("no_onload: BT_TAGS !== location.search", page, path)

    def test_home_page_does_not_announce_a_past_launch(self):
        home = self.made["index.html"]
        ticker = re.search(r'<div class="ticker".*?</div></div>', home, re.S).group(0)
        self.assertNotIn("1 December", ticker)
        self.assertNotIn("data-countdown", home)
        self.assertIn("Public alpha</span>", home)


if __name__ == "__main__":
    unittest.main()

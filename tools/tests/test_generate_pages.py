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
CARD = "https://battletown.store/assets/img/social-card-bt.png"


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

    def test_every_page_with_the_logo_card_describes_it(self):
        with_card = {p: h for p, h in self.made.items() if 'property="og:image" content="%s"' % CARD in h}
        self.assertGreaterEqual(len(with_card), 8)
        for path, page in with_card.items():
            for tag in ('"og:image:width" content="1200"', '"og:image:height" content="630"',
                        '"og:image:type" content="image/png"', '"og:image:alt"',
                        '"twitter:image" content="%s"' % CARD, '"twitter:image:alt"'):
                self.assertIn(tag, page, path)

    def test_home_page_does_not_announce_a_past_launch(self):
        home = self.made["index.html"]
        ticker = re.search(r'<div class="ticker".*?</div></div>', home, re.S).group(0)
        self.assertNotIn("1 December", ticker)
        pill = re.search(r"<a [^>]*data-countdown=[^>]*>", home).group(0)
        self.assertIn('href="#join"', pill)
        self.assertNotIn("calendar", pill)


if __name__ == "__main__":
    unittest.main()

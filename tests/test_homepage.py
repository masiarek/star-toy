"""Keep homepage links in sync with the lessons and public documentation."""
from pathlib import Path
import re
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent


class HomepageTests(unittest.TestCase):
    def test_destinations(self):
        home = (ROOT / "index.html").read_text()
        links = re.findall(r'<a\s[^>]*href="([^"]+)"', home)
        for section in ("bulletin", "bulletin-exercises", "bulletin-python"):
            self.assertIn("wrap-around.html#" + section, links)
        for link in links:
            with self.subTest(link=link):
                url = urlsplit(link)
                if url.netloc and not url.path.startswith("/masiarek/star-toy/blob/main/"):
                    continue
                path = url.path.removeprefix("/masiarek/star-toy/blob/main/")
                text = (ROOT / path).read_text()
                if not url.fragment:
                    continue
                if path == "learn.html":
                    self.assertIn(url.fragment, ["basics", "course", *map(str, range(13))])
                elif path == "explorer.html":
                    self.assertIn("'#" + url.fragment + "'", text)
                else:
                    self.assertIn('id="' + url.fragment + '"', text)

"""The specification (FSD.md) stays traceable: IDs, anchors and links."""
import re
import unittest
from pathlib import Path

from star_toy.shortcuts import SHORTCUTS

ROOT = Path(__file__).resolve().parent.parent
FSD = (ROOT / "FSD.md").read_text(encoding="utf-8")


def ids(pattern, text):
    return set(re.findall(pattern, text))


class Traceability(unittest.TestCase):
    def test_every_shortcut_is_described(self):
        for sid in SHORTCUTS:
            self.assertIn(sid, FSD)

    def test_shortcut_guide(self):
        guide = (ROOT / "LESSONS.md").read_text(encoding="utf-8")
        for sid in SHORTCUTS:
            self.assertIn(f"[`{sid}`](LESSONS.md#{sid.lower()})", FSD)
            self.assertEqual(guide.count(f'<a id="{sid.lower()}"></a>'), 1)
        for link in re.findall(r"\]\(([^)]+)\)", guide):
            if link.startswith(("https://", "http://")):
                continue
            path, _, anchor = link.partition("#")
            target = (ROOT / path).read_text(encoding="utf-8") if path else guide
            if anchor:
                self.assertIn(f'<a id="{anchor}"></a>', target)

    def test_every_scenario_is_described(self):
        for path in (ROOT / "scenarios").glob("*.toml"):
            names = {path.stem, re.sub(r"[a-c]$", "", path.stem)}  # S10a-c are described as S10
            found = any(re.search(rf"\b{re.escape(n)}\b", FSD) for n in names)
            self.assertTrue(found, f"{path.name} is not described in FSD.md")

    def test_test_ids_in_the_suite_exist_in_the_fsd(self):
        suite = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "tests").glob("test_*.py"))
        for tid in ids(r"\b(?:TC-U\d+(?:-EG)?|AT\d\d)\b", suite):
            self.assertIn(tid, FSD)

    def test_requirements_point_at_acceptance_tests_that_exist(self):
        headings = re.findall(r"^#### (R-[A-Z]+-\d+) → (.+)$", FSD, re.M)
        self.assertGreaterEqual(len(headings), 19)
        self.assertEqual(len({r for r, _ in headings}), len(headings), "a requirement ID is used twice")
        defined = ids(r"\bAT\d\d\b", FSD.split("<a id=\"s10\"></a>", 1)[1])
        for req, targets in headings:
            for at in re.findall(r"AT\d\d", targets):
                self.assertIn(at, defined, req)

    def test_lesson_navigation(self):
        for number in range(7):
            self.assertIn(f"](#lesson-{number})", FSD)
            self.assertEqual(FSD.count(f'<a id="lesson-{number}"></a>'), 1)
        for page in ("README.md", "index.html"):
            self.assertIn("FSD.md#lessons", (ROOT / page).read_text(encoding="utf-8"))

    def test_anchors_and_relative_links(self):
        anchors = ids(r'<a id="([^"]+)"></a>', FSD)
        for target in re.findall(r"\]\(#([^)]+)\)", FSD):
            self.assertIn(target, anchors)
        for target in re.findall(r"\]\((?!https?:|#)([^)]+)\)", FSD):
            self.assertTrue((ROOT / target.split("#")[0]).exists(), target)


if __name__ == "__main__":
    unittest.main()

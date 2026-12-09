"""The scanner must find every smell in before.html and nothing in after.html.

Run from the repository root:
    python3 -m unittest discover tests
"""
import importlib.util
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "skills", "anti-slop-ui", "scripts", "slop_scan.py")
BEFORE = os.path.join(HERE, "fixtures", "before.html")
AFTER = os.path.join(HERE, "fixtures", "after.html")

# data-smell markers in before.html and the scanner category each one maps to.
MARKERS = {
    "m": "motion", "1": "eyebrow", "2": "leakage", "3": "badge", "4": "palette",
    "5": "cards", "6": "emoji", "7": "copy", "8": "second-order", "e": "evidence",
}

# Component files and the categories each must produce. Vue keeps its markup
# inside <template>, which the scanner once skipped.
FRAMEWORKS = {
    "Hero.vue": {"eyebrow", "emoji", "copy", "leakage", "evidence", "palette"},
    "Hero.svelte": {"badge", "emoji", "copy", "motion"},
    "Hero.astro": {"eyebrow", "leakage", "evidence", "second-order"},
}

spec = importlib.util.spec_from_file_location("slop_scan", SCRIPT)
slop_scan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(slop_scan)


def categories(path):
    _, report = slop_scan.scan([path])
    return {category for (_, _, category) in report.hits}


class ScanFixtures(unittest.TestCase):
    def test_every_marked_smell_is_found(self):
        with open(BEFORE, encoding="utf-8") as fh:
            marked = set(" ".join(re.findall(r'data-smell="([^"]+)"', fh.read())).split())
        self.assertEqual(marked, set(MARKERS))
        found = categories(BEFORE)
        missing = sorted(MARKERS[m] for m in marked if MARKERS[m] not in found)
        self.assertEqual(missing, [], "smells marked in before.html but not found")

    def test_component_files(self):
        for name, expected in FRAMEWORKS.items():
            found = categories(os.path.join(HERE, "fixtures", "frameworks", name))
            self.assertEqual(sorted(expected - found), [], name)

    def test_clean_page_has_no_candidates(self):
        _, report = slop_scan.scan([AFTER])
        self.assertEqual(dict(report.hits), {})


if __name__ == "__main__":
    unittest.main()

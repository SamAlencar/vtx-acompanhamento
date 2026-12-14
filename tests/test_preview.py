import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PreviewContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads((ROOT / "data/preview.synthetic.json").read_text(encoding="utf-8"))
        cls.app = (ROOT / "src/app.js").read_text(encoding="utf-8")
        cls.html = (ROOT / "index.html").read_text(encoding="utf-8")

    def test_fixture_is_explicitly_synthetic(self):
        self.assertEqual(self.fixture["meta"]["kind"], "synthetic-demo")
        self.assertIn("fictícios", self.fixture["meta"]["notice"])

    def test_all_four_record_collections_exist(self):
        for key in ("projects", "events", "decisions", "costs"):
            with self.subTest(collection=key):
                self.assertTrue(self.fixture[key])

    def test_numeric_values_are_bounded(self):
        for project in self.fixture["projects"]:
            self.assertGreaterEqual(project["progress"], 0)
            self.assertLessEqual(project["progress"], 100)
        for cost in self.fixture["costs"]:
            self.assertGreaterEqual(cost["amount_brl"], 0)

    def test_preview_reads_local_fixture_only(self):
        self.assertIn('fetch("./data/preview.synthetic.json"', self.app)
        self.assertNotRegex(self.app, r"https?://")
        self.assertNotIn("WebSocket", self.app)

    def test_safe_dom_rendering(self):
        self.assertIn("item.textContent", self.app)
        self.assertNotIn("innerHTML", self.app)
        self.assertNotIn("insertAdjacentHTML", self.app)

    def test_page_declares_synthetic_read_only_boundary(self):
        self.assertIn("PREVIEW LOCAL · DADOS SINTÉTICOS", self.html)
        self.assertIn("sem escrita", self.html.lower())
        self.assertIn("noindex,nofollow", self.html)

    def test_record_ids_are_unique(self):
        for key in ("events", "decisions", "costs"):
            ids = [item["id"] for item in self.fixture[key]]
            self.assertEqual(len(ids), len(set(ids)))


if __name__ == "__main__":
    unittest.main()

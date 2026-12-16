import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


class WebInterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (WEB / "index.html").read_text(encoding="utf-8")
        cls.app = (WEB / "app.js").read_text(encoding="utf-8")
        cls.readme = (WEB / "README.md").read_text(encoding="utf-8")
        cls.adr = (ROOT / "docs/adr/0001-interface-web-acesso-restrito.md").read_text(
            encoding="utf-8"
        )

    def test_structure_files_exist(self):
        for name in ("index.html", "app.js", "styles.css", "README.md"):
            with self.subTest(file=name):
                self.assertTrue((WEB / name).is_file())

    def test_reads_same_synthetic_json_only(self):
        self.assertIn('fetch("./data/preview.synthetic.json"', self.app)
        self.assertNotRegex(self.app, r"https?://")
        self.assertNotIn("WebSocket", self.app)
        self.assertIn("synthetic-demo", self.app)

    def test_safe_dom_rendering(self):
        self.assertIn("item.textContent", self.app)
        self.assertNotIn("innerHTML", self.app)
        self.assertNotIn("insertAdjacentHTML", self.app)

    def test_page_declares_restricted_synthetic_boundary(self):
        self.assertIn("ACESSO RESTRITO · DADOS SINTÉTICOS", self.html)
        self.assertIn("Sem login = bloqueio", self.html)
        self.assertIn("noindex,nofollow", self.html)
        self.assertIn('id="projects"', self.html)
        self.assertIn('id="filter"', self.html)

    def test_build_copies_fixture_into_web_data(self):
        self.assertIn(
            "cp data/preview.synthetic.json web/data/preview.synthetic.json",
            self.readme,
        )
        self.assertIn("Destination directory: `web`", self.readme)

    def test_adr_accepted_cites_decision(self):
        self.assertIn("Status: **aceito**", self.adr)
        self.assertIn("A2-2026-008", self.adr)
        self.assertIn("Cloudflare Pages", self.adr)
        self.assertIn("samuel.vtxsystems@gmail.com", self.adr)
        self.assertIn("Teste negativo", self.adr)


if __name__ == "__main__":
    unittest.main()

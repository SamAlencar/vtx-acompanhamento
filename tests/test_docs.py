from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
PRD = (ROOT / "docs" / "prd-mvp.md").read_text(encoding="utf-8")


class DocumentationContractTests(unittest.TestCase):
    def test_readme_links_to_prd(self):
        self.assertIn("[docs/prd-mvp.md](docs/prd-mvp.md)", README)
        self.assertTrue((ROOT / "docs" / "prd-mvp.md").is_file())

    def test_approval_state_and_evidence_are_current(self):
        self.assertIn("hipóteses H1–H4, critérios e apetite aprovados por Samuel", PRD)
        self.assertIn("issuecomment-7714928735", PRD)
        self.assertIn("A revisão independente deste PRD permanece pendente", PRD)
        self.assertIn("A aprovação não autoriza deploy", PRD)

    def test_mvp_connections_remain_in_scope_without_bypassing_dependencies(self):
        self.assertIn("ferramentas/conexões pertence ao MVP", PRD)
        self.assertIn("VTX-115", PRD)
        self.assertIn("VTX-116", PRD)
        self.assertIn("VTX-117", PRD)
        self.assertIn("segredo_ref", PRD)

    def test_public_preview_is_separate_from_private_panel(self):
        self.assertIn("fixture sintética", PRD)
        self.assertIn("painel interno exige login obrigatório", PRD)
        self.assertIn("não autoriza deploy, publicação", PRD)
        self.assertIn("nenhum dado real", PRD.lower())

    def test_local_markdown_links_resolve(self):
        for source in (ROOT / "README.md", ROOT / "docs" / "prd-mvp.md"):
            text = source.read_text(encoding="utf-8")
            for target in (part.split(")", 1)[0] for part in text.split("](")[1:]):
                if target.startswith(("https://", "http://", "mailto:", "#")):
                    continue
                path = target.split("#", 1)[0]
                if path:
                    self.assertTrue((source.parent / path).resolve().is_file(), target)


if __name__ == "__main__":
    unittest.main()

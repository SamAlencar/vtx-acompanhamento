"""Testes sintéticos dos painéis Markdown F11."""
import tempfile
import unittest
from pathlib import Path
import yaml
from gerador.painel import ErroPainel, connections, generate, phases, portfolio

def sample():
    return {
        "schema_version": 1,
        "meta": {"gerado_em": "2026-12-14T20:00:00+00:00"},
        "projeto": {
            "fases": [{"id": "F11", "nome": "Plataforma interna"}],
            "tarefas": [
                {"id": "A", "titulo": "Base pronta", "fase": "F11", "area": "Plataforma interna", "prioridade": 1, "status": "concluído", "depende_de": []},
                {"id": "B", "titulo": "Próxima etapa", "fase": "F11", "area": "Plataforma interna", "prioridade": 2, "status": "a fazer", "depende_de": ["A"]},
                {"id": "C", "titulo": "Bloqueada", "fase": "F11", "area": "Plataforma interna", "prioridade": 3, "status": "a fazer", "depende_de": ["Z"]},
                {"id": "D", "titulo": "Cancelada", "fase": "F11", "area": "Plataforma interna", "prioridade": 4, "status": "cancelado", "notas": "nota privada não exportar"},
            ],
        },
    }

class PortfolioTests(unittest.TestCase):
    def test_progresso_elegibilidade_e_bloqueios(self):
        text = portfolio(sample())
        self.assertIn("**33%** (1/3", text)
        self.assertIn("**B — Próxima etapa**", text)
        self.assertIn("Bloqueadas por dependência: 1", text)
        self.assertNotIn("nota privada não exportar", text)

    def test_resumo_por_fase(self):
        self.assertIn("| F11 | Plataforma interna | 3 | 1 | 0 | 2 | 0 | 33% |", phases(sample()))

    def test_fonte_e_data_da_coleta_nos_dois_relatorios(self):
        for text in (portfolio(sample()), phases(sample())):
            self.assertIn("backlog/projeto.yaml", text)
            self.assertIn("SamAlencar/vtx-core", text)
            self.assertIn("Coleta (geração do JSON) em UTC: 2026-12-14T20:00:00+00:00", text)

class ConnectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.projects = Path(self.temp.name)
        for name in ("vtx-core", "plataforma-projetos"):
            folder = self.projects / name
            folder.mkdir()
            (folder / "conexoes.yaml").write_text(
                yaml.safe_dump({"schema_version": 1, "projeto_id": name, "conexoes": []}),
                encoding="utf-8",
            )

    def test_manifestos_vazios_nao_sao_saude(self):
        text = connections(self.projects)
        self.assertIn("Nenhuma conexão declarada", text)
        self.assertIn("não avaliável", text)
        self.assertNotIn("saudável", text.lower())

    def test_status_declarativo_sem_segredo(self):
        path = self.projects / "vtx-core" / "conexoes.yaml"
        path.write_text(yaml.safe_dump({
            "schema_version": 1, "projeto_id": "vtx-core",
            "conexoes": [{
                "id": "api-interna", "ferramenta_id": "github-mcp-server",
                "tipo": "api", "ambiente": "dev", "status": "planejada",
                "segredo_ref": "env:NUNCA_EXIBIR",
            }],
        }), encoding="utf-8")
        text = connections(self.projects)
        self.assertIn("api-interna", text)
        self.assertNotIn("NUNCA_EXIBIR", text)

    def test_manifesto_invalido_rejeitado(self):
        (self.projects / "vtx-core" / "conexoes.yaml").write_text("invalido: true\n", encoding="utf-8")
        with self.assertRaises(ErroPainel):
            connections(self.projects)

class OutputTests(unittest.TestCase):
    def test_saida_fora_repo_e_permissao_0600(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / "repo"
            repo.mkdir()
            projects = root / "projects"
            projects.mkdir()
            for name in ("vtx-core", "plataforma-projetos"):
                folder = projects / name
                folder.mkdir()
                (folder / "conexoes.yaml").write_text(
                    yaml.safe_dump({"schema_version": 1, "projeto_id": name, "conexoes": []}),
                    encoding="utf-8",
                )
            output = root / "privado"
            paths = generate(sample(), projects, output, repo)
            self.assertEqual({p.name for p in paths}, {"portfolio.md", "fases.md", "conexoes.md"})
            self.assertTrue(all(p.stat().st_mode & 0o777 == 0o600 for p in paths))
            with self.assertRaises(ErroPainel):
                generate(sample(), projects, repo / "painel", repo)

if __name__ == "__main__":
    unittest.main()

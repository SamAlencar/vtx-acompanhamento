"""Integração dos alertas temporais com o relatório VTX-117."""
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import yaml

from gerador.painel import ErroPainel, connections


class TemporalPanelTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.projects = Path(self.temp.name)
        for project in ("vtx-core", "plataforma-projetos"):
            folder = self.projects / project
            folder.mkdir()
            items = []
            if project == "vtx-core":
                items = [{
                    "id": "repo", "ferramenta_id": "github", "tipo": "api",
                    "ambiente": "dev", "status": "ativa",
                    "segredo_ref": "env:SEGREDO_NAO_EXIBIR",
                }]
            (folder / "conexoes.yaml").write_text(yaml.safe_dump({
                "schema_version": 1, "projeto_id": project, "conexoes": items,
            }), encoding="utf-8")
        self.now = datetime(2026, 12, 14, 15, 0, tzinfo=timezone.utc)

    def test_alertas_temporais_sao_exibidos_sem_afirmar_saude(self):
        temporal = {"schema_version": 1, "checks": [{
            "project_id": "vtx-core", "connection_id": "repo",
            "checked_at": "2026-12-11T14:00:00Z",
            "expires_at": "2026-12-20T00:00:00Z",
            "source": "fixture-sintetica",
        }]}
        report = connections(self.projects, temporal, self.now)
        self.assertIn("última verificação há mais de 48 h", report)
        self.assertIn("expira em até 30 dias", report)
        self.assertIn("não comprova conectividade", report)
        self.assertNotIn("SEGREDO_NAO_EXIBIR", report)

    def test_falha_declarada_aparece_como_conexao_quebrada(self):
        temporal = {"schema_version": 1, "checks": [{
            "project_id": "vtx-core", "connection_id": "repo",
            "checked_at": "2026-12-14T14:00:00Z", "resultado": "falha",
            "source": "fixture-sintetica",
        }]}
        report = connections(self.projects, temporal, self.now)
        self.assertIn("conexão quebrada (falha declarada pela origem", report)
        self.assertNotIn("SEGREDO_NAO_EXIBIR", report)

    def test_ausencia_de_metadados_e_desconhecida(self):
        report = connections(self.projects, None, self.now)
        self.assertIn("sem metadado temporal; verificação desconhecida", report)
        self.assertNotIn("saudável", report.lower())

    def test_metadado_invalido_falha_fechado(self):
        with self.assertRaises(ErroPainel):
            connections(self.projects, {"schema_version": 1, "checks": [{
                "project_id": "vtx-core", "connection_id": "repo",
                "checked_at": "2026-12-14T15:00:00",
            }]}, self.now)


if __name__ == "__main__":
    unittest.main()

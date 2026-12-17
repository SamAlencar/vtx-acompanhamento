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


class EndurecimentoPainelTests(unittest.TestCase):
    """Regressões sintéticas do endurecimento VTX-117 (2026-12-17)."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.projects = Path(self.temp.name)
        for project in ("vtx-core", "plataforma-projetos"):
            folder = self.projects / project
            folder.mkdir()
            (folder / "conexoes.yaml").write_text(yaml.safe_dump({
                "schema_version": 1, "projeto_id": project, "conexoes": [],
            }), encoding="utf-8")
        self.now = datetime(2026, 12, 17, 15, 0, tzinfo=timezone.utc)
        self.base = {
            "id": "api-interna", "ferramenta_id": "github", "tipo": "api",
            "ambiente": "dev", "status": "planejada",
        }

    def _escrever(self, items, project="vtx-core", schema=1, raw=None):
        path = self.projects / "vtx-core" / "conexoes.yaml"
        if raw is not None:
            path.write_text(raw, encoding="utf-8")
        else:
            path.write_text(yaml.safe_dump({
                "schema_version": schema, "projeto_id": project,
                "conexoes": items,
            }), encoding="utf-8")

    def test_campo_livre_sensivel_e_markdown_recusado_sem_eco(self):
        self._escrever([dict(
            self.base,
            id="ghp_" + "A" * 30,
            ferramenta_id="contato@exemplo.invalid",
            status="ativa\n\n## Injetado",
        )])
        with self.assertRaises(ErroPainel) as ctx:
            connections(self.projects, None, self.now)
        self.assertNotIn("ghp_", str(ctx.exception))
        self.assertNotIn("exemplo.invalid", str(ctx.exception))

    def test_enum_duplicado_projeto_divergente_e_campo_extra_recusados(self):
        casos = [
            ([dict(self.base, tipo="qualquer")], "vtx-core"),
            ([dict(self.base, ambiente="lua")], "vtx-core"),
            ([dict(self.base, status="saudavel")], "vtx-core"),
            ([self.base, dict(self.base)], "vtx-core"),
            ([self.base], "outro-projeto"),
            ([dict(self.base, token="valor-sintetico")], "vtx-core"),
            ([dict(self.base, segredo_ref="senha=valor-sintetico")], "vtx-core"),
            ([dict(self.base, id=f"c{i}") for i in range(51)], "vtx-core"),
        ]
        for items, project in casos:
            with self.subTest(project=project, items=len(items)):
                self._escrever(items, project=project)
                with self.assertRaises(ErroPainel):
                    connections(self.projects, None, self.now)

    def test_chave_yaml_duplicada_e_schema_nao_inteiro_recusados(self):
        self._escrever([], raw=(
            "schema_version: 1\nprojeto_id: vtx-core\n"
            "conexoes: [{id: api-interna, ferramenta_id: github, tipo: api,"
            " ambiente: dev, status: planejada}]\nconexoes: []\n"
        ))
        with self.assertRaises(ErroPainel):
            connections(self.projects, None, self.now)
        for schema in (True, 1.0):
            self._escrever([], schema=schema)
            with self.assertRaises(ErroPainel):
                connections(self.projects, None, self.now)

    def test_check_temporal_orfao_com_falha_recusa_a_fonte(self):
        self._escrever([self.base])
        temporal = {"schema_version": 1, "checks": [{
            "project_id": "vtx-core", "connection_id": "fantasma",
            "checked_at": "2026-12-17T14:00:00Z", "resultado": "falha",
        }]}
        with self.assertRaises(ErroPainel):
            connections(self.projects, temporal, self.now)


class VariantesRevisorPainelTests(unittest.TestCase):
    """Variantes do mesmo mecanismo fechadas pelo revisor (só sintético)."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.projects = Path(self.temp.name)
        for project in ("vtx-core", "plataforma-projetos"):
            folder = self.projects / project
            folder.mkdir()
            (folder / "conexoes.yaml").write_text(yaml.safe_dump({
                "schema_version": 1, "projeto_id": project, "conexoes": [],
            }), encoding="utf-8")
        self.now = datetime(2026, 12, 17, 15, 0, tzinfo=timezone.utc)
        self.base = {
            "id": "api-interna", "ferramenta_id": "github", "tipo": "api",
            "ambiente": "dev", "status": "planejada",
        }

    def _escrever(self, items=None, raw=None):
        path = self.projects / "vtx-core" / "conexoes.yaml"
        if raw is not None:
            path.write_text(raw, encoding="utf-8")
        else:
            path.write_text(yaml.safe_dump({
                "schema_version": 1, "projeto_id": "vtx-core",
                "conexoes": items,
            }), encoding="utf-8")

    def test_id_ferramenta_e_escopo_com_padrao_de_token(self):
        casos = [
            [dict(self.base, id="sk-" + "a1" * 12)],
            [dict(self.base, ferramenta_id="sk-proj-" + "b2" * 12)],
            [dict(self.base, id="xoxb-" + "1" * 12)],
            [dict(self.base, escopos=["sk-" + "a1" * 12 + ":read"])],
        ]
        for items in casos:
            with self.subTest(items=len(items)):
                self._escrever(items)
                with self.assertRaises(ErroPainel) as ctx:
                    connections(self.projects, None, self.now)
                self.assertNotIn("sk-", str(ctx.exception))

    def test_alias_yaml_aninhado_recusado_sem_expandir(self):
        linhas = [
            "schema_version: 1", "projeto_id: vtx-core", "conexoes: []",
            'x: &a ["' + "a" * 100 + '"]',
        ]
        for i in range(1, 10):
            anterior = "a" if i == 1 else f"b{i - 1}"
            linhas.append(
                f"y{i}: &b{i} [*" + anterior + (",*" + anterior) * 9 + "]"
            )
        self._escrever(raw="\n".join(linhas) + "\n")
        with self.assertRaises(ErroPainel):
            connections(self.projects, None, self.now)

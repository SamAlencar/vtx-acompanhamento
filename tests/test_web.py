import json
import unittest
from datetime import datetime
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


class UsageMetricsTests(unittest.TestCase):
    """Tela de métricas de uso de recursos (fixture sintética, VTX-076/F11)."""

    @classmethod
    def setUpClass(cls):
        cls.html = (WEB / "index.html").read_text(encoding="utf-8")
        cls.metricas = (WEB / "metricas.js").read_text(encoding="utf-8")
        cls.logica = (WEB / "metricas-logica.js").read_text(encoding="utf-8")
        cls.readme = (WEB / "README.md").read_text(encoding="utf-8")
        cls.contrato = (ROOT / "docs/contrato-metricas-uso-recursos.md").read_text(
            encoding="utf-8"
        )
        cls.fixture = json.loads(
            (ROOT / "data/uso-recursos.synthetic.json").read_text(encoding="utf-8")
        )
        cls.workflow = (ROOT / ".github/workflows/docs.yml").read_text(encoding="utf-8")

    def test_tab_and_filters_present(self):
        for marker in (
            'id="tab-metricas"',
            'id="painel-metricas"',
            "Métricas de uso de recursos",
            'id="filtro-projeto"',
            'id="filtro-papel"',
            'id="filtro-tipo"',
            'id="filtro-periodo"',
            'id="metricas-resultado"',
            'src="metricas.js"',
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.html)

    def test_declares_synthetic_and_declaration_bias(self):
        self.assertIn("Dado sintético nesta etapa", self.html)
        self.assertIn("subdeclaração", self.html)
        self.assertIn("correlação declarada", self.html)
        self.assertIn("data/uso-recursos.synthetic.json", self.html)

    def test_safe_dom_and_local_fixture_only(self):
        self.assertIn('fetch("./data/uso-recursos.synthetic.json"', self.metricas)
        self.assertNotRegex(self.metricas, r"https?://")
        for source in (self.metricas, self.logica):
            self.assertNotIn("innerHTML", source)
            self.assertNotIn("insertAdjacentHTML", source)
        self.assertIn("item.textContent", self.metricas)
        self.assertIn("Nenhum registro corresponde aos filtros", self.metricas)
        self.assertIn("Métricas indisponíveis", self.metricas)

    def test_fixture_contract(self):
        meta = self.fixture["meta"]
        self.assertEqual(meta["kind"], "synthetic-usage-metrics")
        self.assertEqual(meta["contract_version"], 1)
        self.assertIn("sintética", meta["notice"])
        tipos = {"skill", "knowledge", "script", "template", "prompt", "codigo", "backlog", "outro"}
        catalogo = {item["caminho"]: item["tipo"] for item in self.fixture["catalogo_arquivos"]}
        self.assertEqual(len(catalogo), len(self.fixture["catalogo_arquivos"]))
        for tipo in catalogo.values():
            self.assertIn(tipo, tipos)
        acessados = set()
        projetos, papeis = set(), set()
        ids = set()
        for registro in self.fixture["registros"]:
            self.assertNotIn(registro["id"], ids)
            ids.add(registro["id"])
            datetime.fromisoformat(registro["data"])
            projetos.add(registro["projeto"])
            papeis.add(registro["papel"])
            for arquivo in registro["arquivos"]:
                acessados.add(arquivo["caminho"])
                self.assertIn(arquivo["tipo"], tipos)
                self.assertIn(arquivo["uso"], {"reaproveitado", "consultado"})
                self.assertIn(arquivo["utilidade"], {"util", "neutro", "nao_util"})
            for lacuna in registro["lacunas"]:
                self.assertIn(lacuna["tipo"], {"nao_encontrado", "desatualizado", "incompleto", "conflitante"})
                self.assertTrue(lacuna["procurado"])
                self.assertTrue(lacuna["descricao"])
            # Mesmo esquema do registro do vtx-core (PR #605).
            self.assertEqual(registro["versao"], 1)
            self.assertIn(registro["origem"], {"declarado", "retrospectivo"})
            self.assertIn(
                registro["resultado"],
                {"pr_aberto", "aprovado", "correcao_solicitada", "mesclado",
                 "bloqueado", "concluido_sem_pr", "em_andamento"},
            )
            sucesso = registro["sucesso_fluxo"]
            self.assertIn(
                sucesso["desfecho_tarefa"],
                {"fechada", "parcial", "falha", "em_andamento"},
            )
            self.assertIn(
                sucesso["ci"],
                {"verde", "vermelho", "nao_aplicavel", "desconhecido"},
            )
            if sucesso["retrabalho_revisao"] is not None:
                self.assertIsInstance(sucesso["retrabalho_revisao"], int)
                self.assertGreaterEqual(sucesso["retrabalho_revisao"], 0)
        # Fragmentação e casos demonstráveis: >1 projeto/papel, lacunas e
        # ao menos um arquivo do catálogo nunca acessado.
        self.assertGreaterEqual(len(projetos), 2)
        self.assertGreaterEqual(len(papeis), 2)
        self.assertTrue(set(catalogo) - acessados)

    def test_contract_doc_declares_pending_alignment_and_partials(self):
        for marker in (
            "Pendência nomeada restante",
            "PR #605",
            "VTX-076 segue parcial",
            "VTX-096",
            "2027-01-13",
            "nenhuma tarefa",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.contrato)

    def test_build_and_ci_cover_metrics(self):
        self.assertIn(
            "cp data/uso-recursos.synthetic.json web/data/uso-recursos.synthetic.json",
            self.readme,
        )
        self.assertIn("node --check web/metricas.js", self.workflow)
        self.assertIn("node --check web/metricas-logica.js", self.workflow)
        self.assertIn("node --test tests/metricas.test.mjs", self.workflow)


class ApprovalsTests(unittest.TestCase):
    """Fila de aprovações e registro de decisões (VTX-092, fixture sintética)."""

    @classmethod
    def setUpClass(cls):
        cls.html = (WEB / "index.html").read_text(encoding="utf-8")
        cls.app = (WEB / "aprovacoes.js").read_text(encoding="utf-8")
        cls.logica = (WEB / "aprovacoes-logica.js").read_text(encoding="utf-8")
        cls.readme = (WEB / "README.md").read_text(encoding="utf-8")
        cls.contrato = (
            ROOT / "docs/contrato-aprovacoes-decisoes.md"
        ).read_text(encoding="utf-8")
        cls.fixture = json.loads(
            (ROOT / "data/aprovacoes.synthetic.json").read_text(encoding="utf-8")
        )
        cls.workflow = (ROOT / ".github/workflows/docs.yml").read_text(
            encoding="utf-8"
        )

    def test_tab_filters_and_sections_present(self):
        for marker in (
            'id="tab-aprovacoes"',
            'id="painel-aprovacoes"',
            "Aprovações e decisões",
            "Sem ações nesta plataforma",
            'id="fila-aprovacoes"',
            'id="registro-decisoes"',
            'id="filtro-aprovacao-tipo"',
            'id="filtro-aprovacao-projeto"',
            'id="busca-aprovacoes"',
            'src="aprovacoes.js"',
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.html)

    def test_safe_dom_and_local_fixture_only(self):
        self.assertIn('fetch("./data/aprovacoes.synthetic.json"', self.app)
        for source in (self.app, self.logica):
            self.assertNotIn("innerHTML", source)
            self.assertNotIn("insertAdjacentHTML", source)
            # Sem escrita: nenhum método de mutação na tela de aprovações.
            self.assertNotRegex(source, r"method:\s*[\"'](POST|PUT|PATCH|DELETE)")
        self.assertIn("item.textContent", self.app)
        self.assertIn("noopener noreferrer", self.app)
        self.assertIn("Aprovações indisponíveis", self.app)
        self.assertIn("Nenhum item aguardando corresponde aos filtros", self.app)

    def test_fixture_contract(self):
        meta = self.fixture["meta"]
        self.assertEqual(meta["kind"], "synthetic-approvals")
        self.assertEqual(meta["contract_version"], 1)
        self.assertIn("sintética", meta["notice"])
        ids = set()
        for item in self.fixture["fila"]:
            self.assertNotIn(item["id"], ids)
            ids.add(item["id"])
            self.assertIn(item["tipo"], {"pr", "decisao_a2"})
            self.assertIn(item["prioridade"], {"alta", "media", "baixa"})
            self.assertEqual(item["estado"], "aguardando")
            self.assertGreaterEqual(len(item["opcoes"]), 2)
            self.assertTrue(item["contexto"].strip())
            self.assertTrue(item["recomendacao"].strip())
            datetime.fromisoformat(item["criado_em"])
            self.assertRegex(
                item["github_url"],
                r"^https://github\.com/exemplo-vtx/[a-z-]+/(pull|issues)/[0-9]+$",
            )
        for decisao in self.fixture["decisoes"]:
            self.assertNotIn(decisao["id"], ids)
            ids.add(decisao["id"])
            self.assertIn(
                decisao["resultado"], {"aprovada", "recusada", "adiada"}
            )
            self.assertTrue(decisao["opcao_escolhida"].strip())
            self.assertTrue(decisao["justificativa"].strip())
            datetime.fromisoformat(decisao["decidido_em"])
            self.assertRegex(
                decisao["github_url"],
                r"^https://github\.com/exemplo-vtx/[a-z-]+/(pull|issues)/[0-9]+$",
            )
        # A fila demonstra os dois tipos e o registro os três resultados.
        self.assertEqual(
            {item["tipo"] for item in self.fixture["fila"]}, {"pr", "decisao_a2"}
        )
        self.assertEqual(
            {d["resultado"] for d in self.fixture["decisoes"]},
            {"aprovada", "recusada", "adiada"},
        )

    def test_contract_doc_names_limits(self):
        for marker in (
            "sem ações na plataforma",
            "VTX-096",
            "decisoes.yaml",
            "fail-closed",
            "fixture sintética",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.contrato)

    def test_build_and_ci_cover_approvals(self):
        self.assertIn(
            "cp data/aprovacoes.synthetic.json web/data/aprovacoes.synthetic.json",
            self.readme,
        )
        self.assertIn("node --check web/aprovacoes.js", self.workflow)
        self.assertIn("node --check web/aprovacoes-logica.js", self.workflow)
        self.assertIn("node --test tests/aprovacoes.test.mjs", self.workflow)

class OperationalMetricsTests(unittest.TestCase):
    """Métricas, custos e alertas (VTX-093, fixture sintética)."""

    @classmethod
    def setUpClass(cls):
        cls.html = (WEB / "index.html").read_text(encoding="utf-8")
        cls.app = (WEB / "metricas-operacionais.js").read_text(encoding="utf-8")
        cls.logica = (WEB / "metricas-operacionais-logica.js").read_text(
            encoding="utf-8"
        )
        cls.readme = (WEB / "README.md").read_text(encoding="utf-8")
        cls.contrato = (
            ROOT / "docs/contrato-metricas-custos-alertas.md"
        ).read_text(encoding="utf-8")
        cls.evidencia = (
            ROOT / "docs/evidencias/vtx-093-metricas-custos-alertas-2026-12-17.md"
        ).read_text(encoding="utf-8")
        cls.fixture = json.loads(
            (ROOT / "data/metricas-operacionais.synthetic.json").read_text(
                encoding="utf-8"
            )
        )
        cls.workflow = (ROOT / ".github/workflows/docs.yml").read_text(
            encoding="utf-8"
        )

    def test_tab_filters_and_sections_present(self):
        for marker in (
            'id="tab-operacional"',
            'id="painel-operacional"',
            "Métricas, custos e alertas",
            "Vazão, lead time, retrabalho, CI, cota de tokens",
            'id="filtro-operacional-projeto"',
            'id="filtro-alerta-severidade"',
            'id="alertas-operacionais"',
            'id="semanas-operacionais"',
            'id="custos-projetos"',
            'id="planos-ativos"',
            'src="metricas-operacionais.js"',
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.html)

    def test_safe_dom_and_local_fixture_only(self):
        self.assertIn(
            'fetch("./data/metricas-operacionais.synthetic.json"', self.app
        )
        for source in (self.app, self.logica):
            self.assertNotIn("innerHTML", source)
            self.assertNotIn("insertAdjacentHTML", source)
            self.assertNotRegex(source, r"https?://")
            self.assertNotRegex(
                source, r"method:\s*[\"'](POST|PUT|PATCH|DELETE)"
            )
        self.assertIn("item.textContent", self.app)
        self.assertIn("Nenhum alerta corresponde aos filtros", self.app)
        self.assertIn("Métricas, custos e alertas indisponíveis", self.app)

    def test_fixture_contract(self):
        meta = self.fixture["meta"]
        self.assertEqual(meta["kind"], "synthetic-operational-metrics")
        self.assertEqual(meta["contract_version"], 1)
        self.assertIn("sintética", meta["notice"])
        projetos = set()
        for semana in self.fixture["semanas"]:
            self.assertRegex(semana["projeto"], r"^demo-[a-z-]+$")
            projetos.add(semana["projeto"])
            self.assertGreaterEqual(
                semana["lead_time_p85_horas"], semana["lead_time_mediana_horas"]
            )
            self.assertLessEqual(
                semana["prs_com_retrabalho"], semana["prs_mesclados"]
            )
            self.assertLessEqual(semana["ci_sucessos"], semana["ci_execucoes"])
        self.assertGreaterEqual(len(projetos), 2)
        estados = {plano["estado"] for plano in self.fixture["planos_ativos"]}
        self.assertEqual(estados, {"ativo", "cancelamento_agendado"})
        self.assertGreater(self.fixture["cota_tokens"]["limite_periodo"], 0)

    def test_contract_and_evidence_name_limits(self):
        for marker in ("VTX-093", "VTX-096", "fail-closed", "fixture sintética",
                       "somente leitura", "demo-*"):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.contrato)
        for marker in ("VTX-093", "Reuso", "Limites nomeados", "VTX-118"):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.evidencia)

    def test_build_and_ci_cover_operational_metrics(self):
        self.assertIn(
            "cp data/metricas-operacionais.synthetic.json "
            "web/data/metricas-operacionais.synthetic.json",
            self.readme,
        )
        # Build: cada cp tem uma fonte e um destino arquivo; cp com
        # várias fontes para destino arquivo falha no build.
        self.assertIn(
            "cp data/conexoes.synthetic.json web/data/conexoes.synthetic.json",
            self.readme,
        )
        self.assertNotIn(
            "data/metricas-operacionais.synthetic.json web/data/conexoes",
            self.readme,
        )
        self.assertIn("node --check web/metricas-operacionais.js", self.workflow)
        self.assertIn(
            "node --check web/metricas-operacionais-logica.js", self.workflow
        )
        self.assertIn(
            "node --test tests/metricas-operacionais.test.mjs", self.workflow
        )


if __name__ == "__main__":
    unittest.main()

"""VTX-309: entrada do editor no vtx-acompanhamento e paridade das superfícies."""
from __future__ import annotations

import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

SUPERFICIES = (
    "AGENTS.md",
    ".github/copilot-instructions.md",
    ".cursor/rules/fluxo-padrao-editor.mdc",
)

INTENCOES = (
    "aprovar desenho",
    "executar tarefa",
    "revisar PR",
    "começar projeto",
    "corrigir algo",
    "fila de aprovações",
)


class TestEntradaEditor(unittest.TestCase):
    def test_superficies_existem_e_roteiam(self):
        for rel in SUPERFICIES:
            texto = " ".join((RAIZ / rel).read_text(encoding="utf-8").split())
            for intencao in INTENCOES:
                self.assertIn(intencao, texto, f"{rel}: {intencao}")
            self.assertIn("avisado", texto, rel)
            self.assertIn("frequência de acesso", texto, rel)

    def test_ressalvas_do_projeto_na_entrada(self):
        texto = " ".join((RAIZ / "AGENTS.md").read_text(encoding="utf-8").split())
        for trecho in (
            "três etapas",
            "rolar a página no painel geral",
            "Portão de desenho",
            "A2-2026-012",
            "dado sintético",
            "VTX-306",
            "VTX-094",
            "além de números",
            "kanban/canvas",
            "tarefas em cada etapa",
            "clique na tarefa abre detalhes",
            "fluxo planejado",
            "Gantt adaptado",
            "previsto em faixa",
            "executado só por evento/evidência",
            "alocação de recursos",
            "botão liga/desliga do planejado passado",
            "HTML só quando for visual ou interativo",
            "começando de onde paramos",
            "propostas de desenho A/B/C",
            "base B",
            "não da tela atual da plataforma",
        ):
            self.assertIn(trecho, texto)

    def test_aprovacao_desenho_comeca_das_propostas_em_todas_superficies(self):
        for rel in SUPERFICIES:
            texto = " ".join((RAIZ / rel).read_text(encoding="utf-8").split())
            for trecho in (
                "de onde paramos",
                "visual inicial das propostas",
                "A/B/C",
                "base B",
                "não da tela atual da plataforma",
            ):
                self.assertIn(trecho, texto, f"{rel}: {trecho}")

    def test_propostas_versionadas_e_apontadas(self):
        propostas = RAIZ / "concepcao" / "propostas-desenho.html"
        self.assertTrue(propostas.is_file(), "concepcao/propostas-desenho.html")
        html = propostas.read_text(encoding="utf-8")
        self.assertIn("sintético", html.lower())
        self.assertIn("lista por urgência", html.lower())
        for rel in SUPERFICIES:
            texto = " ".join((RAIZ / rel).read_text(encoding="utf-8").split())
            self.assertIn("concepcao/propostas-desenho.html", texto, rel)

if __name__ == "__main__":
    unittest.main()

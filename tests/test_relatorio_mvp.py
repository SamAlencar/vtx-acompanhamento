"""Contrato da VTX-094: relatório modelo, avaliador H1–H4 e exemplo sintético.

A preparação não executa a semana de uso real nem decide por Samuel:
os testes travam os limiares do PRD, a matriz continuar/pivotar/parar
como sugestão e a decisão pendente.
"""

import copy
import json
import unittest
from pathlib import Path

from gerador.relatorio_mvp import avaliar, validar_registro

ROOT = Path(__file__).resolve().parents[1]
RELATORIO = (ROOT / "docs" / "relatorio-mvp.md").read_text(encoding="utf-8")
EXEMPLO = json.loads(
    (ROOT / "data" / "relatorio-mvp.synthetic.json").read_text(encoding="utf-8")
)


def registro_base():
    return copy.deepcopy(EXEMPLO)


class RelatorioMvpTests(unittest.TestCase):
    def test_exemplo_sintetico_sugere_continuar_sem_decidir(self):
        resultado = avaliar(registro_base())
        self.assertEqual(resultado["origem"], "sintetico")
        self.assertEqual(resultado["hipoteses"]["H1"]["resultado"], "aprovada")
        self.assertEqual(resultado["hipoteses"]["H2"]["resultado"], "aprovada")
        self.assertEqual(resultado["hipoteses"]["H3"]["resultado"], "aprovada")
        self.assertEqual(
            resultado["hipoteses"]["H4"]["resultado"], "nao_avaliada"
        )
        self.assertEqual(resultado["recomendacao_sugerida"], "continuar")
        self.assertIn("Samuel decide", resultado["decisao"])
        self.assertFalse(resultado["supabase_auth"]["justificado"])

    def test_h1_reprovada_com_base_confiavel_sugere_pivotar(self):
        registro = registro_base()
        registro["h1_dias"][0]["minutos"] = 9
        resultado = avaliar(registro)
        self.assertEqual(resultado["hipoteses"]["H1"]["resultado"], "reprovada")
        self.assertEqual(resultado["recomendacao_sugerida"], "pivotar")

    def test_informacao_essencial_ausente_reprova_h1(self):
        registro = registro_base()
        registro["h1_dias"][2]["informacao_essencial_ausente"] = True
        resultado = avaliar(registro)
        self.assertEqual(resultado["hipoteses"]["H1"]["resultado"], "reprovada")
        self.assertEqual(resultado["recomendacao_sugerida"], "pivotar")

    def test_h2_divergencia_silenciosa_sugere_parar(self):
        registro = registro_base()
        registro["h2"]["divergencias_silenciosas"] = 1
        resultado = avaliar(registro)
        self.assertEqual(resultado["hipoteses"]["H2"]["resultado"], "reprovada")
        self.assertEqual(resultado["recomendacao_sugerida"], "parar")

    def test_h3_falha_como_atual_sugere_parar(self):
        registro = registro_base()
        registro["h3"]["falha_apresentada_como_atual"] = True
        resultado = avaliar(registro)
        self.assertEqual(resultado["hipoteses"]["H3"]["resultado"], "reprovada")
        self.assertEqual(resultado["recomendacao_sugerida"], "parar")

    def test_custo_acima_do_apetite_sugere_parar(self):
        registro = registro_base()
        registro["custo_total_reais"] = 10
        resultado = avaliar(registro)
        self.assertEqual(resultado["recomendacao_sugerida"], "parar")

    def test_semana_incompleta_nao_conclui(self):
        registro = registro_base()
        registro["h1_dias"] = registro["h1_dias"][:4]
        resultado = avaliar(registro)
        self.assertEqual(resultado["hipoteses"]["H1"]["resultado"], "incompleta")
        self.assertEqual(resultado["recomendacao_sugerida"], "incompleto")

    def test_amostra_h2_menor_que_20_e_incompleta(self):
        registro = registro_base()
        registro["h2"].update(total=19, concordantes=19, com_fonte=19)
        resultado = avaliar(registro)
        self.assertEqual(resultado["hipoteses"]["H2"]["resultado"], "incompleta")
        self.assertEqual(resultado["recomendacao_sugerida"], "incompleto")

    def test_h4_avaliada_sem_aprovacao_e_recusada(self):
        registro = registro_base()
        registro["h4"]["estado"] = "avaliado"
        with self.assertRaises(ValueError):
            validar_registro(registro)

    def test_h4_avaliada_com_vazamento_sugere_parar(self):
        registro = registro_base()
        registro["h4"].update(
            estado="avaliado", aprovacao_publicacao=True, vazamento=True
        )
        resultado = avaliar(registro)
        self.assertEqual(resultado["hipoteses"]["H4"]["resultado"], "reprovada")
        self.assertEqual(resultado["recomendacao_sugerida"], "parar")

    def test_supabase_so_justifica_com_necessidade_e_alternativa_insuficiente(self):
        registro = registro_base()
        registro["supabase"].update(
            necessidade_historico_consultavel=True,
            alternativa_arquivos_insuficiente=True,
            justificativa="demo: série de status consultada toda semana",
        )
        resultado = avaliar(registro)
        self.assertTrue(resultado["supabase_auth"]["justificado"])
        self.assertIn("decisão de Samuel", resultado["supabase_auth"]["motivo"])

        registro["supabase"]["alternativa_arquivos_insuficiente"] = False
        self.assertFalse(avaliar(registro)["supabase_auth"]["justificado"])

    def test_registro_malformado_falha_fechado(self):
        casos = []
        extra = registro_base()
        extra["token"] = "demo"
        casos.append(extra)
        booleano_como_numero = registro_base()
        booleano_como_numero["h2"]["total"] = True
        casos.append(booleano_como_numero)
        negativo = registro_base()
        negativo["h1_dias"][0]["minutos"] = -1
        casos.append(negativo)
        fora_de_ordem = registro_base()
        fora_de_ordem["h1_dias"][1]["dia"] = 7
        casos.append(fora_de_ordem)
        concordantes_acima = registro_base()
        concordantes_acima["h2"]["concordantes"] = 21
        casos.append(concordantes_acima)
        for registro in casos:
            with self.assertRaises(ValueError):
                validar_registro(registro)

    def test_relatorio_modelo_marca_parcial_e_decisao_em_branco(self):
        self.assertIn("uso real NÃO iniciado", RELATORIO)
        self.assertIn("parcial nomeada", RELATORIO)
        self.assertIn("VTX-096", RELATORIO)
        self.assertIn("cinco dias úteis consecutivos", RELATORIO)
        self.assertIn("Supabase + auth só se justificado", RELATORIO)
        self.assertIn("Decisão de Samuel (portão da VTX-094)", RELATORIO)
        self.assertIn("Em branco de propósito", RELATORIO)
        self.assertIn("data/relatorio-mvp.synthetic.json", RELATORIO)


if __name__ == "__main__":
    unittest.main()

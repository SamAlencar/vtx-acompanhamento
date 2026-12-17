"""Testes da fonte operacional de conexões (VTX-118), só dado sintético."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from gerador.conexoes import (
    ErroConexoes,
    carregar_catalogo,
    carregar_manifesto,
    construir_conexoes,
    main,
)

CATALOGO = {
    "catalog": [
        {
            "id": "ferramenta-demo",
            "name": "Ferramenta demonstrativa",
            "url": "https://github.com/SamAlencar/vtx-core/blob/main/knowledge/ferramentas/ci-cd/github-actions.md",
        }
    ]
}

MANIFESTO = """\
schema_version: 1
projeto_id: projeto-demo
conexoes:
  - id: repo
    ferramenta_id: ferramenta-demo
    tipo: api
    ambiente: dev
    status: planejada
    segredo_ref: env:NOME_SINTETICO
    escopos: ["contents:read"]
"""

MANIFESTO_VAZIO = """\
schema_version: 1
projeto_id: projeto-vazio
conexoes: []
"""


class ConexoesGeradorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name)

    def escrever(self, nome: str, conteudo: str) -> Path:
        caminho = self.raiz / nome
        caminho.write_text(conteudo, encoding="utf-8")
        return caminho

    def catalogo(self) -> list:
        caminho = self.escrever("catalogo.json", json.dumps(CATALOGO))
        return carregar_catalogo(caminho)

    def test_consolida_manifesto_e_descarta_segredo_ref(self) -> None:
        manifesto = self.escrever("conexoes.yaml", MANIFESTO)
        documento = construir_conexoes(
            [manifesto], self.catalogo(), gerado_em="2026-12-17T00:00:00+00:00"
        )
        self.assertEqual(documento["meta"]["kind"], "private-project-connections")
        projeto = documento["projects"][0]
        self.assertEqual(projeto["id"], "projeto-demo")
        self.assertEqual(
            projeto["connections"],
            [{
                "id": "repo",
                "tool_id": "ferramenta-demo",
                "type": "api",
                "environment": "dev",
                "status": "planejada",
                "scopes": ["contents:read"],
            }],
        )
        serializado = json.dumps(documento)
        self.assertNotIn("segredo_ref", serializado)
        self.assertNotIn("NOME_SINTETICO", serializado)

    def test_manifesto_vazio_e_projeto_sem_conexoes(self) -> None:
        manifesto = self.escrever("conexoes.yaml", MANIFESTO_VAZIO)
        documento = construir_conexoes([manifesto], self.catalogo())
        self.assertEqual(documento["projects"][0]["connections"], [])

    def test_recusa_campo_extra_e_credencial(self) -> None:
        for extra in ("    token: nao-real\n", "    inesperado: x\n"):
            manifesto = self.escrever("conexoes.yaml", MANIFESTO + extra)
            with self.assertRaises(ErroConexoes):
                carregar_manifesto(manifesto)

    def test_recusa_segredo_ref_fora_do_formato_sem_ecoar(self) -> None:
        manifesto = self.escrever(
            "conexoes.yaml",
            MANIFESTO.replace("env:NOME_SINTETICO", "valor-livre-sintetico"),
        )
        with self.assertRaises(ErroConexoes) as contexto:
            carregar_manifesto(manifesto)
        self.assertNotIn("valor-livre-sintetico", str(contexto.exception))

    def test_recusa_chave_duplicada_e_enum_invalido(self) -> None:
        duplicado = self.escrever(
            "a.yaml", MANIFESTO.replace("status: planejada", "status: planejada\n    status: ativa")
        )
        with self.assertRaises(ErroConexoes):
            carregar_manifesto(duplicado)
        invalido = self.escrever(
            "b.yaml", MANIFESTO.replace("status: planejada", "status: saudavel")
        )
        with self.assertRaises(ErroConexoes):
            carregar_manifesto(invalido)

    def test_recusa_ferramenta_fora_do_catalogo_e_projeto_duplicado(self) -> None:
        manifesto = self.escrever("conexoes.yaml", MANIFESTO)
        with self.assertRaises(ErroConexoes):
            construir_conexoes([manifesto], [])
        with self.assertRaises(ErroConexoes):
            construir_conexoes([manifesto, manifesto], self.catalogo())

    def test_recusa_catalogo_com_url_externa_ou_campo_extra(self) -> None:
        externo = json.loads(json.dumps(CATALOGO))
        externo["catalog"][0]["url"] = "https://evil.example/ficha.md"
        caminho = self.escrever("catalogo.json", json.dumps(externo))
        with self.assertRaises(ErroConexoes):
            carregar_catalogo(caminho)
        extra = json.loads(json.dumps(CATALOGO))
        extra["catalog"][0]["api_key"] = "nao-real"
        caminho = self.escrever("catalogo2.json", json.dumps(extra))
        with self.assertRaises(ErroConexoes):
            carregar_catalogo(caminho)

    def test_recusa_chave_json_duplicada_no_catalogo(self) -> None:
        url = CATALOGO["catalog"][0]["url"]
        casos = (
            # Primeiro catalog inválido escondido atrás do segundo válido.
            '{"catalog":[{"id":"x","name":"X",'
            '"url":"https://evil.example/x.md"}],'
            f'"catalog":[{{"id":"ferramenta-demo","name":"Demo","url":"{url}"}}]}}',
            # url externa escondida atrás da url válida na mesma ferramenta.
            '{"catalog":[{"id":"ferramenta-demo","name":"Demo",'
            '"url":"https://evil.example/x.md",'
            f'"url":"{url}"}}]}}',
            # Chave duplicada na forma escapada também é duplicada.
            f'{{"catalog":[{{"id":"ferramenta-demo","name":"Demo","url":"{url}"}}],'
            f'"\\u0063atalog":[{{"id":"ferramenta-demo","name":"Demo","url":"{url}"}}]}}',
            # id duplicado não troca a identidade da ferramenta.
            '{"catalog":[{"id":"outra","id":"ferramenta-demo",'
            f'"name":"Demo","url":"{url}"}}]}}',
        )
        for indice, texto in enumerate(casos):
            caminho = self.escrever(f"duplicado{indice}.json", texto)
            with self.assertRaises(ErroConexoes) as contexto:
                carregar_catalogo(caminho)
            self.assertIn("duplicada", str(contexto.exception))
            self.assertNotIn("evil.example", str(contexto.exception))

    def test_recusa_constante_profundo_e_surrogate_no_catalogo(self) -> None:
        url = CATALOGO["catalog"][0]["url"]
        casos = (
            f'{{"catalog":[{{"id":"ferramenta-demo","name":NaN,"url":"{url}"}}]}}',
            f'{{"catalog":[{{"id":"ferramenta-demo","name":Infinity,"url":"{url}"}}]}}',
            f'{{"catalog":[{{"id":"ferramenta-demo","name":-Infinity,"url":"{url}"}}]}}',
            # Inteiro acima do limite de dígitos do Python: erro
            # nomeado, nunca ValueError/traceback escapando do loader.
            '{"catalog":[{"id":"ferramenta-demo","name":'
            + "1" * 5000
            + f',"url":"{url}"}}]}}',
            '{"catalog":' + "[" * 50000 + "]" * 50000 + "}",
            '{"catalog":[{"id":"ferramenta-demo","name":"\\ud800",'
            f'"url":"{url}"}}]}}',
        )
        for indice, texto in enumerate(casos):
            caminho = self.escrever(f"invalido{indice}.json", texto)
            with self.assertRaises(ErroConexoes):
                carregar_catalogo(caminho)

    def test_recusa_manifesto_profundo_e_inteiro_gigante(self) -> None:
        # Mesmo escape do catálogo, no manifesto do mesmo módulo:
        # aninhamento excessivo e inteiro acima do limite de dígitos
        # são erro nomeado, nunca RecursionError/ValueError escapando.
        casos = (
            "schema_version: " + "1" * 5000
            + "\nprojeto_id: projeto-demo\nconexoes: []\n",
            "schema_version: 1\nprojeto_id: projeto-demo\nconexoes: "
            + "[" * 20000 + "]" * 20000 + "\n",
        )
        for indice, texto in enumerate(casos):
            caminho = self.escrever(f"manifesto{indice}.yaml", texto)
            with self.assertRaises(ErroConexoes):
                carregar_manifesto(caminho)

    def test_cli_grava_privado_fora_do_repositorio(self) -> None:
        manifesto = self.escrever("conexoes.yaml", MANIFESTO)
        catalogo = self.escrever("catalogo.json", json.dumps(CATALOGO))
        destino = self.raiz / "privado" / "conexoes.private.json"
        codigo = main([
            "--manifesto", str(manifesto),
            "--catalogo-json", str(catalogo),
            "--output", str(destino),
        ])
        self.assertEqual(codigo, 0)
        documento = json.loads(destino.read_text(encoding="utf-8"))
        self.assertEqual(documento["meta"]["kind"], "private-project-connections")
        self.assertEqual(destino.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()

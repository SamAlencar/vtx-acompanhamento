"""Testes da fonte operacional de atividade e handoffs (VTX-091)."""

import copy
import json
import os
import tempfile
import unittest
from pathlib import Path

from gerador.atividade import (
    ErroAtividade,
    carregar_handoffs_json,
    construir_atividade,
    eventos_dos_diarios,
    validar_handoffs,
)

ROOT = Path(__file__).resolve().parents[1]
BACKLOG_LIB = os.environ.get("VTX_CORE_BACKLOG_LIB")

DIAS = [
    {
        "data": "2026-12-13",
        "tarefas": [
            {
                "id": "VTX-091",
                "titulo": "Atividade e handoffs",
                "status": "em andamento",
                "responsavel": "agente-produtor-vtx",
                "area": "Plataforma interna",
                "notas": "nota livre que não entra no evento",
            }
        ],
    },
    {
        "data": "2026-12-14",
        "tarefas": [
            {"id": "VTX-091", "status": "aguardando"},
            {"id": "VTX-091", "status": "em andamento", "titulo": "Retomada"},
            {"id": "VTX-092", "status": "desconhecido"},
        ],
    },
]

PAYLOAD = {
    "schema_version": 1,
    "origem": "agente-produtor",
    "destino": "agente-revisor",
    "dono": "agente-revisor",
    "tarefa": "VTX-091: revisar a fonte operacional",
    "artefato": "gerador/atividade.py",
    "criterio_saida": "CI verde na HEAD exata e veredito registrado.",
    "estado": "pronto",
    "evidencias": [{"tipo": "teste", "referencia": "tests/test_atividade.py"}],
    "pendencias": [],
    "duvidas": [],
    "decisoes": {"A1": [], "A2": []},
    "proximo_passo": "Revisar o PR.",
}


def registro(**mudancas):
    base = {
        "id": "handoff-2026-12-14-vtx-091",
        "data": "2026-12-14",
        "projeto": "vtx-core",
        "payload": copy.deepcopy(PAYLOAD),
    }
    base.update(mudancas)
    return base


class EventosDosDiariosTests(unittest.TestCase):
    def test_deriva_eventos_allowlist_sem_notas_e_ordenados(self):
        eventos, cobertura = eventos_dos_diarios(
            DIAS, {"VTX-091": "Título do mestre"}, projeto="VTX"
        )
        self.assertEqual(len(eventos), 4)
        self.assertEqual(eventos[0]["data"], "2026-12-14")
        self.assertEqual(
            {evento["id"] for evento in eventos},
            {
                "diario-2026-12-13-vtx-091",
                "diario-2026-12-14-vtx-091",
                "diario-2026-12-14-vtx-091-2",
                "diario-2026-12-14-vtx-092",
            },
        )
        for evento in eventos:
            self.assertNotIn("notas", evento)
            self.assertEqual(evento["fonte"], f"backlog/{evento['data']}.yaml")
        sem_titulo = next(e for e in eventos if e["id"].endswith("12-14-vtx-091"))
        self.assertEqual(sem_titulo["titulo"], "Título do mestre")
        self.assertIsNone(sem_titulo["responsavel"])
        self.assertEqual(cobertura["registros_diario"], 4)
        self.assertEqual(cobertura["registros_sem_status_valido"], 1)
        invalido = next(e for e in eventos if e["tarefa"] == "VTX-092")
        self.assertIsNone(invalido["status"])

    def test_diario_malformado_falha_fechado(self):
        for dias in (
            "não-lista",
            [{"data": "14/12/2026", "tarefas": []}],
            [{"data": "2026-12-14", "tarefas": [{"status": "concluído"}]}],
            [{"data": "2026-12-14", "tarefas": ["texto"]}],
        ):
            with self.subTest(dias=dias), self.assertRaises(ErroAtividade):
                eventos_dos_diarios(dias)

    def test_segredo_no_titulo_bloqueia_e_pessoal_redige(self):
        dias = [{
            "data": "2026-12-14",
            "tarefas": [{
                "id": "VTX-091",
                "status": "em andamento",
                "titulo": "token ghp_" + "A" * 24,
            }],
        }]
        with self.assertRaises(ErroAtividade):
            eventos_dos_diarios(dias)
        dias[0]["tarefas"][0]["titulo"] = "contato pessoa@exemplo.invalid"
        eventos, _ = eventos_dos_diarios(dias)
        self.assertNotIn("pessoa@exemplo.invalid", eventos[0]["titulo"])
        self.assertIn("[removido]", eventos[0]["titulo"])


class HandoffsTests(unittest.TestCase):
    def test_payload_valido_vira_allowlist(self):
        handoffs = validar_handoffs([registro()])
        self.assertEqual(len(handoffs), 1)
        handoff = handoffs[0]
        self.assertEqual(handoff["origem"], "agente-produtor")
        self.assertEqual(handoff["destino"], "agente-revisor")
        self.assertEqual(handoff["estado"], "pronto")
        self.assertEqual(handoff["fonte"], "payload_handoff_declarado")
        self.assertNotIn("schema_version", handoff)

    def test_payload_fora_do_contrato_falha_fechado(self):
        casos = []
        payload = copy.deepcopy(PAYLOAD)
        payload["extra"] = "x"
        casos.append(registro(payload=payload))
        payload = copy.deepcopy(PAYLOAD)
        del payload["dono"]
        casos.append(registro(payload=payload))
        payload = copy.deepcopy(PAYLOAD)
        payload["estado"] = "aprovado"
        casos.append(registro(payload=payload))
        payload = copy.deepcopy(PAYLOAD)
        payload["evidencias"] = []
        casos.append(registro(payload=payload))
        payload = copy.deepcopy(PAYLOAD)
        payload["schema_version"] = True
        casos.append(registro(payload=payload))
        payload = copy.deepcopy(PAYLOAD)
        payload["decisoes"] = {"A1": []}
        casos.append(registro(payload=payload))
        casos.append(registro(id="ID Inválido"))
        casos.append(registro(data="2026-02-30"))
        for caso in casos:
            with self.subTest(caso=caso["id"]), self.assertRaises(ErroAtividade):
                validar_handoffs([caso])
        with self.assertRaises(ErroAtividade):
            validar_handoffs([registro(), registro()])

    def test_exemplo_sintetico_do_repositorio_e_valido(self):
        registros = carregar_handoffs_json(ROOT / "gerador/handoffs.synthetic.json")
        handoffs = validar_handoffs(registros)
        self.assertEqual(handoffs[0]["projeto"], "demo-projeto")
        bruto = (ROOT / "gerador/handoffs.synthetic.json").read_text(encoding="utf-8")
        self.assertNotIn("SamAlencar", bruto)

    def test_arquivo_malformado_falha_sem_ecoar_conteudo(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "handoffs.json"
            caminho.write_text("{quebrado", encoding="utf-8")
            with self.assertRaises(ErroAtividade):
                carregar_handoffs_json(caminho)
            caminho.write_text(
                json.dumps({"contract_version": 2, "handoffs": []}), encoding="utf-8"
            )
            with self.assertRaises(ErroAtividade):
                carregar_handoffs_json(caminho)


def _documento_sintetico(base, pesos1, pesos2):
    def digito(digitos, pesos):
        resto = sum(int(d) * p for d, p in zip(digitos, pesos)) % 11
        return str(0 if resto < 2 else 11 - resto)

    numero = base + digito(base, pesos1)
    return numero + digito(numero, pesos2)


class EndurecimentoFailClosedTests(unittest.TestCase):
    """Sondagem adversarial sintética de 2026-12-17 (VTX-091)."""

    def _dias_com_titulo(self, titulo):
        return [{
            "data": "2026-12-14",
            "tarefas": [{"id": "VTX-091", "status": "em andamento",
                         "titulo": titulo}],
        }]

    def test_projeto_do_evento_e_validado(self):
        for projeto in ("ghp_" + "A" * 24, "senha=" + "abc123456"):
            with self.subTest(projeto=projeto[:6]), self.assertRaises(ErroAtividade):
                eventos_dos_diarios(DIAS, projeto=projeto)
        eventos, _ = eventos_dos_diarios(
            DIAS, projeto="contato pessoa@exemplo.invalid"
        )
        self.assertNotIn("pessoa@exemplo.invalid", eventos[0]["projeto"])
        self.assertIn("[removido]", eventos[0]["projeto"])

    def test_segredo_em_outras_formas_bloqueia(self):
        titulos = (
            "ASIA" + "A" * 16,
            "AIza" + "A" * 35,
            "sk-proj-" + "A" * 24,
            "Authorization: Basic " + "A1" * 12,
            "senha: " + "abc123456",
            "client_secret=" + "abc123456",
            "clientSecret: " + "abc123456",
            "eyJ" + "a" * 10 + "." + "b" * 10 + "." + "c" * 10,
            "-----BEGIN ENCRYPTED PRIVATE KEY-----",
            "ghp_" + "A" * 12 + "\u200b" + "A" * 12,
        )
        for titulo in titulos:
            with self.subTest(titulo=titulo[:12]), self.assertRaises(ErroAtividade):
                eventos_dos_diarios(self._dias_com_titulo(titulo))

    def test_contagem_e_nome_de_recurso_nao_bloqueiam(self):
        for titulo in ("token_count: 123456", "secret_scanning habilitado",
                       "token de leitura pendente"):
            with self.subTest(titulo=titulo):
                eventos, _ = eventos_dos_diarios(self._dias_com_titulo(titulo))
                self.assertEqual(eventos[0]["titulo"], titulo)

    def test_pessoal_sem_formatacao_e_partido_redige(self):
        cpf = _documento_sintetico("123456789", range(10, 1, -1), range(11, 1, -1))
        cnpj = _documento_sintetico(
            "123456780001", [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2],
            [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2],
        )
        for titulo, proibido in (
            (f"documento {cpf}", cpf),
            (f"documento {cnpj}", cnpj),
            ("contato pessoa\u200b@exemplo.invalid", "pessoa"),
            ("contato pessoa @ exemplo.invalid", "pessoa"),
        ):
            with self.subTest(titulo=titulo[:16]):
                eventos, _ = eventos_dos_diarios(self._dias_com_titulo(titulo))
                self.assertNotIn(proibido, eventos[0]["titulo"])
                self.assertIn("[removido]", eventos[0]["titulo"])
        # Número longo sem dígito verificador válido não é documento.
        eventos, _ = eventos_dos_diarios(
            self._dias_com_titulo("execução 50063745192 registrada")
        )
        self.assertIn("50063745192", eventos[0]["titulo"])

    def test_data_so_canonica(self):
        for data in ("20261214", "2026-W51-1", "14/12/2026"):
            with self.subTest(data=data), self.assertRaises(ErroAtividade):
                eventos_dos_diarios([{"data": data, "tarefas": []}])
            with self.subTest(data=data), self.assertRaises(ErroAtividade):
                validar_handoffs([registro(data=data)])

    def test_json_chave_duplicada_e_constante_recusam(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "handoffs.json"
            caminho.write_text(
                '{"contract_version": 1, "contract_version": 1, "handoffs": []}',
                encoding="utf-8",
            )
            with self.assertRaises(ErroAtividade):
                carregar_handoffs_json(caminho)
            bruto = json.dumps({"contract_version": 1, "handoffs": [registro()]})
            bruto = bruto.replace(
                '"estado": "pronto"', '"estado": "bloqueado", "estado": "pronto"'
            )
            caminho.write_text(bruto, encoding="utf-8")
            with self.assertRaises(ErroAtividade):
                carregar_handoffs_json(caminho)
            caminho.write_text(
                '{"contract_version": 1, "handoffs": [], "extra": NaN}',
                encoding="utf-8",
            )
            with self.assertRaises(ErroAtividade):
                carregar_handoffs_json(caminho)


    def test_variantes_do_mesmo_mecanismo_bloqueiam_ou_redigem(self):
        # Revisão independente: invisível fora da lista original (word
        # joiner, marca direcional, grapheme joiner, seletor de
        # variação), esquema de autorização só com letras, chave
        # privada em minúsculas e atribuição em outra grafia.
        titulos = (
            "ghp_" + "A" * 12 + "\u2060" + "A" * 12,
            "ghp_" + "A" * 12 + "\u034f" + "A" * 12,
            "senha\u200e=" + "abc123456",
            "Authorization: Bearer " + "abcdefghijklmnop",
            "Authorization: Token " + "abcdefghijklmnop",
            "-----begin private key-----",
            "secretKey: " + "abc123456",
            "chave_api: " + "abc123456",
            'senha: "ab cd ef gh"',
        )
        for titulo in titulos:
            with self.subTest(titulo=titulo[:16]), self.assertRaises(ErroAtividade):
                eventos_dos_diarios(self._dias_com_titulo(titulo))
        cpf = _documento_sintetico("123456789", range(10, 1, -1), range(11, 1, -1))
        agrupado = f"{cpf[:3]} {cpf[3:6]} {cpf[6:9]} {cpf[9:]}"
        for titulo in (
            f"documento {agrupado}",
            "contato pessoa [at] exemplo.invalid",
            "contato pessoa\u2060@exemplo.invalid",
        ):
            with self.subTest(titulo=titulo[:16]):
                eventos, _ = eventos_dos_diarios(self._dias_com_titulo(titulo))
                self.assertIn("[removido]", eventos[0]["titulo"])
                self.assertNotIn("pessoa", eventos[0]["titulo"])
        # Placeholder entre aspas e prosa comum não bloqueiam.
        for titulo in ('senha: "pendente de definição"',
                       "chave de leitura do cofre pendente"):
            with self.subTest(titulo=titulo):
                eventos, _ = eventos_dos_diarios(self._dias_com_titulo(titulo))
                self.assertEqual(eventos[0]["titulo"], titulo)
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "handoffs.json"
            caminho.write_text("[" * 20000 + "]" * 20000, encoding="utf-8")
            with self.assertRaises(ErroAtividade):
                carregar_handoffs_json(caminho)


class ConstruirAtividadeTests(unittest.TestCase):
    def test_sem_payload_declarado_nao_vira_zero_handoffs(self):
        atividade = construir_atividade(DIAS, projeto="VTX")
        self.assertEqual(atividade["contract_version"], 1)
        self.assertEqual(atividade["fonte_handoffs"], "nao_fornecida")
        self.assertEqual(atividade["handoffs"], [])
        self.assertEqual(atividade["cobertura"]["handoffs_estado"], "nao_fornecidos")
        self.assertIn("não significa zero handoffs", atividade["cobertura"]["observacao"])

    def test_com_payload_declarado(self):
        atividade = construir_atividade(DIAS, projeto="VTX", handoffs=[registro()])
        self.assertEqual(atividade["fonte_handoffs"], "payloads_declarados")
        self.assertEqual(atividade["cobertura"]["handoffs"], 1)
        self.assertEqual(atividade["cobertura"]["handoffs_estado"], "fornecidos")


@unittest.skipUnless(BACKLOG_LIB, "CI deve fornecer scripts/backlog_lib.py do vtx-core")
class IntegracaoGeradorTests(unittest.TestCase):
    def test_documento_privado_inclui_atividade_dos_diarios(self):
        from gerador.gerar import construir_documento

        with tempfile.TemporaryDirectory() as pasta:
            backlog = Path(pasta) / "backlog"
            backlog.mkdir()
            (backlog / "projeto.yaml").write_text(
                "projeto: VTX\n"
                "fases:\n  - {id: F11, nome: Plataforma interna}\n"
                "tarefas:\n"
                "  - id: VTX-091\n"
                "    titulo: Atividade e handoffs\n"
                "    fase: F11\n    area: Plataforma interna\n"
                "    prioridade: 106\n    status: em andamento\n"
                "    tamanho: M\n    depende_de: [VTX-096]\n"
                "    responsavel: agente\n    notas: detalhe\n",
                encoding="utf-8",
            )
            (backlog / "2026-12-14.yaml").write_text(
                'data: "2026-12-14"\n'
                "tarefas:\n"
                "  - id: VTX-091\n"
                "    status: em andamento\n"
                "    responsavel: agente-produtor-vtx\n"
                "    notas: nota livre fora do evento\n",
                encoding="utf-8",
            )
            documento = construir_documento(backlog, Path(BACKLOG_LIB), [registro()])
        atividade = documento["atividade"]
        self.assertEqual(atividade["cobertura"]["eventos"], 1)
        self.assertEqual(atividade["eventos"][0]["titulo"], "Atividade e handoffs")
        self.assertNotIn("nota livre", json.dumps(atividade, ensure_ascii=False))
        self.assertEqual(atividade["cobertura"]["handoffs"], 1)


if __name__ == "__main__":
    unittest.main()

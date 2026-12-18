"""Testes sintéticos do catálogo multi-projeto VTX-097."""
import os
import tempfile
import unittest
from pathlib import Path

import yaml

from gerador.gerar import ErroGeracao, agregar_repositorios, construir_documento

BACKLOG_LIB = os.environ.get("VTX_CORE_BACKLOG_LIB")


@unittest.skipUnless(BACKLOG_LIB, "CI deve fornecer scripts/backlog_lib.py do vtx-core")
class AgregacaoProjetosTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repos = self.root / "repos"
        self.repos.mkdir()
        self.manifesto = self.root / "projetos.yaml"
        self.backlog_core = self.root / "backlog-core"
        self.backlog_core.mkdir()
        (self.backlog_core / "projeto.yaml").write_text(
            "projeto: VTX\nfases: []\ntarefas: []\n", encoding="utf-8"
        )
        for name, task in (
            ("aurora-app", "APP-1"),
            ("aurora-docs", "DOC-1"),
            ("horizonte-painel", "WEB-1"),
        ):
            backlog = self.repos / name / "backlog"
            backlog.mkdir(parents=True)
            (backlog / "projeto.yaml").write_text(
                f"""projeto: {name}
fases:
  - {{id: F1, nome: Sintética}}
tarefas:
  - id: {task}
    titulo: tarefa fictícia
    fase: F1
    area: demonstração
    prioridade: 1
    status: a fazer
    depende_de: []
""",
                encoding="utf-8",
            )
            (backlog / "2026-12-16.yaml").write_text(
                f'data: "2026-12-16"\ntarefas: []\n', encoding="utf-8"
            )
        self.manifesto.write_text(
            """schema_version: 1
projetos:
  - codigo: DEMO-AURORA
    apelido: Aurora
    tipo: cliente
    repositorios:
      - {id: app, nome: demo-org/aurora-app, caminho: aurora-app}
      - {id: docs, nome: demo-org/aurora-docs, caminho: aurora-docs}
  - codigo: DEMO-HORIZONTE
    apelido: Horizonte
    tipo: interno
    repositorios:
      - {id: painel, nome: demo-org/horizonte-painel, caminho: horizonte-painel}
""",
            encoding="utf-8",
        )

    def documento_base(self):
        return construir_documento(self.backlog_core, Path(BACKLOG_LIB))

    def test_agrega_projetos_por_codigo_apelido_e_multiplos_repos(self):
        doc = agregar_repositorios(
            self.documento_base(), self.manifesto, self.repos, Path(BACKLOG_LIB)
        )
        self.assertEqual(doc["meta"]["catalogo_projetos"], "manifesto_local_explicito")
        self.assertEqual([p["codigo"] for p in doc["projetos"]], ["DEMO-AURORA", "DEMO-HORIZONTE"])
        self.assertEqual(doc["projetos"][0]["apelido"], "Aurora")
        self.assertEqual(doc["projetos"][0]["tipo"], "cliente")
        self.assertEqual(
            [r["nome"] for r in doc["projetos"][0]["repositorios"]],
            ["demo-org/aurora-app", "demo-org/aurora-docs"],
        )
        self.assertEqual(doc["projetos"][0]["repositorios"][0]["tarefas"][0]["id"], "APP-1")
        self.assertEqual(doc["projetos"][1]["repositorios"][0]["tarefas"][0]["id"], "WEB-1")

    def test_allowlist_e_sanitizacao_se_aplicam_a_cada_repositorio(self):
        (self.repos / "aurora-app/backlog/projeto.yaml").write_text(
            """projeto: aurora
fases: []
tarefas:
  - id: APP-1
    titulo: tarefa sintética
    status: a fazer
    segredo: NAO_EXPORTAR
    notas: contato teste@example.com
""",
            encoding="utf-8",
        )
        doc = agregar_repositorios(
            self.documento_base(), self.manifesto, self.repos, Path(BACKLOG_LIB)
        )
        tarefa = doc["projetos"][0]["repositorios"][0]["tarefas"][0]
        self.assertNotIn("segredo", tarefa)
        self.assertNotIn("teste@example.com", tarefa["notas"])
        self.assertIn("[removido]", tarefa["notas"])

    def test_rejeita_traversal_e_caminho_absoluto(self):
        manifesto = yaml.safe_load(self.manifesto.read_text(encoding="utf-8"))
        manifesto["projetos"][0]["repositorios"][0]["caminho"] = "../fora"
        self.manifesto.write_text(yaml.safe_dump(manifesto), encoding="utf-8")
        with self.assertRaises(ErroGeracao):
            agregar_repositorios(
                self.documento_base(), self.manifesto, self.repos, Path(BACKLOG_LIB)
            )

    def test_rejeita_url_no_campo_repositorio(self):
        manifesto = yaml.safe_load(self.manifesto.read_text(encoding="utf-8"))
        manifesto["projetos"][0]["repositorios"][0]["nome"] = "https://github.com/demo-org/aurora"
        self.manifesto.write_text(yaml.safe_dump(manifesto), encoding="utf-8")
        with self.assertRaises(ErroGeracao):
            agregar_repositorios(
                self.documento_base(), self.manifesto, self.repos, Path(BACKLOG_LIB)
            )

    def test_rejeita_repositorio_duplicado_e_apelido_duplicado(self):
        manifesto = yaml.safe_load(self.manifesto.read_text(encoding="utf-8"))
        manifesto["projetos"][1]["repositorios"][0]["nome"] = "demo-org/aurora-app"
        self.manifesto.write_text(yaml.safe_dump(manifesto), encoding="utf-8")
        with self.assertRaises(ErroGeracao):
            agregar_repositorios(
                self.documento_base(), self.manifesto, self.repos, Path(BACKLOG_LIB)
            )

    def test_rejeita_alias_e_id_local_duplicados(self):
        manifesto = yaml.safe_load(self.manifesto.read_text(encoding="utf-8"))
        manifesto["projetos"][1]["apelido"] = "aurora"
        self.manifesto.write_text(yaml.safe_dump(manifesto), encoding="utf-8")
        with self.assertRaises(ErroGeracao):
            agregar_repositorios(
                self.documento_base(), self.manifesto, self.repos, Path(BACKLOG_LIB)
            )
        manifesto["projetos"][1]["apelido"] = "Horizonte"
        manifesto["projetos"][0]["repositorios"][1]["id"] = "app"
        self.manifesto.write_text(yaml.safe_dump(manifesto), encoding="utf-8")
        with self.assertRaises(ErroGeracao):
            agregar_repositorios(
                self.documento_base(), self.manifesto, self.repos, Path(BACKLOG_LIB)
            )

    def test_rejeita_caminho_windows_e_symlink_para_fora_da_raiz(self):
        manifesto = yaml.safe_load(self.manifesto.read_text(encoding="utf-8"))
        manifesto["projetos"][0]["repositorios"][0]["caminho"] = r"C:\\repos\\cliente"
        self.manifesto.write_text(yaml.safe_dump(manifesto), encoding="utf-8")
        with self.assertRaises(ErroGeracao):
            agregar_repositorios(
                self.documento_base(), self.manifesto, self.repos, Path(BACKLOG_LIB)
            )
        manifesto["projetos"][0]["repositorios"][0]["caminho"] = "atalho"
        self.manifesto.write_text(yaml.safe_dump(manifesto), encoding="utf-8")
        fora = self.root / "fora"
        (fora / "backlog").mkdir(parents=True)
        (fora / "backlog/projeto.yaml").write_text(
            "projeto: fora\nfases: []\ntarefas: []\n", encoding="utf-8"
        )
        try:
            (self.repos / "atalho").symlink_to(fora, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlink indisponível neste ambiente")
        with self.assertRaises(ErroGeracao):
            agregar_repositorios(
                self.documento_base(), self.manifesto, self.repos, Path(BACKLOG_LIB)
            )

    def test_rejeita_raiz_local_ausente_e_backlog_ausente(self):
        with self.assertRaises(ErroGeracao):
            agregar_repositorios(
                self.documento_base(), self.manifesto, self.root / "nao-existe", Path(BACKLOG_LIB)
            )
        manifesto = yaml.safe_load(self.manifesto.read_text(encoding="utf-8"))
        manifesto["projetos"][0]["repositorios"][0]["caminho"] = "nao-existe"
        self.manifesto.write_text(yaml.safe_dump(manifesto), encoding="utf-8")
        with self.assertRaises(ErroGeracao):
            agregar_repositorios(
                self.documento_base(), self.manifesto, self.repos, Path(BACKLOG_LIB)
            )

    def test_rejeita_symlink_de_backlog_e_de_projeto_para_fora(self):
        fora = self.root / "fora-backlog"
        fora.mkdir()
        (fora / "projeto.yaml").write_text(
            "projeto: fora\nfases: []\ntarefas: []\n", encoding="utf-8"
        )
        backlog = self.repos / "aurora-app/backlog"
        for arquivo in backlog.iterdir():
            arquivo.unlink()
        backlog.rmdir()
        try:
            backlog.symlink_to(fora, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlink indisponível neste ambiente")
        with self.assertRaises(ErroGeracao):
            agregar_repositorios(
                self.documento_base(), self.manifesto, self.repos, Path(BACKLOG_LIB)
            )
        backlog.unlink()
        backlog.mkdir()
        (backlog / "projeto.yaml").symlink_to(fora / "projeto.yaml")
        with self.assertRaises(ErroGeracao):
            agregar_repositorios(
                self.documento_base(), self.manifesto, self.repos, Path(BACKLOG_LIB)
            )

    def test_rejeita_repositorio_duplicado_sem_distinguir_caixa(self):
        manifesto = yaml.safe_load(self.manifesto.read_text(encoding="utf-8"))
        manifesto["projetos"][1]["repositorios"][0]["nome"] = "DEMO-ORG/Aurora-App"
        self.manifesto.write_text(yaml.safe_dump(manifesto), encoding="utf-8")
        with self.assertRaises(ErroGeracao):
            agregar_repositorios(
                self.documento_base(), self.manifesto, self.repos, Path(BACKLOG_LIB)
            )

    def test_rejeita_schema_booleano_chave_extra_e_chave_yaml_duplicada(self):
        original = self.manifesto.read_text(encoding="utf-8")
        for texto in (
            original.replace("schema_version: 1", "schema_version: true"),
            original.replace("tipo: cliente", "tipo: cliente\n    extra: oculto"),
            original + "schema_version: 1\n",
        ):
            self.manifesto.write_text(texto, encoding="utf-8")
            with self.assertRaises(ErroGeracao):
                agregar_repositorios(
                    self.documento_base(), self.manifesto, self.repos,
                    Path(BACKLOG_LIB),
                )

    def _agregar(self):
        return agregar_repositorios(
            self.documento_base(), self.manifesto, self.repos, Path(BACKLOG_LIB)
        )

    def _mutar_manifesto(self, mutacao):
        manifesto = yaml.safe_load(self.manifesto.read_text(encoding="utf-8"))
        mutacao(manifesto)
        self.manifesto.write_text(
            yaml.safe_dump(manifesto, allow_unicode=True), encoding="utf-8"
        )

    def test_rejeita_apelido_oculto_contato_e_duplicado_normalizado(self):
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "Aurora\nFAKE: concluído",
            "Aurora\u200b",
            "Aurora\u202eodazilaer",
            "Aurora 11 98765-4321",
            "Aurora 12345678909",
            "https://cliente.exemplo.invalid",
            "contato@exemplo.invalid",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for primeiro, segundo in (
            ("Aurora Sul", "Aurora  Sul"),
            ("Aurora Á", "Aurora A\u0301"),
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=primeiro, b=segundo: (
                    m["projetos"][0].update(apelido=a),
                    m["projetos"][1].update(apelido=b),
                )
            )
            with self.assertRaises(ErroGeracao, msg=repr((primeiro, segundo))):
                self._agregar()

    def test_rejeita_nome_repositorio_fora_das_regras_owner_name(self):
        original = self.manifesto.read_text(encoding="utf-8")
        for nome in (
            "demo-org/aurora-app.git",
            "demo-org/aurora..app",
            "demo-org/aurora_app.",
            "demo--org/aurora-app",
            "demo-org/" + "a" * 101,
            "d" * 40 + "/aurora-app",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, n=nome: m["projetos"][0]["repositorios"][0].update(nome=n)
            )
            with self.assertRaises(ErroGeracao, msg=nome):
                self._agregar()

    def test_rejeita_caminho_nao_canonico_e_duplicado_sem_caixa(self):
        original = self.manifesto.read_text(encoding="utf-8")
        for caminho in ("./aurora-app", "aurora-app//", "~/aurora-app", "aurora-app/."):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, c=caminho: m["projetos"][0]["repositorios"][0].update(
                    caminho=c
                )
            )
            with self.assertRaises(ErroGeracao, msg=caminho):
                self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._mutar_manifesto(
            lambda m: m["projetos"][1]["repositorios"][0].update(caminho="AURORA-APP")
        )
        with self.assertRaises(ErroGeracao):
            self._agregar()

    def test_rejeita_snapshot_sem_mestre_e_malformado(self):
        projeto = self.repos / "aurora-app/backlog/projeto.yaml"
        original = projeto.read_text(encoding="utf-8")
        projeto.unlink()
        with self.assertRaises(ErroGeracao):
            self._agregar()
        for texto in (
            "projeto: x\nfases: []\ntarefas:\n  - texto-solto\n",
            "projeto: x\nfases: []\ntarefas:\n  - {status: a fazer}\n",
            (
                "projeto: x\nfases: []\ntarefas:\n"
                "  - {id: APP-1, titulo: um, status: a fazer}\n"
                "  - {id: APP-1, titulo: dois, status: concluído}\n"
            ),
            (
                "projeto: x\nfases: []\ntarefas:\n"
                "  - {id: APP-1, titulo: ok, status: bloqueado}\n"
            ),
            "projeto: x\nfases:\n  - texto\ntarefas: []\n",
            (
                "projeto: x\nfases:\n  - {id: F1, nome: um}\n"
                "  - {id: F1, nome: dois}\ntarefas: []\n"
            ),
        ):
            projeto.write_text(texto, encoding="utf-8")
            with self.assertRaises(ErroGeracao, msg=texto):
                self._agregar()
        projeto.write_text(original, encoding="utf-8")

    def test_rejeita_tipos_nao_exportaveis_e_segredo_em_chave(self):
        projeto = self.repos / "aurora-app/backlog/projeto.yaml"
        original = projeto.read_text(encoding="utf-8")
        chave_segredo = "ghp_" + "a" * 24
        for texto in (
            (
                "projeto: x\nfases: []\ntarefas:\n  - id: APP-1\n"
                "    titulo: {teste@example.com: x}\n    status: a fazer\n"
            ),
            (
                "projeto: x\nfases: []\ntarefas:\n  - id: APP-1\n"
                "    titulo: ok\n    status: a fazer\n"
                f"    notas: {{'{chave_segredo}': x}}\n"
            ),
            (
                "projeto: x\nfases: []\ntarefas:\n"
                "  - {id: APP-1, titulo: ok, status: a fazer, prioridade: .nan}\n"
            ),
            (
                "projeto: x\nfases: []\ntarefas:\n"
                "  - {id: APP-1, titulo: ok, status: a fazer, prioridade: true}\n"
            ),
            (
                "projeto: x\nfases: []\ntarefas:\n"
                "  - {id: APP-1, titulo: ok, status: a fazer,"
                " depende_de: [123, null]}\n"
            ),
            (
                "projeto: x\nfases: []\ntarefas:\n"
                "  - {id: APP-1, titulo: 2026-12-17, status: a fazer}\n"
            ),
        ):
            projeto.write_text(texto, encoding="utf-8")
            with self.assertRaises(ErroGeracao, msg=texto):
                self._agregar()
        projeto.write_text(original, encoding="utf-8")

    def test_bloqueia_segredo_jwt_e_atribuicao_nas_notas(self):
        projeto = self.repos / "aurora-app/backlog/projeto.yaml"
        original = projeto.read_text(encoding="utf-8")
        jwt_sintetico = "eyJ" + "a" * 10 + "." + "b" * 10 + "." + "c" * 10
        for notas in (jwt_sintetico, "password: valor-sintetico"):
            projeto.write_text(
                "projeto: x\nfases: []\ntarefas:\n"
                f"  - {{id: APP-1, titulo: ok, status: a fazer, notas: '{notas}'}}\n",
                encoding="utf-8",
            )
            with self.assertRaises(ErroGeracao, msg=notas[:12]):
                self._agregar()
        projeto.write_text(original, encoding="utf-8")

    def test_fase_nome_pessoal_e_redigido(self):
        projeto = self.repos / "aurora-app/backlog/projeto.yaml"
        projeto.write_text(
            "projeto: x\nfases:\n  - {id: F1, nome: teste@example.com}\ntarefas: []\n",
            encoding="utf-8",
        )
        doc = self._agregar()
        nome = doc["projetos"][0]["repositorios"][0]["fases"][0]["nome"]
        self.assertNotIn("teste@example.com", nome)
        self.assertIn("[removido]", nome)

    def test_rejeita_hardlink_de_projeto_para_fora(self):
        fora = self.root / "fora.yaml"
        fora.write_text(
            "projeto: fora\nfases: []\ntarefas:\n"
            "  - {id: FORA-1, titulo: externo, status: a fazer}\n",
            encoding="utf-8",
        )
        projeto = self.repos / "aurora-app/backlog/projeto.yaml"
        projeto.unlink()
        try:
            projeto.hardlink_to(fora)
        except (OSError, NotImplementedError):
            self.skipTest("hardlink indisponível neste ambiente")
        with self.assertRaises(ErroGeracao):
            self._agregar()

    def test_revisor_bloqueia_variantes_e_redige_documento(self):
        # Correção do revisor (só sintético): variantes do mesmo mecanismo
        # ainda passavam — Basic/Token, ASIA/AIza, chave privada em
        # minúsculas, atribuição em outra grafia, invisível partindo o
        # padrão — e CPF/CNPJ sem formatação e e-mail [at]/arroba não
        # eram redigidos; grapheme joiner/seletor no apelido escapava.
        projeto = self.repos / "aurora-app/backlog/projeto.yaml"
        original = projeto.read_text(encoding="utf-8")
        wj = chr(0x2060)
        for notas in (
            "Basic " + "dXNlcjpwYXNzd29yZA==",
            "Authorization: Token " + "a" * 16,
            "-----begin private key-----",
            "secretKey = valor-sintetico",
            "chave_api: valor-sintetico",
            '"senha" : "valor-sintetico"',
            "ASIA" + "A" * 16,
            "AIza" + "A" * 35,
            "pass" + wj + "word: valor-sintetico",
        ):
            projeto.write_text(
                "projeto: x\nfases: []\ntarefas:\n"
                f"  - {{id: APP-1, titulo: ok, status: a fazer, notas: '{notas}'}}\n",
                encoding="utf-8",
            )
            with self.assertRaises(ErroGeracao, msg=notas[:12]):
                self._agregar()
        for notas in (
            "doc 52998224725 fim",
            "doc 529 982 247 25 fim",
            "doc 11222333000181 fim",
            "teste [at] exemplo [dot] com",
            "teste arroba exemplo ponto com",
            "teste" + wj + "@exemplo.com",
        ):
            projeto.write_text(
                "projeto: x\nfases: []\ntarefas:\n"
                f"  - {{id: APP-1, titulo: ok, status: a fazer, notas: '{notas}'}}\n",
                encoding="utf-8",
            )
            doc = self._agregar()
            tarefa = doc["projetos"][0]["repositorios"][0]["tarefas"][0]
            self.assertIn("[removido]", tarefa["notas"], msg=notas[:12])
        # Sem sobrebloqueio de contagem/nome de recurso.
        projeto.write_text(
            "projeto: x\nfases: []\ntarefas:\n"
            "  - {id: APP-1, titulo: ok, status: a fazer, "
            "notas: 'token_count: 123 secret_scanning enabled'}\n",
            encoding="utf-8",
        )
        self._agregar()
        # Estrutura falsy malformada não é filtrada como vazia.
        projeto.write_text(
            "projeto: x\nfases: 0\ntarefas: []\n", encoding="utf-8"
        )
        with self.assertRaises(ErroGeracao):
            self._agregar()
        projeto.write_text(original, encoding="utf-8")
        manifesto = self.manifesto.read_text(encoding="utf-8")
        for apelido in ("Aurora" + chr(0x034F), "Aurora" + chr(0xFE0F)):
            self.manifesto.write_text(
                manifesto.replace("apelido: Aurora", f"apelido: {apelido}"),
                encoding="utf-8",
            )
            with self.assertRaises(ErroGeracao):
                self._agregar()
        self.manifesto.write_text(manifesto, encoding="utf-8")

    def test_rejeita_diario_que_mascara_status_e_data_divergente(self):
        # Status ausente/inválido no diário sobrescrevia o mestre e era
        # coagido para "a fazer"; data divergente do nome do arquivo
        # mudava a precedência; duplicado no dia fazia o último vencer.
        diario = self.repos / "aurora-app/backlog/2026-12-17.yaml"
        for texto in (
            'data: "2026-12-17"\ntarefas:\n  - {id: APP-1, status: feito}\n',
            'data: "2026-12-17"\ntarefas:\n  - {id: APP-1}\n',
            'data: "2026-12-17"\ntarefas:\n  - {id: APP-1, status: null}\n',
            'data: "2020-01-01"\ntarefas:\n  - {id: APP-1, status: a fazer}\n',
            'tarefas:\n  - {id: APP-1, status: a fazer}\n',
            (
                'data: "2026-12-17"\ntarefas:\n'
                "  - {id: APP-1, status: concluído}\n"
                "  - {id: app-1, status: a fazer}\n"
            ),
        ):
            diario.write_text(texto, encoding="utf-8")
            with self.assertRaises(ErroGeracao, msg=texto):
                self._agregar()
        diario.unlink()
        self._agregar()

    def test_rejeita_symlink_interno_caminho_backlog_e_diario(self):
        # Link interno atribuiria outro snapshot ao repositório
        # declarado ou duplicaria o dia do diário.
        try:
            (self.repos / "atalho").symlink_to(
                self.repos / "horizonte-painel", target_is_directory=True
            )
        except (OSError, NotImplementedError):
            self.skipTest("symlink indisponível neste ambiente")
        original = self.manifesto.read_text(encoding="utf-8")
        self._mutar_manifesto(
            lambda m: m["projetos"][0]["repositorios"][0].update(caminho="atalho")
        )
        with self.assertRaises(ErroGeracao):
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        backlog = self.repos / "aurora-app/backlog"
        (backlog / "2026-12-17.yaml").symlink_to(backlog / "2026-12-16.yaml")
        with self.assertRaises(ErroGeracao):
            self._agregar()
        (backlog / "2026-12-17.yaml").unlink()
        self._agregar()

    def test_rejeita_apelido_dominio_nu_e_www_espacado(self):
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "cliente.exemplo.com",
            "www . exemplo . com",
            "cliente . exemplo . com",
            "www exemplo . com",
            "cliente_exemplo.com",
            "cliente.ex\u00e9mplo.com",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=apelido):
                self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_rejeita_controle_em_campo_curto_e_duplicidade_sem_caixa(self):
        projeto = self.repos / "aurora-app/backlog/projeto.yaml"
        original = projeto.read_text(encoding="utf-8")
        for texto in (
            (
                "projeto: x\nfases: []\ntarefas:\n  - id: APP-1\n"
                '    titulo: "ok\\nFAKE: concluído"\n    status: a fazer\n'
            ),
            (
                "projeto: x\nfases: []\ntarefas:\n"
                '  - {id: APP-1, titulo: "ok\u202eodazilaer", status: a fazer}\n'
            ),
            (
                "projeto: x\nfases: []\ntarefas:\n"
                "  - {id: APP-1, titulo: um, status: a fazer}\n"
                "  - {id: app-1, titulo: dois, status: a fazer}\n"
            ),
            (
                "projeto: x\nfases: []\ntarefas:\n"
                "  - {id: APP-1, titulo: ok, status: a fazer, "
                "depende_de: [app-1]}\n"
            ),
            (
                'projeto: x\nfases: [{id: F1, nome: "Sint\u200betica"}]\n'
                "tarefas: []\n"
            ),
            (
                "projeto: x\nfases: []\ntarefas:\n"
                '  - {id: APP-1, titulo: ok, status: a fazer, '
                'depende_de: [" app-1 "]}\n'
            ),
            (
                "projeto: x\nfases: []\ntarefas:\n"
                "  - {id: APP-1, titulo: ok, status: a fazer, "
                'depende_de: ["APP-2", "app-2\u200b"]}\n'
            ),
        ):
            projeto.write_text(texto, encoding="utf-8")
            with self.assertRaises(ErroGeracao, msg=texto[:40]):
                self._agregar()
        projeto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_rejeita_identidade_unicode_fullwidth_e_homoglifo(self):
        # Domínio com ponto unicode/fullwidth e contato com ＠ passavam
        # como apelido; apelido fullwidth duplicava o comum; id de
        # tarefa/fase/dependência/diário fullwidth ou com homóglifo
        # cirílico escapava da duplicidade e da auto-dependência.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "cliente\u3002exemplo\u3002com",
            "cliente\uff0eexemplo\uff0ecom",
            "cliente\u2024exemplo\u2024com",
            "www\u3002exemplo\u3002com",
            "contato\uff20exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._mutar_manifesto(
            lambda m: m["projetos"][1].update(apelido="\uff21urora")
        )
        with self.assertRaises(ErroGeracao):
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        projeto = self.repos / "aurora-app/backlog/projeto.yaml"
        original_projeto = projeto.read_text(encoding="utf-8")
        for texto in (
            (
                "projeto: x\nfases: []\ntarefas:\n"
                "  - {id: APP-1, titulo: um, status: a fazer}\n"
                "  - {id: \uff21PP-1, titulo: dois, status: a fazer}\n"
            ),
            (
                "projeto: x\nfases: []\ntarefas:\n"
                "  - {id: \u0410PP-1, titulo: ok, status: a fazer}\n"
            ),
            (
                "projeto: x\nfases: [{id: \uff26" + "1, nome: Sintética}]\n"
                "tarefas: []\n"
            ),
            (
                "projeto: x\nfases: []\ntarefas:\n"
                "  - {id: APP-1, titulo: ok, status: a fazer, "
                "depende_de: [\uff21PP-1]}\n"
            ),
        ):
            projeto.write_text(texto, encoding="utf-8")
            with self.assertRaises(ErroGeracao, msg=repr(texto[:40])):
                self._agregar()
        diario = self.repos / "aurora-app/backlog/2026-12-17.yaml"
        diario.write_text(
            'data: "2026-12-17"\ntarefas:\n'
            "  - {id: \uff21PP-1, status: concluído}\n",
            encoding="utf-8",
        )
        projeto.write_text(original_projeto, encoding="utf-8")
        with self.assertRaises(ErroGeracao):
            self._agregar()
        diario.unlink()
        # Diário com id em caixa divergente/desconhecido e status em
        # NFD seriam ignorados/coagidos em silêncio pela biblioteca.
        for texto_diario in (
            'data: "2026-12-17"\ntarefas:\n'
            "  - {id: app-1, status: concluído}\n",
            'data: "2026-12-17"\ntarefas:\n'
            "  - {id: APP-99, status: concluído}\n",
            'data: "2026-12-17"\ntarefas:\n'
            "  - {id: APP-1, status: conclui\u0301do}\n",
        ):
            diario.write_text(texto_diario, encoding="utf-8")
            with self.assertRaises(ErroGeracao, msg=repr(texto_diario)):
                self._agregar()
        diario.unlink()
        for texto in (
            (
                "projeto: x\nfases: []\ntarefas:\n"
                "  - {id: APP-1, titulo: ok, status: a fazer, "
                "depende_de: [APP-99]}\n"
            ),
            (
                "projeto: x\nfases: []\ntarefas:\n"
                "  - {id: APP-1, titulo: ok, status: a fazer, "
                "depende_de: [app-2]}\n"
                "  - {id: APP-2, titulo: outra, status: a fazer}\n"
            ),
        ):
            projeto.write_text(texto, encoding="utf-8")
            with self.assertRaises(ErroGeracao, msg=repr(texto[:40])):
                self._agregar()
        # Sem sobrebloqueio: apelido com versão passa.
        self._mutar_manifesto(
            lambda m: m["projetos"][0].update(apelido="Aurora 2.0")
        )
        projeto.write_text(
            "projeto: x\nfases: []\ntarefas:\n"
            "  - {id: APP-1, titulo: ok, status: concluído, "
            "depende_de: [APP-2]}\n"
            "  - {id: APP-2, titulo: outra, status: a fazer}\n",
            encoding="utf-8",
        )
        doc = self._agregar()
        tarefa = doc["projetos"][0]["repositorios"][0]["tarefas"][0]
        self.assertEqual(tarefa["status"], "concluído")
        projeto.write_text(original_projeto, encoding="utf-8")
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_revisor_rejeita_variantes_identidade_e_referencia(self):
        # Variantes do mesmo mecanismo reproduzidas pelo revisor só
        # com sintético na HEAD do produtor: domínio com ponto
        # médio/grego/katakana/bullet, contato [at]/(at)/arroba de
        # rótulo único, documento em dígito circulado/sobrescrito,
        # esquema com uma barra e apelido com homóglifo cirílico
        # duplicando o comum; fase de tarefa e nome de arquivo do
        # snapshot em grafia divergente escapavam em silêncio.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "cliente\u00b7exemplo\u00b7com",
            "cliente\u0387exemplo\u0387com",
            "cliente\u30fbexemplo\u30fbcom",
            "cliente\u2022exemplo\u2022com",
            "www\u00b7exemplo",
            "contato [at] exemplo",
            "contato(at)exemplo",
            "contato arroba exemplo",
            "Aurora \u2460\u2461\u2462\u2463\u2464\u2465\u2466\u2467",
            "Aurora \u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078",
            "https:/exemplo",
            "https:\\\\exemplo",
            "//exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._mutar_manifesto(
            lambda m: m["projetos"][1].update(apelido="\u0410urora")
        )
        with self.assertRaises(ErroGeracao):
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        projeto = self.repos / "aurora-app/backlog/projeto.yaml"
        original_projeto = projeto.read_text(encoding="utf-8")
        for fase in ("\uff261", "f1", "F99", "F1 "):
            projeto.write_text(
                "projeto: x\nfases: [{id: F1, nome: Sintética}]\n"
                "tarefas:\n  - {id: APP-1, titulo: ok, fase: "
                + repr(fase).replace("'", '"')
                + ", status: a fazer}\n",
                encoding="utf-8",
            )
            with self.assertRaises(ErroGeracao, msg=repr(fase)):
                self._agregar()
        projeto.write_text(original_projeto, encoding="utf-8")
        backlog = self.repos / "aurora-app/backlog"
        for nome in (
            "2026-12-17.yml",
            "2026-12-17.YAML",
            "\uff12\uff10\uff12\uff16-12-17.yaml",
            "Projeto.yaml",
        ):
            divergente = backlog / nome
            divergente.write_text(
                'data: "2026-12-17"\ntarefas: []\n', encoding="utf-8"
            )
            with self.assertRaises(ErroGeracao, msg=nome):
                self._agregar()
            divergente.unlink()
        # Sem sobrebloqueio: separador espaçado, versão e fase exata.
        for apelido in ("Aurora \u00b7 Sul", "Aurora 2.0", "Projeto Arroba"):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup_rejeita_separador_contato_e_small_caps(self):
        # Variantes do mesmo mecanismo fora da HEAD mesclada do PR
        # #28, reproduzidas pelo revisor do PR #757 do vtx-core só
        # com sintético: domínio com operador bullet, vírgula
        # ideográfica/fullwidth e elipse entre letras, contato
        # {at}/<at>/[a t]/℀ de rótulo único e apelido em small caps
        # duplicando o comum.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "cliente\u2219exemplo\u2219com",
            "cliente\u3001exemplo\u3001com",
            "cliente\uff0cexemplo\uff0ccom",
            "cliente\u2026exemplo\u2026com",
            "contato {at} exemplo",
            "contato<at>exemplo",
            "contato [a t] exemplo",
            "contato\u2100exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._mutar_manifesto(
            lambda m: m["projetos"][1].update(apelido="\u1d00urora")
        )
        with self.assertRaises(ErroGeracao):
            self._agregar()
        # Sem sobrebloqueio: vírgula/espaço e versão seguem legítimos.
        for apelido in ("Aurora, Sul", "Aurora 2.0", "Projeto Arroba"):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_revisor_followup_rejeita_variantes_mesmo_mecanismo(self):
        # Variantes sondadas pelo revisor corretor independente deste
        # PR #29 só com sintético: vírgula árabe/baixa/armênia/
        # invertida e ponto acima entre letras, contato at/a t/-at-/
        # _at_/℁ e [at] em colchetes 【】⟦⟧«»‹› de rótulo único e
        # small caps X duplicando o comum.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "cliente\u060cexemplo\u060ccom",
            "cliente\u201aexemplo\u201acom",
            "cliente\u055dexemplo\u055dcom",
            "cliente\u2e41exemplo\u2e41com",
            "cliente\u2e32exemplo\u2e32com",
            "cliente\u02d9exemplo\u02d9com",
            "contato at exemplo",
            "contato a t exemplo",
            "contato -at- exemplo",
            "contato_at_exemplo",
            "contato\u2101exemplo",
            "contato\u3010at\u3011exemplo",
            "contato\u27e6at\u27e7exemplo",
            "contato\u00abat\u00bbexemplo",
            "contato\u2039at\u203aexemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._mutar_manifesto(
            lambda m: m["projetos"][0].update(apelido="Xis")
        )
        self._mutar_manifesto(
            lambda m: m["projetos"][1].update(apelido="\uab53is")
        )
        with self.assertRaises(ErroGeracao):
            self._agregar()
        # Sem sobrebloqueio: vírgula espaçada, versão e arroba final.
        for apelido in ("Aurora, Sul", "Aurora 2.0", "Projeto Arroba"):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_followup2_rejeita_ponto_final_alfabeto_e_homoglifo(self):
        # Variantes sondadas pelo revisor corretor independente do
        # PR #757 do vtx-core só com sintético: domínio com ponto
        # final de outro alfabeto entre letras, contato com a
        # circulado/parentesado de rótulo único e apelido com
        # homóglifo cherokee/grego duplicando o comum.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "cliente\u0701exemplo\u0701com",
            "cliente\u0702exemplo\u0702com",
            "cliente\u05c3exemplo\u05c3com",
            "cliente\u0589exemplo\u0589com",
            "cliente\u104bexemplo\u104bcom",
            "cliente\u104aexemplo\u104acom",
            "cliente\u1361exemplo\u1361com",
            "cliente\u1802exemplo\u1802com",
            "cliente\u1362exemplo\u1362com",
            "cliente\u1803exemplo\u1803com",
            "cliente\u2e33exemplo\u2e33com",
            "cliente\u066bexemplo\u066bcom",
            "cliente\u06d4exemplo\u06d4com",
            "cliente\ua60eexemplo\ua60ecom",
            "cliente\u2e31exemplo\u2e31com",
            "contato\u24d0exemplo",
            "contato \u249c exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for apelido in ("\u13aaurora", "A\u03c5rora"):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][1].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: vírgula espaçada, versão, arroba final
        # e enumeração (a) seguem legítimos.
        for apelido in (
            "Aurora, Sul", "Aurora 2.0", "Projeto Arroba",
            "Projeto (a) Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_revisor30_rejeita_pontuacao_frase_e_a_decorado(self):
        # Variantes do mesmo mecanismo sondadas pelo revisor
        # independente deste PR só com sintético: pontuação de frase
        # dos mesmos alfabetos e bullet entre letras como separador
        # de domínio, A decorado sem espaço como contato e
        # homóglifo restante duplicando o comum.
        original = self.manifesto.read_text(encoding="utf-8")
        for sep in (
            "\u0700", "\u0703", "\u0704", "\u0705", "\u16ec",
            "\u16ed", "\u1360", "\u1363", "\u1364", "\u1365",
            "\u1368", "\u1801", "\u1804", "\u1805", "\u1808",
            "\u1809", "\u0f0b", "\u0f0d", "\u0f0e", "\u17d4",
            "\u17d5", "\ua60d", "\u061b", "\u2023", "\u2043",
            "\u25e6", "\u25aa",
        ):
            apelido = f"cliente{sep}exemplo{sep}com"
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for apelido in (
            "contato\u24b6exemplo", "contato\U0001f130exemplo",
            "contato\U0001f110exemplo", "contato\u1d00exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for apelido in (
            "\u0251urora", "\ua4eeurora", "A\u057drora",
            "Auror\u0251",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][1].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for apelido in ("H\u0585rizonte", "Hor\u04c0zonte"):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: (
                    m["projetos"][0].update(apelido="Horizonte"),
                    m["projetos"][1].update(apelido=a),
                )
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Cobertura explícita dos mapeamentos do produtor (revisor
        # dedicado): grego nu/omega e cirílicos ucraniano/dze/ha/je.
        for base, apelido in (
            ("Vetor", "\u03bdetor"), ("Web", "\u03c9eb"),
            ("Horizonte", "Hor\u0406zonte"),
            ("Horizonte", "Hor\u0456zonte"),
            ("Sul", "\u0405ul"), ("Sul", "\u0455ul"),
            ("Horizonte", "\u04bborizonte"),
            ("Janela", "\u0408anela"), ("Janela", "\u0458anela"),
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, b=base, a=apelido: (
                    m["projetos"][0].update(apelido=b),
                    m["projetos"][1].update(apelido=a),
                )
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: vírgula espaçada, versão, arroba final,
        # enumeração (a) e A decorado espaçado seguem legítimos.
        for apelido in (
            "Aurora, Sul", "Aurora 2.0", "Projeto Arroba",
            "Projeto (a) Sul", "Projeto \u24b6 Sul",
            "Aurora \u2023 Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_followup3_rejeita_pontuacao_outros_alfabetos_e_envolvente(self):
        # Variantes do mesmo mecanismo sondadas só com sintético
        # sobre a main pós-PR #30: pontuação de frase de outros
        # alfabetos entre letras como separador de domínio, A/a com
        # marca envolvente combinante sem espaço como contato e
        # homóglifo restante duplicando o comum.
        original = self.manifesto.read_text(encoding="utf-8")
        for sep in (
            "\u0964", "\u0965", "\u05c0", "\u2d70", "\u07f7",
            "\u0830", "\u0831", "\u0832", "\u085e", "\u0e4f",
            "\u0e5a", "\u104e", "\u10fb", "\u1735", "\u1736",
            "\u1b5e", "\u1b5f", "\ua92e", "\ua9de", "\uaa5c",
            "\uaa5d", "\uaa5e", "\uaa5f", "\u1aa8", "\u1aa9",
            "\u1aaa", "\u1aab", "\u1aac", "\u1aad",
        ):
            apelido = f"cliente{sep}exemplo{sep}com"
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for apelido in (
            "contatoA\u20ddexemplo", "contatoa\u20ddexemplo",
            "contatoA\u20deexemplo", "contatoa\u20dfexemplo",
            "contatoA\u20e4exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for base, apelido in (
            ("Horizonte", "\u04baorizonte"), ("Farol", "\u03dcarol"),
            ("Farol", "\u03ddarol"), ("Queda", "\u03d8ueda"),
            ("Queda", "\u03d9ueda"), ("Janela", "\u03f3anela"),
            ("Sul", "\u054dul"), ("Terra", "\u054ferra"),
            ("Terra", "\u057ferra"), ("Vetor", "\u054eetor"),
            ("Vetor", "\u057eetor"), ("Uniao", "\u0548niao"),
            ("Norte", "\u0578orte"),
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, b=base, a=apelido: (
                    m["projetos"][0].update(apelido=b),
                    m["projetos"][1].update(apelido=a),
                )
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: vírgula espaçada, versão, arroba final,
        # enumeração, A envolvente espaçado e pontuação espaçada
        # seguem legítimos.
        for apelido in (
            "Aurora, Sul", "Aurora 2.0", "Projeto Arroba",
            "Projeto (a) Sul", "Projeto A\u20dd Sul",
            "Aurora \u0964 Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_revisor31_rejeita_restantes_e_copta(self):
        # Revisor independente: variantes do mesmo mecanismo ainda
        # aceitas na HEAD despachada, só com sintético — pontuação
        # de frase dos alfabetos restantes entre letras, A/a com
        # envolvente círculo-com-barra/tela/keycap sem espaço e
        # homóglifo copta duplicando o comum.
        original = self.manifesto.read_text(encoding="utf-8")
        for sep in (
            "\u166e", "\u1944", "\u1945", "\u1a1e", "\u1c3b",
            "\u1c3c", "\u1c3d", "\u1c3e", "\u1c3f", "\u1c7e",
            "\u1c7f", "\u0df4", "\u2cf9", "\u2cfa", "\ua4fe",
            "\ua4ff", "\ua60f", "\ua6f2", "\ua6f3", "\ua6f4",
            "\ua6f5", "\ua6f6", "\ua6f7", "\ua874", "\ua875",
            "\ua876", "\ua877", "\ua8ce", "\ua8cf", "\ua92f",
            "\ua95f", "\ua9c1", "\uaade", "\uaadf", "\uaaf0",
            "\uaaf1",
        ):
            apelido = f"cliente{sep}exemplo{sep}com"
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for apelido in (
            "contatoA\u20e0exemplo", "contatoa\u20e2exemplo",
            "contatoA\u20e3exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for base, apelido in (
            ("Aurora", "\u2c80urora"), ("Bola", "\u2c82ola"),
            ("Eco", "\u2c88co"), ("Zelo", "\u2c8celo"),
            ("Horta", "\u2c8eorta"), ("Iris", "\u2c92ris"),
            ("Kilo", "\u2c94ilo"), ("Luz", "\u2c96uz"),
            ("Mesa", "\u2c98esa"), ("Norte", "\u2c9aorte"),
            ("Onda", "\u2c9enda"), ("Porto", "\u2ca2orto"),
            ("Casa", "\u2ca4asa"), ("Terra", "\u2ca6erra"),
            ("Yara", "\u2ca8ara"), ("Xadrez", "\u2cacadrez"),
            ("Wagner", "\u2cb0agner"),
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, b=base, a=apelido: (
                    m["projetos"][0].update(apelido=b),
                    m["projetos"][1].update(apelido=a),
                )
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: pontuação/A envolvente espaçados e
        # enumeração seguem legítimos.
        for apelido in (
            "Aurora \u166e Sul", "Projeto A\u20e3 Sul",
            "Projeto (a) Sul", "Aurora, Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_followup4_rejeita_pontuacao_restante_e_a_envolvente(self):
        # Variantes restantes do mesmo mecanismo sondadas só com
        # sintético sobre a main pós-PR #31: pontuação de frase de
        # outros alfabetos entre letras (inclusive suplementares e
        # formas que o NFKC converteria em ASCII), A/a em qualquer
        # grafia com marca envolvente e homóglifo restante
        # duplicando o comum.
        original = self.manifesto.read_text(encoding="utf-8")
        for sep in (
            "\u0833", "\u0f0f", "\u1b5a", "\u1bfc", "\u1cc0",
            "\u2cfe", "\ua9c8", "\uabeb", "\u037e", "\u2047",
            "\U00011047", "\U000111c5", "\U00016af5",
            "\U00016e98", "\U0001da88", "\U00010a56",
            "\U00010101",
        ):
            apelido = f"cliente{sep}exemplo{sep}com"
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for apelido in (
            "contatoA\u0488exemplo", "contatoa\u1abeexemplo",
            "contatoA\ua670exemplo", "contato\uff21\u20ddexemplo",
            "contato\U0001d400\u20ddexemplo",
            "contato\u00c1\u20ddexemplo",
            "contato\U0001f150exemplo", "contato\U0001f170exemplo",
            "contato\u1d2c\u20ddexemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for base, apelido in (
            ("Aurora", "\u1d2curora"), ("Bola", "\u1d2eola"),
            ("Delta", "\u13a0elta"), ("Rota", "\u13a1ota"),
            ("Onda", "\ua4f3nda"), ("Mesa", "\u0544esa"),
            ("Farol", "\u0556arol"), ("Cais", "\u03fdais"),
            ("Sul", "\u13cdul"), ("Terra", "\ua4d4erra"),
            ("aurora", "\u1d43urora"),
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, b=base, a=apelido: (
                    m["projetos"][0].update(apelido=b),
                    m["projetos"][1].update(apelido=a),
                )
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: pontuação/A envolvente espaçados,
        # apóstrofo, adaga, e-comercial sem espaço, versão e
        # enumeração seguem legítimos.
        for apelido in (
            "Aurora \u2cfe Sul", "Projeto \U0001f150 Sul",
            "O'Brien", "Aurora\u2020Sul", "Aurora&Sul",
            "Aurora 2.0", "Projeto (a) Sul", "Aurora, Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_revisor32_rejeita_bullet_geometrico_e_caixa_oposta(self):
        # Sondagem limitada do revisor corretor só com sintético:
        # bullet geométrico/estrela/operador de ponto, barra partida,
        # seção/parágrafo e dois-pontos modificador entre letras são
        # o mesmo separador de domínio; A alfa maiúsculo e cherokee
        # minúsculo com marca envolvente são o mesmo contato; e a
        # caixa oposta do homóglifo já mapeado (cherokee minúsculo,
        # grego/cirílico/armênio) duplicava o comum.
        original = self.manifesto.read_text(encoding="utf-8")
        for sep in (
            "\u25cf", "\u25cb", "\u25a0", "\u25a1", "\u25c6",
            "\u25c7", "\u2605", "\u2606", "\u25b8", "\u25ab",
            "\u2218", "\u22c4", "\u22c6", "\u00a6", "\u00a7",
            "\u00b6", "\u00a1", "\u00bf", "\u02d0", "\u02d1",
            "\u02f8", "\u2b50", "\u2b1b", "\u2726",
            "\U0001f7e0", "\U0001f532",
        ):
            apelido = f"cliente{sep}exemplo{sep}com"
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for apelido in (
            "contato\u2c6d\u20ddexemplo",
            "contato\uab7a\u20ddexemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for base, apelido in (
            ("Delta", "\uab70elta"), ("Rota", "\uab71ota"),
            ("Aurora", "\uab7aurora"), ("Sul", "\uab9dul"),
            ("Bola", "\u13fcola"), ("Bola", "\u03b2ola"),
            ("Eixo", "\u03b5ixo"), ("Horta", "\u03b7orta"),
            ("Mesa", "\u03bcesa"), ("Uva", "\u03a5va"),
            ("Bola", "\u0432ola"), ("Yoga", "\u0423oga"),
            ("Mesa", "\u0574esa"), ("Farol", "\u0586arol"),
            ("Aurora", "\u2c6durora"), ("Gelo", "\ua7acelo"),
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, b=base, a=apelido: (
                    m["projetos"][0].update(apelido=b),
                    m["projetos"][1].update(apelido=a),
                )
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: separador geométrico espaçado segue
        # rótulo legítimo, como apóstrofo e e-comercial sem espaço.
        for apelido in (
            "Aurora \u25cf Sul", "Aurora \u2605 Sul",
            "Aurora \u00a7 Sul", "Projeto \u25a0 Sul",
            "Aurora \u00b6 Sul", "O'Brien", "Aurora&Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_followup5_rejeita_separador_repetido_e_confundivel(self):
        # Variantes restantes do mesmo mecanismo sondadas só com
        # sintético sobre a main pós-PR #32: qualquer pontuação ou
        # símbolo repetido entre segmentos (dois-pontos, barra,
        # cerquilha, pipe, til, moeda, coração, seta, colchete,
        # aspa, forma pequena) é o mesmo domínio/contato ofuscado;
        # letra de outro alfabeto com marca envolvente sem espaço é
        # o mesmo contato decorado; homóglifo de alfabeto não mapeado
        # duplicando o comum no mesmo tamanho não coexiste; e glifo
        # sem atribuição ou de uso privado não é rótulo.
        original = self.manifesto.read_text(encoding="utf-8")
        for sep in (
            ":", ";", "?", "!", "/", "\\", "#", "%", "*", "|",
            "~", "=", "$", "\u20ac", "\u2665", "\u2192",
            "\u00a9", "\u00b0", "\ufe54", "\ufe55", "\ufe56",
            "\ufe57", "\ufe5f", "\ufe61", "\ufe68", "\ufe6a",
            "\u00ab", "\u201c",
        ):
            apelido = f"cliente{sep}exemplo{sep}com"
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for apelido in (
            "contato(a)exemplo", "contato[a]exemplo",
            "contato{a}exemplo", "contato<a>exemplo",
            "cliente(exemplo)com", "cliente[exemplo]com",
            "contato\u0250\u20ddexemplo",
            "contato\u0531\u20ddexemplo",
            "contato\u10d0\u20ddexemplo",
            "contato\u140a\u20ddexemplo",
            "contato\U00010400\u20ddexemplo",
            "contatoe\u20ddexemplo",
            "Aurora\ue000Sul", "Aurora\u0378Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for base, apelido in (
            ("Aurora", "\u10d0urora"), ("Delta", "\u0394elta"),
            ("Sul", "\u13daul"), ("Auroraa", "Aurora\u03b1"),
            ("Aurora Sul", "Aurora \u13daul"),
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, b=base, a=apelido: (
                    m["projetos"][0].update(apelido=b),
                    m["projetos"][1].update(apelido=a),
                )
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: conector de rótulo repetido ou espaçado,
        # versão, hora, enumeração, símbolo espaçado, outro alfabeto
        # sozinho e acento seguem legítimos.
        for apelido in (
            "Aurora&Sul&Norte", "Aurora+Sul+Norte",
            "Jean-Luc Picard", "Aurora_Sul_Norte",
            "Aurora\u2013Sul\u2013Norte", "Aurora / Sul / Norte",
            "Aurora: Sul: Norte", "Hora 12:30:45",
            "Vers\u00e3o 1.2.3", "Aurora \u2665 Sul \u2665 Norte",
            "Projeto \U0001f600 Sul", "Aurora (Sul) (Norte)",
            "O'Brien", "\u0394elta", "Aurora\u03b1",
            "Projeto \u6771\u4eac", "Caf\u00e9",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_revisor33_rejeita_corrida_de_separador_e_digito_homoglifo(self):
        # Sondagem limitada do revisor corretor só com sintético:
        # corrida de separadores ("::", "//", "##", "((", "-:")
        # escondia o domínio/contato repetido pelo segmento vazio
        # entre os glifos, e dígito de outro alfabeto duplicava o
        # apelido comum no mesmo tamanho.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "cliente::exemplo::com", "cliente//exemplo//com",
            "cliente##exemplo##com", "cliente((exemplo))com",
            "cliente[[exemplo]]com", "cliente-:exemplo-:com",
            "cliente:-exemplo:-com",
            "cliente\u00b7\u00b7exemplo\u00b7\u00b7com",
            "cliente::exemplo:com", "cliente:exemplo::com",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for base, apelido in (
            ("Projeto1", "Projeto\u09e7"),
            ("Projeto1", "Projeto\u0661"),
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, b=base, a=apelido: (
                    m["projetos"][0].update(apelido=b),
                    m["projetos"][1].update(apelido=a),
                )
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: corrida única ou de conector, hora,
        # símbolo espaçado e dígito comum diferente seguem legítimos.
        for apelido in (
            "Aurora::Sul", "C++ Sul", "Aurora ## Sul",
            "Projeto #1 #2", "Aurora--Sul--Norte",
            "Aurora__Sul__Norte", "Aurora++Sul++Norte",
            "Hora 12:30:45", "Aurora (Sul) (Norte)",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._mutar_manifesto(
            lambda m: (
                m["projetos"][0].update(apelido="Projeto1"),
                m["projetos"][1].update(apelido="Projeto2"),
            )
        )
        self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup6_rejeita_apresentacao_esquema_www_atsign(self):
        # Variantes restantes do mesmo mecanismo sondadas só com
        # sintético sobre a main pós-PR #33: separador repetido em
        # forma de apresentação que o NFKC dobra em letra/dígito
        # comum (sobrescrito, subscrito, circulado, romano, letra
        # circulada/quadrada/parentesada, modificadora), esquema
        # conhecido sem barra, "www" com espaço ou outro separador
        # e contato "atsign" são o mesmo domínio/contato/URL
        # ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "cliente\u00b2exemplo\u00b2com",
            "cliente\u2082exemplo\u2082com",
            "cliente\u2460exemplo\u2460com",
            "cliente\u2160exemplo\u2160com",
            "cliente\u2170exemplo\u2170com",
            "cliente\u24b7exemplo\u24b7com",
            "cliente\U0001f131exemplo\U0001f131com",
            "cliente\u249dexemplo\u249dcom",
            "cliente\u02b0exemplo\u02b0com",
            "https:exemplo", "http:exemplo", "ftp:exemplo",
            "mailto:contato", "tel:1234", "sms:1234",
            "ws:exemplo", "wss:exemplo", "https: exemplo",
            "mailto: contato", "www exemplo", "www-exemplo",
            "www_exemplo", "www:exemplo", "www/exemplo",
            "contato atsign exemplo", "contato at_sign exemplo",
            "contato at sign exemplo", "contato at-sign exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: apresentação única ou espaçada,
        # enumeração, hora, versão, símbolo espaçado, "www" no fim
        # e rótulo com dois-pontos de palavra comum seguem
        # legítimos.
        for apelido in (
            "Aurora\u00b2 Sul", "Projeto\u00b2", "Versao 2\u00b2",
            "Aurora \u2160 Sul", "Capitulo \u2160", "Aurora::Sul",
            "Aurora: Sul: Norte", "Aurora / Sul / Norte",
            "Aurora \u2665 Sul \u2665 Norte", "Hora 12:30:45",
            "Vers\u00e3o 1.2.3", "Projeto WWW", "www", "Nota: Sul",
            "Aurora:Sul", "Data: 2026", "Projeto \u24b7 Sul",
            "Projeto (a) Sul", "Aurora&Sul&Norte",
            "Jean-Luc Picard", "Caf\u00e9", "Projeto #1 #2",
            "Aurora--Sul--Norte", "Modulo1Alpha1Beta",
            "Projeto Arroba", "Aurora, Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_revisor34_rejeita_apresentacao_ascii_esquema_www_pontuacao(self):
        # Correção do revisor independente: sondagem limitada de
        # variantes do mesmo mecanismo só com sintético reproduziu
        # escapes da HEAD despachada — apresentação Lo/Ll/Lu que o
        # NFKC dobra em ASCII (ordinal, ligadura, fullwidth,
        # matemática, ℓ/K, micro), esquema conhecido fora da lista
        # curta ou com ponto-e-vírgula/espaço/dois-pontos afim,
        # "www" com qualquer pontuação ou espaçado letra a letra e
        # "at__sign"/"atsigns".
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "cliente\u00aaexemplo\u00aacom",
            "cliente\u00baexemplo\u00bacom",
            "cliente\u00b5exemplo\u00b5com",
            "cliente\ufb01exemplo\ufb01com",
            "cliente\uff41exemplo\uff41com",
            "cliente\U0001d41aexemplo\U0001d41acom",
            "cliente\u2113exemplo\u2113com",
            "cliente\u212aexemplo\u212acom",
            "ssh:exemplo", "git:exemplo", "ldap:exemplo",
            "callto:exemplo", "magnet:exemplo", "urn:exemplo",
            "javascript:exemplo", "smtp:exemplo", "doi:exemplo",
            "https;exemplo", "https\u2236exemplo",
            "mailto contato", "https exemplo",
            "h t t p s:exemplo", "data:texto/html",
            "www;exemplo", "www|exemplo", "www#exemplo",
            "www~exemplo", "www+exemplo", "www&exemplo",
            "www(exemplo", "w w w exemplo",
            "contato at__sign exemplo",
            "contato atsigns exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: ordinal/enumeração, ligadura e letra
        # matemática em palavra, rótulo com dois-pontos de palavra
        # comum, "www" no fim/sozinho e "atsign" no fim seguem
        # legítimos.
        for apelido in (
            "1\u00aa Fase", "2\u00ba Turno", "Fase\u00aa Sul",
            "Projeto \ufb01nal", "\U0001d400urora Sul",
            "Fase \U0001d400 Sul", "\u2113 Sul", "\u00b5 Sul",
            "Nota: Sul", "Data: 2026", "Aurora:Sul", "Hora 12:30:45",
            "Projeto WWW", "www", "WWW!", "W W W", "Git Sul",
            "Feed Sul", "Projeto atsign", "Aurora, Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup7_rejeita_esquema_palavra_comum_e_host_curto(self):
        # Variantes restantes do mesmo mecanismo sondadas só com
        # sintético sobre a main pós-PR #34: esquema de palavra
        # comum sem barra na forma de esquema (follow-up nomeado do
        # revisor do #34), esquema inequívoco restante ou com outra
        # pontuação colada, esquema soletrado, "www"/"vvv" soletrado
        # ou com hífen/sublinhado/ponto e host numérico curto são a
        # mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "data:exemplo", "file:documento", "feed:exemplo",
            "news:grupo", "geo:-23,-46", "about:config",
            "chrome:config", "tag:exemplo", "tv:canal",
            "info:exemplo", "service:exemplo", "redis:exemplo",
            "fax:1234", "web+exemplo:valor", "ms-exemplo:valor",
            "filesystem:exemplo", "sip:contato", "xmpp:contato",
            "irc:canal", "ipfs:exemplo", "intent:exemplo",
            "steam:exemplo", "spotify:exemplo", "facetime:contato",
            "rtsp:exemplo", "https|exemplo", "https?exemplo",
            "https#exemplo", "https~exemplo", "https=exemplo",
            "https%exemplo", "https(exemplo", "mailto|contato",
            "mailto_contato", "https_exemplo", "ssh;exemplo",
            "git;exemplo", "callto contato", "skype contato",
            "whatsapp contato", "sip contato",
            "m a i l t o:contato", "f t p:exemplo", "s s h:exemplo",
            "h-t-t-p-s:exemplo", "h_t_t_p_s:exemplo",
            "m-a-i-l-t-o:contato", "d a t a:exemplo",
            "w-w-w exemplo", "w_w_w exemplo", "w.w.w exemplo",
            "vvv exemplo", "v v v exemplo", "vvw exemplo",
            "10.0.0.1", "127.0.0.1", "10.0.0.1:8080", "::1",
            "[::1]", "fe80::1", "localhost:8080",
            "localhost/exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço depois dos
        # dois-pontos, palavra comum sozinha, versão, hora,
        # enumeração, símbolo espaçado/único e "www"/"vvv" no fim
        # ou sozinhos seguem legítimos.
        for apelido in (
            "Nota: Sul", "Data: 2026", "Feed: Sul", "TV: Canal",
            "Arquivo: documento", "Sobre: Aurora", "Aurora:Sul",
            "Hora 12:30:45", "Vers\u00e3o 1.2.3",
            "Vers\u00e3o 1.2.3.4", "Feed Sul", "Data Sul",
            "Geo Sul", "Git Sul", "Tag Sul", "TV Sul", "Info Sul",
            "Projeto WWW", "www", "W W W", "Projeto VVV", "VVV",
            "V V V", "Git-Exemplo", "Https! Sul", "Data!Sul",
            "Localhost Sul", "Localhost: Sul", "Aurora::Sul",
            "Projeto 10.0", "Fase 1.2", "A U R O R A: Sul",
            "M A I L T O Sul", "Aurora (Sul)", "Caf\u00e9",
            "1\u00aa Fase", "Jean-Luc Picard", "Aurora&Sul&Norte",
            "Projeto atsign",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_revisor35_rejeita_esquema_app_e_host_restante(self):
        # Sondagem do revisor corretor só com sintético sobre a HEAD
        # do produtor: esquema de aplicativo/banco/mensagem na forma
        # de esquema, esquema de palavra comum com ponto-e-vírgula ou
        # pipe colado, esquema soletrado de duas letras e host curto
        # restante (IPv4 com ponto final/parte extra/zero à esquerda,
        # privado curto, hexadecimal, IPv6 completo e localhost com
        # outra pontuação) são a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "vscode:exemplo", "vscode-insiders:exemplo",
            "obsidian:exemplo", "notion:exemplo", "tg:contato",
            "signal:contato", "viber:contato", "weixin:contato",
            "msteams:exemplo", "zoom:exemplo", "webex:exemplo",
            "thunderlink:exemplo", "zotero:exemplo", "itunes:exemplo",
            "apt:exemplo", "snap:exemplo", "monero:exemplo",
            "matrix:contato", "element:contato", "discord:exemplo",
            "s3:exemplo", "gs:exemplo", "hdfs:exemplo",
            "mongodb:exemplo", "postgres:exemplo", "mysql:exemplo",
            "amqp:exemplo", "mqtt:exemplo", "coap:exemplo",
            "dns:exemplo", "cifs:exemplo", "webdav:exemplo",
            "caldav:exemplo", "carddav:exemplo", "call:1234",
            "phone:1234", "data|exemplo", "data;exemplo",
            "file|documento", "file;documento", "feed;exemplo",
            "news|grupo", "geo|-23,-46", "about|config",
            "t v:canal", "g o:exemplo", "i m:contato", "w s:exemplo",
            "127.0.0.1.", "1.2.3.4.5", "0177.0.0.1", "192.168.1",
            "10.0.1", "127.0.1", "127.1", "0x7f000001",
            "fe80:0:0:0:1", "2001:db8:0:0:0:0:0:1",
            "[1:2:3:4:5:6:7:8]", "localhost.:8080", "localhost:8",
            "localhost;8080", "localhost|8080", "localhost?exemplo",
            "localhost#exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: nome de aplicativo como rótulo com
        # espaço depois dos dois-pontos ou sozinho, versão anunciada,
        # hora, enumeração e símbolo espaçado seguem legítimos.
        for apelido in (
            "Zoom: Sul", "Signal Sul", "Discord: Canal",
            "Matrix: Sul", "Element: Sul", "Call: Sul",
            "Phone: Sul", "Notion Sul", "Data; Sul", "Feed| Sul",
            "Vers\u00e3o 10.0.1", "Vers\u00e3o 1.2.3.4",
            "Hora 12:30:45", "Projeto 10.0", "Fase 1.2",
            "Localhost Sul", "Localhost: Sul",
            "Aurora::Sul", "1\u00aa Fase", "T V Sul",
            "Aurora (Sul)", "Jean-Luc Picard",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup8_rejeita_esquemas_acesso_remoto_vcs_e_proxy(self):
        # Variantes restantes do mesmo mecanismo, só com apelidos
        # sintéticos: protocolos de acesso remoto, proxy e VCS podem
        # aparecer como URI sem barra; rótulos comuns com espaço após
        # dois-pontos ou sem dois-pontos continuam legítimos.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "vnc:exemplo", "rdp:exemplo", "telnet:exemplo",
            "rlogin:exemplo", "rsh:exemplo", "socks:exemplo",
            "socks4:exemplo", "socks5:exemplo", "svn:exemplo",
            "svn+ssh:exemplo", "hg:exemplo", "hg+ssh:exemplo",
            "cvs:exemplo", "rsync:exemplo", "bzr:exemplo",
            "fossil:exemplo", "perforce:exemplo", "p4:exemplo",
            "git+ssh:exemplo", "git+https:exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        for apelido in (
            "VNC: Sala", "RDP: Sala", "Telnet: Sala",
            "SVN: Projeto", "HG: Projeto", "CVS: Projeto",
            "RSync: pasta", "Proxy: Sala", "Git+SSH Sul",
            "Perforce Sul", "P4: Sala", "Fossil: Projeto",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_followup8_rejeita_separador_codificado_e_host_restante(self):
        # Variantes restantes do mesmo mecanismo sondadas só com
        # sintético sobre a main pós-PR #35: separador codificado
        # colado no valor (percentual, inclusive duplo, e entidade
        # HTML nomeada), "www" com dígito, domínio com hífen na
        # borda do segmento, rótulo punycode, IPv4 com octeto
        # hexadecimal/octal curto/ponto espaçado/ponto-e-vírgula ou
        # pipe, IPv6 comprimido só de letras ou completo de oito
        # grupos e "localhost" com pontuação de host colada ou no
        # fim são a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "contato%40exemplo", "file%3adocumento", "data%3atexto",
            "feed%3aexemplo", "geo%3a-23,-46", "tv%3acanal",
            "zoom%3aexemplo", "tg%3acontato", "exemplo%2ecom",
            "exemplo%2ecom%2ebr", "contato%2540exemplo",
            "exemplo%252ecom", "https&colon;exemplo",
            "mailto&colon;contato", "file&colon;documento",
            "file&semi;documento", "contato&commat;exemplo",
            "exemplo&period;com", "contato&amp;commat;exemplo",
            "www2 exemplo", "www3 exemplo", "www1 exemplo",
            "exemplo-.com", "-exemplo-.com", "Aurora-.Sul",
            "xn--exemplo", "xn--bcher-kva", "Projeto xn--exemplo",
            "0x7f.0.0.1", "127.0x0.0.1", "0x7f.1", "0177.1",
            "127;0;0;1", "10|0|0|1", "192;168;0;1",
            "8 . 8 . 8 . 8", "127 . 0 . 0 . 1",
            "dead::beef", "abcd::ef", "::ffff", "ffff::",
            "[::]", "[a::b]", "1:2:3:4:5:6:7:8",
            "localhost.", "localhost:", "localhost/",
            "localhost?", "localhost#", "localhost,8080",
            "localhost_8080", "meu-localhost:8080",
            "ip6-localhost", "ip6-loopback", "broadcasthost",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço depois dos
        # dois-pontos, palavra comum ou nome de aplicativo
        # sozinho, versão (inclusive espaçada), hora, enumeração,
        # codificação espaçada, percentual comum, e-comercial de
        # rótulo e "www2"/"xn--" sozinhos ou no fim seguem
        # legítimos.
        for apelido in (
            "Nota: Sul", "Data: 2026", "Feed: Sul", "Zoom: Sul",
            "Discord: Canal", "Call: Sul", "Aurora:Sul",
            "Vers\u00e3o 1.2.3", "Vers\u00e3o 1.2.3.4",
            "Vers\u00e3o 8 . 8 . 8 . 8", "Hora 12:30:45",
            "10:20:30:40", "1\u00aa Fase", "2\u00ba Lugar",
            "Projeto WWW", "Projeto WWW2", "www2", "Feed Sul",
            "Git Sul", "SSH Sul", "Localhost Sul",
            "Localhost: Sul", "Projeto Localhost",
            "Localhost 2026", "Aurora \u00b7 Sul", "Aurora::Sul",
            "Fase A::B", "Jean-Luc Picard", "O'Brien",
            "Aurora&Sul&Norte", "R&D Sul", "AT&T",
            "Desconto 50%", "Taxa 10% Sul", "Projeto %40 Sul",
            "Nota &colon; Sul", "Fases 1;2;3;4", "xn--",
            "Dead Beef", "Cafe Sul", "M A I L T O Sul",
            "S S H Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_followup9_rejeita_esquema_restante_e_entidade_sem_ponto_virgula(self):
        # Variantes restantes do mesmo mecanismo sondadas só com
        # sintético sobre a main pós-PR #36: esquema de proxy,
        # banco, mensagem, mídia, mapa, editor e acesso remoto
        # na forma de esquema, esquema de palavra comum com
        # fragmento/consulta colados ou ponto antes dos
        # dois-pontos, entidade HTML com zeros à esquerda ou sem
        # ponto-e-vírgula, separador codificado colado em um só
        # lado, escape literal de separador, "www" com vários
        # dígitos e "localhost" com dígito são a mesma
        # URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "socks5h:exemplo", "socks4a:exemplo",
            "podcast:exemplo", "sqlite:exemplo",
            "cassandra:exemplo", "neo4j:exemplo",
            "clickhouse:exemplo", "mariadb:exemplo",
            "mssql:exemplo", "sqlserver:exemplo",
            "couchdb:exemplo", "influxdb:exemplo",
            "duckdb:exemplo", "oracle:exemplo",
            "snowflake:exemplo", "jdbc:exemplo",
            "nostr:exemplo", "litecoin:exemplo",
            "dogecoin:exemplo", "solana:exemplo",
            "metamask:exemplo", "cursor:exemplo",
            "jetbrains:exemplo", "zed:exemplo",
            "anydesk:exemplo", "rustdesk:exemplo",
            "teamviewer:exemplo", "citrix:exemplo",
            "parsec:exemplo", "nomachine:exemplo",
            "spice:exemplo", "waze:exemplo", "maps:exemplo",
            "tidal:exemplo", "deezer:exemplo",
            "soundcloud:exemplo",
            "file#documento", "data#exemplo", "feed#exemplo",
            "zoom#exemplo", "vnc#exemplo", "socks5#exemplo",
            "mongodb#exemplo", "tg#contato",
            "file?documento", "feed?exemplo", "tv?canal",
            "file.:documento", "data.:exemplo",
            "feed.:exemplo",
            "exemplo&#0046;com", "contato&#0064;exemplo",
            "https&#0058;exemplo", "localhost&#0058;8080",
            "exemplo&#x002e;com", "contato&#x0040;exemplo",
            "https&colon exemplo", "contato&commat exemplo",
            "exemplo&period com", "file&#58documento",
            "contato&#64exemplo", "exemplo&#46com",
            "mailto&lowbar;contato", "https&ast;exemplo",
            "file&num;documento",
            "contato%40 exemplo", "contato %40exemplo",
            "https&colon; exemplo",
            r"https\u003aexemplo", r"contato\u0040exemplo",
            r"https\x3aexemplo", r"contato\x40exemplo",
            r"exemplo\u002ecom", r"file\u003adocumento",
            "www22 exemplo", "www2026 exemplo",
            "localhost6:8080", "localhost6.",
            "localhost6,8080",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço depois dos
        # dois-pontos, nome sozinho, palavra comum, versão,
        # hora, enumeração, codificação espaçada dos dois
        # lados, percentual comum, atribuição, palavra que
        # começa como entidade e "www"/"localhost" com dígito
        # sozinhos ou no fim seguem legítimos.
        for apelido in (
            "Nota: Sul", "Data: 2026", "Feed: Sul",
            "Zoom: Sul", "Cursor: Sul", "Maps: Sul",
            "Spice: Sul", "Oracle: Sul", "AnyDesk: Sala",
            "Localhost6: Sul", "Feed.: Sul", "Nota? Sul",
            "Feed# Sul", "Aurora:Sul", "Podcast Sul",
            "SQLite Sul", "Signal Sul", "Perforce Sul",
            "Localhost Sul", "localhost6 Sul",
            "Vers\u00e3o 1.2.3", "Vers\u00e3o 1.2.3.4",
            "Hora 12:30:45", "10:20:30:40", "1\u00aa Fase",
            "Fases 1;2;3;4", "Projeto WWW", "Projeto WWW2026",
            "www2026", "www2", "xn--", "Data=2026",
            "Projeto %40 Sul", "Nota &colon; Sul",
            "Nota&colon; Sul", "Arquivo&colon; documento",
            "Desconto 50%", "Taxa 10% Sul",
            "Cresceu 50%2C Sul", "R&D Sul", "AT&T",
            "exemplo&colonial", "Projeto &ampersand Sul",
            r"Projeto \u0040 Sul", "Jean-Luc Picard",
            "O'Brien", "Aurora \u00b7 Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_followup10_rejeita_entidade_restante_e_espaco_codificado(self):
        # Correção do revisor corretor independente, só com
        # sintético: esquema restante de editor/mensagem/mídia/
        # mapa/proxy/VPN/carteira/banco/acesso remoto, caminho ou
        # separador raro colado em esquema de palavra comum,
        # entidade nomeada restante, espaço codificado colado,
        # escape octal, percentual unicode e aninhado, localhost com
        # hífen, www grafado com v, transporte VCS extensível,
        # octeto binário e IPvFuture são a mesma URL/contato
        # ofuscado (casos da frente concorrente reconciliados).
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "atom:exemplo", "sublime:exemplo", "vim:exemplo",
            "nvim:exemplo", "emacs:exemplo", "idea:exemplo",
            "grpc:exemplo", "kafka:exemplo", "telegram:contato",
            "youtube:canal", "twitch:canal", "googlemaps:exemplo",
            "applemaps:exemplo", "osm:exemplo", "shadowsocks:exemplo",
            "ss:exemplo", "vmess:exemplo", "vless:exemplo",
            "wireguard:exemplo", "openvpn:exemplo", "cardano:exemplo",
            "walletconnect:exemplo", "coinbase:exemplo", "firebase:exemplo",
            "supabase:exemplo", "elasticsearch:exemplo", "memcached:exemplo",
            "splashtop:exemplo", "remmina:exemplo", "file/documento",
            "file\\documento", "file~documento", "file^documento",
            "file`documento", "file*documento", "cursor/exemplo",
            "sqlite/exemplo", "feed/exemplo", "file..:documento",
            "file&ast;documento", "file&sol;documento", "file&bsol;documento",
            "https&equals;exemplo", "https&lpar;exemplo", "https&rpar;exemplo",
            "https&lsqb;exemplo", "https&lcub;exemplo", "https&dollar;exemplo",
            "https&percnt;exemplo", "https&excl;exemplo", "https&tilde;exemplo",
            "https&grave;exemplo", "https&quot;exemplo", "https&lt;exemplo",
            "https&gt;exemplo", "https&Hat;exemplo", "https&Tab;exemplo",
            "https&NewLine;exemplo", "mailto&Tab;contato", "https&#32;exemplo",
            "https&#x20;exemplo", "https%20exemplo", "https%09exemplo",
            "mailto&#9;contato", "www&#32;exemplo", "www%20exemplo",
            "https\\u0020exemplo", "https\\x20exemplo", "contato\\100exemplo",
            "https\\072exemplo", "exemplo\\056com", "contato%u0040exemplo",
            "https%u003aexemplo", "https%u0020exemplo", "localhost-8080",
            "localhost6-8080", "local-host:8080", "wvw exemplo",
            "vwv exemplo", "git+foo:exemplo", "svn+foo:exemplo",
            "hg+foo:exemplo", "rsync+foo:exemplo", "contato%25252540exemplo",
            "127.0b0.0.1", "0b1.0.0.1", "[v1.exemplo]",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço depois dos
        # dois-pontos, palavra comum/nome sozinho, versão, hora,
        # enumeração, atribuição, codificação espaçada dos dois
        # lados, espaço codificado virando rótulo com espaço e
        # pontuação de rótulo seguem legítimos.
        for apelido in (
            "Cursor: Sul", "Maps: Sul", "Feed.: Sul",
            "Feed..: Sul", "Atom: Sul", "Telegram: Sul",
            "YouTube: Sul", "Grpc: Sul", "Kafka: Sul",
            "Firebase: Sul", "WireGuard: Sul", "Podcast Sul",
            "SQLite Sul", "Versão 1.2.3", "Hora 12:30:45",
            "Data=2026", "file&equals;documento", "Nota&equals;Sul",
            "Nota&plus;Sul", "Nota&comma;Sul", "Nota&hyphen;Sul",
            "O'Brien", "Jean-Luc Picard", "Projeto %40 Sul",
            "Projeto %20 Sul", "Nota &colon; Sul", "Nota &#32; Sul",
            "Cursor&#32;Sul", "Nota&#x20;Sul", "Nota&Tab;Sul",
            "Nota%09Sul", "Nota\\u0020Sul", "Nota\\040Sul",
            "Projeto \\040 Sul", "Feed!Sul", "Feed+Sul",
            "Feed=Sul", "Feed_Sul", "Arquivo/Sul",
            "Arquivo / Sul", "Localhost: Sul", "Local-Host: Sul",
            "localhost6 Sul", "www2026", "Projeto WVW",
            "&colonial", "Fases 1;2;3;4", "Aurora:Sul",
            "Nota..:Sul", "Localhost 2026", "Git+Foo Sul",
            "Git+SSH Sul", "[v1.2] Sul", "0b1010 Sul",
            "Projeto %252540 Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup11_rejeita_esquema_registrado_e_entidade_caixa(self):
        # Follow-up do produtor, só com sintético: esquema
        # registrado ou de aplicativo restante, transporte
        # extensível de esquema conhecido ("https+foo:",
        # "https-foo:"), entidade nomeada em outra caixa ou
        # restante ("&COLON;", "&verbar;"), "www" com quatro
        # letras ou sublinhado espaçado, "localhost" com porta
        # espaçada, IPv4 curto com ponto final ou privado com
        # sublinhado/hífen e endereço MAC são a mesma
        # URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "aim:contato", "content:exemplo", "did:exemplo", "finger:exemplo", "fish:exemplo",
            "gg:contato", "hxxp:exemplo", "hxxps:exemplo", "icon:exemplo", "ipn:exemplo",
            "jar:exemplo", "lastfm:exemplo", "lbry:exemplo", "message:exemplo", "modem:exemplo",
            "mumble:exemplo", "notes:exemplo", "oid:exemplo", "onenote:exemplo", "pack:exemplo",
            "payment:exemplo", "payto:exemplo", "platform:exemplo", "query:exemplo",
            "rediss:exemplo", "res:exemplo", "resource:exemplo", "rmi:exemplo", "rtspu:exemplo",
            "secondlife:exemplo", "sgn:exemplo", "shttp:exemplo", "simpleledger:exemplo",
            "snews:exemplo", "spiffe:exemplo", "submit:exemplo", "teamspeak:exemplo",
            "tftp:exemplo", "things:exemplo", "thismessage:exemplo", "udp:exemplo",
            "unreal:exemplo", "ut2004:exemplo", "ventrilo:exemplo", "videotex:exemplo",
            "vsls:exemplo", "webcal:exemplo", "wtai:exemplo", "wyciwyg:exemplo", "xfire:exemplo",
            "xri:exemplo", "ymsgr:exemplo", "attachment:exemplo", "bitcoincash:exemplo",
            "browserext:exemplo", "dhttp:exemplo", "dpp:exemplo", "dtn:exemplo", "dyn:exemplo",
            "example:exemplo", "facetime-audio:exemplo", "gemini:exemplo", "ham:exemplo",
            "hcp:exemplo", "ipps:exemplo", "irc6:exemplo", "itms:exemplo", "jms:exemplo",
            "keyparc:exemplo", "lvlt:exemplo", "msnim:exemplo", "msrps:exemplo", "mvn:exemplo",
            "ocf:exemplo", "openpgp4fpr:exemplo", "palm:exemplo", "pkcs11:exemplo", "pwid:exemplo",
            "qb:exemplo", "quic-transport:exemplo", "rtmfp:exemplo", "rtspt:exemplo",
            "soldat:exemplo", "teliaeid:exemplo", "tool:exemplo", "v-event:exemplo", "ves:exemplo",
            "viewpoint:exemplo", "wpid:exemplo", "xcon-userid:exemplo", "linear:exemplo",
            "figma:exemplo", "miro:exemplo", "canva:exemplo", "trello:exemplo", "asana:exemplo",
            "jira:exemplo", "confluence:exemplo", "gitlab:exemplo", "bitbucket:exemplo",
            "docker:exemplo", "kubernetes:exemplo", "k8s:exemplo", "cockroachdb:exemplo",
            "arangodb:exemplo", "etcd:exemplo", "nats:exemplo", "pulsar:exemplo",
            "rabbitmq:exemplo", "activemq:exemplo", "zeromq:exemplo", "zmq:exemplo",
            "thrift:exemplo", "http2:exemplo", "h2c:exemplo", "quic:exemplo", "webrtc:exemplo",
            "rtmp:exemplo", "rtmps:exemplo", "hls:exemplo", "dash:exemplo", "srt:exemplo",
            "rist:exemplo", "ndi:exemplo", "obs:exemplo", "applemusic:exemplo", "netflix:exemplo",
            "primevideo:exemplo", "hulu:exemplo", "disneyplus:exemplo", "paramountplus:exemplo",
            "peacock:exemplo", "max:exemplo", "crunchyroll:exemplo", "vimeo:exemplo",
            "dailymotion:exemplo", "rumble:exemplo", "odysee:exemplo", "peertube:exemplo",
            "mastodon:exemplo", "bluesky:exemplo", "bsky:exemplo", "threads:exemplo",
            "instagram:exemplo", "facebook:exemplo", "twitter:exemplo", "linkedin:exemplo",
            "pinterest:exemplo", "reddit:exemplo", "tiktok:exemplo", "snapchat:exemplo",
            "tumblr:exemplo", "flickr:exemplo", "vk:exemplo", "wechat:exemplo", "line:exemplo",
            "kakaotalk:exemplo", "threema:exemplo", "briar:exemplo", "simplex:exemplo",
            "wire:exemplo", "wickr:exemplo", "tox:exemplo", "jami:exemplo", "nextcloud:exemplo",
            "owncloud:exemplo", "seafile:exemplo", "syncthing:exemplo", "resilio:exemplo",
            "hyper:exemplo", "ed2k:exemplo", "g2:exemplo", "gnutella:exemplo", "kazaa:exemplo",
            "dcpp:exemplo", "adc:exemplo", "dchub:exemplo", "https+foo:exemplo", "ftp+foo:exemplo",
            "ssh+foo:exemplo", "file+foo:documento", "mailto+foo:contato", "ws+foo:exemplo",
            "https-foo:exemplo", "file-foo:documento", "feed-foo:exemplo", "https&COLON;exemplo",
            "https&Colon;exemplo", "contato&COMMAT;exemplo", "exemplo&Period;com",
            "https&TAB;exemplo", "https&NEWLINE;exemplo", "https&verbar;exemplo",
            "file&verbar;documento", "https&horbar;foo:exemplo", "mailto&UnderBar;contato",
            "https&midast;exemplo", "https&star;exemplo", "wwww exemplo", "vvvv exemplo",
            "www_ exemplo", "localhost: 8080", "localhost :443", "localhost: 80", "127.1.",
            "10.0.1.", "192.168.1.", "127_0_0_1", "10_0_0_1", "10-0-0-1", "172_16_0_1",
            "172-16-0-1", "192_168_1", "192-168-1", "169_254_1_1", "00:11:22:33:44:55",
            "aa-bb-cc-dd-ee-ff",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço depois dos
        # dois-pontos, palavra comum/nome sozinho, versão, hora,
        # ano ("Localhost: 2026"), enumeração, atribuição,
        # codificação espaçada dos dois lados, espaço codificado
        # virando rótulo com espaço e pontuação de rótulo seguem
        # legítimos.
        for apelido in (
            "Cursor: Sul", "Atom: Sul", "Feed..: Sul", "Content: Sul", "Message: Sul",
            "Notes: Sul", "Payment: Sul", "Platform: Sul", "Query: Sul", "Resource: Sul",
            "Things: Sul", "Tool: Sul", "Example: Sul", "Max: Sul", "Wire: Sul", "Line: Sul",
            "Dash: Sul", "Obs: Sul", "Aim: Sul", "Did: Sul", "Finger: Sul", "Fish: Sul",
            "Icon: Sul", "Jar: Sul", "Modem: Sul", "Oid: Sul", "Pack: Sul", "Res: Sul", "Udp: Sul",
            "Unreal: Sul", "Webcal: Sul", "Xri: Sul", "Gemini: Sul", "Linear: Sul", "Figma: Sul",
            "Docker: Sul", "Quic: Sul", "Rtmp: Sul", "Hls: Sul", "Netflix: Sul", "Mastodon: Sul",
            "Instagram: Sul", "Reddit: Sul", "Nextcloud: Sul", "Hyper: Sul", "Ed2k: Sul",
            "Wire Sul", "Max Sul", "Podcast Sul", "Versão 1.2.3", "Versão 10.0.1.", "Versão 127.1",
            "Hora 12:30:45", "Fase 01:02:03:04", "Fases 1;2;3;4", "Data=2026", "Feed!Sul",
            "Feed+Sul", "Arquivo/Sul", "Projeto WWW", "Projeto WWWW", "WWWW", "W3 Sul",
            "Localhost: Sul", "Localhost: 2026", "Localhost 2026", "Nota &colon; Sul",
            "Projeto %40 Sul", "Cursor&#32;Sul", "Nota&TAB;Sul", "Nota&Tab;Sul",
            "Nota &verbar; Sul", "Projeto &verbar; Sul", "&colonial Sul", "&ampersand Sul",
            "Git+SSH Sul", "Git+Foo Sul", "HTTPS+Foo Sul", "Feed-Sul: Norte", "Feed+Sul: Norte",
            "Aurora:Sul", "Nota..:Sul", "Jean-Luc Picard", "Nota&horbar;Sul", "https-exemplo",
            "O'Brien",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()



    def test_followup12_rejeita_esquema_restante_e_entidade_real(self):
        # Correção do revisor, só com sintético: esquema
        # registrado/aplicativo restante, entidade real restante
        # ("&frasl;", "&ratio;"), "localhost" com pontuação e
        # porta espaçada, IPv4 curto com sublinhado/hífen e MAC
        # com sublinhado/agrupado são a mesma URL/contato.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "acct:exemplo", "adiumxtra:exemplo", "afs:exemplo", "aw:exemplo", "bolo:exemplo",
            "coaps:exemplo", "dis:exemplo", "dlna-playcontainer:exemplo", "dvb:exemplo", "gizmoproject:exemplo",
            "hydrazone:exemplo", "iotdisco:exemplo", "mailserver:exemplo", "moz:exemplo", "mss:exemplo",
            "rtp:exemplo", "applenews:exemplo", "books:exemplo", "shortcuts:exemplo", "workflow:exemplo",
            "weather:exemplo", "comgooglemaps:exemplo", "googlechrome:exemplo", "firefox:exemplo", "vivaldi:exemplo",
            "arc:exemplo", "windsurf:exemplo", "pycharm:exemplo", "webstorm:exemplo", "xcode:exemplo",
            "eclipse:exemplo", "netbeans:exemplo", "brackets:exemplo", "textmate:exemplo", "nova:exemplo",
            "tableplus:exemplo", "dbeaver:exemplo", "pgadmin:exemplo", "postman:exemplo", "insomnia:exemplo",
            "rapidapi:exemplo", "podman:exemplo", "rancher:exemplo", "lens:exemplo", "k9s:exemplo",
            "minikube:exemplo", "vagrant:exemplo", "virtualbox:exemplo", "vmware:exemplo", "parallels:exemplo",
            "qemu:exemplo", "tailscale:exemplo", "zerotier:exemplo", "nebula:exemplo", "headscale:exemplo",
            "netbird:exemplo", "cloudflare:exemplo", "warp:exemplo", "protonvpn:exemplo", "nordvpn:exemplo",
            "expressvpn:exemplo", "mullvad:exemplo", "surfshark:exemplo", "cyberghost:exemplo", "ipvanish:exemplo",
            "hotspotshield:exemplo", "trojan:exemplo", "hysteria:exemplo", "hysteria2:exemplo", "tuic:exemplo",
            "naive:exemplo", "https&frasl;exemplo", "https&setminus;exemplo", "https&smallsetminus;exemplo", "https&ssetmn;exemplo",
            "https&bsolhsub;exemplo", "https&suphsol;exemplo", "https&solbar;exemplo", "https&solb;exemplo", "https&bsolb;exemplo",
            "https&ratio;exemplo", "https&proportion;exemplo", "file&frasl;documento", "https&FRASL;exemplo", "https&Ratio;exemplo",
            "localhost; 8080", "localhost, 8080", "localhost| 8080", "localhost/ 8080", "localhost? 8080",
            "localhost# 8080", "localhost_ 8080", "localhost- 8080", "localhost6; 8080", "local-host, 443",
            "127_1", "10_1", "10_0_1", "127_0_1", "127-0-1",
            "10-0-1", "127;1", "10|0|1", "00_11_22_33_44_55", "AA_BB_CC_DD_EE_FF",
            "0011:2233:4455", "aabb:ccdd:eeff",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, palavra comum/
        # nome sozinho, versão, hora, ano, enumeração, placar,
        # atribuição, codificação espaçada e pontuação de
        # rótulo seguem legítimos.
        for apelido in (
            "Acct: Sul", "Weather: Sul", "Firefox: Sul", "Warp: Sul", "Trojan: Sul",
            "Tailscale: Sul", "Books: Sul", "Shortcuts: Sul", "Arc: Sul", "Nova: Sul",
            "Lens: Sul", "Cloudflare: Sul", "Acct Sul", "Weather Sul", "Firefox Sul",
            "Warp Sul", "Versão 10.0.1.", "Versão 1.2.3", "Hora 12:30:45", "Localhost: 2026",
            "Localhost, 2026", "Localhost; Sul", "Localhost Sul", "Data=2026", "Nota &frasl; Sul",
            "Nota &ratio; Sul", "Projeto %40 Sul", "Nota &colon; Sul", "Cursor&#32;Sul", "Nota&TAB;Sul",
            "Feed!Sul", "Feed+Sul", "Arquivo/Sul", "Git+SSH Sul", "Placar 10-1",
            "Fase 0011:2233", "Fase 01:02:03:04", "Content: Sul", "Max: Sul", "Wire: Sul",
            "https-exemplo", "Nota&horbar;Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()



    def test_followup13_rejeita_esquema_restante_e_separador_host(self):
        # Follow-up do produtor, só com sintético: esquema
        # registrado/aplicativo restante, entidade real restante
        # ("&parallel;", "&middot;", "&lbrace;"), "localhost"
        # com outra pontuação na porta ou grafia
        # local_host/localdomain, MAC/EUI-64 e agrupado com
        # hífen/sublinhado e IPv4 privado com outro separador,
        # dois-pontos ou separador espaçado são a mesma
        # URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "dntp:exemplo", "vls:exemplo", "epicgames:exemplo", "origin:exemplo", "uplay:exemplo",
            "battlenet:exemplo", "goggalaxy:exemplo", "minecraft:exemplo", "roblox:exemplo",
            "teams:exemplo", "gotomeeting:exemplo", "safari:exemplo", "tor:exemplo",
            "duckduckgo:exemplo", "replit:exemplo", "codesandbox:exemplo", "stackblitz:exemplo",
            "gitpod:exemplo", "orientdb:exemplo", "ravendb:exemplo", "rethinkdb:exemplo",
            "surrealdb:exemplo", "questdb:exemplo", "singlestore:exemplo", "planetscale:exemplo",
            "turso:exemplo", "libsql:exemplo", "messenger:exemplo", "rocketchat:exemplo",
            "mattermost:exemplo", "zulip:exemplo", "gitter:exemplo", "plex:exemplo",
            "jellyfin:exemplo", "emby:exemplo", "kodi:exemplo", "vlc:exemplo", "mpv:exemplo",
            "iina:exemplo", "mapbox:exemplo", "openstreetmap:exemplo", "outline:exemplo",
            "psiphon:exemplo", "lantern:exemplo", "i2p:exemplo", "freenet:exemplo",
            "yggdrasil:exemplo", "cjdns:exemplo", "zcash:exemplo", "ripple:exemplo", "xrp:exemplo",
            "stellar:exemplo", "tron:exemplo", "polkadot:exemplo", "tezos:exemplo",
            "algorand:exemplo", "avalanche:exemplo", "cosmos:exemplo", "binance:exemplo",
            "kraken:exemplo", "ledger:exemplo", "trezor:exemplo", "phantom:exemplo",
            "trustwallet:exemplo", "dropbox:exemplo", "googledrive:exemplo", "onedrive:exemplo",
            "icloud:exemplo", "mega:exemplo", "pcloud:exemplo", "arweave:exemplo", "storj:exemplo",
            "filecoin:exemplo", "sia:exemplo", "bittorrent:exemplo", "logmein:exemplo",
            "gotomypc:exemplo", "screenconnect:exemplo", "connectwise:exemplo", "atera:exemplo",
            "dameware:exemplo", "remotepc:exemplo", "moonlight:exemplo", "sunshine:exemplo",
            "steamlink:exemplo", "https&parallel;exemplo", "https&middot;exemplo",
            "https&centerdot;exemplo", "https&sdot;exemplo", "https&circ;exemplo",
            "https&sim;exemplo", "https&macr;exemplo", "https&oline;exemplo",
            "https&mdash;exemplo", "https&ndash;exemplo", "https&hellip;exemplo",
            "https&mldr;exemplo", "https&bull;exemplo", "https&bullet;exemplo",
            "https&laquo;exemplo", "https&raquo;exemplo", "https&lsaquo;exemplo",
            "https&rsaquo;exemplo", "https&prime;exemplo", "https&Prime;exemplo",
            "https&deg;exemplo", "https&para;exemplo", "https&sect;exemplo",
            "https&dagger;exemplo", "https&Dagger;exemplo", "https&permil;exemplo",
            "https&pertenk;exemplo", "https&lbrace;exemplo", "https&rbrace;exemplo",
            "https&lbrack;exemplo", "https&rbrack;exemplo", "https&lparen;exemplo",
            "https&rparen;exemplo", "https&lang;exemplo", "https&rang;exemplo",
            "https&langle;exemplo", "https&rangle;exemplo", "https&vellip;exemplo",
            "https&ctdot;exemplo", "https&utdot;exemplo", "https&dtdot;exemplo",
            "https&compfn;exemplo", "https&smallcircle;exemplo", "https&ring;exemplo",
            "https&acute;exemplo", "https&cedil;exemplo", "https&uml;exemplo",
            "https&breve;exemplo", "https&dot;exemplo", "https&die;exemplo",
            "mailto&parallel;contato", "mailto&middot;contato",
            "https&PARALLEL;exemplo", "https&Middot;exemplo", "localhost+8080", "localhost+ 8080",
            "localhost=8080", "localhost= 8080", "localhost~8080", "localhost~ 8080",
            "localhost*8080", "localhost* 8080", "localhost!8080", "localhost! 8080",
            "localhost$8080", "localhost$ 8080", "localhost%8080", "localhost% 8080",
            "localhost^8080", "localhost^ 8080", "localhost&8080", "localhost& 8080",
            "localhost(8080", "localhost( 8080", "localhost[8080", "localhost[ 8080",
            "localhost{8080", "localhost{ 8080", "localhost<8080", "localhost< 8080",
            "localhost\\8080", "localhost\\ 8080", "localhost'8080", "localhost' 8080",
            "localhost\"8080", "localhost\" 8080", "localhost`8080", "localhost` 8080",
            "localhost>8080", "localhost> 8080", "localhost. 8080", "local_host:8080",
            "localdomain:8080", "local_host; 8080", "localdomain, 443", "aa-bb-cc-dd-ee-ff-00-11",
            "aa_bb_cc_dd_ee_ff_00_11", "aabb-ccdd-eeff", "aabb_ccdd_eeff", "0011_2233_4455",
            "AA-BB-CC-DD-EE-FF-00-11", "127+0+0+1", "10+0+1", "192+168+1+1", "127~0~0~1", "10~0~1",
            "192~168~1~1", "127*0*0*1", "10*0*1", "192*168*1*1", "127!0!0!1", "10!0!1",
            "192!168!1!1", "127$0$0$1", "10$0$1", "192$168$1$1", "127%0%0%1", "10%0%1",
            "192%168%1%1", "127^0^0^1", "10^0^1", "192^168^1^1", "127&0&0&1", "10&0&1",
            "192&168&1&1", "127/0/0/1", "10/0/1", "192/168/1/1", "127\\0\\0\\1", "10\\0\\1",
            "192\\168\\1\\1", "127?0?0?1", "10?0?1", "192?168?1?1", "127#0#0#1", "10#0#1",
            "192#168#1#1", "127=0=0=1", "10=0=1", "192=168=1=1", "127<0<0<1", "10<0<1",
            "192<168<1<1", "127>0>0>1", "10>0>1", "192>168>1>1", "127:0:0:1",
            "192:168:1:1", "127:1", "127 - 0 - 0 - 1", "127 _ 0 _ 0 _ 1", "127 , 0 , 0 , 1",
            "10 - 0 - 0 - 1",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, palavra comum/
        # nome sozinho, versão, hora, ano, enumeração, placar,
        # soma de duas partes, atribuição, codificação
        # espaçada e pontuação de rótulo seguem legítimos.
        for apelido in (
            "Safari: Sul", "Teams: Sul", "Origin: Sul", "Mega: Sul", "Ledger: Sul", "Cosmos: Sul",
            "Tron: Sul", "Tor: Sul", "Outline: Sul", "Phantom: Sul", "Safari Sul", "Teams Sul",
            "Mega Sul", "Versão 10.0.1.", "Versão 1.2.3", "Hora 12:30:45", "Hora 10:0:1", "10:20:30:40",
            "Localhost: 2026", "Localhost, 2026", "Localhost. 2026", "Localhost+ 2026",
            "Localhost+ Sul", "Localhost: Sul", "Localdomain: Sul", "Localdomain Sul",
            "Local_Host: Sul", "Data=2026", "Nota &middot; Sul", "Nota &parallel; Sul",
            "Nota &mdash; Sul", "Projeto %40 Sul", "Nota &colon; Sul", "Cursor&#32;Sul",
            "Nota&TAB;Sul", "Feed&middot;Sul", "Feed!Sul", "Feed+Sul", "Arquivo/Sul",
            "Git+SSH Sul", "Placar 10-1", "Placar 10 - 1", "Soma 127+1", "Soma 10+1",
            "Fases 1 - 2 - 3 - 4", "Fase 0011:2233", "Fase aabb-ccdd", "Fase aa-bb-cc",
            "Fase 01:02:03:04", "Content: Sul", "Max: Sul", "Wire: Sul", "Acct: Sul",
            "Weather: Sul", "Warp: Sul", "https-exemplo", "Nota&horbar;Sul",
            "Enumeração 1, 2, 3, 4", "Fase aa bb cc", "Codigo aabbccddeeff",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup14_rejeita_esquema_entidade_e_separador_host(self):
        # Correção do revisor, só com sintético: esquema de
        # banco/busca/nuvem/mídia/jogo/editor/reunião/carteira
        # restante, entidade real de símbolo/matemática/moeda
        # ("&infin;", "&ne;", "&times;", "&copy;"), "localhost"
        # com fechamento/separador repetido ou nome "loopback",
        # MAC com mais ou espaço e IPv4 privado com
        # colchete/aspas ou separador espaçado são a mesma
        # URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "couchbase:exemplo", "dynamodb:exemplo", "firestore:exemplo",
            "bigquery:exemplo", "opensearch:exemplo", "solr:exemplo",
            "typesense:exemplo", "meilisearch:exemplo", "algolia:exemplo",
            "trino:exemplo", "presto:exemplo", "hive:exemplo", "spark:exemplo",
            "box:exemplo", "tresorit:exemplo", "protondrive:exemplo",
            "stremio:exemplo", "infuse:exemplo", "bandcamp:exemplo",
            "mixcloud:exemplo", "gog:exemplo", "xbox:exemplo", "playstation:exemplo",
            "nintendo:exemplo", "itch:exemplo", "dwservice:exemplo", "supremo:exemplo",
            "ultraviewer:exemplo", "exodus:exemplo", "electrum:exemplo",
            "keplr:exemplo", "rabby:exemplo", "fleet:exemplo", "lapce:exemplo",
            "helix:exemplo", "geany:exemplo", "kate:exemplo", "gedit:exemplo",
            "bbedit:exemplo", "zoomus:exemplo", "webexteams:exemplo",
            "gotowebinar:exemplo", "joinme:exemplo", "bluejeans:exemplo",
            "chime:exemplo", "ringcentral:exemplo", "dialpad:exemplo",
            "aircall:exemplo", "https&infin;exemplo", "https&ne;exemplo",
            "https&le;exemplo", "https&ge;exemplo", "https&times;exemplo",
            "https&divide;exemplo", "https&minus;exemplo", "https&plusmn;exemplo",
            "https&brvbar;exemplo", "https&copy;exemplo", "https&reg;exemplo",
            "https&trade;exemplo", "https&euro;exemplo", "https&pound;exemplo",
            "https&yen;exemplo", "https&cent;exemplo", "https&curren;exemplo",
            "https&iexcl;exemplo", "https&iquest;exemplo", "https&not;exemplo",
            "https&shy;exemplo", "https&forall;exemplo", "https&exist;exemplo",
            "https&empty;exemplo", "https&nabla;exemplo", "https&isin;exemplo",
            "https&notin;exemplo", "https&ni;exemplo", "https&lowast;exemplo",
            "https&prop;exemplo", "https&ang;exemplo", "https&and;exemplo",
            "https&or;exemplo", "https&cap;exemplo", "https&cup;exemplo",
            "https&there4;exemplo", "https&cong;exemplo", "https&sub;exemplo",
            "https&sup;exemplo", "https&nsub;exemplo", "https&sube;exemplo",
            "https&supe;exemplo", "https&ominus;exemplo", "https&lceil;exemplo",
            "https&rceil;exemplo", "https&lfloor;exemplo", "https&rfloor;exemplo",
            "https&loz;exemplo", "https&spades;exemplo", "https&clubs;exemplo",
            "https&hearts;exemplo", "https&diams;exemplo", "https&sum;exemplo",
            "https&radic;exemplo", "https&int;exemplo", "https&asymp;exemplo",
            "https&equiv;exemplo", "https&oplus;exemplo", "https&otimes;exemplo",
            "https&perp;exemplo", "mailto&infin;contato", "https&INFIN;exemplo",
            "localhost)8080", "localhost]8080", "localhost}8080", "localhost) 8080",
            "localhost] 8080", "loopback:8080", "loopback; 8080", "localhost..:8080",
            "localhost-:8080", "localhost_:8080", "localhost--8080", "localhost__8080",
            "localhost..8080", "aa+bb+cc+dd+ee+ff", "aa bb cc dd ee ff",
            "aabb+ccdd+eeff", "aabb ccdd eeff", "aa+bb+cc+dd+ee+ff+00+11",
            "aa bb cc dd ee ff 00 11", "127(0(0(1", "127[0[0[1", "127{0{0{1",
            "127'0'0'1", '127"0"0"1', "127`0`0`1", "127)0)0)1", "127]0]0]1",
            "127}0}0}1", "10(0(1", "127 + 0 + 0 + 1", "127 / 0 / 0 / 1",
            "127 * 0 * 0 * 1", "127 : 0 : 0 : 1", "192 + 168 + 1 + 1",
            "192 : 168 : 1 : 1", "127 = 0 = 0 = 1", "127 ~ 0 ~ 0 ~ 1",
            "10 + 0 + 0 + 1",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, palavra comum/
        # nome sozinho, versão, hora inclusive espaçada, ano,
        # enumeração, placar, soma de duas partes, atribuição,
        # codificação espaçada e pontuação de rótulo seguem
        # legítimos.
        for apelido in (
            "Safari: Sul", "Box: Sul", "Spark: Sul", "Kate: Sul", "Chime: Sul",
            "Fleet: Sul", "Hive Sul", "Box Sul", "Nota &infin; Sul", "Nota &copy; Sul",
            "Feed&infin;Sul", "Feed&copy;Sul", "Versão 10.0.1.", "Versão 1.2.3",
            "Hora 12:30:45", "Hora 10:0:1", "10:20:30:40", "Hora 12 : 30 : 45",
            "10 : 20 : 30 : 40", "Localhost: 2026", "Localhost. 2026",
            "Localhost+ 2026", "Localhost) 2026", "Localhost) Sul", "Localhost-: Sul",
            "Localhost_: Sul", "Localhost..: Sul", "Loopback: Sul", "Loopback Sul",
            "Loopback: 2026", "Loopback. 2026", "Placar 10-1", "Placar 10 - 1",
            "Soma 127+1", "Soma 127 + 1", "Data=2026", "Enumeração 1, 2, 3, 4",
            "Enumeração (1) (2) (3)", "Nota 'Sul' Norte", 'Nota "Sul" Norte',
            "Fases 1 + 2 + 3 + 4", "Fase aa+bb", "Fase aa bb cc", "Fase aabb ccdd",
            "Codigo aabbccddeeff", "Projeto %40 Sul", "Nota &colon; Sul",
            "Cursor&#32;Sul", "Nota&TAB;Sul", "Feed!Sul", "Feed+Sul", "Arquivo/Sul",
            "Git+SSH Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup15_rejeita_esquema_entidade_e_espaco_host(self):
        # Follow-up, só com sintético: esquema de produtividade/
        # terminal/nuvem/mídia/jogo/editor/carteira/remoto/
        # reunião/backup/navegador/host local restante, entidade
        # grega/seta/símbolo/espaço/largura zero, "localhost" com
        # porta só com espaço, pontuação antes dos dois-pontos ou
        # repetida, MAC com e-comercial/aspas/espaço duplo ou
        # agrupado numérico com outro separador e IPv4 privado
        # com separador repetido, espaçado repetido ou só espaço
        # são a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "clickup:exemplo", "smartsheet:exemplo", "airtable:exemplo",
            "evernote:exemplo", "ulysses:exemplo", "dayone:exemplo",
            "todoist:exemplo", "ticktick:exemplo", "omnifocus:exemplo",
            "fantastical:exemplo", "airmail:exemplo", "mailspring:exemplo",
            "protonmail:exemplo", "tutanota:exemplo", "fastmail:exemplo",
            "superhuman:exemplo", "raycast:exemplo", "alfred:exemplo",
            "launchbar:exemplo", "hammerspoon:exemplo", "iterm:exemplo",
            "iterm2:exemplo", "alacritty:exemplo", "wezterm:exemplo",
            "ghostty:exemplo", "mobaxterm:exemplo", "putty:exemplo",
            "winscp:exemplo", "filezilla:exemplo", "cyberduck:exemplo",
            "totalcommander:exemplo", "doublecmd:exemplo", "railway:exemplo",
            "flyio:exemplo", "vercel:exemplo", "netlify:exemplo",
            "heroku:exemplo", "digitalocean:exemplo", "linode:exemplo",
            "vultr:exemplo", "hetzner:exemplo", "ovh:exemplo",
            "scaleway:exemplo", "fastly:exemplo", "akamai:exemplo",
            "guilded:exemplo", "revolt:exemplo", "audible:exemplo",
            "libby:exemplo", "hoopla:exemplo", "kanopy:exemplo",
            "shudder:exemplo", "britbox:exemplo", "eaapp:exemplo",
            "ubisoftconnect:exemplo", "riotclient:exemplo", "leagueoflegends:exemplo",
            "rockstargames:exemplo", "notepadplusplus:exemplo", "ultraedit:exemplo",
            "editplus:exemplo", "coteditor:exemplo", "litexl:exemplo",
            "kakoune:exemplo", "vscodium:exemplo", "jsfiddle:exemplo",
            "codepen:exemplo", "pancakeswap:exemplo", "magiceden:exemplo",
            "chromeremotedesktop:exemplo", "msrdc:exemplo", "freerdp:exemplo",
            "meshcentral:exemplo", "dwagent:exemplo", "aeroadmin:exemplo",
            "zohoassist:exemplo", "bomgar:exemplo", "beyondtrust:exemplo",
            "gotoassist:exemplo", "livestorm:exemplo", "googlemeet:exemplo",
            "bigbluebutton:exemplo", "dyte:exemplo", "vonage:exemplo",
            "tokbox:exemplo", "opentok:exemplo", "messagebird:exemplo",
            "spideroak:exemplo", "idrive:exemplo", "carbonite:exemplo",
            "backblaze:exemplo", "sugarsync:exemplo", "livedrive:exemplo",
            "opendrive:exemplo", "icedrive:exemplo", "internxt:exemplo",
            "jottacloud:exemplo", "cryptomator:exemplo", "duplicati:exemplo",
            "veeam:exemplo", "acronis:exemplo", "macrium:exemplo",
            "chromium:exemplo", "librewolf:exemplo", "waterfox:exemplo",
            "palemoon:exemplo", "basilisk:exemplo", "seamonkey:exemplo",
            "konqueror:exemplo", "qutebrowser:exemplo", "netsurf:exemplo",
            "w3m:exemplo", "maxthon:exemplo", "slimjet:exemplo",
            "floorp:exemplo", "zenbrowser:exemplo", "sigmaos:exemplo",
            "wavebox:exemplo", "rambox:exemplo", "franz:exemplo",
            "ferdium:exemplo", "intranet:exemplo", "gateway:exemplo",
            "router:exemplo", "lan:exemplo", "nas:exemplo",
            "printer:exemplo", "pihole:exemplo", "adguard:exemplo",
            "homeassistant:exemplo", "openwrt:exemplo", "pfsense:exemplo",
            "opnsense:exemplo", "truenas:exemplo", "unraid:exemplo",
            "synology:exemplo", "qnap:exemplo", "proxmox:exemplo",
            "esxi:exemplo", "vsphere:exemplo", "vcenter:exemplo",
            "portainer:exemplo", "grafana:exemplo", "prometheus:exemplo",
            "kibana:exemplo", "jenkins:exemplo", "gitea:exemplo",
            "forgejo:exemplo", "sonarqube:exemplo", "nexus:exemplo",
            "artifactory:exemplo", "harbor:exemplo", "minio:exemplo",
            "ceph:exemplo", "monday:exemplo", "bear:exemplo",
            "coda:exemplo", "render:exemplo", "neon:exemplo",
            "humble:exemplo", "paradox:exemplo", "blur:exemplo",
            "around:exemplo", "gather:exemplo", "daily:exemplo",
            "meet:exemplo", "agora:exemplo", "local:exemplo",
            "home:exemplo", "host:exemplo", "server:exemplo",
            "camera:exemplo", "registry:exemplo", "micro:exemplo",
            "nano:exemplo", "observable:exemplo", "glitch:exemplo",
            "theia:exemplo", "transmit:exemplo", "forklift:exemplo",
            "tabby:exemplo", "kitty:exemplo", "ladybird:exemplo",
            "midori:exemplo", "epiphany:exemplo", "lynx:exemplo",
            "borg:exemplo", "kopia:exemplo", "restic:exemplo",
            "rclone:exemplo", "filen:exemplo", "koofr:exemplo",
            "zalo:exemplo", "mubi:exemplo", "dazn:exemplo",
            "fubo:exemplo", "sling:exemplo", "philo:exemplo",
            "valorant:exemplo", "bethesda:exemplo", "fanatical:exemplo",
            "rainbow:exemplo", "argent:exemplo", "zapper:exemplo",
            "debank:exemplo", "uniswap:exemplo", "opensea:exemplo",
            "rarible:exemplo", "guacamole:exemplo", "whereby:exemplo",
            "demio:exemplo", "jitsi:exemplo", "twilio:exemplo",
            "bandwidth:exemplo", "plivo:exemplo", "telnyx:exemplo",
            "sync:exemplo", "xfinity:exemplo", "smultron:exemplo",
            "codium:exemplo", "zerion:exemplo", "crashplan:exemplo",
            "falkon:exemplo", "nyxt:exemplo", "dillo:exemplo",
            "https&alpha;exemplo", "https&beta;exemplo", "https&gamma;exemplo",
            "https&delta;exemplo", "https&epsilon;exemplo", "https&zeta;exemplo",
            "https&eta;exemplo", "https&theta;exemplo", "https&iota;exemplo",
            "https&kappa;exemplo", "https&lambda;exemplo", "https&mu;exemplo",
            "https&nu;exemplo", "https&xi;exemplo", "https&omicron;exemplo",
            "https&pi;exemplo", "https&rho;exemplo", "https&sigma;exemplo",
            "https&sigmaf;exemplo", "https&tau;exemplo", "https&upsilon;exemplo",
            "https&phi;exemplo", "https&chi;exemplo", "https&psi;exemplo",
            "https&omega;exemplo", "https&thetasym;exemplo", "https&upsih;exemplo",
            "https&piv;exemplo", "https&varepsilon;exemplo", "https&vartheta;exemplo",
            "https&varpi;exemplo", "https&varrho;exemplo", "https&varsigma;exemplo",
            "https&varphi;exemplo", "https&Alpha;exemplo", "https&Beta;exemplo",
            "https&Gamma;exemplo", "https&Delta;exemplo", "https&Epsilon;exemplo",
            "https&Zeta;exemplo", "https&Eta;exemplo", "https&Theta;exemplo",
            "https&Iota;exemplo", "https&Kappa;exemplo", "https&Lambda;exemplo",
            "https&Mu;exemplo", "https&Nu;exemplo", "https&Xi;exemplo",
            "https&Omicron;exemplo", "https&Pi;exemplo", "https&Rho;exemplo",
            "https&Sigma;exemplo", "https&Tau;exemplo", "https&Upsilon;exemplo",
            "https&Phi;exemplo", "https&Chi;exemplo", "https&Psi;exemplo",
            "https&Omega;exemplo", "https&larr;exemplo", "https&uarr;exemplo",
            "https&rarr;exemplo", "https&darr;exemplo", "https&harr;exemplo",
            "https&crarr;exemplo", "https&lArr;exemplo", "https&uArr;exemplo",
            "https&rArr;exemplo", "https&dArr;exemplo", "https&hArr;exemplo",
            "https&leftarrow;exemplo", "https&uparrow;exemplo", "https&rightarrow;exemplo",
            "https&downarrow;exemplo", "https&leftrightarrow;exemplo", "https&hookleftarrow;exemplo",
            "https&hookrightarrow;exemplo", "https&mapsto;exemplo", "https&alefsym;exemplo",
            "https&weierp;exemplo", "https&image;exemplo", "https&real;exemplo",
            "https&check;exemplo", "https&checkmark;exemplo", "https&cross;exemplo",
            "https&starf;exemplo", "https&sung;exemplo", "https&female;exemplo",
            "https&male;exemplo", "https&flat;exemplo", "https&natural;exemplo",
            "https&sharp;exemplo", "https&clubsuit;exemplo", "https&heartsuit;exemplo",
            "https&spadesuit;exemplo", "https&diamondsuit;exemplo", "https&lozenge;exemplo",
            "https&square;exemplo", "https&triangle;exemplo", "https&bigcirc;exemplo",
            "https&circledast;exemplo", "https&circledcirc;exemplo", "https&circleddash;exemplo",
            "https&boxplus;exemplo", "https&boxminus;exemplo", "https&boxtimes;exemplo",
            "https&ordf;exemplo", "https&ordm;exemplo", "https&micro;exemplo",
            "https&ensp;exemplo", "https&emsp;exemplo", "https&thinsp;exemplo",
            "https&hairsp;exemplo", "https&nbsp;exemplo", "https&numsp;exemplo",
            "https&puncsp;exemplo", "https&MediumSpace;exemplo", "https&ThickSpace;exemplo",
            "https&ThinSpace;exemplo", "https&VeryThinSpace;exemplo", "https&zwnj;exemplo",
            "https&zwj;exemplo", "https&lrm;exemplo", "https&rlm;exemplo",
            "https&ZeroWidthSpace;exemplo", "mailto&alpha;contato", "https&ALPHA;exemplo",
            "local:8080", "grafana:8080", "localhost 8080",
            "localhost 443", "localhost 80", "loopback 8080",
            "localdomain 8080", "local_host 8080", "localhost+:8080",
            "localhost=:8080", "localhost~:8080", "localhost):8080",
            "localhost]:8080", "localhost(:8080", "localhost++8080",
            "localhost==8080", "localhost~~8080", "localhost))8080",
            "localhost]]8080", "localhost,,8080", "localhost**8080",
            "localhost!!8080", "localhost$$8080", "localhost%%8080",
            "localhost&&8080", "localhost\\\\8080", "localhost''8080",
            "localhost\"\"8080", "localhost``8080", "localhost<<8080",
            "localhost>>8080", "localhost{{8080", "localhost}}8080",
            "localhost[[8080", "localhost((8080", "aa&bb&cc&dd&ee&ff",
            "aa'bb'cc'dd'ee'ff", "aabb&ccdd&eeff", "aabb'ccdd'eeff",
            "0011&2233&4455", "0011'2233'4455", "aa  bb  cc  dd  ee  ff",
            "aabb  ccdd  eeff", "aa&bb&cc&dd&ee&ff&00&11", "0011~2233~4455",
            "0011/2233/4455", "0011=2233=4455", "0011|2233|4455",
            "0011;2233;4455", "0011*2233*4455", "0011?2233?4455",
            "0011#2233#4455", "0011!2233!4455", "0011$2233$4455",
            "0011%2233%4455", "0011^2233^4455", "0011<2233<4455",
            "0011>2233>4455", "0011[2233[4455", "0011]2233]4455",
            "0011{2233{4455", "0011}2233}4455", "0011(2233(4455",
            "0011)2233)4455", "0011\"2233\"4455", "0011`2233`4455",
            "0011\\2233\\4455", "127--0--0--1", "127__0__0__1",
            "127++0++0++1", "127~~0~~0~~1", "127==0==0==1",
            "127//0//0//1", "127;;0;;0;;1", "127||0||0||1",
            "127((0((0((1", "127[[0[[0[[1", "127''0''0''1",
            "127\"\"0\"\"0\"\"1", "127``0``0``1", "127**0**0**1",
            "127!!0!!0!!1", "127$$0$$0$$1", "127%%0%%0%%1",
            "127&&0&&0&&1", "127??0??0??1", "127##0##0##1",
            "127\\\\0\\\\0\\\\1", "127<<0<<0<<1", "127>>0>>0>>1",
            "127{{0{{0{{1", "127}}0}}0}}1", "127]]0]]0]]1",
            "127))0))0))1", "127 - - 0 - - 0 - - 1", "127 + + 0 + + 0 + + 1",
            "10 - - 0 - - 0 - - 1", "127 0 0 1", "10 0 0 1",
            "172 16 0 1", "169 254 1 1", "192 168 1 1",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, palavra comum/
        # nome sozinho, versão inclusive espaçada e com ponto
        # final, hora inclusive espaçada, ano, enumeração,
        # placar, soma de duas partes, atribuição, codificação
        # espaçada, espaço codificado virando rótulo e
        # pontuação de rótulo seguem legítimos.
        for apelido in (
            "Airtable: Sul", "ClickUp: Sul", "Vercel: Sul",
            "Jitsi: Sul", "Grafana: Sul", "Meet: Sul",
            "Local: Sul", "Home: Sul", "Camera: Sul",
            "Daily: Sul", "Gather: Sul", "Around: Sul",
            "Sync: Sul", "Micro: Sul", "Nano: Sul",
            "Render: Sul", "Neon: Sul", "Bear: Sul",
            "Monday: Sul", "Agora: Sul", "Airtable Sul",
            "Meet Sul", "Local Sul", "Nota &alpha; Sul",
            "Nota &rarr; Sul", "Nota &check; Sul", "Feed&alpha;Sul",
            "Feed&rarr;Sul", "Feed&check;Sul", "Cursor&ensp;Sul",
            "Nota&ensp;Sul", "Feed&zwnj;Sul", "Nota &ensp; Sul",
            "Localhost 2026", "Localhost 1999", "Localhost 1",
            "Localhost 12", "Localhost Sul", "Localhost: Sul",
            "Localhost+: Sul", "Localhost++ Sul", "Loopback 2026",
            "Loopback Sul", "Fase aa&bb", "Fase aa  bb  cc",
            "Fase aabb  ccdd", "Fase 0011/2233", "Valores 1000/2000",
            "Nota 'Sul' Norte", "R&D Sul", "Desconto 50% Sul",
            "Fases 1 2 3 4", "Fases 1 - - 2 - - 3 - - 4", "Versão 10 0 0 1",
            "Versão 10.0.1.", "Versão 1.2.3", "Hora 12:30:45",
            "Hora 12 : 30 : 45", "10:20:30:40", "Placar 10-1",
            "Placar 10 - 1", "Placar 10--1", "Soma 127+1",
            "Soma 127 + 1", "Soma 127++1", "Data=2026",
            "Enumeração 1, 2, 3, 4", "Projeto %40 Sul", "Nota &colon; Sul",
            "Cursor&#32;Sul", "Nota&TAB;Sul", "Feed!Sul",
            "Feed+Sul", "Arquivo/Sul", "Git+SSH Sul",
            "Ano 2026", "Localhost: 2026",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup16_rejeita_esquema_entidade_e_pontuacao_mista(self):
        # Correção do revisor, só com sintético: esquema de
        # produtividade/CRM, terminal, nuvem, mídia, jogo, editor,
        # carteira, remoto, reunião, backup, navegador e rede/host
        # local restante, entidade prod/largura zero restante,
        # "localhost" com pontuação mista repetida e IPv4 privado
        # com vírgula repetida, cifrão espaçado, separador espaçado
        # repetido com cifrão/ponto/dois-pontos ou espaço duplo são
        # a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "basecamp:exemplo", "wrike:exemplo", "teamwork:exemplo",
            "podio:exemplo", "nifty:exemplo", "flow:exemplo",
            "height:exemplo", "cycle:exemplo", "attio:exemplo",
            "folk:exemplo", "close:exemplo", "pipedrive:exemplo",
            "hubspot:exemplo", "salesforce:exemplo", "zendesk:exemplo",
            "intercom:exemplo", "drift:exemplo", "crisp:exemplo",
            "tawk:exemplo", "freshdesk:exemplo", "helpscout:exemplo",
            "frontapp:exemplo", "missive:exemplo", "canary:exemplo",
            "newton:exemplo", "edison:exemplo", "boxer:exemplo",
            "blue:exemplo", "terminus:exemplo", "electerm:exemplo",
            "extraterm:exemplo", "blackbox:exemplo", "pantheon:exemplo",
            "coolretro:exemplo", "appwrite:exemplo", "pocketbase:exemplo",
            "convex:exemplo", "cockroach:exemplo", "fauna:exemplo",
            "upstash:exemplo", "deno:exemplo", "bun:exemplo",
            "bunny:exemplo", "keycdn:exemplo", "stackpath:exemplo",
            "limelight:exemplo", "funimation:exemplo", "hidive:exemplo",
            "manga:exemplo", "webtoon:exemplo", "tapas:exemplo",
            "inkitt:exemplo", "wattpad:exemplo", "radish:exemplo",
            "dreame:exemplo", "galatea:exemplo", "episode:exemplo",
            "choices:exemplo", "bitlife:exemplo", "fortnite:exemplo",
            "genshin:exemplo", "honkai:exemplo", "zenless:exemplo",
            "wuthering:exemplo", "arknights:exemplo", "azurlane:exemplo",
            "vis:exemplo", "amp:exemplo", "xi:exemplo",
            "oni:exemplo", "vico:exemplo", "cudatext:exemplo",
            "mousepad:exemplo", "pluma:exemplo", "xed:exemplo",
            "kwrite:exemplo", "leafpad:exemplo", "featherpad:exemplo",
            "solflare:exemplo", "backpack:exemplo", "frame:exemplo",
            "tally:exemplo", "xdefi:exemplo", "leap:exemplo",
            "cosmostation:exemplo", "coinbasewallet:exemplo", "atomic:exemplo",
            "guarda:exemplo", "bluewallet:exemplo", "sparrow:exemplo",
            "wasabi:exemplo", "samourai:exemplo", "ninjaone:exemplo",
            "syncro:exemplo", "kaseya:exemplo", "datto:exemplo",
            "pulseway:exemplo", "action1:exemplo", "levelio:exemplo",
            "tacticalrmm:exemplo", "lifesize:exemplo", "starleaf:exemplo",
            "pexip:exemplo", "enghouse:exemplo", "vidyo:exemplo",
            "kaltura:exemplo", "brightcove:exemplo", "bitchute:exemplo",
            "arq:exemplo", "chronosync:exemplo", "goodsync:exemplo",
            "freefilesync:exemplo", "pydio:exemplo", "filerun:exemplo",
            "cubby:exemplo", "megasync:exemplo", "dia:exemplo",
            "comet:exemplo", "perplexity:exemplo", "sidekick:exemplo",
            "ghost:exemplo", "stack:exemplo", "shift:exemplo",
            "station:exemplo", "ferdi:exemplo", "choosy:exemplo",
            "finicky:exemplo", "browsersaurus:exemplo", "switch:exemplo",
            "hub:exemplo", "bridge:exemplo", "repeater:exemplo",
            "accesspoint:exemplo", "controller:exemplo", "firewall:exemplo",
            "vpn:exemplo", "dhcp:exemplo", "samba:exemplo",
            "iscsi:exemplo", "raid:exemplo", "ups:exemplo",
            "kvm:exemplo", "ipmi:exemplo", "ilo:exemplo",
            "idrac:exemplo", "amt:exemplo", "https&prod;exemplo",
            "https&zwsp;exemplo", "https&zwnbsp;exemplo", "localhost-=8080",
            "localhost!.8080", "localhost-_8080", "localhost-=:8080",
            "localhost.-8080", "localhost;-8080", "127,,0,,0,,1",
            "192,,168,,1,,1", "127 $ 0 $ 0 $ 1", "192 $ 168 $ 1 $ 1",
            "127 $ $ 0 $ $ 0 $ $ 1", "127 . . 0 . . 0 . . 1", "192 . . 168 . . 1 . . 1",
            "127 : : 0 : : 0 : : 1", "192 : : 168 : : 1 : : 1", "172 - - 16 - - 0 - - 1",
            "172 $ $ 16 $ $ 0 $ $ 1", "127  0  0  1", "10   0   0   1",
            "192  168  1  1", "172  16  0  1",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, travessão de ano, versão
        # inclusive espaçada, hora, ano, enumeração, placar, soma,
        # atribuição e pontuação de rótulo seguem legítimos.
        for apelido in (
            "Basecamp: Sul", "Hubspot: Sul", "Switch: Sul",
            "Flow: Sul", "Blue: Sul", "Dia: Sul",
            "Ghost: Sul", "Stack: Sul", "Shift: Sul",
            "Station: Sul", "Hub: Sul", "Bridge: Sul",
            "Controller: Sul", "Firewall: Sul", "VPN: Sul",
            "Basecamp Sul", "Switch Sul", "Nota &prod; Sul",
            "Feed&prod;Sul", "Nota &zwsp; Sul", "Feed&zwsp;Sul",
            "Cursor&zwnbsp;Sul", "Localhost—2026", "Localhost–2026",
            "Localhost- Sul", "Localhost-= Sul", "Localhost!. Sul",
            "Versão 10  0  0  1", "Versão 10 . . 0 . . 0 . . 1", "Versão 10.0.1.",
            "Hora 12:30:45", "Hora 12 : 30 : 45", "10:20:30:40",
            "Localhost 2026", "Localhost: 2026", "Localhost 12",
            "Fases 1 2 3 4", "Fases 1  2  3  4", "Placar 10-1",
            "Placar 10--1", "Soma 127 + 1", "Soma 127++1",
            "Soma 127 $ 1", "Data=2026", "Projeto %40 Sul",
            "Nota &alpha; Sul", "Cursor&ensp;Sul", "Feed&alpha;Sul",
            "Feed!Sul", "Arquivo/Sul", "Git+SSH Sul",
            "Airtable: Sul", "Meet: Sul", "Local: Sul",
            "Camera: Sul", "Enumeração 127, 0, 0, 1", "Fases 1 $ 2 $ 3 $ 4",
            "127 1", "10 0 1", "192 168 1",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup17_rejeita_esquema_entidade_e_host_misto(self):
        # Follow-up do produtor, só com sintético: esquema de
        # gestão/dados, pagamento, desenvolvimento, IA, mídia,
        # editor/terminal e rede/casa conectada restante,
        # entidade de seta diagonal/símbolo/fração/sobrescrito/
        # latina acentuada restante, "localhost" com pontuação
        # mista ou repetida espaçada, IPv4 privado com ponto
        # misto espaçado e MAC com separador misto, repetido ou
        # espaçado são a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "zoho:exemplo", "odoo:exemplo", "sap:exemplo",
            "workday:exemplo", "servicenow:exemplo", "databricks:exemplo",
            "tableau:exemplo", "looker:exemplo", "powerbi:exemplo",
            "metabase:exemplo", "superset:exemplo", "airflow:exemplo",
            "dbt:exemplo", "fivetran:exemplo", "airbyte:exemplo",
            "stripe:exemplo", "paypal:exemplo", "pix:exemplo",
            "nubank:exemplo", "wise:exemplo", "revolut:exemplo",
            "monzo:exemplo", "cashapp:exemplo", "venmo:exemplo",
            "zelle:exemplo", "alipay:exemplo", "github:exemplo",
            "codeberg:exemplo", "sourceforge:exemplo", "circleci:exemplo",
            "travisci:exemplo", "buildkite:exemplo", "teamcity:exemplo",
            "argocd:exemplo", "helm:exemplo", "terraform:exemplo",
            "pulumi:exemplo", "ansible:exemplo", "puppet:exemplo",
            "chef:exemplo", "chatgpt:exemplo", "claude:exemplo",
            "copilot:exemplo", "poe:exemplo", "qq:exemplo",
            "icq:exemplo", "hbomax:exemplo", "appletv:exemplo",
            "discoveryplus:exemplo", "espn:exemplo", "globoplay:exemplo",
            "intellij:exemplo", "rio:exemplo", "contour:exemplo",
            "foot:exemplo", "xterm:exemplo", "konsole:exemplo",
            "cmder:exemplo", "conemu:exemplo", "mintty:exemplo",
            "cygwin:exemplo", "chromecast:exemplo", "roku:exemplo",
            "sonos:exemplo", "alexa:exemplo", "echo:exemplo",
            "nest:exemplo", "ring:exemplo", "arlo:exemplo",
            "wyze:exemplo", "eufy:exemplo", "blink:exemplo",
            "reolink:exemplo", "hikvision:exemplo", "dahua:exemplo",
            "ubiquiti:exemplo", "unifi:exemplo", "mikrotik:exemplo",
            "cisco:exemplo", "juniper:exemplo", "aruba:exemplo",
            "fortinet:exemplo", "sophos:exemplo", "watchguard:exemplo",
            "sonicwall:exemplo", "checkpoint:exemplo", "paloalto:exemplo",
            "meraki:exemplo", "netgear:exemplo", "tplink:exemplo",
            "dlink:exemplo", "linksys:exemplo", "asus:exemplo",
            "wireless:exemplo", "wifi:exemplo", "ethernet:exemplo",
            "fiber:exemplo", "ont:exemplo", "onu:exemplo",
            "firestick:exemplo", "shield:exemplo", "homepod:exemplo",
            "googlehome:exemplo", "appletvplus:exemplo", "starplus:exemplo",
            "telecine:exemplo", "https&nearr;exemplo", "https&searr;exemplo",
            "https&swarr;exemplo", "https&nwarr;exemplo", "https&envelope;exemplo",
            "https&bigstar;exemplo", "https&sun;exemplo", "https&moon;exemplo",
            "https&cloud;exemplo", "https&umbrella;exemplo", "https&snowman;exemplo",
            "https&pencil;exemplo", "https&scissors;exemplo", "https&heart;exemplo",
            "https&frac12;exemplo", "https&frac14;exemplo", "https&frac34;exemplo",
            "https&sup1;exemplo", "https&sup2;exemplo", "https&sup3;exemplo",
            "https&agrave;exemplo", "https&eacute;exemplo", "https&ccedil;exemplo",
            "https&atilde;exemplo", "https&ouml;exemplo", "https&szlig;exemplo",
            "https&aelig;exemplo", "https&oslash;exemplo", "https&aring;exemplo",
            "https&eth;exemplo", "https&thorn;exemplo", "https&yuml;exemplo",
            "localhost - = 8080", "localhost ! . 8080", "localhost -= 8080",
            "localhost - =8080", "localhost.. 8080", "localhost-- 8080",
            "localhost - - 8080", "localhost . . 8080", "localhost : : 8080",
            "localhost,, 8080", "localhost , , 8080", "127 -. 0 -. 0 -. 1",
            "127 . - 0 . - 0 . - 1", "127 - . 0 - . 0 - . 1", "192 -. 168 -. 1 -. 1",
            "172 -. 16 -. 0 -. 1", "10 -. 0 -. 0 -. 1", "aa bb-cc dd-ee ff",
            "aa-bb cc-dd ee-ff", "aa--bb--cc--dd--ee--ff", "aa__bb__cc__dd__ee__ff",
            "aa - bb - cc - dd - ee - ff", "aa : bb : cc : dd : ee : ff", "aa_ bb_ cc_ dd_ ee_ ff",
            "aabb ccdd-eeff", "aabb--ccdd--eeff", "aa++bb++cc++dd++ee++ff",
            "aa  bb-cc  dd-ee  ff",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, ano espaçado, versão
        # inclusive com ponto misto, hora, ano, enumeração,
        # placar, soma, atribuição e pontuação de rótulo seguem
        # legítimos.
        for apelido in (
            "Zoho: Sul", "Wise: Sul", "Echo: Sul",
            "Chef: Sul", "Rio: Sul", "Claude: Sul",
            "Github: Sul", "Wifi: Sul", "Zoho Sul",
            "Switch Sul", "Nota &nearr; Sul", "Feed&nearr;Sul",
            "Nota &agrave; Sul", "Feed&agrave;Sul", "Nota &frac12; Sul",
            "Feed&frac12;Sul", "Nota &envelope; Sul", "Feed&envelope;Sul",
            "Localhost - - 2026", "Localhost . . 2026", "Localhost -= Sul",
            "Localhost - = Sul", "Localhost: : Sul", "Localhost,, Sul",
            "Localhost—2026", "Versão 10 -. 0 -. 0 -. 1", "Versão 10 . - 0 . - 0 . - 1",
            "Versão 10  0  0  1", "Versão 10.0.1.", "Fases 1 -. 2 -. 3 -. 4",
            "Placar 10-.1", "Soma 127 -. 1", "Fase aa bb-cc",
            "Fase aa--bb", "Fase aabb--ccdd", "Hora 12:30:45",
            "Hora 12 : 30 : 45", "10:20:30:40", "Localhost 2026",
            "Localhost: 2026", "Localhost 12", "Fases 1 2 3 4",
            "Placar 10-1", "Placar 10--1", "Soma 127 + 1",
            "Soma 127 $ 1", "Data=2026", "Projeto %40 Sul",
            "Nota &alpha; Sul", "Cursor&ensp;Sul", "Feed&alpha;Sul",
            "Feed!Sul", "Arquivo/Sul", "Git+SSH Sul",
            "Basecamp: Sul", "Airtable: Sul", "Meet: Sul",
            "Local: Sul", "Camera: Sul", "Enumeração 127, 0, 0, 1",
            "127 1", "10 0 1", "192 168 1",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup18_rejeita_esquema_entidade_e_host_misto(self):
        # Correção do revisor independente, só com sintético:
        # esquema de gestão/RH, pagamento, comércio,
        # produto/dados, observabilidade, IA, conteúdo e
        # correio restante, entidade de aspas, ligadura ou
        # letra latina acentuada restante, IPv4 privado/
        # loopback com ponto misto espaçado ou colado e MAC
        # com outra pontuação espaçada, mista ou repetida são
        # a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "netsuite:exemplo", "bamboohr:exemplo", "greenhouse:exemplo", "lever:exemplo",
            "ashby:exemplo", "rippling:exemplo", "gusto:exemplo", "deel:exemplo", "plaid:exemplo",
            "mercury:exemplo", "ramp:exemplo", "brex:exemplo", "n26:exemplo", "bunq:exemplo",
            "starling:exemplo", "qonto:exemplo", "sumup:exemplo", "square:exemplo",
            "lightspeed:exemplo", "toast:exemplo", "clover:exemplo", "shopify:exemplo",
            "woocommerce:exemplo", "magento:exemplo", "bigcommerce:exemplo", "wix:exemplo",
            "squarespace:exemplo", "webflow:exemplo", "framer:exemplo", "bubble:exemplo",
            "glide:exemplo", "softr:exemplo", "productboard:exemplo", "amplitude:exemplo",
            "mixpanel:exemplo", "heap:exemplo", "fullstory:exemplo", "hotjar:exemplo",
            "logrocket:exemplo", "sentry:exemplo", "datadog:exemplo", "newrelic:exemplo",
            "splunk:exemplo", "pagerduty:exemplo", "opsgenie:exemplo", "launchdarkly:exemplo",
            "optimizely:exemplo", "segment:exemplo", "rudderstack:exemplo", "hightouch:exemplo",
            "census:exemplo", "mode:exemplo", "sigma:exemplo", "preset:exemplo",
            "lightdash:exemplo", "redash:exemplo", "snowplow:exemplo", "posthog:exemplo",
            "pendo:exemplo", "appcues:exemplo", "affinity:exemplo", "clay:exemplo",
            "apollo:exemplo", "outreach:exemplo", "salesloft:exemplo", "gong:exemplo",
            "chorus:exemplo", "fireflies:exemplo", "otter:exemplo", "fathom:exemplo",
            "grain:exemplo", "loom:exemplo", "vidyard:exemplo", "wistia:exemplo", "mux:exemplo",
            "cloudinary:exemplo", "imgix:exemplo", "uploadcare:exemplo", "filestack:exemplo",
            "apify:exemplo", "modal:exemplo", "replicate:exemplo", "huggingface:exemplo",
            "openai:exemplo", "anthropic:exemplo", "cohere:exemplo", "mistral:exemplo",
            "groq:exemplo", "pinecone:exemplo", "weaviate:exemplo", "qdrant:exemplo",
            "chroma:exemplo", "milvus:exemplo", "langchain:exemplo", "wandb:exemplo",
            "mlflow:exemplo", "prefect:exemplo", "dagster:exemplo", "temporal:exemplo",
            "inngest:exemplo", "hasura:exemplo", "directus:exemplo", "strapi:exemplo",
            "sanity:exemplo", "contentful:exemplo", "storyblok:exemplo", "prismic:exemplo",
            "payload:exemplo", "keystone:exemplo", "workable:exemplo", "smartrecruiters:exemplo",
            "icims:exemplo", "taleo:exemplo", "successfactors:exemplo", "oraclecloud:exemplo",
            "dynamics:exemplo", "powerapps:exemplo", "sharepoint:exemplo", "outlook:exemplo",
            "gmail:exemplo", "yahoo:exemplo", "icloudmail:exemplo", "proton:exemplo",
            "tuta:exemplo", "freshworks:exemplo", "front:exemplo", "https&lsquo;exemplo",
            "https&rsquo;exemplo", "https&sbquo;exemplo", "https&ldquo;exemplo",
            "https&rdquo;exemplo", "https&bdquo;exemplo", "https&OElig;exemplo",
            "https&oelig;exemplo", "https&Scaron;exemplo", "https&scaron;exemplo",
            "https&fnof;exemplo", "https&Aacute;exemplo", "https&Acirc;exemplo",
            "https&Auml;exemplo", "https&Egrave;exemplo", "https&Ecirc;exemplo",
            "https&Euml;exemplo", "https&Igrave;exemplo", "https&Iacute;exemplo",
            "https&Icirc;exemplo", "https&Iuml;exemplo", "https&Ntilde;exemplo",
            "https&Ograve;exemplo", "https&Oacute;exemplo", "https&Ocirc;exemplo",
            "https&Otilde;exemplo", "https&Ugrave;exemplo", "https&Uacute;exemplo",
            "https&Ucirc;exemplo", "https&Uuml;exemplo", "https&Yacute;exemplo",
            "https&aacute;exemplo", "https&acirc;exemplo", "https&auml;exemplo",
            "https&ecirc;exemplo", "https&euml;exemplo", "https&igrave;exemplo",
            "https&iacute;exemplo", "https&icirc;exemplo", "https&iuml;exemplo",
            "https&ntilde;exemplo", "https&ograve;exemplo", "https&oacute;exemplo",
            "https&ocirc;exemplo", "https&otilde;exemplo", "https&ugrave;exemplo",
            "https&uacute;exemplo", "https&ucirc;exemplo", "https&uuml;exemplo",
            "https&yacute;exemplo", "127 ,. 0 ,. 0 ,. 1", "127 ., 0 ., 0 ., 1",
            "127 ;. 0 ;. 0 ;. 1", "127 :. 0 :. 0 :. 1", "127 _. 0 _. 0 _. 1", "127 /. 0 /. 0 /. 1",
            "127 |. 0 |. 0 |. 1", "127 +. 0 +. 0 +. 1", "127 =. 0 =. 0 =. 1", "127 ~. 0 ~. 0 ~. 1",
            "127 *. 0 *. 0 *. 1", "127 !. 0 !. 0 !. 1", "127 $. 0 $. 0 $. 1", "127 %. 0 %. 0 %. 1",
            "127 ^. 0 ^. 0 ^. 1", "127 &. 0 &. 0 &. 1", "192 ,. 168 ,. 1 ,. 1", "127-.0-.0-.1",
            "127.-0.-0.-1", "127;.0;.0;.1", "192-.168-.1-.1", "172-.16-.0-.1", "169-.254-.1-.1",
            "aa , bb , cc , dd , ee , ff", "aa ; bb ; cc ; dd ; ee ; ff",
            "aa | bb | cc | dd | ee | ff", "aa / bb / cc / dd / ee / ff",
            "aa ~ bb ~ cc ~ dd ~ ee ~ ff", "aa * bb * cc * dd * ee * ff",
            "aa + bb + cc + dd + ee + ff", "aa = bb = cc = dd = ee = ff",
            "aa . . bb . . cc . . dd . . ee . . ff", "aa - . bb - . cc - . dd - . ee - . ff",
            "aa , , bb , , cc , , dd , , ee , , ff", "aabb , ccdd , eeff",
            "aabb . . ccdd . . eeff",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão inclusive com
        # ponto misto e ponto final, hora inclusive espaçada,
        # ano espaçado, enumeração curta, placar, soma de duas
        # partes, atribuição, codificação espaçada dos dois
        # lados, espaço codificado virando rótulo com espaço e
        # pontuação de rótulo seguem legítimos.
        for apelido in (
            "Square: Sul", "Front: Sul", "Mode: Sul", "Heap: Sul", "Clay: Sul", "Lever: Sul",
            "Toast: Sul", "Bubble: Sul", "Sigma: Sul", "Census: Sul", "Segment: Sul",
            "Temporal: Sul", "Sanity: Sul", "Payload: Sul", "Outlook: Sul", "Gmail: Sul",
            "Shopify Sul", "Sentry Sul", "Nota &lsquo; Sul", "Feed&lsquo;Sul", "Nota &aacute; Sul",
            "Feed&aacute;Sul", "Nota &OElig; Sul", "Feed&OElig;Sul", "Versão 10 ,. 0 ,. 0 ,. 1",
            "Versão 10-.0-.0-.1", "Versão 10 -. 0 -. 0 -. 1", "Versão 10.0.1.",
            "Fases 1 ,. 2 ,. 3 ,. 4", "Placar 10-.1", "Placar 10-1", "Soma 127-.1", "Soma 127 + 1",
            "Hora 12 :. 30 :. 45", "Hora 12:30:45", "Hora 12 : 30 : 45", "Hora 12 , 30 , 45",
            "Fase aa , bb , cc", "Fase aabb , ccdd", "Fase aa bb-cc", "Localhost - - 2026",
            "Localhost . . 2026", "Localhost 2026", "Localhost: 2026", "Localhost 12",
            "Fases 1 2 3 4", "Data=2026", "Projeto %40 Sul", "Nota &alpha; Sul", "Cursor&ensp;Sul",
            "Feed&alpha;Sul", "Feed!Sul", "Arquivo/Sul", "Git+SSH Sul", "Enumeração 127, 0, 0, 1",
            "127 1", "10 0 1", "192 168 1", "Wise: Sul", "Echo: Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup19_rejeita_esquema_entidade_e_mac_misto(self):
        # Follow-up pós-PR #42, só com sintético: esquema de RH,
        # pagamento, comércio, observabilidade, IA, conteúdo,
        # correio, agendamento/formulário e construtor restante,
        # entidade de fração ou letra latina estendida restante
        # e MAC com pontuação mista colada entre espaços são a
        # mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "personio:exemplo", "factorial:exemplo", "hibob:exemplo", "lattice:exemplo",
            "cultureamp:exemplo", "bonusly:exemplo", "adyen:exemplo", "klarna:exemplo",
            "affirm:exemplo", "afterpay:exemplo", "dlocal:exemplo", "ebanx:exemplo",
            "pagseguro:exemplo", "mercadopago:exemplo", "picpay:exemplo", "prestashop:exemplo",
            "opencart:exemplo", "ecwid:exemplo", "gumroad:exemplo", "paddle:exemplo",
            "chargebee:exemplo", "recurly:exemplo", "honeycomb:exemplo", "dynatrace:exemplo",
            "appdynamics:exemplo", "instana:exemplo", "sumologic:exemplo", "rollbar:exemplo",
            "bugsnag:exemplo", "airbrake:exemplo", "raygun:exemplo", "grok:exemplo",
            "deepseek:exemplo", "qwen:exemplo", "midjourney:exemplo", "runway:exemplo",
            "elevenlabs:exemplo", "suno:exemplo", "wordpress:exemplo", "substack:exemplo",
            "medium:exemplo", "beehiiv:exemplo", "mailchimp:exemplo", "sendgrid:exemplo",
            "postmark:exemplo", "resend:exemplo", "thunderbird:exemplo", "emclient:exemplo",
            "hey:exemplo", "canarymail:exemplo", "calendly:exemplo", "doodle:exemplo",
            "typeform:exemplo", "surveymonkey:exemplo", "jotform:exemplo", "adalo:exemplo",
            "thunkable:exemplo", "flutterflow:exemplo", "draftbit:exemplo", "weweb:exemplo",
            "plasmic:exemplo", "builderio:exemplo", "locofy:exemplo", "https&frac18;exemplo",
            "https&frac38;exemplo", "https&frac58;exemplo", "https&frac78;exemplo", "https&Abreve;exemplo",
            "https&abreve;exemplo", "https&Amacr;exemplo", "https&amacr;exemplo", "https&Aogon;exemplo",
            "https&aogon;exemplo", "https&Cacute;exemplo", "https&cacute;exemplo", "https&Ccaron;exemplo",
            "https&ccaron;exemplo", "https&Cdot;exemplo", "https&cdot;exemplo", "https&Dcaron;exemplo",
            "https&dcaron;exemplo", "https&Dstrok;exemplo", "https&dstrok;exemplo", "https&Ecaron;exemplo",
            "https&ecaron;exemplo", "https&Edot;exemplo", "https&edot;exemplo", "https&Emacr;exemplo",
            "https&emacr;exemplo", "https&Eogon;exemplo", "https&eogon;exemplo", "https&Gbreve;exemplo",
            "https&gbreve;exemplo", "https&Gcedil;exemplo", "https&Gcirc;exemplo", "https&gcirc;exemplo",
            "https&Gdot;exemplo", "https&gdot;exemplo", "https&Hcirc;exemplo", "https&hcirc;exemplo",
            "https&Hstrok;exemplo", "https&hstrok;exemplo", "https&IJlig;exemplo", "https&ijlig;exemplo",
            "https&Idot;exemplo", "https&Itilde;exemplo", "https&itilde;exemplo", "https&Jcirc;exemplo",
            "https&jcirc;exemplo", "https&Kcedil;exemplo", "https&kcedil;exemplo", "https&Lacute;exemplo",
            "https&lacute;exemplo", "https&Lcaron;exemplo", "https&lcaron;exemplo", "https&Lcedil;exemplo",
            "https&lcedil;exemplo", "https&Lmidot;exemplo", "https&lmidot;exemplo", "https&Lstrok;exemplo",
            "https&lstrok;exemplo", "https&Nacute;exemplo", "https&nacute;exemplo", "https&Ncaron;exemplo",
            "https&ncaron;exemplo", "https&Ncedil;exemplo", "https&ncedil;exemplo", "https&Omacr;exemplo",
            "https&omacr;exemplo", "https&Odblac;exemplo", "https&odblac;exemplo", "https&Racute;exemplo",
            "https&racute;exemplo", "https&Rcaron;exemplo", "https&rcaron;exemplo", "https&Rcedil;exemplo",
            "https&rcedil;exemplo", "https&Sacute;exemplo", "https&sacute;exemplo", "https&Scirc;exemplo",
            "https&scirc;exemplo", "https&Scedil;exemplo", "https&scedil;exemplo", "https&Tcaron;exemplo",
            "https&tcaron;exemplo", "https&Tcedil;exemplo", "https&tcedil;exemplo", "https&Tstrok;exemplo",
            "https&tstrok;exemplo", "https&Ubreve;exemplo", "https&ubreve;exemplo", "https&Uring;exemplo",
            "https&uring;exemplo", "https&Utilde;exemplo", "https&utilde;exemplo", "https&Zacute;exemplo",
            "https&zacute;exemplo", "https&Zcaron;exemplo", "https&zcaron;exemplo", "https&Zdot;exemplo",
            "https&zdot;exemplo", "https&ENG;exemplo", "https&eng;exemplo", "aa ., bb ., cc ., dd ., ee ., ff",
            "aa ,. bb ,. cc ,. dd ,. ee ,. ff", "aa .,. bb .,. cc .,. dd .,. ee .,. ff", "aa -., bb -., cc -., dd -., ee -., ff", "aa ;. bb ;. cc ;. dd ;. ee ;. ff",
            "aa :. bb :. cc :. dd :. ee :. ff", "aa |. bb |. cc |. dd |. ee |. ff", "aa /. bb /. cc /. dd /. ee /. ff", "aabb ., ccdd ., eeff",
            "aabb ,. ccdd ,. eeff", "aabb .,. ccdd .,. eeff", "aabb -., ccdd -., eeff",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão inclusive com
        # ponto misto e ponto final, hora inclusive espaçada,
        # ano espaçado, enumeração curta, placar, soma de duas
        # partes, atribuição, codificação espaçada dos dois
        # lados, espaço codificado virando rótulo com espaço e
        # pontuação de rótulo seguem legítimos.
        for apelido in (
            "Personio: Sul", "Adyen: Sul", "Klarna: Sul", "Wordpress: Sul",
            "Substack: Sul", "Medium: Sul", "Hey: Sul", "Grok: Sul",
            "Runway: Sul", "Paddle: Sul", "Calendly: Sul", "Typeform: Sul",
            "Personio Sul", "Wordpress Sul", "Nota &frac18; Sul", "Feed&frac18;Sul",
            "Nota &Abreve; Sul", "Feed&Abreve;Sul", "Nota &IJlig; Sul", "Feed&IJlig;Sul",
            "Versão 10 ., 0 ., 0 ., 1", "Versão 10-.0-.0-.1", "Versão 10 -. 0 -. 0 -. 1", "Versão 10.0.1.",
            "Fases 1 ., 2 ., 3 ., 4", "Placar 10-.1", "Placar 10-1", "Soma 127-.1",
            "Soma 127 + 1", "Hora 12 ., 30 ., 45", "Hora 12:30:45", "Hora 12 : 30 : 45",
            "Fase aa ., bb ., cc", "Fase aabb ., ccdd", "Fase aa bb-cc", "Localhost - - 2026",
            "Localhost . . 2026", "Localhost 2026", "Localhost: 2026", "Localhost 12",
            "Fases 1 2 3 4", "Data=2026", "Projeto %40 Sul", "Nota &alpha; Sul",
            "Cursor&ensp;Sul", "Feed&alpha;Sul", "Feed!Sul", "Arquivo/Sul",
            "Git+SSH Sul", "Enumeração 127, 0, 0, 1", "127 1", "10 0 1",
            "192 168 1", "Square: Sul", "Front: Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup20_rejeita_esquema_e_entidade_restantes(self):
        # Correção do revisor no PR #43, só com sintético:
        # esquema de RH/contratação, conteúdo, atendimento,
        # agendamento/formulário e construtor interno restante
        # e entidade restante de fração ou letra latina
        # estendida são a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "remote:exemplo", "convertkit:exemplo", "livechat:exemplo", "savvycal:exemplo",
            "acuity:exemplo", "setmore:exemplo", "simplybook:exemplo", "googleforms:exemplo",
            "paperform:exemplo", "cognitoforms:exemplo", "appsheet:exemplo", "retool:exemplo",
            "appsmith:exemplo", "budibase:exemplo", "https&frac13;exemplo", "https&frac23;exemplo",
            "https&frac15;exemplo", "https&frac25;exemplo", "https&frac35;exemplo", "https&frac45;exemplo",
            "https&frac16;exemplo", "https&frac56;exemplo", "https&Imacr;exemplo", "https&imacr;exemplo",
            "https&Iogon;exemplo", "https&iogon;exemplo", "https&napos;exemplo", "https&Umacr;exemplo",
            "https&umacr;exemplo", "https&Udblac;exemplo", "https&udblac;exemplo", "https&Uogon;exemplo",
            "https&uogon;exemplo", "https&Ycirc;exemplo", "https&ycirc;exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão, hora, ano,
        # enumeração curta, placar, soma, atribuição,
        # codificação espaçada, espaço codificado e pontuação
        # de rótulo seguem legítimos.
        for apelido in (
            "Remote: Sul", "Convertkit: Sul", "Livechat: Sul", "Savvycal: Sul",
            "Retool: Sul", "Budibase: Sul", "Remote Sul", "Retool Sul",
            "Nota &frac13; Sul", "Feed&frac13;Sul", "Nota &Imacr; Sul", "Feed&Imacr;Sul",
            "Versão 10 ., 0 ., 0 ., 1", "Versão 10.0.1.", "Hora 12:30:45", "Hora 12 : 30 : 45",
            "Localhost - - 2026", "Localhost 2026", "Localhost: 2026", "Localhost 12",
            "Fases 1 2 3 4", "Fase aa ., bb ., cc", "Placar 10-1", "Soma 127 + 1",
            "Data=2026", "Projeto %40 Sul", "Nota &alpha; Sul", "Cursor&ensp;Sul",
            "Feed&alpha;Sul", "Feed!Sul", "Arquivo/Sul", "Git+SSH Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup21_rejeita_esquema_e_entidade_restantes(self):
        # Follow-up VTX-097, só com sintético: esquema de
        # RH/contratação, atendimento, agendamento/formulário,
        # evento e construtor interno restante e entidade
        # restante de letra matemática, espaço negativo, ligadura
        # ou forma geométrica são a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "jazzhr:exemplo", "breezy:exemplo", "recruitee:exemplo", "teamtailor:exemplo",
            "pinpoint:exemplo", "homerun:exemplo", "freshteam:exemplo", "keka:exemplo",
            "olark:exemplo", "smartsupp:exemplo", "jivochat:exemplo", "tidio:exemplo",
            "chatwoot:exemplo", "kayako:exemplo", "gorgias:exemplo", "gladly:exemplo",
            "kustomer:exemplo", "youcanbookme:exemplo", "appointlet:exemplo", "bookafy:exemplo",
            "picktime:exemplo", "koalendar:exemplo", "tidycal:exemplo", "zcal:exemplo",
            "fillout:exemplo", "formstack:exemplo", "wufoo:exemplo", "gravityforms:exemplo",
            "formidable:exemplo", "ninjaforms:exemplo", "microsoftforms:exemplo", "tooljet:exemplo",
            "lowcoder:exemplo", "jetadmin:exemplo", "forestadmin:exemplo", "internalio:exemplo",
            "oysterhr:exemplo", "papayaglobal:exemplo", "multiplierhr:exemplo", "velocityglobal:exemplo",
            "heydoc:exemplo", "zocdoc:exemplo", "doctolib:exemplo", "calendlyapp:exemplo",
            "oncehub:exemplo", "scheduleonce:exemplo", "bookwhen:exemplo", "eventbrite:exemplo",
            "meetup:exemplo", "luma:exemplo", "partiful:exemplo", "splash:exemplo",
            "hopin:exemplo", "airmeet:exemplo", "goldcast:exemplo", "https&Aopf;exemplo",
            "https&Bopf;exemplo", "https&Copf;exemplo", "https&Dopf;exemplo", "https&Eopf;exemplo",
            "https&Fopf;exemplo", "https&Gopf;exemplo", "https&Hopf;exemplo", "https&Iopf;exemplo",
            "https&Jopf;exemplo", "https&Kopf;exemplo", "https&Lopf;exemplo", "https&Mopf;exemplo",
            "https&Nopf;exemplo", "https&Oopf;exemplo", "https&Popf;exemplo", "https&Qopf;exemplo",
            "https&Ropf;exemplo", "https&Sopf;exemplo", "https&Topf;exemplo", "https&Uopf;exemplo",
            "https&Vopf;exemplo", "https&Wopf;exemplo", "https&Xopf;exemplo", "https&Yopf;exemplo",
            "https&Zopf;exemplo", "https&aopf;exemplo", "https&bopf;exemplo", "https&copf;exemplo",
            "https&dopf;exemplo", "https&eopf;exemplo", "https&fopf;exemplo", "https&gopf;exemplo",
            "https&hopf;exemplo", "https&iopf;exemplo", "https&jopf;exemplo", "https&kopf;exemplo",
            "https&lopf;exemplo", "https&mopf;exemplo", "https&nopf;exemplo", "https&oopf;exemplo",
            "https&popf;exemplo", "https&qopf;exemplo", "https&ropf;exemplo", "https&sopf;exemplo",
            "https&topf;exemplo", "https&uopf;exemplo", "https&vopf;exemplo", "https&wopf;exemplo",
            "https&xopf;exemplo", "https&yopf;exemplo", "https&zopf;exemplo", "https&Ascr;exemplo",
            "https&Bscr;exemplo", "https&Cscr;exemplo", "https&Dscr;exemplo", "https&Escr;exemplo",
            "https&Fscr;exemplo", "https&Gscr;exemplo", "https&Hscr;exemplo", "https&Iscr;exemplo",
            "https&Jscr;exemplo", "https&Kscr;exemplo", "https&Lscr;exemplo", "https&Mscr;exemplo",
            "https&Nscr;exemplo", "https&Oscr;exemplo", "https&Pscr;exemplo", "https&Qscr;exemplo",
            "https&Rscr;exemplo", "https&Sscr;exemplo", "https&Tscr;exemplo", "https&Uscr;exemplo",
            "https&Vscr;exemplo", "https&Wscr;exemplo", "https&Xscr;exemplo", "https&Yscr;exemplo",
            "https&Zscr;exemplo", "https&ascr;exemplo", "https&bscr;exemplo", "https&cscr;exemplo",
            "https&dscr;exemplo", "https&escr;exemplo", "https&fscr;exemplo", "https&gscr;exemplo",
            "https&hscr;exemplo", "https&iscr;exemplo", "https&jscr;exemplo", "https&kscr;exemplo",
            "https&lscr;exemplo", "https&mscr;exemplo", "https&nscr;exemplo", "https&oscr;exemplo",
            "https&pscr;exemplo", "https&qscr;exemplo", "https&rscr;exemplo", "https&sscr;exemplo",
            "https&tscr;exemplo", "https&uscr;exemplo", "https&vscr;exemplo", "https&wscr;exemplo",
            "https&xscr;exemplo", "https&yscr;exemplo", "https&zscr;exemplo", "https&Afr;exemplo",
            "https&Bfr;exemplo", "https&Cfr;exemplo", "https&Dfr;exemplo", "https&Efr;exemplo",
            "https&Ffr;exemplo", "https&Gfr;exemplo", "https&Hfr;exemplo", "https&Ifr;exemplo",
            "https&Jfr;exemplo", "https&Kfr;exemplo", "https&Lfr;exemplo", "https&Mfr;exemplo",
            "https&Nfr;exemplo", "https&Ofr;exemplo", "https&Pfr;exemplo", "https&Qfr;exemplo",
            "https&Rfr;exemplo", "https&Sfr;exemplo", "https&Tfr;exemplo", "https&Ufr;exemplo",
            "https&Vfr;exemplo", "https&Wfr;exemplo", "https&Xfr;exemplo", "https&Yfr;exemplo",
            "https&Zfr;exemplo", "https&afr;exemplo", "https&bfr;exemplo", "https&cfr;exemplo",
            "https&dfr;exemplo", "https&efr;exemplo", "https&ffr;exemplo", "https&gfr;exemplo",
            "https&hfr;exemplo", "https&ifr;exemplo", "https&jfr;exemplo", "https&kfr;exemplo",
            "https&lfr;exemplo", "https&mfr;exemplo", "https&nfr;exemplo", "https&ofr;exemplo",
            "https&pfr;exemplo", "https&qfr;exemplo", "https&rfr;exemplo", "https&sfr;exemplo",
            "https&tfr;exemplo", "https&ufr;exemplo", "https&vfr;exemplo", "https&wfr;exemplo",
            "https&xfr;exemplo", "https&yfr;exemplo", "https&zfr;exemplo", "https&NonBreakingSpace;exemplo",
            "https&NegativeVeryThinSpace;exemplo", "https&NegativeThinSpace;exemplo", "https&NegativeMediumSpace;exemplo", "https&NegativeThickSpace;exemplo",
            "https&fjlig;exemplo", "https&blacksquare;exemplo", "https&whitesquare;exemplo", "https&blacktriangle;exemplo",
            "https&whitetriangle;exemplo", "https&blackcircle;exemplo", "https&whitecircle;exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão, hora, ano,
        # enumeração curta, placar, soma, atribuição,
        # codificação espaçada, espaço codificado e pontuação
        # de rótulo seguem legítimos.
        for apelido in (
            "Jazzhr: Sul", "Tidio: Sul", "Youcanbookme: Sul", "Fillout: Sul",
            "Tooljet: Sul", "Eventbrite: Sul", "Jazzhr Sul", "Tooljet Sul",
            "Nota &Aopf; Sul", "Feed&Aopf;Sul", "Nota &Ascr; Sul", "Feed&Ascr;Sul",
            "Nota &blacksquare; Sul", "Feed&blacksquare;Sul", "Versão 10 ., 0 ., 0 ., 1", "Versão 10.0.1.",
            "Hora 12:30:45", "Hora 12 : 30 : 45", "Localhost - - 2026", "Localhost 2026",
            "Localhost: 2026", "Localhost 12", "Fases 1 2 3 4", "Fase aa ., bb ., cc",
            "Placar 10-1", "Soma 127 + 1", "Data=2026", "Projeto %40 Sul",
            "Nota &alpha; Sul", "Cursor&ensp;Sul", "Feed&alpha;Sul", "Feed!Sul",
            "Arquivo/Sul", "Git+SSH Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_followup22_rejeita_esquema_e_entidade_restantes(self):
        # Correção do revisor VTX-097, só com sintético: esquema
        # de recrutamento, avaliação, desenho, projeto, correio,
        # identidade e cofre restante e entidade restante de
        # ligadura, bloco, caixa, ângulo, letra
        # hebraica/matemática, número, telefone ou forma
        # geométrica são a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "bullhorn:exemplo", "jobvite:exemplo", "wellfound:exemplo", "crunchbase:exemplo",
            "producthunt:exemplo", "capterra:exemplo", "trustpilot:exemplo", "glassdoor:exemplo",
            "indeed:exemplo", "ziprecruiter:exemplo", "monster:exemplo", "careerbuilder:exemplo",
            "simplyhired:exemplo", "dice:exemplo", "flexjobs:exemplo", "huntr:exemplo",
            "teal:exemplo", "simplify:exemplo", "jobscan:exemplo", "kickresume:exemplo",
            "novoresume:exemplo", "figjam:exemplo", "mural:exemplo", "excalidraw:exemplo",
            "tldraw:exemplo", "whimsical:exemplo", "lucidchart:exemplo", "drawio:exemplo",
            "creately:exemplo", "gliffy:exemplo", "smartdraw:exemplo", "cacoo:exemplo",
            "shortcut:exemplo", "clubhouse:exemplo", "pivotal:exemplo", "redmine:exemplo",
            "bugzilla:exemplo", "mantis:exemplo", "youtrack:exemplo", "polymail:exemplo",
            "activecampaign:exemplo", "drip:exemplo", "klaviyo:exemplo", "mailgun:exemplo",
            "sparkpost:exemplo", "mandrill:exemplo", "customerio:exemplo", "iterable:exemplo",
            "braze:exemplo", "onesignal:exemplo", "pusher:exemplo", "ably:exemplo",
            "pubnub:exemplo", "clerk:exemplo", "auth0:exemplo", "okta:exemplo",
            "onelogin:exemplo", "pingidentity:exemplo", "jumpcloud:exemplo", "duo:exemplo",
            "lastpass:exemplo", "bitwarden:exemplo", "dashlane:exemplo", "keeper:exemplo",
            "nordpass:exemplo", "protonpass:exemplo", "enpass:exemplo", "https&ffilig;exemplo",
            "https&ffllig;exemplo", "https&filig;exemplo", "https&fllig;exemplo", "https&blacklozenge;exemplo",
            "https&blk12;exemplo", "https&blk14;exemplo", "https&blk34;exemplo", "https&block;exemplo",
            "https&boxH;exemplo", "https&boxV;exemplo", "https&angle;exemplo", "https&angrt;exemplo",
            "https&aleph;exemplo", "https&beth;exemplo", "https&gimel;exemplo", "https&daleth;exemplo",
            "https&wp;exemplo", "https&ell;exemplo", "https&hbar;exemplo", "https&planckh;exemplo",
            "https&numero;exemplo", "https&telrec;exemplo", "https&blank;exemplo", "https&squ;exemplo",
            "https&squf;exemplo", "https&triangledown;exemplo", "https&lozf;exemplo", "https&marker;exemplo",
            "https&target;exemplo", "https&Diamond;exemplo", "https&diamsuit;exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão, hora, ano,
        # enumeração curta, placar, soma, atribuição,
        # codificação espaçada, espaço codificado e pontuação
        # de rótulo seguem legítimos.
        for apelido in (
            "Bullhorn: Sul", "Figjam: Sul", "Shortcut: Sul", "Klaviyo: Sul",
            "Auth0: Sul", "Bitwarden: Sul", "Bullhorn Sul", "Auth0 Sul",
            "Nota &ffilig; Sul", "Feed&ffilig;Sul", "Nota &angle; Sul", "Feed&angle;Sul",
            "Nota &blacklozenge; Sul", "Feed&blacklozenge;Sul", "Versão 10 ., 0 ., 0 ., 1", "Versão 10.0.1.",
            "Hora 12:30:45", "Hora 12 : 30 : 45", "Localhost - - 2026", "Localhost 2026",
            "Localhost: 2026", "Localhost 12", "Fases 1 2 3 4", "Fase aa ., bb ., cc",
            "Placar 10-1", "Soma 127 + 1", "Data=2026", "Projeto %40 Sul",
            "Nota &alpha; Sul", "Cursor&ensp;Sul", "Feed&alpha;Sul", "Feed!Sul",
            "Arquivo/Sul", "Git+SSH Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_followup23_rejeita_esquema_e_entidade_restantes(self):
        # Follow-up VTX-097, só com sintético: esquema de
        # identidade, cofre, desenho, recrutamento, correio,
        # projeto e CRM restante e entidade restante cirílica,
        # matemática, de caixa, triângulo, circulada ou cópia
        # são a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "keycloak:exemplo", "authentik:exemplo", "authelia:exemplo", "zitadel:exemplo",
            "fusionauth:exemplo", "supertokens:exemplo", "stytch:exemplo", "workos:exemplo",
            "frontegg:exemplo", "cognito:exemplo", "forgerock:exemplo", "pingone:exemplo",
            "wso2:exemplo", "gluu:exemplo", "kanidm:exemplo", "logto:exemplo",
            "descope:exemplo", "hanko:exemplo", "ory:exemplo", "roboform:exemplo",
            "passbolt:exemplo", "vaultwarden:exemplo", "1password:exemplo", "sketch:exemplo",
            "invision:exemplo", "zeplin:exemplo", "abstract:exemplo", "marvel:exemplo",
            "axure:exemplo", "balsamiq:exemplo", "uizard:exemplo", "visily:exemplo",
            "avature:exemplo", "phenom:exemplo", "eightfold:exemplo", "beamery:exemplo",
            "loxo:exemplo", "manatal:exemplo", "hireez:exemplo", "seekout:exemplo",
            "brevo:exemplo", "mailjet:exemplo", "elasticemail:exemplo", "smtp2go:exemplo",
            "sendinblue:exemplo", "mailersend:exemplo", "mailtrap:exemplo", "sendpulse:exemplo",
            "moosend:exemplo", "omnisend:exemplo", "getresponse:exemplo", "aweber:exemplo",
            "campaignmonitor:exemplo", "emarsys:exemplo", "sailthru:exemplo", "proofhub:exemplo",
            "paymo:exemplo", "azendoo:exemplo", "ntask:exemplo", "teamworkdesk:exemplo",
            "freshsales:exemplo", "copper:exemplo", "insightly:exemplo", "nimble:exemplo",
            "salesflare:exemplo", "https&Acy;exemplo", "https&acy;exemplo", "https&Bcy;exemplo",
            "https&bcy;exemplo", "https&angst;exemplo", "https&approx;exemplo", "https&Assign;exemplo",
            "https&Backslash;exemplo", "https&Barwed;exemplo", "https&because;exemplo", "https&between;exemplo",
            "https&bigcap;exemplo", "https&bigcup;exemplo", "https&bigoplus;exemplo", "https&bigotimes;exemplo",
            "https&blacktriangledown;exemplo", "https&blacktriangleleft;exemplo", "https&blacktriangleright;exemplo", "https&bot;exemplo",
            "https&bowtie;exemplo", "https&boxDL;exemplo", "https&boxDR;exemplo", "https&boxUL;exemplo",
            "https&boxUR;exemplo", "https&caret;exemplo", "https&caron;exemplo", "https&Cedilla;exemplo",
            "https&circledR;exemplo", "https&circledS;exemplo", "https&copysr;exemplo", "https&coprod;exemplo",
            "https&ContourIntegral;exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão, hora, ano,
        # enumeração curta, placar, soma, atribuição,
        # codificação espaçada, espaço codificado e pontuação
        # de rótulo seguem legítimos.
        for apelido in (
            "Keycloak: Sul", "Sketch: Sul", "Brevo: Sul", "Proofhub: Sul",
            "1Password: Sul", "Authentik: Sul", "Keycloak Sul", "Sketch Sul",
            "Nota &Acy; Sul", "Feed&Acy;Sul", "Nota &bigcap; Sul", "Feed&bigcap;Sul",
            "Nota &boxDL; Sul", "Feed&boxDL;Sul", "Versão 10 ., 0 ., 0 ., 1", "Versão 10.0.1.",
            "Hora 12:30:45", "Hora 12 : 30 : 45", "Localhost - - 2026", "Localhost 2026",
            "Localhost: 2026", "Localhost 12", "Fases 1 2 3 4", "Fase aa ., bb ., cc",
            "Placar 10-1", "Soma 127 + 1", "Data=2026", "Projeto %40 Sul",
            "Nota &alpha; Sul", "Cursor&ensp;Sul", "Feed&alpha;Sul", "Feed!Sul",
            "Arquivo/Sul", "Git+SSH Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup24_rejeita_esquema_e_entidade_restantes(self):
        # Revisão VTX-097, só com sintético: esquema de
        # identidade, recrutamento/HR e correio/CRM restante e
        # entidade restante cirílica, matemática, diacrítica ou
        # de seta são a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "kinde:exemplo", "magic:exemplo", "privy:exemplo", "dynamic:exemplo",
            "lucia:exemplo", "betterauth:exemplo", "nextauth:exemplo", "authjs:exemplo",
            "scalekit:exemplo", "propelauth:exemplo", "oyster:exemplo", "papaya:exemplo",
            "safeguardglobal:exemplo", "multiplier:exemplo", "innovay:exemplo", "hireology:exemplo",
            "pinpointhq:exemplo", "breezyhr:exemplo", "applicantpro:exemplo", "clearcompany:exemplo",
            "hiringthing:exemplo", "mightyrecruiter:exemplo", "recruiterbox:exemplo", "hiretual:exemplo",
            "hireflow:exemplo", "fetcher:exemplo", "sugarcrm:exemplo", "vtiger:exemplo",
            "bitrix24:exemplo", "streak:exemplo", "nutshell:exemplo", "capsule:exemplo",
            "lessannoyingcrm:exemplo", "constantcontact:exemplo", "icontact:exemplo", "verticalresponse:exemplo",
            "benchmarkemail:exemplo", "mailerlite:exemplo", "sendfox:exemplo", "flodesk:exemplo",
            "convertflow:exemplo", "optinmonster:exemplo", "leadpages:exemplo", "unbounce:exemplo",
            "instapage:exemplo", "clickfunnels:exemplo", "https&Dashv;exemplo", "https&dashv;exemplo",
            "https&dbkarow;exemplo", "https&dblac;exemplo", "https&Dcy;exemplo", "https&dcy;exemplo",
            "https&DD;exemplo", "https&dd;exemplo", "https&ddagger;exemplo", "https&ddarr;exemplo",
            "https&DDotrahd;exemplo", "https&ddotseq;exemplo", "https&Del;exemplo", "https&demptyv;exemplo",
            "https&dfisht;exemplo", "https&dHar;exemplo", "https&dharl;exemplo", "https&dharr;exemplo",
            "https&DiacriticalAcute;exemplo", "https&DiacriticalDot;exemplo", "https&DiacriticalDoubleAcute;exemplo", "https&DiacriticalGrave;exemplo",
            "https&DiacriticalTilde;exemplo", "https&diam;exemplo", "https&DifferentialD;exemplo", "https&digamma;exemplo",
            "https&disin;exemplo", "https&div;exemplo", "https&divideontimes;exemplo", "https&divonx;exemplo",
            "https&DJcy;exemplo", "https&djcy;exemplo", "https&dlcorn;exemplo", "https&dlcrop;exemplo",
            "https&DotDot;exemplo", "https&doteq;exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão, hora, ano,
        # enumeração curta, placar, soma, atribuição,
        # codificação espaçada, espaço codificado e pontuação
        # de rótulo seguem legítimos.
        for apelido in (
            "Kinde: Sul", "Magic: Sul", "Privy: Sul", "Dynamic: Sul",
            "Oyster: Sul", "Papaya: Sul", "Sugarcrm: Sul", "Capsule: Sul",
            "Kinde Sul", "Magic Sul", "Nota &Dcy; Sul", "Feed&Dcy;Sul",
            "Nota &Dashv; Sul", "Feed&Dashv;Sul", "Nota &DiacriticalAcute; Sul", "Feed&DiacriticalAcute;Sul",
            "Versão 10 ., 0 ., 0 ., 1", "Versão 10.0.1.", "Hora 12:30:45", "Hora 12 : 30 : 45",
            "Localhost - - 2026", "Localhost 2026", "Localhost: 2026", "Localhost 12",
            "Fases 1 2 3 4", "Fase aa ., bb ., cc", "Placar 10-1", "Soma 127 + 1",
            "Data=2026", "Projeto %40 Sul", "Nota &alpha; Sul", "Cursor&ensp;Sul",
            "Feed&alpha;Sul", "Feed!Sul", "Arquivo/Sul", "Git+SSH Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup25_rejeita_esquema_e_entidade_restantes(self):
        # Produtor VTX-097, só com sintético: esquema de
        # analítica/feature-flag, RH, financeiro/ERP, formulário
        # e pagamento restante e entidade restante cirílica,
        # matemática ou de relação são a mesma URL/contato
        # ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "clarity:exemplo", "matomo:exemplo", "plausible:exemplo", "statsig:exemplo",
            "splitio:exemplo", "vwo:exemplo", "abtasty:exemplo", "convert:exemplo",
            "kameleoon:exemplo", "growthbook:exemplo", "flagsmith:exemplo", "unleash:exemplo",
            "configcat:exemplo", "devcycle:exemplo", "eppo:exemplo", "gainsight:exemplo",
            "userpilot:exemplo", "justworks:exemplo", "zenefits:exemplo", "namely:exemplo",
            "sesamehr:exemplo", "kenjo:exemplo", "kiwihr:exemplo", "sagehr:exemplo",
            "xero:exemplo", "quickbooks:exemplo", "freshbooks:exemplo", "waveapps:exemplo",
            "erpnext:exemplo", "sage:exemplo", "intacct:exemplo", "billdotcom:exemplo",
            "relay:exemplo", "novo:exemplo", "bluevine:exemplo", "qualtrics:exemplo",
            "xendit:exemplo", "razorpay:exemplo", "lemonway:exemplo", "checkout:exemplo",
            "stone:exemplo", "cielo:exemplo", "rede:exemplo", "getnet:exemplo",
            "safrapay:exemplo", "vindi:exemplo", "iugu:exemplo", "asaas:exemplo",
            "celcoin:exemplo", "fitbank:exemplo", "https&Ecy;exemplo", "https&ecy;exemplo",
            "https&EE;exemplo", "https&ee;exemplo", "https&egr;exemplo", "https&ebreve;exemplo",
            "https&edotseq;exemplo", "https&efDot;exemplo", "https&eg;exemplo", "https&egv;exemplo",
            "https&egs;exemplo", "https&egsdot;exemplo", "https&elinters;exemplo", "https&els;exemplo",
            "https&elsdot;exemplo", "https&emptyv;exemplo", "https&epar;exemplo", "https&eparsl;exemplo",
            "https&eplus;exemplo", "https&epsiv;exemplo", "https&eqcirc;exemplo", "https&eqcolon;exemplo",
            "https&eqsim;exemplo", "https&eqslantgtr;exemplo", "https&eqslantless;exemplo", "https&erarr;exemplo",
            "https&erDot;exemplo", "https&esdot;exemplo", "https&esim;exemplo", "https&esime;exemplo",
            "https&esiml;exemplo", "https&etha;exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão, hora, ano,
        # enumeração curta, placar, soma, atribuição,
        # codificação espaçada, espaço codificado e pontuação
        # de rótulo seguem legítimos.
        for apelido in (
            "Clarity: Sul", "Matomo: Sul", "Justworks: Sul", "Xero: Sul",
            "Stone: Sul", "Qualtrics: Sul", "Novo: Sul", "Relay: Sul",
            "Clarity Sul", "Xero Sul", "Nota &Ecy; Sul", "Feed&Ecy;Sul",
            "Nota &EE; Sul", "Feed&EE;Sul", "Nota &eqsim; Sul", "Feed&eqsim;Sul",
            "Versão 10 ., 0 ., 0 ., 1", "Versão 10.0.1.", "Hora 12:30:45", "Hora 12 : 30 : 45",
            "Localhost - - 2026", "Localhost 2026", "Localhost: 2026", "Localhost 12",
            "Fases 1 2 3 4", "Fase aa ., bb ., cc", "Placar 10-1", "Soma 127 + 1",
            "Data=2026", "Projeto %40 Sul", "Nota &alpha; Sul", "Cursor&ensp;Sul",
            "Feed&alpha;Sul", "Feed!Sul", "Arquivo/Sul", "Git+SSH Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_followup26_rejeita_esquema_e_entidade_restantes(self):
        # Revisor VTX-097, só com sintético: esquema de
        # atendimento/telefonia/mensagem, suporte/produto,
        # assinatura, RH/folha e ERP restante e entidade
        # restante cirílica, de forma, matemática ou de
        # relação são a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "liveperson:exemplo", "genesys:exemplo", "five9:exemplo", "talkdesk:exemplo",
            "nextiva:exemplo", "sinch:exemplo", "infobip:exemplo", "kaleyra:exemplo",
            "gupshup:exemplo", "openphone:exemplo", "justcall:exemplo", "cloudtalk:exemplo",
            "sakari:exemplo", "textmagic:exemplo", "eztexting:exemplo", "simpletexting:exemplo",
            "groove:exemplo", "liveagent:exemplo", "reamaze:exemplo", "userlike:exemplo",
            "helpshift:exemplo", "uservoice:exemplo", "canny:exemplo", "prodpad:exemplo",
            "airfocus:exemplo", "forethought:exemplo", "docusign:exemplo", "hellosign:exemplo",
            "pandadoc:exemplo", "signnow:exemplo", "adobesign:exemplo", "dropboxsign:exemplo",
            "ironclad:exemplo", "contractbook:exemplo", "adp:exemplo", "ukg:exemplo",
            "paychex:exemplo", "paylocity:exemplo", "ceridian:exemplo", "dayforce:exemplo",
            "dynamics365:exemplo", "dolibarr:exemplo", "tryton:exemplo", "acumatica:exemplo",
            "epicor:exemplo", "https&Fcy;exemplo", "https&FilledSmallSquare;exemplo", "https&FilledVerySmallSquare;exemplo",
            "https&Fouriertrf;exemplo", "https&fallingdotseq;exemplo", "https&fcy;exemplo", "https&fflig;exemplo",
            "https&fltns;exemplo", "https&fork;exemplo", "https&forkv;exemplo", "https&fpartint;exemplo",
            "https&frown;exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão, hora, ano,
        # enumeração curta, placar, soma, atribuição,
        # codificação espaçada, espaço codificado e pontuação
        # de rótulo seguem legítimos.
        for apelido in (
            "Liveperson: Sul", "Genesys: Sul", "Talkdesk: Sul", "Sinch: Sul",
            "Docusign: Sul", "Paychex: Sul", "Dynamics365: Sul", "Groove: Sul",
            "Liveperson Sul", "Docusign Sul", "Nota &Fcy; Sul", "Feed&Fcy;Sul",
            "Nota &frown; Sul", "Feed&frown;Sul", "Nota &fork; Sul", "Feed&fork;Sul",
            "Versão 10 ., 0 ., 0 ., 1", "Versão 10.0.1.", "Hora 12:30:45", "Hora 12 : 30 : 45",
            "Localhost - - 2026", "Localhost 2026", "Localhost: 2026", "Localhost 12",
            "Fases 1 2 3 4", "Fase aa ., bb ., cc", "Placar 10-1", "Soma 127 + 1",
            "Data=2026", "Projeto %40 Sul", "Nota &alpha; Sul", "Cursor&ensp;Sul",
            "Feed&alpha;Sul", "Feed!Sul", "Arquivo/Sul", "Git+SSH Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_followup27_rejeita_esquema_e_entidade_restantes(self):
        # Revisor VTX-097 (redespacho), só com sintético: esquema
        # de CMS headless e agendamento/produtividade restante e
        # entidade restante cirílica, grega, matemática ou de
        # relação são a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "hygraph:exemplo", "datocms:exemplo", "buttercms:exemplo", "cal:exemplo",
            "acuityscheduling:exemplo", "chilipiper:exemplo", "reclaim:exemplo", "motion:exemplo",
            "sunsama:exemplo", "akiflow:exemplo", "https&Gcy;exemplo", "https&gcy;exemplo",
            "https&gEl;exemplo", "https&gel;exemplo", "https&ges;exemplo", "https&gtcc;exemplo",
            "https&gtcir;exemplo", "https&gtdot;exemplo", "https&gtquest;exemplo", "https&gtrarr;exemplo",
            "https&gtrdot;exemplo", "https&gtreqless;exemplo", "https&gtrless;exemplo", "https&gtrsim;exemplo",
            "https&gvnE;exemplo", "https&harrw;exemplo", "https&hercon;exemplo", "https&hslash;exemplo",
            "https&hybull;exemplo", "https&Gammad;exemplo", "https&gammad;exemplo", "https&gap;exemplo",
            "https&gescc;exemplo", "https&gesdot;exemplo", "https&gesdoto;exemplo", "https&gesdotol;exemplo",
            "https&gesl;exemplo", "https&gesles;exemplo", "https&gjcy;exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão, hora, ano,
        # enumeração curta, placar, soma, atribuição,
        # codificação espaçada, espaço codificado e pontuação
        # de rótulo seguem legítimos.
        for apelido in (
            "Hygraph: Sul", "Datocms: Sul", "Cal: Sul", "Motion: Sul",
            "Reclaim: Sul", "Sunsama: Sul", "Akiflow: Sul", "Buttercms: Sul",
            "Hygraph Sul", "Motion Sul", "Nota &Gcy; Sul", "Feed&Gcy;Sul",
            "Nota &gtrsim; Sul", "Feed&gtrsim;Sul", "Nota &harrw; Sul", "Feed&harrw;Sul",
            "Versão 10 ., 0 ., 0 ., 1", "Versão 10.0.1.", "Hora 12:30:45", "Hora 12 : 30 : 45",
            "Localhost - - 2026", "Localhost 2026", "Localhost: 2026", "Localhost 12",
            "Fases 1 2 3 4", "Fase aa ., bb ., cc", "Placar 10-1", "Soma 127 + 1",
            "Data=2026", "Projeto %40 Sul", "Nota &alpha; Sul", "Cursor&ensp;Sul",
            "Feed&alpha;Sul", "Feed!Sul", "Arquivo/Sul", "Git+SSH Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_followup28_rejeita_esquema_e_entidade_restantes(self):
        # Produtor VTX-097 (watchdog 13:50), só com sintético:
        # esquema de CMS/construtor, agendamento, bem-estar e
        # serviços locais restante e entidade restante cirílica,
        # diacrítica, matemática ou de relação são a mesma
        # URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "builder:exemplo", "tina:exemplo", "when2meet:exemplo", "fresha:exemplo",
            "vagaro:exemplo", "mindbody:exemplo", "zenoti:exemplo", "houzz:exemplo",
            "thumbtack:exemplo", "angi:exemplo", "booksy:exemplo", "treatwell:exemplo",
            "https&HARDcy;exemplo", "https&Hacek;exemplo", "https&HilbertSpace;exemplo",
            "https&HorizontalLine;exemplo", "https&HumpDownHump;exemplo", "https&HumpEqual;exemplo",
            "https&half;exemplo", "https&hamilt;exemplo", "https&hardcy;exemplo",
            "https&harrcir;exemplo", "https&hksearow;exemplo", "https&hkswarow;exemplo",
            "https&hoarr;exemplo", "https&homtht;exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão, hora, ano,
        # enumeração curta, placar, soma, atribuição,
        # codificação espaçada, espaço codificado e pontuação
        # de rótulo seguem legítimos.
        for apelido in (
            "Builder: Sul", "Tina: Sul", "Fresha: Sul", "Houzz: Sul",
            "Booksy: Sul", "Treatwell: Sul", "Builder Sul", "Fresha Sul",
            "Nota &HARDcy; Sul", "Feed&HARDcy;Sul", "Nota &half; Sul", "Feed&half;Sul",
            "Nota &homtht; Sul", "Feed&homtht;Sul",
            "Versão 10 ., 0 ., 0 ., 1", "Versão 10.0.1.", "Hora 12:30:45", "Hora 12 : 30 : 45",
            "Localhost - - 2026", "Localhost 2026", "Localhost: 2026", "Localhost 12",
            "Fases 1 2 3 4", "Fase aa ., bb ., cc", "Placar 10-1", "Soma 127 + 1",
            "Data=2026", "Projeto %40 Sul", "Nota &alpha; Sul", "Cursor&ensp;Sul",
            "Feed&alpha;Sul", "Feed!Sul", "Arquivo/Sul", "Git+SSH Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_followup29_rejeita_esquema_e_entidade_restantes(self):
        # Revisor corretor VTX-097 (watchdog 13:50), só com
        # sintético: esquema de construtor, bem-estar e
        # serviços locais restante e entidade restante
        # cirílica, matemática ou de relação são a mesma
        # URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "duda:exemplo", "glofox:exemplo", "classpass:exemplo", "wellhub:exemplo",
            "gympass:exemplo", "taskrabbit:exemplo", "bark:exemplo", "checkatrade:exemplo",
            "phorest:exemplo", "squareup:exemplo",
            "https&Icy;exemplo", "https&idcy;exemplo", "https&iecy;exemplo",
            "https&imath;exemplo", "https&inodot;exemplo", "https&iprod;exemplo",
            "https&isindot;exemplo", "https&isins;exemplo", "https&isinsv;exemplo",
            "https&iukcy;exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão, hora, ano,
        # enumeração curta, placar, soma, atribuição,
        # codificação espaçada, espaço codificado e pontuação
        # de rótulo seguem legítimos.
        for apelido in (
            "Duda: Sul", "Glofox: Sul", "Taskrabbit: Sul", "Phorest: Sul",
            "Duda Sul", "Bark Sul",
            "Nota &Icy; Sul", "Feed&Icy;Sul", "Nota &imath; Sul", "Feed&imath;Sul",
            "Versão 10.0.1.", "Hora 12:30:45", "Localhost 2026", "Localhost: 2026",
            "Fases 1 2 3 4", "Placar 10-1", "Soma 127 + 1", "Data=2026",
            "Projeto %40 Sul", "Cursor&ensp;Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

    def test_followup30_rejeita_esquema_e_entidade_restantes(self):
        # Produtor VTX-097 (watchdog 14:20), só com sintético:
        # esquema de agendamento, bem-estar/saúde e restaurante
        # restante e entidade restante cirílica ou matemática
        # são a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "schedulicity:exemplo", "vcita:exemplo", "timely:exemplo", "appointy:exemplo",
            "supersaas:exemplo", "strava:exemplo", "peloton:exemplo", "headspace:exemplo",
            "calm:exemplo", "betterhelp:exemplo", "opentable:exemplo", "resy:exemplo",
            "https&Jcy;exemplo", "https&Jsercy;exemplo", "https&Jukcy;exemplo",
            "https&jcy;exemplo", "https&jmath;exemplo", "https&jsercy;exemplo",
            "https&jukcy;exemplo", "https&kappav;exemplo", "https&kgreen;exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão, hora, ano,
        # enumeração curta, placar, soma, atribuição,
        # codificação espaçada e espaço codificado seguem
        # legítimos.
        for apelido in (
            "Schedulicity: Sul", "Timely: Sul", "Strava: Sul", "Calm: Sul",
            "Opentable: Sul", "Resy: Sul", "Strava Sul", "Calm Sul",
            "Nota &Jcy; Sul", "Feed&Jcy;Sul", "Nota &jmath; Sul", "Feed&jmath;Sul",
            "Versão 10.0.1.", "Hora 12:30:45", "Localhost 2026", "Localhost: 2026",
            "Fases 1 2 3 4", "Placar 10-1", "Soma 127 + 1", "Data=2026",
            "Projeto %40 Sul", "Cursor&ensp;Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup31_rejeita_esquema_e_entidade_restantes(self):
        # Revisor VTX-097 (watchdog 14:20), só com sintético:
        # esquema de restaurante e bem-estar/saúde restante e
        # entidade restante cirílica, matemática ou de relação
        # são a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "sevenrooms:exemplo", "tock:exemplo", "yelp:exemplo", "zomato:exemplo",
            "noom:exemplo", "myfitnesspal:exemplo", "fitbit:exemplo", "garmin:exemplo",
            "whoop:exemplo", "oura:exemplo", "zwift:exemplo", "runkeeper:exemplo",
            "https&Lcy;exemplo", "https&langd;exemplo", "https&lap;exemplo",
            "https&larrb;exemplo", "https&late;exemplo", "https&lcy;exemplo",
            "https&leg;exemplo", "https&leq;exemplo", "https&ljcy;exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão, hora, ano,
        # enumeração curta, placar, soma, atribuição,
        # codificação espaçada e espaço codificado seguem
        # legítimos.
        for apelido in (
            "Sevenrooms: Sul", "Yelp: Sul", "Noom: Sul", "Fitbit: Sul",
            "Oura: Sul", "Zwift: Sul", "Noom Sul", "Yelp Sul",
            "Nota &Lcy; Sul", "Feed&Lcy;Sul", "Nota &leq; Sul", "Feed&leq;Sul",
            "Versão 10.0.1.", "Hora 12:30:45", "Localhost 2026", "Localhost: 2026",
            "Fases 1 2 3 4", "Placar 10-1", "Soma 127 + 1", "Data=2026",
            "Projeto %40 Sul", "Cursor&ensp;Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup32_rejeita_esquema_e_entidade_restantes(self):
        # Produtor VTX-097 (watchdog 14:20), só com sintético:
        # esquema de viagem/hospedagem e entrega restante e
        # entidade restante cirílica, matemática ou de relação
        # são a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "tripadvisor:exemplo", "booking:exemplo", "expedia:exemplo", "airbnb:exemplo",
            "vrbo:exemplo", "skyscanner:exemplo", "doordash:exemplo", "grubhub:exemplo",
            "deliveroo:exemplo", "ifood:exemplo", "rappi:exemplo", "hostelworld:exemplo",
            "https&Mcy;exemplo", "https&Map;exemplo", "https&mcomma;exemplo",
            "https&maltese;exemplo", "https&mcy;exemplo", "https&midcir;exemplo",
            "https&minusb;exemplo", "https&minusd;exemplo", "https&mnplus;exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão, hora, ano,
        # enumeração curta, placar, soma, atribuição,
        # codificação espaçada e espaço codificado seguem
        # legítimos.
        for apelido in (
            "Tripadvisor: Sul", "Booking: Sul", "Airbnb: Sul", "Ifood: Sul",
            "Vrbo: Sul", "Rappi: Sul", "Airbnb Sul", "Ifood Sul",
            "Nota &Mcy; Sul", "Feed&Mcy;Sul", "Nota &Map; Sul", "Feed&Map;Sul",
            "Versão 10.0.1.", "Hora 12:30:45", "Localhost 2026", "Localhost: 2026",
            "Fases 1 2 3 4", "Placar 10-1", "Soma 127 + 1", "Data=2026",
            "Projeto %40 Sul", "Cursor&ensp;Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()


    def test_followup33_rejeita_esquema_e_entidade_restantes(self):
        # Revisor VTX-097 (watchdog 14:20), só com sintético:
        # esquema de viagem, entrega, transporte e marketplace
        # restante e entidade restante cirílica, matemática ou
        # de relação são a mesma URL/contato ofuscado.
        original = self.manifesto.read_text(encoding="utf-8")
        for apelido in (
            "priceline:exemplo", "kayak:exemplo", "agoda:exemplo", "trivago:exemplo",
            "ubereats:exemplo", "justeat:exemplo", "swiggy:exemplo", "uber:exemplo",
            "lyft:exemplo", "bolt:exemplo", "decolar:exemplo", "shopee:exemplo",
            "https&Ncy;exemplo", "https&NJcy;exemplo", "https&ncap;exemplo",
            "https&ncup;exemplo", "https&ncy;exemplo", "https&nedot;exemplo",
            "https&nequiv;exemplo", "https&ngeq;exemplo", "https&ngt;exemplo",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            with self.assertRaises(ErroGeracao, msg=repr(apelido)):
                self._agregar()
        # Sem sobrebloqueio: rótulo com espaço, nome sozinho,
        # entidade espaçada ou de rótulo, versão, hora, ano,
        # enumeração curta, placar, soma, atribuição,
        # codificação espaçada e espaço codificado seguem
        # legítimos.
        for apelido in (
            "Priceline: Sul", "Kayak: Sul", "Ubereats: Sul", "Uber: Sul",
            "Lyft: Sul", "Shopee: Sul", "Uber Sul", "Shopee Sul",
            "Nota &Ncy; Sul", "Feed&Ncy;Sul", "Nota &ngeq; Sul", "Feed&ngeq;Sul",
            "Versão 10.0.1.", "Hora 12:30:45", "Localhost 2026", "Localhost: 2026",
            "Fases 1 2 3 4", "Placar 10-1", "Soma 127 + 1", "Data=2026",
            "Projeto %40 Sul", "Cursor&ensp;Sul",
        ):
            self.manifesto.write_text(original, encoding="utf-8")
            self._mutar_manifesto(
                lambda m, a=apelido: m["projetos"][0].update(apelido=a)
            )
            self._agregar()
        self.manifesto.write_text(original, encoding="utf-8")
        self._agregar()

if __name__ == "__main__":
    unittest.main()

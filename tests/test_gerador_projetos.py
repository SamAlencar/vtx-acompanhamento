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


if __name__ == "__main__":
    unittest.main()

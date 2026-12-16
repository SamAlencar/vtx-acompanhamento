"""Testes do gerador privado VTX-089."""
import json
import os
import tempfile
import unittest
from pathlib import Path

from gerador.gerar import ErroGeracao, construir_documento, gravar_privado

BACKLOG_LIB = os.environ.get("VTX_CORE_BACKLOG_LIB")


@unittest.skipUnless(BACKLOG_LIB, "CI deve fornecer scripts/backlog_lib.py do vtx-core")
class GeradorPrivadoTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.backlog = self.root / "backlog"
        self.backlog.mkdir()
        (self.backlog / "projeto.yaml").write_text(
            """projeto: VTX
fases:
  - {id: F11, nome: Plataforma interna}
tarefas:
  - id: VTX-089
    titulo: Gerador JSON
    fase: F11
    area: Plataforma interna
    prioridade: 100
    status: a fazer
    tamanho: M
    depende_de: [VTX-087, VTX-088, VTX-115]
    responsavel: agente
    notas: detalhe interno
""",
            encoding="utf-8",
        )
        (self.backlog / "2026-12-14.yaml").write_text(
            """data: "2026-12-14"
tarefas:
  - id: VTX-089
    status: em andamento
    notas: execução iniciada
""",
            encoding="utf-8",
        )

    def documento(self):
        return construir_documento(self.backlog, Path(BACKLOG_LIB))

    def test_uses_canonical_backlog_lib_and_latest_diary(self):
        doc = self.documento()
        tarefa = doc["projeto"]["tarefas"][0]
        self.assertEqual(tarefa["id"], "VTX-089")
        self.assertEqual(tarefa["status"], "em andamento")
        self.assertEqual(tarefa["notas"], "detalhe interno")
        self.assertEqual(tarefa["depende_de"], ["VTX-087", "VTX-088", "VTX-115"])
        self.assertEqual(doc["meta"]["diarios_considerados"], ["2026-12-14"])

    def test_exports_only_allowlisted_task_fields(self):
        doc = self.documento()
        tarefa = doc["projeto"]["tarefas"][0]
        self.assertNotIn("segredo", tarefa)
        self.assertEqual(set(tarefa), {
            "id", "titulo", "fase", "area", "prioridade", "status",
            "tamanho", "depende_de", "responsavel", "notas",
        })

    def test_rejects_secret_or_personal_data(self):
        doc = self.documento()
        doc["projeto"]["tarefas"][0]["notas"] = "contato teste@example.com"
        with self.assertRaises(ErroGeracao):
            gravar_privado(doc, self.root / "privado.json", self.root / "repo")

    def test_redacts_personal_data_in_backlog_notes(self):
        projeto = self.backlog / "projeto.yaml"
        projeto.write_text(
            projeto.read_text(encoding="utf-8").replace(
                "notas: detalhe interno",
                "notas: contato teste@example.com CNPJ 12.345.678/0001-90",
            ),
            encoding="utf-8",
        )
        notas = self.documento()["projeto"]["tarefas"][0]["notas"]
        self.assertNotIn("teste@example.com", notas)
        self.assertNotIn("12.345.678/0001-90", notas)
        self.assertIn("[removido]", notas)

    def test_secret_in_backlog_notes_still_blocks(self):
        projeto = self.backlog / "projeto.yaml"
        projeto.write_text(
            projeto.read_text(encoding="utf-8").replace(
                "notas: detalhe interno",
                "notas: token ghp_" + "a" * 24,
            ),
            encoding="utf-8",
        )
        with self.assertRaises(ErroGeracao):
            self.documento()

    def test_refuses_output_inside_repository(self):
        repo = self.root / "repo"
        repo.mkdir()
        with self.assertRaises(ErroGeracao):
            gravar_privado(self.documento(), repo / "plataforma.json", repo)

    def test_writes_atomic_private_json_outside_repository(self):
        repo = self.root / "repo"
        repo.mkdir()
        destino = self.root / "private" / "plataforma.json"
        gravar_privado(self.documento(), destino, repo)
        self.assertTrue(destino.is_file())
        self.assertEqual(json.loads(destino.read_text(encoding="utf-8"))["schema_version"], 1)
        self.assertEqual(destino.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()

"""Gera o documento privado e sanitizado consumido pela plataforma."""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import os
import re
import stat
import sys
import tempfile
from pathlib import Path
from typing import Any

CHAVES_TAREFA = (
    "id", "titulo", "fase", "area", "prioridade", "status",
    "tamanho", "depende_de", "responsavel", "notas",
)
STATUS_VALIDOS = {"a fazer", "em andamento", "concluído", "aguardando", "cancelado"}
PADROES_SEGREDO = (
    re.compile(r"(?i)\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    re.compile(r"(?i)\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{12,}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)
# Dado pessoal em texto livre do backlog (ex.: e-mail/CNPJ públicos nas
# notas) é redigido na sanitização; segredo continua bloqueando a geração.
PADROES_PESSOAIS = (
    re.compile(r"(?i)\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),
    re.compile(r"(?i)\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"),
    re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b"),
)
PADROES_SENSIVEIS = PADROES_SEGREDO + PADROES_PESSOAIS
REDACAO = "[removido]"


class ErroGeracao(ValueError):
    """Entrada inválida ou conteúdo que não pode ser exportado."""


def _carregar_backlog_lib(caminho: Path):
    caminho = caminho.resolve()
    if not caminho.is_file():
        raise ErroGeracao(f"backlog_lib.py não encontrado: {caminho}")
    spec = importlib.util.spec_from_file_location("vtx_backlog_lib", caminho)
    if spec is None or spec.loader is None:
        raise ErroGeracao("não foi possível carregar scripts/backlog_lib.py")
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = modulo
    spec.loader.exec_module(modulo)
    return modulo


def _validar_texto(valor: Any, caminho: str) -> None:
    if isinstance(valor, str):
        for padrao in PADROES_SENSIVEIS:
            if padrao.search(valor):
                raise ErroGeracao(f"conteúdo sensível bloqueado em {caminho}")
    elif isinstance(valor, dict):
        for chave, item in valor.items():
            _validar_texto(item, f"{caminho}.{chave}")
    elif isinstance(valor, list):
        for indice, item in enumerate(valor):
            _validar_texto(item, f"{caminho}[{indice}]")


def _redigir_pessoal(valor: Any) -> Any:
    if isinstance(valor, str):
        for padrao in PADROES_PESSOAIS:
            valor = padrao.sub(REDACAO, valor)
        return valor
    if isinstance(valor, dict):
        return {chave: _redigir_pessoal(item) for chave, item in valor.items()}
    if isinstance(valor, list):
        return [_redigir_pessoal(item) for item in valor]
    return valor


def _sanitizar_tarefa(tarefa: dict[str, Any]) -> dict[str, Any]:
    resultado = {chave: tarefa[chave] for chave in CHAVES_TAREFA if chave in tarefa}
    resultado["status"] = str(resultado.get("status") or "a fazer").strip().lower()
    if resultado["status"] not in STATUS_VALIDOS:
        resultado["status"] = "a fazer"
    if "depende_de" in resultado and not isinstance(resultado["depende_de"], list):
        raise ErroGeracao(f"depende_de inválido na tarefa {tarefa.get('id', 'sem-id')}")
    resultado = _redigir_pessoal(resultado)
    _validar_texto(resultado, f"tarefa[{tarefa.get('id', 'sem-id')}]")
    return resultado


def construir_documento(backlog_dir: Path, backlog_lib: Path) -> dict[str, Any]:
    """Consolida o backlog mestre e diários usando a biblioteca canônica."""
    modulo = _carregar_backlog_lib(backlog_lib)
    projeto, dias = modulo.carregar(str(backlog_dir.resolve()))
    fases = projeto.get("fases") or []
    tarefas = projeto.get("tarefas") or []
    if not isinstance(fases, list) or not isinstance(tarefas, list):
        raise ErroGeracao("estrutura de fases/tarefas inválida no backlog")
    documento = {
        "schema_version": 1,
        "meta": {
            "gerado_em": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "fonte": "vtx-core/backlog",
            "somente_leitura": True,
            "classificacao": "privado",
            "diarios_considerados": [dia["data"] for dia in dias],
        },
        "projeto": {
            "nome": projeto.get("projeto", ""),
            "fases": [
                {chave: fase[chave] for chave in ("id", "nome") if chave in fase}
                for fase in fases
                if isinstance(fase, dict)
            ],
            "tarefas": [
                _sanitizar_tarefa(tarefa)
                for tarefa in tarefas
                if isinstance(tarefa, dict)
            ],
        },
    }
    _validar_texto(documento, "plataforma")
    return documento


def gravar_privado(documento: dict[str, Any], destino: Path, raiz_repo: Path) -> Path:
    """Grava atomicamente com modo restrito, sempre fora da árvore Git."""
    _validar_texto(documento, "plataforma")
    destino = destino.expanduser().resolve()
    raiz_repo = raiz_repo.resolve()
    if destino == raiz_repo or raiz_repo in destino.parents:
        raise ErroGeracao("o JSON privado deve ficar fora da árvore do repositório")
    destino.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(documento, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    fd, temporario = tempfile.mkstemp(prefix=".plataforma-", suffix=".tmp", dir=destino.parent)
    try:
        os.fchmod(fd, stat.S_IRUSR | stat.S_IWUSR)
        with os.fdopen(fd, "w", encoding="utf-8") as arquivo:
            arquivo.write(payload)
            arquivo.flush()
            os.fsync(arquivo.fileno())
        os.replace(temporario, destino)
        os.chmod(destino, stat.S_IRUSR | stat.S_IWUSR)
    except Exception:
        try:
            os.unlink(temporario)
        except FileNotFoundError:
            pass
        raise
    return destino


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backlog-dir", type=Path, required=True, help="diretório backlog do clone vtx-core")
    parser.add_argument("--backlog-lib", type=Path, required=True, help="caminho para scripts/backlog_lib.py")
    parser.add_argument("--output", type=Path, required=True, help="destino do JSON privado, fora deste repositório")
    args = parser.parse_args(argv)
    raiz_repo = Path(__file__).resolve().parents[1]
    try:
        documento = construir_documento(args.backlog_dir, args.backlog_lib)
        destino = gravar_privado(documento, args.output, raiz_repo)
    except (ErroGeracao, OSError, json.JSONDecodeError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 2
    print(f"JSON privado gerado: {destino} ({len(documento['projeto']['tarefas'])} tarefas)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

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

import yaml

try:
    from gerador.atividade import (
        ErroAtividade,
        carregar_handoffs_json,
        construir_atividade,
    )
except ModuleNotFoundError:  # execução direta: python3 gerador/gerar.py
    from atividade import (  # type: ignore[no-redef]
        ErroAtividade,
        carregar_handoffs_json,
        construir_atividade,
    )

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


def construir_documento(
    backlog_dir: Path,
    backlog_lib: Path,
    handoffs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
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
    titulos = {
        tarefa["id"]: tarefa["titulo"]
        for tarefa in documento["projeto"]["tarefas"]
        if isinstance(tarefa.get("id"), str) and isinstance(tarefa.get("titulo"), str)
    }
    try:
        documento["atividade"] = construir_atividade(
            dias,
            projeto=str(projeto.get("projeto") or ""),
            titulos_por_tarefa=titulos,
            handoffs=handoffs,
        )
    except ErroAtividade as erro:
        raise ErroGeracao(str(erro)) from erro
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


CODIGO_PROJETO = re.compile(r"^[A-Z0-9][A-Z0-9_-]{1,31}$")
ID_REPOSITORIO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*$")
ID_LOCAL = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")


def _carregar_manifesto_projetos(caminho: Path, modulo: Any) -> dict[str, Any]:
    try:
        with caminho.open(encoding="utf-8") as arquivo:
            # ler_yaml da biblioteca canônica recusa chaves YAML duplicadas.
            manifesto = modulo.ler_yaml(arquivo)
    except (OSError, yaml.YAMLError) as erro:
        raise ErroGeracao("manifesto de projetos ausente ou inválido") from erro
    if (
        not isinstance(manifesto, dict)
        or set(manifesto) != {"schema_version", "projetos"}
        or type(manifesto.get("schema_version")) is not int
        or manifesto.get("schema_version") != 1
    ):
        raise ErroGeracao("manifesto de projetos deve usar schema_version 1")
    projetos = manifesto.get("projetos")
    if not isinstance(projetos, list) or not projetos or len(projetos) > 50:
        raise ErroGeracao("manifesto deve conter de 1 a 50 projetos")
    return manifesto


def agregar_repositorios(
    documento: dict[str, Any],
    manifesto_path: Path,
    repos_root: Path,
    backlog_lib: Path,
) -> dict[str, Any]:
    """Agrega snapshots locais explicitamente listados; não descobre nem clona repos."""
    modulo = _carregar_backlog_lib(backlog_lib)
    manifesto = _carregar_manifesto_projetos(manifesto_path, modulo)
    raiz = repos_root.expanduser().resolve()
    if not raiz.is_dir():
        raise ErroGeracao("raiz de repositórios locais não existe")
    codigos: set[str] = set()
    apelidos: set[str] = set()
    nomes_repos: set[str] = set()
    caminhos: set[Path] = set()
    resultado: list[dict[str, Any]] = []

    for projeto in manifesto["projetos"]:
        if not isinstance(projeto, dict) or set(projeto) != {
            "codigo", "apelido", "tipo", "repositorios",
        }:
            raise ErroGeracao("cada projeto do manifesto deve ser um objeto")
        codigo, apelido, tipo = (
            projeto.get("codigo"), projeto.get("apelido"), projeto.get("tipo")
        )
        if not isinstance(codigo, str) or not CODIGO_PROJETO.fullmatch(codigo):
            raise ErroGeracao("código de projeto inválido")
        if codigo in codigos:
            raise ErroGeracao("código de projeto duplicado: " + codigo)
        if not isinstance(apelido, str) or not apelido.strip() or len(apelido) > 60:
            raise ErroGeracao("apelido de projeto inválido")
        chave_apelido = apelido.strip().casefold()
        if chave_apelido in apelidos:
            raise ErroGeracao("apelido de projeto duplicado: " + apelido)
        if not isinstance(tipo, str) or tipo not in {"interno", "cliente"}:
            raise ErroGeracao("tipo de projeto deve ser interno ou cliente")
        repositorios = projeto.get("repositorios")
        if not isinstance(repositorios, list) or not repositorios or len(repositorios) > 20:
            raise ErroGeracao("cada projeto deve declarar de 1 a 20 repositórios")
        codigos.add(codigo)
        apelidos.add(chave_apelido)
        _validar_texto({"codigo": codigo, "apelido": apelido}, "projeto")

        saida_repos: list[dict[str, Any]] = []
        ids_repos_projeto: set[str] = set()
        for repositorio in repositorios:
            if not isinstance(repositorio, dict) or set(repositorio) != {
                "id", "nome", "caminho",
            }:
                raise ErroGeracao("repositório deve ser um objeto")
            identificador = repositorio.get("id")
            nome = repositorio.get("nome")
            caminho_relativo = repositorio.get("caminho")
            if not isinstance(identificador, str) or not ID_LOCAL.fullmatch(identificador):
                raise ErroGeracao("id local de repositório inválido")
            if not isinstance(nome, str) or not ID_REPOSITORIO.fullmatch(nome):
                raise ErroGeracao("repositório deve usar identificador owner/name, sem URL")
            if identificador in ids_repos_projeto:
                raise ErroGeracao("id local de repositório duplicado: " + identificador)
            ids_repos_projeto.add(identificador)
            _validar_texto(nome, "repositório")
            if nome.casefold() in nomes_repos:
                raise ErroGeracao("repositório duplicado no manifesto: " + nome)
            if not isinstance(caminho_relativo, str) or not caminho_relativo.strip():
                raise ErroGeracao("caminho local do repositório ausente")
            if "\\" in caminho_relativo or ":" in caminho_relativo:
                raise ErroGeracao("caminho local deve usar separadores relativos POSIX")
            relativo = Path(caminho_relativo)
            if relativo.is_absolute() or ".." in relativo.parts or relativo == Path("."):
                raise ErroGeracao("caminho do repositório deve ser relativo e contido na raiz")
            pasta = (raiz / relativo).resolve()
            try:
                pasta.relative_to(raiz)
            except ValueError as erro:
                raise ErroGeracao("caminho local escapa da raiz de repositórios") from erro
            if pasta in caminhos:
                raise ErroGeracao("caminho local de repositório duplicado")
            backlog_dir = pasta / "backlog"
            if not backlog_dir.is_dir():
                raise ErroGeracao("backlog ausente no snapshot local: " + identificador)
            # Symlink em backlog/ ou nos YAML lidos não pode escapar do snapshot.
            backlog_resolvido = backlog_dir.resolve()
            try:
                backlog_resolvido.relative_to(pasta)
                for arquivo in (
                    backlog_dir / "projeto.yaml",
                    *backlog_dir.glob(
                        "[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].yaml"
                    ),
                ):
                    if arquivo.exists() or arquivo.is_symlink():
                        arquivo.resolve().relative_to(backlog_resolvido)
            except ValueError as erro:
                raise ErroGeracao(
                    "backlog local escapa do snapshot: " + identificador
                ) from erro
            projeto_repo, dias = modulo.carregar(str(backlog_resolvido))
            fases = projeto_repo.get("fases") or []
            tarefas = projeto_repo.get("tarefas") or []
            if not isinstance(fases, list) or not isinstance(tarefas, list):
                raise ErroGeracao("estrutura de backlog inválida: " + identificador)
            repo_doc = {
                "id": identificador,
                "nome": nome,
                "fases": [
                    {chave: fase[chave] for chave in ("id", "nome") if chave in fase}
                    for fase in fases if isinstance(fase, dict)
                ],
                "tarefas": [
                    _sanitizar_tarefa(tarefa)
                    for tarefa in tarefas if isinstance(tarefa, dict)
                ],
                "diarios_considerados": [dia["data"] for dia in dias],
            }
            titulos_repo = {
                tarefa["id"]: tarefa["titulo"]
                for tarefa in repo_doc["tarefas"]
                if isinstance(tarefa.get("id"), str)
                and isinstance(tarefa.get("titulo"), str)
            }
            try:
                repo_doc["atividade"] = construir_atividade(
                    dias, projeto=nome, titulos_por_tarefa=titulos_repo
                )
            except ErroAtividade as erro:
                raise ErroGeracao(str(erro)) from erro
            _validar_texto(repo_doc, "projeto." + codigo + ".repositorio." + identificador)
            saida_repos.append(repo_doc)
            nomes_repos.add(nome.casefold())
            caminhos.add(pasta)

        resultado.append({
            "codigo": codigo,
            "apelido": apelido.strip(),
            "tipo": tipo,
            "repositorios": saida_repos,
        })

    documento["projetos"] = resultado
    documento["meta"]["catalogo_projetos"] = "manifesto_local_explicito"
    documento["meta"]["somente_leitura"] = True
    _validar_texto(resultado, "projetos")
    return documento


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backlog-dir", type=Path, required=True, help="diretório backlog do clone vtx-core")
    parser.add_argument("--backlog-lib", type=Path, required=True, help="caminho para scripts/backlog_lib.py")
    parser.add_argument("--output", type=Path, required=True, help="destino do JSON privado, fora deste repositório")
    parser.add_argument("--projetos-yaml", type=Path, help="manifesto explícito de projetos/repositórios locais")
    parser.add_argument("--repos-root", type=Path, help="raiz que contém os snapshots locais listados no manifesto")
    parser.add_argument("--handoffs-json", type=Path, help="arquivo local com payloads de handoff declarados (VTX-091)")
    args = parser.parse_args(argv)
    raiz_repo = Path(__file__).resolve().parents[1]
    try:
        if bool(args.projetos_yaml) != bool(args.repos_root):
            raise ErroGeracao("--projetos-yaml e --repos-root devem ser informados juntos")
        handoffs = None
        if args.handoffs_json:
            try:
                handoffs = carregar_handoffs_json(args.handoffs_json)
            except ErroAtividade as erro:
                raise ErroGeracao(str(erro)) from erro
        documento = construir_documento(args.backlog_dir, args.backlog_lib, handoffs)
        if args.projetos_yaml:
            documento = agregar_repositorios(documento, args.projetos_yaml, args.repos_root, args.backlog_lib)
        destino = gravar_privado(documento, args.output, raiz_repo)
    except (ErroGeracao, OSError, json.JSONDecodeError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 2
    print(f"JSON privado gerado: {destino} ({len(documento['projeto']['tarefas'])} tarefas)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

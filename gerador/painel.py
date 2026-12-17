"""Gera Markdown privado para VTX-090 e VTX-117 a partir de fontes existentes."""
from __future__ import annotations

import argparse
import json
import os
import stat
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

try:
    from gerador.conexoes import ErroConexoes, carregar_manifesto
    from gerador.temporal import ErroTemporal, alertas_temporais, validar_metadados
except ModuleNotFoundError:  # execução direta: python3 gerador/painel.py
    from conexoes import ErroConexoes, carregar_manifesto
    from temporal import ErroTemporal, alertas_temporais, validar_metadados

MANIFESTOS = ("vtx-core/conexoes.yaml", "plataforma-projetos/conexoes.yaml")
STATUS = {"a fazer", "em andamento", "concluído", "aguardando", "cancelado"}


class ErroPainel(ValueError):
    """Entrada inválida ou destino inseguro."""


def validar_documento(doc: dict[str, Any]):
    if (
        not isinstance(doc, dict)
        or type(doc.get("schema_version")) is not int
        or doc.get("schema_version") != 1
        or not isinstance(doc.get("projeto"), dict)
    ):
        raise ErroPainel("JSON incompatível com VTX-089 v1")
    fases, tarefas = doc["projeto"].get("fases"), doc["projeto"].get("tarefas")
    if not isinstance(fases, list) or not isinstance(tarefas, list):
        raise ErroPainel("fases/tarefas ausentes ou inválidas")
    if not all(isinstance(x, dict) for x in fases + tarefas):
        raise ErroPainel("fases/tarefas devem conter objetos")
    ids = [str(t.get("id", "")) for t in tarefas]
    if any(not x for x in ids) or len(ids) != len(set(ids)):
        raise ErroPainel("IDs de tarefas ausentes ou duplicados")
    return fases, tarefas


def status(t: dict[str, Any]) -> str:
    value = str(t.get("status") or "desconhecido").strip().lower()
    return value if value in STATUS else "desconhecido"


def deps_ok(t: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> bool:
    deps = t.get("depende_de") or []
    if not isinstance(deps, list):
        raise ErroPainel("dependências inválidas em " + str(t.get("id", "sem-id")))
    return all(dep in by_id and status(by_id[dep]) == "concluído" for dep in deps)


def fonte_e_coleta(doc: dict[str, Any]) -> list[str]:
    """Fonte e data da coleta exibidas no próprio relatório (VTX-090)."""
    gerado_em = str((doc.get("meta") or {}).get("gerado_em", "não informado"))
    return [
        "- Fonte: JSON privado VTX-089 gerado do backlog mestre "
        "(`backlog/projeto.yaml`) e dos diários (`backlog/AAAA-MM-DD.yaml`) "
        "de `SamAlencar/vtx-core`, pelo status efetivo.",
        f"- Coleta (geração do JSON) em UTC: {gerado_em}",
    ]


def portfolio(doc: dict[str, Any]) -> str:
    _, tasks = validar_documento(doc)
    by_id = {str(t["id"]): t for t in tasks}
    counted = [t for t in tasks if status(t) != "cancelado"]
    done = sum(status(t) == "concluído" for t in counted)
    pct = round(100 * done / len(counted)) if counted else 0
    eligible = [t for t in tasks if status(t) == "a fazer" and deps_ok(t, by_id)]
    blocked = sum(status(t) == "a fazer" and not deps_ok(t, by_id) for t in tasks)
    lines = [
        "# Portfólio VTX", "",
        "> Relatório privado, somente leitura. Não versionar nem publicar.", "",
        *fonte_e_coleta(doc),
        f"- Progresso: **{pct}%** ({done}/{len(counted)} tarefas não canceladas concluídas)",
        f"- Em andamento: {sum(status(t) == 'em andamento' for t in tasks)}",
        f"- Aguardando: {sum(status(t) == 'aguardando' for t in tasks)}",
        f"- Bloqueadas por dependência: {blocked}", "", "## Próximas tarefas elegíveis", ""
    ]
    if eligible:
        for t in sorted(eligible, key=lambda x: (x.get("prioridade", 10**9), x["id"])):
            lines.append(f"- **{t['id']} — {t.get('titulo', 'Sem título')}** ({t.get('fase', 'sem fase')})")
    else:
        lines.append("- Nenhuma tarefa elegível identificada.")
    lines.extend(["", "## Tarefas", "", "| ID | Tarefa | Fase | Área | Status | Dependências |", "|---|---|---|---|---|---|"])
    for t in sorted(tasks, key=lambda x: (str(x.get("fase", "")), x.get("prioridade", 10**9), x["id"])):
        cells = [str(t.get(k, "—")).replace("|", "\\|").replace("\n", " ") for k in ("id", "titulo", "fase", "area")]
        deps = ", ".join(str(x) for x in (t.get("depende_de") or [])) or "—"
        lines.append("| " + " | ".join(cells) + f" | {status(t)} | {deps} |")
    return "\n".join(lines) + "\n"


def phases(doc: dict[str, Any]) -> str:
    phase_list, tasks = validar_documento(doc)
    lines = [
        "# Fases e progresso VTX", "",
        "> Relatório privado, somente leitura; canceladas ficam fora do denominador.", "",
        *fonte_e_coleta(doc), "",
        "| Fase | Nome | Total | Concluídas | Em andamento | A fazer | Aguardando | Progresso |",
        "|---|---|---:|---:|---:|---:|---:|---:|"
    ]
    for phase in phase_list:
        fid = str(phase.get("id", ""))
        group = [t for t in tasks if str(t.get("fase", "")) == fid and status(t) != "cancelado"]
        total = len(group)
        done = sum(status(t) == "concluído" for t in group)
        active = sum(status(t) == "em andamento" for t in group)
        todo = sum(status(t) == "a fazer" for t in group)
        waiting = sum(status(t) == "aguardando" for t in group)
        pct = round(100 * done / total) if total else 0
        name = str(phase.get("nome", "Sem nome")).replace("|", "\\|")
        lines.append(f"| {fid} | {name} | {total} | {done} | {active} | {todo} | {waiting} | {pct}% |")
    return "\n".join(lines) + "\n"


def read_manifests(projects_dir: Path):
    """Lê os manifestos pela validação fail-closed da VTX-118.

    Reusa ``gerador/conexoes.py`` (schema VTX-115: campos exatos, enums,
    ids, teto de 50, chave YAML duplicada, leitura limitada e
    ``segredo_ref`` validado e descartado) em vez da conferência frouxa
    anterior, que emitia campo livre — inclusive segredo, e-mail e
    quebra de linha/Markdown — no relatório privado. O ``projeto_id``
    precisa ser o do diretório declarado: manifesto trocado não
    reatribui conexões a outro projeto.
    """
    result = []
    for relative in MANIFESTOS:
        esperado = relative.split("/")[0]
        try:
            projeto = carregar_manifesto(projects_dir / relative)
        except ErroConexoes as exc:
            raise ErroPainel(f"manifesto inválido: {relative} ({exc})") from exc
        if projeto["id"] != esperado:
            raise ErroPainel("projeto_id divergente do manifesto: " + relative)
        items = [
            {
                "id": item["id"],
                "ferramenta_id": item["tool_id"],
                "tipo": item["type"],
                "ambiente": item["environment"],
                "status": item["status"],
            }
            for item in projeto["connections"]
        ]
        result.append((projeto["id"], items))
    return result


def connections(
    projects_dir: Path,
    temporal_document: dict[str, Any] | None = None,
    now: datetime | None = None,
) -> str:
    manifests = read_manifests(projects_dir)
    try:
        temporal = validar_metadados(temporal_document)
    except ErroTemporal as exc:
        raise ErroPainel(str(exc)) from exc
    declaradas = {
        (project, item["id"]) for project, items in manifests for item in items
    }
    if set(temporal) - declaradas:
        # Check de conexão não declarada (inclusive resultado falha)
        # não some em silêncio: a fonte inteira é recusada.
        raise ErroPainel("metadado temporal de conexão não declarada")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ErroPainel("relógio de referência precisa conter fuso explícito")
    total = sum(len(items) for _, items in manifests)
    lines = [
        "# Conexões e alertas", "",
        "> Relatório privado. Status é declarativo; não comprova conectividade, autenticação ou saúde.", "",
        "## Conexões declaradas", "",
        "| Projeto | ID | Ferramenta | Tipo | Ambiente | Status declarado | Verificada em (UTC) | Expira em (UTC) |",
        "|---|---|---|---|---|---|---|---|"
    ]
    alerts = []
    if total:
        for project, items in manifests:
            for item in sorted(items, key=lambda x: x["id"]):
                temporal_item = temporal.get((project, item["id"]))
                checked = temporal_item["checked_at"].isoformat() if temporal_item else "desconhecido"
                expires = temporal_item["expires_at"].isoformat() if temporal_item and temporal_item["expires_at"] else "não informado"
                values = [project] + [str(item[k]).replace("|", "\\|") for k in
                                 ("id", "ferramenta_id", "tipo", "ambiente", "status")]
                lines.append("| " + " | ".join(values + [checked, expires]) + " |")
                for alert in alertas_temporais(project, item["id"], temporal, current):
                    alerts.append(f"- **{project}/{item['id']}**: {alert}.")
    else:
        lines.append("| — | — | — | — | — | Nenhuma conexão declarada | desconhecido | não informado |")
    lines.extend(["", "## Alertas temporais", ""])
    lines.extend(alerts or ["- Nenhum alerta temporal calculado para os metadados fornecidos."])
    lines.extend([
        "", "## Limites de avaliação", "",
        "- Saúde/conectividade/autenticação: **não avaliável** por este relatório; timestamp não é prova de sucesso.",
        "- Sem metadado temporal: verificação **desconhecida**, sem inferência de sucesso.",
        "- Expiração é metadado declarado; não valida certificado, token ou plano.",
        "- Referências e valores de segredos são sempre omitidos.", "",
        f"Manifestos lidos: {len(manifests)}; conexões declaradas: {total}. Ausência de registros não confirma saúde.", ""
    ])
    return "\n".join(lines)


def generate(doc: dict[str, Any], projects_dir: Path, output_dir: Path, repo_root: Path,
             temporal_document: dict[str, Any] | None = None):
    output_dir, repo_root = output_dir.expanduser().resolve(), repo_root.resolve()
    if output_dir == repo_root or repo_root in output_dir.parents:
        raise ErroPainel("relatórios privados devem ficar fora da árvore do repositório")
    content = {
        "portfolio.md": portfolio(doc),
        "fases.md": phases(doc),
        "conexoes.md": connections(projects_dir, temporal_document),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, text in content.items():
        fd, temp = tempfile.mkstemp(prefix=".painel-", suffix=".tmp", dir=output_dir)
        try:
            os.fchmod(fd, stat.S_IRUSR | stat.S_IWUSR)
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                stream.write(text)
                stream.flush()
                os.fsync(stream.fileno())
            target = output_dir / name
            os.replace(temp, target)
            os.chmod(target, stat.S_IRUSR | stat.S_IWUSR)
            paths.append(target)
        except Exception:
            try:
                os.unlink(temp)
            except FileNotFoundError:
                pass
            raise
    return paths


def _objeto_json_sem_duplicadas(pares):
    objeto = {}
    for chave, valor in pares:
        if chave in objeto:
            raise ErroPainel("chave JSON duplicada na entrada")
        objeto[chave] = valor
    return objeto


def _constante_json_recusada(_constante):
    raise ErroPainel("constante JSON inválida na entrada")


MAX_JSON_BYTES = 16 * 1024 * 1024


def _ler_json(caminho: Path):
    try:
        with caminho.open("rb") as arquivo:
            bruto = arquivo.read(MAX_JSON_BYTES + 1)
        if len(bruto) > MAX_JSON_BYTES:
            raise ErroPainel("JSON de entrada excede o tamanho máximo")
        return json.loads(
            bruto.decode("utf-8"),
            object_pairs_hook=_objeto_json_sem_duplicadas,
            parse_constant=_constante_json_recusada,
        )
    except ErroPainel:
        raise
    except (OSError, ValueError, RecursionError) as exc:
        raise ErroPainel("JSON de entrada inválido ou ilegível") from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", dest="json_path", type=Path, required=True)
    parser.add_argument("--projects-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--temporal-json", type=Path, help="metadados temporais locais privados; nunca versionar/publicar")
    args = parser.parse_args(argv)
    try:
        doc = _ler_json(args.json_path)
        temporal = _ler_json(args.temporal_json) if args.temporal_json else None
        paths = generate(doc, args.projects_dir, args.output_dir, Path(__file__).resolve().parents[1], temporal)
    except (OSError, ErroPainel) as exc:
        parser.exit(2, f"erro: {exc}\n")
    print("Painéis privados gerados: " + ", ".join(str(p) for p in paths))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

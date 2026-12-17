"""Fonte operacional de atividade e handoffs da VTX-091.

Eventos são derivados dos diários do backlog (``backlog/AAAA-MM-DD.yaml``
do vtx-core, já consolidados por ``backlog_lib.carregar``): cada registro
de tarefa num diário vira um evento ``status_registrado`` com a data do
diário — granularidade de dia, sem hora inventada — e somente campos da
allowlist (as notas livres do diário não entram).

Handoffs não são inferidos do diário: entram apenas payloads declarados
no contrato ``knowledge/processos/handoff.schema.json`` do vtx-core
(schema_version 1), embrulhados num registro com ``id``, ``data`` e
``projeto``. Sem payload fornecido, a cobertura declara
``handoffs_estado: nao_fornecidos`` — ausência de fonte nunca vira
"zero handoffs".

Validação fail-closed: campo desconhecido, enum fora do contrato,
segredo conhecido ou estrutura malformada recusam a fonte inteira.
Dado pessoal conhecido (e-mail/CPF/CNPJ) em texto livre é redigido,
como já faz ``gerador/gerar.py`` nas notas do backlog. Nada aqui lê
rede, escreve em fonte ou executa handoff: é somente leitura.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

STATUS_VALIDOS = {"a fazer", "em andamento", "concluído", "aguardando", "cancelado"}
ESTADOS_HANDOFF = {"pronto", "em andamento", "bloqueado", "concluído"}
TIPOS_EVIDENCIA = {"pr", "commit", "teste", "arquivo", "checklist", "outro"}
ID_TAREFA = re.compile(r"^[A-Z][A-Z0-9]*-[0-9]+$")
ID_REGISTRO = re.compile(r"^[a-z0-9]+(?:[-_][a-z0-9]+)*$")
# Mesmos padrões de gerador/gerar.py: segredo bloqueia, dado pessoal redige.
PADROES_SEGREDO = (
    re.compile(r"(?i)\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    re.compile(r"(?i)\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{12,}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)
PADROES_PESSOAIS = (
    re.compile(r"(?i)\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),
    re.compile(r"(?i)\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"),
    re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b"),
)
REDACAO = "[removido]"
TAMANHO_MAXIMO_ARQUIVO = 5 * 1024 * 1024
CHAVES_PAYLOAD = {
    "schema_version", "origem", "destino", "dono", "tarefa", "artefato",
    "criterio_saida", "estado", "evidencias", "pendencias", "duvidas",
    "decisoes", "proximo_passo",
}


class ErroAtividade(ValueError):
    """Fonte de atividade/handoffs inválida ou não exportável."""


def _texto(valor: Any, campo: str, limite: int = 500) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ErroAtividade(f"{campo} deve ser texto não vazio")
    texto = valor.strip()
    if len(texto) > limite:
        raise ErroAtividade(f"{campo} excede {limite} caracteres")
    for padrao in PADROES_SEGREDO:
        if padrao.search(texto):
            raise ErroAtividade(f"conteúdo sensível bloqueado em {campo}")
    for padrao in PADROES_PESSOAIS:
        texto = padrao.sub(REDACAO, texto)
    return texto


def _texto_opcional(valor: Any, campo: str, limite: int = 200) -> str | None:
    if valor is None or (isinstance(valor, str) and not valor.strip()):
        return None
    return _texto(valor, campo, limite)


def _data(valor: Any, campo: str) -> str:
    if not isinstance(valor, str):
        raise ErroAtividade(f"{campo} deve ser data ISO AAAA-MM-DD")
    try:
        return dt.date.fromisoformat(valor.strip()).isoformat()
    except ValueError as erro:
        raise ErroAtividade(f"{campo} deve ser data ISO AAAA-MM-DD") from erro


def _lista_textos(valor: Any, campo: str) -> list[str]:
    if not isinstance(valor, list):
        raise ErroAtividade(f"{campo} deve ser lista")
    return [_texto(item, f"{campo}[{indice}]") for indice, item in enumerate(valor)]


def eventos_dos_diarios(
    dias: Any,
    titulos_por_tarefa: dict[str, str] | None = None,
    projeto: str = "",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Deriva eventos de status dos diários consolidados (allowlist)."""
    if not isinstance(dias, list):
        raise ErroAtividade("diários devem ser lista")
    titulos = titulos_por_tarefa or {}
    eventos: list[dict[str, Any]] = []
    registros = 0
    sem_status_valido = 0
    ocorrencias: dict[tuple[str, str], int] = {}
    for dia in dias:
        if not isinstance(dia, dict) or not isinstance(dia.get("tarefas"), list):
            raise ErroAtividade("diário sem lista de tarefas")
        data = _data(dia.get("data"), "diario.data")
        for entrada in dia["tarefas"]:
            if not isinstance(entrada, dict):
                raise ErroAtividade("registro de diário deve ser objeto")
            registros += 1
            tarefa = entrada.get("id")
            if not isinstance(tarefa, str) or not ID_TAREFA.fullmatch(tarefa.strip()):
                raise ErroAtividade("registro de diário sem id de tarefa válido")
            tarefa = tarefa.strip()
            status_bruto = entrada.get("status")
            status = (
                status_bruto.strip().lower()
                if isinstance(status_bruto, str)
                else ""
            )
            if status not in STATUS_VALIDOS:
                status = None
                sem_status_valido += 1
            titulo = _texto_opcional(entrada.get("titulo"), "diario.titulo") or _texto(
                titulos.get(tarefa) or tarefa, "diario.titulo"
            )
            chave = (data, tarefa)
            ocorrencias[chave] = ocorrencias.get(chave, 0) + 1
            sufixo = "" if ocorrencias[chave] == 1 else f"-{ocorrencias[chave]}"
            eventos.append({
                "id": f"diario-{data}-{tarefa.lower()}{sufixo}",
                "data": data,
                "tipo": "status_registrado",
                "projeto": projeto,
                "tarefa": tarefa,
                "titulo": titulo,
                "status": status,
                "responsavel": _texto_opcional(
                    entrada.get("responsavel"), "diario.responsavel", 120
                ),
                "area": _texto_opcional(entrada.get("area"), "diario.area", 120),
                "fonte": f"backlog/{data}.yaml",
            })
    eventos.sort(key=lambda e: (e["data"], e["tarefa"], e["id"]), reverse=True)
    cobertura = {
        "diarios": len(dias),
        "registros_diario": registros,
        "eventos": len(eventos),
        "registros_sem_status_valido": sem_status_valido,
    }
    return eventos, cobertura


def _validar_payload(payload: Any) -> dict[str, Any]:
    """Espelha knowledge/processos/handoff.schema.json (vtx-core, v1)."""
    if not isinstance(payload, dict):
        raise ErroAtividade("payload de handoff deve ser objeto")
    chaves = set(payload)
    if not CHAVES_PAYLOAD.issubset(chaves) or not chaves.issubset(
        CHAVES_PAYLOAD | {"correlacao"}
    ):
        raise ErroAtividade("payload de handoff com campos fora do contrato v1")
    versao = payload.get("schema_version")
    if type(versao) is not int or versao != 1:
        raise ErroAtividade("payload de handoff deve usar schema_version 1")
    estado = payload.get("estado")
    if estado not in ESTADOS_HANDOFF:
        raise ErroAtividade("estado de handoff fora do contrato")
    evidencias_brutas = payload.get("evidencias")
    if not isinstance(evidencias_brutas, list) or not evidencias_brutas:
        raise ErroAtividade("handoff exige ao menos uma evidência")
    evidencias = []
    for indice, evidencia in enumerate(evidencias_brutas):
        if not isinstance(evidencia, dict) or set(evidencia) != {"tipo", "referencia"}:
            raise ErroAtividade("evidência de handoff deve ter tipo e referencia")
        if evidencia.get("tipo") not in TIPOS_EVIDENCIA:
            raise ErroAtividade("tipo de evidência fora do contrato")
        evidencias.append({
            "tipo": evidencia["tipo"],
            "referencia": _texto(
                evidencia.get("referencia"), f"evidencias[{indice}].referencia"
            ),
        })
    decisoes = payload.get("decisoes")
    if not isinstance(decisoes, dict) or set(decisoes) != {"A1", "A2"}:
        raise ErroAtividade("decisoes do handoff devem ter A1 e A2")
    resultado: dict[str, Any] = {
        "origem": _texto(payload.get("origem"), "handoff.origem", 120),
        "destino": _texto(payload.get("destino"), "handoff.destino", 120),
        "dono": _texto(payload.get("dono"), "handoff.dono", 120),
        "tarefa": _texto(payload.get("tarefa"), "handoff.tarefa"),
        "artefato": _texto(payload.get("artefato"), "handoff.artefato"),
        "criterio_saida": _texto(payload.get("criterio_saida"), "handoff.criterio_saida"),
        "estado": estado,
        "evidencias": evidencias,
        "pendencias": _lista_textos(payload.get("pendencias"), "handoff.pendencias"),
        "duvidas": _lista_textos(payload.get("duvidas"), "handoff.duvidas"),
        "decisoes": {
            "A1": _lista_textos(decisoes.get("A1"), "handoff.decisoes.A1"),
            "A2": _lista_textos(decisoes.get("A2"), "handoff.decisoes.A2"),
        },
        "proximo_passo": _texto(payload.get("proximo_passo"), "handoff.proximo_passo"),
    }
    if "correlacao" in payload:
        correlacao = payload["correlacao"]
        if not isinstance(correlacao, dict) or set(correlacao) != {"run_id", "trace_id"}:
            raise ErroAtividade("correlacao do handoff deve ter run_id e trace_id")
        resultado["correlacao"] = {
            chave: _texto(correlacao.get(chave), f"handoff.correlacao.{chave}", 200)
            for chave in ("run_id", "trace_id")
        }
        if any(
            len(valor.split()) != 1
            for valor in resultado["correlacao"].values()
        ):
            raise ErroAtividade("correlacao do handoff não admite espaços")
    return resultado


def validar_handoffs(registros: Any) -> list[dict[str, Any]]:
    """Valida registros {id, data, projeto, payload} e devolve a allowlist."""
    if not isinstance(registros, list):
        raise ErroAtividade("handoffs devem ser lista")
    ids: set[str] = set()
    resultado: list[dict[str, Any]] = []
    for registro in registros:
        if not isinstance(registro, dict) or set(registro) != {
            "id", "data", "projeto", "payload",
        }:
            raise ErroAtividade("registro de handoff deve ter id, data, projeto e payload")
        identificador = registro.get("id")
        if not isinstance(identificador, str) or not ID_REGISTRO.fullmatch(identificador):
            raise ErroAtividade("id de registro de handoff inválido")
        if identificador in ids:
            raise ErroAtividade("id de registro de handoff duplicado: " + identificador)
        ids.add(identificador)
        item = {
            "id": identificador,
            "data": _data(registro.get("data"), "handoff.data"),
            "projeto": _texto(registro.get("projeto"), "handoff.projeto", 120),
            "fonte": "payload_handoff_declarado",
        }
        item.update(_validar_payload(registro.get("payload")))
        resultado.append(item)
    resultado.sort(key=lambda h: (h["data"], h["id"]), reverse=True)
    return resultado


def carregar_handoffs_json(caminho: Path) -> list[dict[str, Any]]:
    """Lê o arquivo local de payloads declarados (nunca versionado com dado real)."""
    try:
        bruto = caminho.read_bytes()
    except OSError as erro:
        raise ErroAtividade("arquivo de handoffs ausente ou ilegível") from erro
    if len(bruto) > TAMANHO_MAXIMO_ARQUIVO:
        raise ErroAtividade("arquivo de handoffs excede o limite de tamanho")
    try:
        documento = json.loads(bruto.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as erro:
        raise ErroAtividade("arquivo de handoffs não é JSON válido") from erro
    if (
        not isinstance(documento, dict)
        or set(documento) != {"contract_version", "handoffs"}
        or type(documento.get("contract_version")) is not int
        or documento.get("contract_version") != 1
    ):
        raise ErroAtividade("arquivo de handoffs deve usar contract_version 1")
    registros = documento.get("handoffs")
    validar_handoffs(registros)  # valida já na leitura; devolve os registros crus
    return registros


def construir_atividade(
    dias: Any,
    projeto: str = "",
    titulos_por_tarefa: dict[str, str] | None = None,
    handoffs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Monta a seção ``atividade`` do JSON privado (VTX-091)."""
    eventos, cobertura = eventos_dos_diarios(dias, titulos_por_tarefa, projeto)
    fornecidos = handoffs is not None
    lista_handoffs = validar_handoffs(handoffs) if fornecidos else []
    cobertura.update({
        "handoffs": len(lista_handoffs),
        "handoffs_estado": "fornecidos" if fornecidos else "nao_fornecidos",
        "observacao": (
            "Eventos têm granularidade de dia (data do diário, sem hora "
            "inventada) e não incluem as notas livres. Handoff só entra "
            "por payload declarado no contrato do vtx-core; fonte não "
            "fornecida não significa zero handoffs."
        ),
    })
    return {
        "contract_version": 1,
        "fonte_eventos": "vtx-core/backlog (diários)",
        "fonte_handoffs": (
            "payloads_declarados" if fornecidos else "nao_fornecida"
        ),
        "eventos": eventos,
        "handoffs": lista_handoffs,
        "cobertura": cobertura,
    }

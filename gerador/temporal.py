"""Contrato temporal sintético/de leitura para alertas VTX-117.

A entrada é metadado de observação, não prova de conectividade. Nenhum segredo
ou payload operacional é aceito ou emitido por este módulo.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any

# Mesmo formato de id do schema VTX-115 (projects/CONEXOES.schema.json).
ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
# source é identificador curto da origem: nunca URL, e-mail ou credencial.
SOURCE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,79}$")
# Timestamp canônico: sem espaço, sem formato básico e com fuso explícito.
INSTANTE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?(Z|[+-]\d{2}:\d{2})$"
)
MAX_CHECKS = 100  # 2 manifestos x 50 conexões do schema VTX-115
# Mesmo espírito de gerador/conexoes.py: identificador curto não é
# credencial nem dado pessoal, mesmo sem ser emitido no relatório.
SENSIVEL = (
    re.compile(r"(?i)\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    re.compile(r"(?i)\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"\bglpat-[A-Za-z0-9_-]{15,}\b"),
    re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),
    re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"),
    re.compile(r"\d{9,}"),
)


def _sensivel(valor: str) -> bool:
    return any(padrao.search(valor) for padrao in SENSIVEL)

STALE_AFTER = timedelta(hours=48)
EXPIRY_WINDOW = timedelta(days=30)


class ErroTemporal(ValueError):
    """Metadado temporal inválido."""


def _instant(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not INSTANTE.fullmatch(value):
        raise ErroTemporal(f"{field} deve ser timestamp ISO 8601 canônico com fuso")
    # -00:00 significa fuso desconhecido (RFC 3339), não UTC; e nenhum
    # fuso real passa de ±14:00. Aceitar deslocamento implausível
    # deslocaria o instante avaliado sem sinalizar.
    if value.endswith("-00:00"):
        raise ErroTemporal(f"{field} deve ser timestamp ISO 8601 canônico com fuso")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ErroTemporal(f"{field} inválido") from exc
    if abs(parsed.utcoffset()) > timedelta(hours=14):
        raise ErroTemporal(f"{field} deve ser timestamp ISO 8601 canônico com fuso")
    return parsed.astimezone(timezone.utc)


def validar_metadados(document: dict[str, Any] | None) -> dict[tuple[str, str], dict[str, Any]]:
    if document is None:
        return {}
    if (
        not isinstance(document, dict)
        or set(document) != {"schema_version", "checks"}
        or type(document.get("schema_version")) is not int
        or document.get("schema_version") != 1
    ):
        raise ErroTemporal("contrato temporal incompatível (schema_version=1)")
    checks = document.get("checks")
    if not isinstance(checks, list) or len(checks) > MAX_CHECKS:
        raise ErroTemporal("checks deve ser uma lista de até 100 itens")
    result: dict[tuple[str, str], dict[str, Any]] = {}
    for item in checks:
        if not isinstance(item, dict):
            raise ErroTemporal("check deve ser objeto")
        project, connection = item.get("project_id"), item.get("connection_id")
        if (
            not isinstance(project, str) or not ID.fullmatch(project)
            or _sensivel(project)
            or not isinstance(connection, str) or not ID.fullmatch(connection)
            or _sensivel(connection)
        ):
            raise ErroTemporal("project_id/connection_id fora do formato VTX-115")
        extra = set(item) - {"project_id", "connection_id", "checked_at", "expires_at", "source", "resultado"}
        if extra:
            raise ErroTemporal("propriedade não permitida no metadado temporal")
        key = (project, connection)
        if key in result:
            raise ErroTemporal("check temporal duplicado")
        checked = _instant(item.get("checked_at"), "checked_at")
        expires_raw = item.get("expires_at")
        expires = _instant(expires_raw, "expires_at") if expires_raw is not None else None
        source = item.get("source")
        if source is not None and (
            not isinstance(source, str)
            or not SOURCE.fullmatch(source)
            or _sensivel(source)
        ):
            raise ErroTemporal("source deve ser identificador curto")
        resultado = item.get("resultado")
        if resultado is not None and (
            not isinstance(resultado, str) or resultado not in {"ok", "falha"}
        ):
            raise ErroTemporal("resultado deve ser ok ou falha")
        result[key] = {
            "checked_at": checked, "expires_at": expires,
            "source": source, "resultado": resultado,
        }
    return result


def alertas_temporais(
    project_id: str,
    connection_id: str,
    metadata: dict[tuple[str, str], dict[str, Any]],
    now: datetime,
) -> list[str]:
    if now.tzinfo is None or now.utcoffset() is None:
        raise ErroTemporal("now precisa conter fuso explícito")
    item = metadata.get((project_id, connection_id))
    if item is None:
        return ["sem metadado temporal; verificação desconhecida"]
    current = now.astimezone(timezone.utc)
    checked = item["checked_at"]
    alerts = []
    if item.get("resultado") == "falha":
        alerts.append("conexão quebrada (falha declarada pela origem da observação)")
    if checked > current + timedelta(minutes=5):
        alerts.append("timestamp de verificação no futuro; metadado inválido")
    elif current - checked > STALE_AFTER:
        alerts.append("última verificação há mais de 48 h")
    expires = item["expires_at"]
    if expires is not None:
        remaining = expires - current
        if remaining < timedelta(0):
            alerts.append("metadado de expiração vencido")
        elif remaining <= EXPIRY_WINDOW:
            alerts.append("expira em até 30 dias")
    return alerts

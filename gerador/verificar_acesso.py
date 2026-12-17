"""Verificador do teste negativo sem login (VTX-096).

Prepara a evidência exigida pelo ADR 0001 (condição 3): sem login,
produção e um preview respondem com a tela de login do Cloudflare
Access, não com o conteúdo da interface. Este módulo NÃO publica,
NÃO configura Cloudflare e NÃO usa credencial: faz requisições GET
sem cookies e sem seguir redirecionamentos, e classifica cada
superfície de forma fail-closed.

Classificação por superfície:

- ``protegido``: somente redirecionamento para o Access
  (``*.cloudflareaccess.com`` ou caminho ``/cdn-cgi/access/``).
- ``exposto``: HTTP 200 sem login, com ou sem marcadores conhecidos
  da interface — conteúdo servido a quem não fez login.
- ``inconclusivo``: qualquer outro caso (erro de rede, 401/403 sem
  identificação do Access, redirecionamento inesperado, página de
  login servida com 200, status inesperado). Inconclusivo nunca
  conta como protegido; exige conferência manual registrada.

A saída é JSON sanitizado (superfície, host, status, classificação e
motivo), sem corpo, sem cabeçalhos e sem ecoar a URL recebida.
Códigos de saída: 0 = todas protegidas, 1 = alguma exposta,
2 = inconclusivo ou entrada inválida.

Uso (após a publicação protegida autorizada por Samuel):

    python3 -m gerador.verificar_acesso \
        --producao https://<projeto>.pages.dev \
        --preview https://<preview>.<projeto>.pages.dev
"""

from __future__ import annotations

import argparse
import json
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone

REDIRECIONAMENTOS = {301, 302, 303, 307, 308}
MARCADORES_INTERFACE = (
    "acesso restrito",
    "projetos em movimento",
    "sem login = bloqueio",
    "preview.synthetic.json",
)
MARCADORES_ACCESS = ("cloudflareaccess.com", "/cdn-cgi/access/")
LIMITE_CORPO = 65536


@dataclass
class Resposta:
    """Resposta mínima para classificação, sem dado sensível."""

    status: int | None = None
    cabecalhos: dict = field(default_factory=dict)
    corpo: bytes = b""
    erro: str | None = None


class _SemRedirecionar(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def buscar(url: str, timeout: float) -> Resposta:
    """GET sem cookies e sem seguir redirecionamentos."""
    pedido = urllib.request.Request(
        url,
        headers={
            "User-Agent": "vtx-verificar-acesso/1",
            "Accept": "text/html",
        },
        method="GET",
    )
    abridor = urllib.request.build_opener(_SemRedirecionar())
    try:
        with abridor.open(pedido, timeout=timeout) as resposta:
            return Resposta(
                status=resposta.status,
                cabecalhos={k.lower(): v for k, v in resposta.headers.items()},
                corpo=resposta.read(LIMITE_CORPO),
            )
    except urllib.error.HTTPError as erro:
        cabecalhos = {}
        if erro.headers is not None:
            cabecalhos = {k.lower(): v for k, v in erro.headers.items()}
        corpo = b""
        try:
            corpo = erro.read(LIMITE_CORPO)
        except Exception:
            corpo = b""
        return Resposta(status=erro.code, cabecalhos=cabecalhos, corpo=corpo)
    except (urllib.error.URLError, TimeoutError, ssl.SSLError, OSError):
        return Resposta(erro="rede")


def classificar(resposta: Resposta) -> tuple[str, str]:
    """Classifica uma resposta; devolve (classificação, motivo)."""
    if resposta.erro is not None or resposta.status is None:
        return "inconclusivo", "erro_de_rede"
    texto = resposta.corpo.decode("utf-8", errors="ignore").lower()
    if resposta.status in REDIRECIONAMENTOS:
        destino = resposta.cabecalhos.get("location", "")
        partes = urllib.parse.urlparse(destino)
        host = (partes.hostname or "").lower()
        if host == "cloudflareaccess.com" or host.endswith(
            ".cloudflareaccess.com"
        ):
            return "protegido", "redirecionamento_access"
        # Caminho Access só conta em redirecionamento relativo (mesma
        # origem); absoluto para host qualquer com esse caminho não
        # prova Access e fica inconclusivo (fail-closed).
        if not partes.netloc and partes.path.startswith("/cdn-cgi/access/"):
            return "protegido", "redirecionamento_access"
        return "inconclusivo", "redirecionamento_inesperado"
    if resposta.status == 200:
        if any(marcador in texto for marcador in MARCADORES_INTERFACE):
            return "exposto", "conteudo_da_interface_sem_login"
        if any(marcador in texto for marcador in MARCADORES_ACCESS):
            return "inconclusivo", "pagina_de_login_sem_redirecionamento"
        return "exposto", "conteudo_sem_login"
    if resposta.status in (401, 403):
        if any(marcador in texto for marcador in MARCADORES_ACCESS):
            return "inconclusivo", "bloqueio_com_marca_access_sem_redirecionamento"
        return "inconclusivo", "bloqueio_sem_identificacao_access"
    return "inconclusivo", "status_inesperado"


def _host_valido(url: str) -> str | None:
    """Host de uma URL https de raiz, sem credencial nem consulta."""
    try:
        partes = urllib.parse.urlparse(url)
        porta = partes.port
    except ValueError:
        return None
    if partes.scheme != "https":
        return None
    if partes.username or partes.password:
        return None
    if porta not in (None, 443):
        return None
    if partes.path not in ("", "/") or partes.query or partes.fragment:
        return None
    host = (partes.hostname or "").lower()
    if not host or "." not in host:
        return None
    if host == "localhost" or host.endswith(
        (".invalid", ".example", ".test", ".localhost")
    ):
        return None
    return host


def validar_superficies(
    producao: str, preview: str, dominio: str | None
) -> tuple[list[tuple[str, str, str]] | None, str | None]:
    """Valida as superfícies do ADR; devolve (lista, motivo_do_erro)."""
    host_producao = _host_valido(producao)
    if host_producao is None:
        return None, "producao_invalida"
    rotulos = host_producao.split(".")
    if (
        len(rotulos) != 3
        or rotulos[1:] != ["pages", "dev"]
        or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", rotulos[0])
    ):
        return None, "producao_fora_de_pages_dev"
    host_preview = _host_valido(preview)
    if host_preview is None:
        return None, "preview_invalido"
    sufixo = "." + host_producao
    if not host_preview.endswith(sufixo):
        return None, "preview_fora_do_projeto"
    prefixo = host_preview[: -len(sufixo)]
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", prefixo):
        return None, "preview_fora_do_projeto"
    superficies = [
        ("producao", host_producao, producao),
        ("preview", host_preview, preview),
    ]
    if dominio is not None:
        host_dominio = _host_valido(dominio)
        if (
            host_dominio is None
            or host_dominio.endswith(".pages.dev")
            or host_dominio == "cloudflareaccess.com"
            or host_dominio.endswith(".cloudflareaccess.com")
        ):
            return None, "dominio_invalido"
        if host_dominio in (host_producao, host_preview):
            return None, "dominio_duplicado"
        superficies.append(("dominio", host_dominio, dominio))
    return superficies, None


def executar(
    producao: str,
    preview: str,
    dominio: str | None = None,
    timeout: float = 15.0,
    buscar_fn=buscar,
) -> tuple[int, dict]:
    """Executa o teste negativo; devolve (código, relatório sanitizado)."""
    if not 1 <= timeout <= 60:
        return 2, {"resultado": "invalido", "motivo": "timeout_fora_da_faixa"}
    superficies, motivo = validar_superficies(producao, preview, dominio)
    if superficies is None:
        return 2, {"resultado": "invalido", "motivo": motivo}
    resultados = []
    for nome, host, url in superficies:
        resposta = buscar_fn(url, timeout)
        classificacao, razao = classificar(resposta)
        resultados.append(
            {
                "superficie": nome,
                "host": host,
                "status": resposta.status,
                "classificacao": classificacao,
                "motivo": razao,
            }
        )
    classes = {item["classificacao"] for item in resultados}
    if "exposto" in classes:
        resultado, codigo = "exposto", 1
    elif classes == {"protegido"}:
        resultado, codigo = "aprovado", 0
    else:
        resultado, codigo = "inconclusivo", 2
    relatorio = {
        "tarefa": "VTX-096",
        "teste": "negativo_sem_login",
        "registrado_em": datetime.now(timezone.utc).isoformat(),
        "resultado": resultado,
        "superficies": resultados,
    }
    return codigo, relatorio


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Teste negativo sem login da VTX-096 (ADR 0001)."
    )
    parser.add_argument("--producao", required=True)
    parser.add_argument("--preview", required=True)
    parser.add_argument("--dominio")
    parser.add_argument("--timeout", type=float, default=15.0)
    args = parser.parse_args(argv)
    codigo, relatorio = executar(
        args.producao, args.preview, args.dominio, args.timeout
    )
    print(json.dumps(relatorio, ensure_ascii=False, indent=2))
    return codigo


if __name__ == "__main__":
    sys.exit(main())

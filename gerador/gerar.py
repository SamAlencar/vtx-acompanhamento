"""Gera o documento privado e sanitizado consumido pela plataforma."""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import math
import os
import re
import stat
import sys
import tempfile
import unicodedata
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
# Id de tarefa/fase é identificador de máquina (código, apelido, id
# local e owner/name já são canônicos ASCII): grafia fullwidth ou
# homóglifo de outro alfabeto (А cirílico por A) criava id visualmente
# igual ao existente, escapando da duplicidade sem caixa, da
# auto-dependência e do id duplicado do diário.
ID_CANONICO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def _status_canonico(valor: Any) -> str | None:
    if not isinstance(valor, str):
        return None
    # Grafia exata: status em NFD (acento combinante) não casa com o
    # conjunto da biblioteca canônica, que o coagiria para "a fazer"
    # mascarando "concluído" — recusar é o fail-closed.
    normalizado = valor.strip().lower()
    return normalizado if normalizado in STATUS_VALIDOS else None
# Segredo bloqueia, dado pessoal redige. Os padrões espelham os já
# mesclados em ``gerador/atividade.py`` (VTX-091): cobrem chave de nuvem
# temporária, chave de API, JWT, Basic/Token, atribuição de
# senha/token em outra grafia e chave privada em qualquer caixa, sem
# disparar em contagem ou nome de recurso (``token_count``,
# ``secret_scanning``) nem em placeholder.
PADROES_SEGREDO = (
    re.compile(r"(?i)\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    re.compile(r"(?i)\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    re.compile(r"\bsk-(?:proj-|ant-|live-)?[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(
        r"(?i)(?:\b(?:Bearer|Basic)\s+|\bAuthorization\s*:\s*Token\s+)"
        r"[A-Za-z0-9._~+/=-]{12,}"
    ),
    re.compile(
        r"(?i)\bToken\s+"
        r"(?=[A-Za-z0-9._~+/=-]*\d)[A-Za-z0-9._~+/=-]{12,}"
    ),
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    re.compile(r"(?i)-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----"),
    re.compile(r"(?i)://[^\s/:@]+:[^\s/@]{4,}@"),
    re.compile(
        r"(?i)[\"']?\b(?:senha|password|passwd|secret|token|credencial|"
        r"chave(?:[_-]?(?:api|secreta|privada|de[_-]?acesso))?|"
        r"(?:client|access|api|private|auth)[_-]?(?:secret|token|key))"
        r"(?:[_-]?(?:key|value|valor|hash))?"
        r"[\"']?\s*[:=]\s*"
        r"(?:[\"'](?!(?:<|\[|\*|x{3,}|exemplo|pendente|removido|nao\b|não\b))"
        r"[^\"\'\n]{6,}[\"']"
        r"|(?!(?:[\"']?(?:<|\[|\*|x{3,}|exemplo|pendente|removido|nao\b|não\b)))"
        r"\S{6,})"
    ),
)
# Dado pessoal em texto livre do backlog (ex.: e-mail/CNPJ públicos nas
# notas) é redigido na sanitização; segredo continua bloqueando a geração.
PADROES_PESSOAIS = (
    re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),
    re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"),
    re.compile(r"(?i)\b[A-Z0-9._%+-]+\s*@\s*[A-Z0-9.-]+\.[A-Z]{2,}\b"),
    re.compile(
        r"(?i)\b[A-Z0-9._%+-]+\s*(?:\[at\]|\(at\)|\barroba\b)\s*"
        r"[A-Z0-9.-]+(?:\.|\s*(?:\[dot\]|\(dot\)|\bponto\b)\s*)[A-Z]{2,}\b"
    ),
)
# CPF/CNPJ sem formatação (ou agrupado por espaço/ponto/hífen/barra) só
# redige com dígito verificador válido: número longo comum (id de
# execução, por exemplo) não é dado pessoal.
DOCUMENTO_AGRUPADO = re.compile(
    r"\b\d(?:[ .\-/]?\d){13}\b|\b\d(?:[ .\-/]?\d){10}\b"
)
PADROES_SENSIVEIS = PADROES_SEGREDO + PADROES_PESSOAIS
REDACAO = "[removido]"


def _sem_invisiveis(texto: str) -> str:
    # Remove todo caractere de formatação (categoria Cf: zero-width,
    # word joiner, marcas direcionais, soft hyphen), o combining
    # grapheme joiner e seletores de variação: padrão partido por
    # qualquer invisível não escapa (mesma regra de atividade.py).
    limpo = "".join(
        caractere
        for caractere in texto
        if unicodedata.category(caractere) != "Cf"
        and caractere != "\u034f"
        and not "\ufe00" <= caractere <= "\ufe0f"
        and not "\U000e0100" <= caractere <= "\U000e01ef"
    )
    return unicodedata.normalize("NFC", limpo)


def _normalizar_deteccao(texto: str) -> str:
    return _sem_invisiveis(unicodedata.normalize("NFKC", texto))


def _digito_verificador(digitos: str, pesos: Any) -> int:
    resto = sum(int(d) * p for d, p in zip(digitos, pesos)) % 11
    return 0 if resto < 2 else 11 - resto


def _documento_valido(numero: str) -> bool:
    """CPF (11) ou CNPJ (14) sem formatação, pelo dígito verificador."""
    if len(set(numero)) == 1:
        return False
    if len(numero) == 11:
        return (
            _digito_verificador(numero[:9], range(10, 1, -1)) == int(numero[9])
            and _digito_verificador(numero[:10], range(11, 1, -1))
            == int(numero[10])
        )
    pesos = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    if _digito_verificador(numero[:12], pesos) != int(numero[12]):
        return False
    return _digito_verificador(numero[:13], [6, *pesos]) == int(numero[13])


def _redigir_documento(correspondencia: re.Match[str]) -> str:
    digitos = re.sub(r"\D", "", correspondencia.group())
    return REDACAO if _documento_valido(digitos) else correspondencia.group()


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


_CHAVE_SEGURA = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


def _validar_texto(valor: Any, caminho: str, _profundidade: int = 0) -> None:
    """Recusa conteúdo sensível e qualquer valor não exportável como JSON.

    Chaves de mapa são validadas como valores (segredo/dado pessoal numa
    chave não escapa), sem ecoar a chave na mensagem de erro. Tipos que o
    YAML produz mas o JSON não representa (data, binário, conjunto), float
    não finito e surrogate solto são recusados aqui, não na escrita.
    """
    if _profundidade > 50:
        raise ErroGeracao(f"estrutura profunda demais em {caminho}")
    if isinstance(valor, str):
        try:
            valor.encode("utf-8")
        except UnicodeEncodeError as erro:
            raise ErroGeracao(f"texto não codificável em UTF-8 em {caminho}") from erro
        normalizado = _normalizar_deteccao(valor)
        for padrao in PADROES_SENSIVEIS:
            if padrao.search(valor) or padrao.search(normalizado):
                raise ErroGeracao(f"conteúdo sensível bloqueado em {caminho}")
    elif valor is None or isinstance(valor, (bool, int)):
        return
    elif isinstance(valor, float):
        if not math.isfinite(valor):
            raise ErroGeracao(f"número não finito em {caminho}")
    elif isinstance(valor, dict):
        for chave, item in valor.items():
            if not isinstance(chave, str):
                raise ErroGeracao(f"chave não textual em {caminho}")
            _validar_texto(chave, f"{caminho}.<chave>", _profundidade + 1)
            rotulo = chave if _CHAVE_SEGURA.fullmatch(chave) else "<chave>"
            _validar_texto(item, f"{caminho}.{rotulo}", _profundidade + 1)
    elif isinstance(valor, (list, tuple)):
        for indice, item in enumerate(valor):
            _validar_texto(item, f"{caminho}[{indice}]", _profundidade + 1)
    else:
        raise ErroGeracao(f"valor não exportável em {caminho}")


def _redigir_pessoal(valor: Any) -> Any:
    if isinstance(valor, str):
        valor = _sem_invisiveis(valor)
        for padrao in PADROES_PESSOAIS:
            valor = padrao.sub(REDACAO, valor)
        return DOCUMENTO_AGRUPADO.sub(_redigir_documento, valor)
    if isinstance(valor, dict):
        resultado: dict[Any, Any] = {}
        for chave, item in valor.items():
            chave_redigida = _redigir_pessoal(chave) if isinstance(chave, str) else chave
            if chave_redigida in resultado:
                raise ErroGeracao("chaves colidem após redação de dado pessoal")
            resultado[chave_redigida] = _redigir_pessoal(item)
        return resultado
    if isinstance(valor, list):
        return [_redigir_pessoal(item) for item in valor]
    return valor


def _texto_obrigatorio(valor: Any, campo: str) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ErroGeracao(f"{campo} deve ser texto não vazio")
    return valor


def _sanitizar_tarefa(tarefa: Any) -> dict[str, Any]:
    if not isinstance(tarefa, dict):
        raise ErroGeracao("tarefa do backlog deve ser um objeto")
    resultado = {chave: tarefa[chave] for chave in CHAVES_TAREFA if chave in tarefa}
    identificador = _texto_obrigatorio(resultado.get("id"), "tarefa.id")
    if not ID_CANONICO.fullmatch(identificador):
        raise ErroGeracao("tarefa.id deve ser identificador canônico")
    _texto_obrigatorio(resultado.get("titulo"), "tarefa.titulo")
    for campo in ("fase", "area", "tamanho", "responsavel", "notas"):
        if campo in resultado and not isinstance(resultado[campo], str):
            raise ErroGeracao(f"tarefa.{campo} deve ser texto")
    # Campo curto é rótulo de uma linha no painel: controle, quebra de
    # linha ou invisível (bidi/zero-width) não pode injetar linha falsa
    # nem embaralhar a leitura. Notas livres seguem multilinha.
    for campo in ("titulo", "fase", "area", "tamanho", "responsavel"):
        if campo in resultado and _tem_caractere_oculto(resultado[campo]):
            raise ErroGeracao(f"tarefa.{campo} contém caractere de controle")
    for campo in ("fase", "area"):
        if campo in resultado:
            _texto_obrigatorio(resultado[campo], f"tarefa.{campo}")
    if "prioridade" in resultado and type(resultado["prioridade"]) is not int:
        raise ErroGeracao("tarefa.prioridade deve ser inteiro")
    if "status" not in resultado:
        resultado["status"] = "a fazer"
    elif _status_canonico(resultado["status"]) is None:
        # Sem coerção silenciosa: status desconhecido não vira "a fazer".
        raise ErroGeracao(f"status inválido na tarefa {identificador}")
    else:
        resultado["status"] = _status_canonico(resultado["status"])
    if "depende_de" in resultado:
        dependencias = resultado["depende_de"]
        if not isinstance(dependencias, list) or any(
            not isinstance(item, str) or not ID_CANONICO.fullmatch(item)
            for item in dependencias
        ):
            raise ErroGeracao(f"depende_de inválido na tarefa {identificador}")
        chaves = [item.casefold() for item in dependencias]
        if len(set(chaves)) != len(chaves):
            raise ErroGeracao(f"depende_de duplicado na tarefa {identificador}")
        if identificador.casefold() in chaves:
            raise ErroGeracao(f"tarefa depende de si mesma: {identificador}")
    resultado = _redigir_pessoal(resultado)
    _validar_texto(resultado, f"tarefa[{identificador}]")
    return resultado


def _sanitizar_tarefas(tarefas: Any) -> list[dict[str, Any]]:
    if not isinstance(tarefas, list) or len(tarefas) > 10_000:
        raise ErroGeracao("lista de tarefas inválida ou grande demais")
    resultado = [_sanitizar_tarefa(tarefa) for tarefa in tarefas]
    # Sem distinguir caixa: APP-1 e app-1 colidem no painel e nos ids
    # de evento derivados em minúsculas.
    ids = [tarefa["id"].casefold() for tarefa in resultado]
    if len(set(ids)) != len(ids):
        raise ErroGeracao("id de tarefa duplicado no backlog")
    return resultado


def _sanitizar_fases(fases: Any) -> list[dict[str, Any]]:
    if not isinstance(fases, list) or len(fases) > 1_000:
        raise ErroGeracao("lista de fases inválida ou grande demais")
    resultado: list[dict[str, Any]] = []
    ids: set[str] = set()
    for fase in fases:
        if not isinstance(fase, dict):
            raise ErroGeracao("fase do backlog deve ser um objeto")
        identificador = _texto_obrigatorio(fase.get("id"), "fase.id")
        _texto_obrigatorio(fase.get("nome"), "fase.nome")
        if not ID_CANONICO.fullmatch(identificador) or _tem_caractere_oculto(
            fase["nome"]
        ):
            raise ErroGeracao("fase contém espaço ou caractere de controle")
        if identificador.casefold() in ids:
            raise ErroGeracao("id de fase duplicado no backlog")
        ids.add(identificador.casefold())
        limpa = _redigir_pessoal({"id": identificador, "nome": fase["nome"]})
        _validar_texto(limpa, f"fase[{identificador}]")
        resultado.append(limpa)
    return resultado


def construir_documento(
    backlog_dir: Path,
    backlog_lib: Path,
    handoffs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Consolida o backlog mestre e diários usando a biblioteca canônica."""
    modulo = _carregar_backlog_lib(backlog_lib)
    projeto, dias = modulo.carregar(str(backlog_dir.resolve()))
    if not isinstance(projeto, dict) or not isinstance(dias, list):
        raise ErroGeracao("estrutura de backlog inválida")
    nome_projeto = projeto.get("projeto", "")
    if not isinstance(nome_projeto, str):
        raise ErroGeracao("nome do projeto deve ser texto")
    diarios = []
    for dia in dias:
        if not isinstance(dia, dict) or not isinstance(dia.get("data"), str):
            raise ErroGeracao("diário sem data textual")
        diarios.append(dia["data"])
    documento = {
        "schema_version": 1,
        "meta": {
            "gerado_em": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "fonte": "vtx-core/backlog",
            "somente_leitura": True,
            "classificacao": "privado",
            "diarios_considerados": diarios,
        },
        "projeto": {
            "nome": nome_projeto,
            "fases": _sanitizar_fases(projeto.get("fases") if projeto.get("fases") is not None else []),
            "tarefas": _sanitizar_tarefas(projeto.get("tarefas") if projeto.get("tarefas") is not None else []),
        },
    }
    titulos = {
        tarefa["id"]: tarefa["titulo"]
        for tarefa in documento["projeto"]["tarefas"]
    }
    try:
        documento["atividade"] = construir_atividade(
            dias,
            projeto=nome_projeto,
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
# Owner do GitHub: 1-39 caracteres, hífen simples e nunca nas bordas.
DONO_REPOSITORIO = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")
NOME_REPOSITORIO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")
ID_LOCAL = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
_CATEGORIAS_OCULTAS = {"Cc", "Cf", "Cs", "Zl", "Zp"}


def _tem_caractere_oculto(texto: str) -> bool:
    return any(
        unicodedata.category(c) in _CATEGORIAS_OCULTAS
        or c == "\u034f"
        or "\ufe00" <= c <= "\ufe0f"
        or "\U000e0100" <= c <= "\U000e01ef"
        for c in texto
    )


# Pontuação que não é de frase (apóstrofo de nome, primo, adaga, por
# mil, seção, referência, asterismo e formas ASCII de apresentação/
# fullwidth) não vira separador de domínio: "O'Brien" e "Aurora†Sul"
# seguem rótulos legítimos.
_PONTUACAO_NAO_FRASE = set(
    "\u055a\u05f3\u05f4\u2016\u2017\u2020\u2021\u2030\u2031"
    "\u2032\u2033\u2034\u2035\u2036\u2037\u2038\u203b\u203e"
    "\u2041\u2042\u204a\u204b\u204c\u204d\u204e\u2050\u2051"
    "\u2053\u2055\u3003\u303d\ufe13\ufe14\ufe15\ufe16\ufe49"
    "\ufe4a\ufe4b\ufe4c\ufe54\ufe55\ufe56\ufe57\ufe5f\ufe60"
    "\ufe61\ufe68\ufe6a\uff01\uff02\uff03\uff05\uff06\uff07"
    "\uff0a\uff0f\uff1a\uff1b\uff1f\uff3c"
)


def _eh_separador_dominio(caractere: str) -> bool:
    if caractere in _PONTUACAO_NAO_FRASE:
        return False
    codigo = ord(caractere)
    if unicodedata.category(caractere) == "Po" and (
        codigo >= 0x037E or caractere in "\u00a1\u00a7\u00b6\u00bf"
    ):
        return True
    # Bullet geométrico/estrela e operador de ponto/anel/losango
    # entre letras são o mesmo separador que o bullet comum
    # ("cliente\u25cfexemplo\u25cfcom", "cliente\u2605exemplo\u2605com"),
    # assim como barra partida, dois-pontos modificador e ponto
    # triangular; espaçados seguem separador legítimo de rótulo.
    return (
        caractere in "\u00a6\u2218\u22c4\u22c6\u02d0\u02d1\u02f8"
        or 0x25A0 <= codigo <= 0x25FF
        or 0x2B1B <= codigo <= 0x2B2E
        or codigo in {0x2605, 0x2606, 0x2B50}
        or 0x2726 <= codigo <= 0x2727
        or 0x2736 <= codigo <= 0x274B
        or 0x1F532 <= codigo <= 0x1F53D
        or 0x1F7E0 <= codigo <= 0x1F7EB
    )


def _separador_dominio_outro_alfabeto(texto: str) -> str:
    # Qualquer pontuação (categoria Po) de outro alfabeto entre
    # letras/dígitos é o mesmo separador de domínio, sem enumerar
    # alfabeto a alfabeto: samaritano, tibetano, balinês, batak,
    # sundanês, copta, javanês e os dandas/pontos finais dos
    # alfabetos suplementares fecham pelo mesmo mecanismo.
    # Espaçada segue separador legítimo de rótulo.
    caracteres = list(texto)
    for indice, caractere in enumerate(caracteres):
        if (
            not _eh_separador_dominio(caractere)
            or indice == 0
            or indice == len(caracteres) - 1
        ):
            continue
        anterior = unicodedata.category(caracteres[indice - 1])[0]
        seguinte = unicodedata.category(caracteres[indice + 1])[0]
        if anterior in "LNM" and seguinte in "LNM":
            caracteres[indice] = "."
    return "".join(caracteres)


def _contato_a_envolvente(texto: str) -> str:
    # Letra em qualquer grafia ou alfabeto (A/a fullwidth, matemática,
    # acentuada, homóglifo ou letra de outro alfabeto) com qualquer
    # marca envolvente combinante (categoria Me:
    # círculo/quadrado/losango/barra/tela/keycap/triângulo, parênteses
    # sobrepostos e sinais cirílicos de milhar) entre caracteres sem
    # espaço é o mesmo contato decorado embutido na palavra; espaçado
    # segue enumeração legítima.
    base = unicodedata.normalize(
        "NFD", unicodedata.normalize("NFKC", texto)
    ).translate(_HOMOGLIFOS)
    resultado: list[str] = []
    indice = 0
    while indice < len(base):
        caractere = base[indice]
        if (
            unicodedata.category(caractere).startswith("L")
            and resultado
            and not resultado[-1].isspace()
        ):
            fim = indice + 1
            envolvente = False
            while fim < len(base) and unicodedata.category(base[fim]) in {
                "Mn",
                "Me",
            }:
                envolvente = envolvente or unicodedata.category(base[fim]) == "Me"
                fim += 1
            if envolvente and fim < len(base) and not base[fim].isspace():
                resultado.append("@")
                indice = fim
                continue
        resultado.append(caractere)
        indice += 1
    return "".join(resultado)


# Conector legítimo de rótulo não vira separador de domínio mesmo
# repetido: hífen/travessão (Pd), sublinhado e afins (Pc), apóstrofo,
# e-comercial e mais ligam palavras do rótulo ("Jean-Luc", "O'Brien",
# "Aurora&Sul&Norte", "Aurora+Sul"). Qualquer outra pontuação ou
# símbolo (categorias P*/S*: dois-pontos, ponto e vírgula, barra,
# cerquilha, pipe, til, moeda, coração/seta/emoji, colchete, aspa,
# forma pequena) repetido entre segmentos, com segmento final só de
# letras, é o mesmo domínio/contato ofuscado com outro glifo
# ("cliente:exemplo:com", "contato(a)exemplo"); espaçado ou único
# segue separador legítimo de rótulo.
_CONECTORES_ROTULO = set("'\u2019\u02bc&+")


def _eh_apresentacao_separador(caractere: str) -> bool:
    # Forma de apresentação que o NFKC dobra em letra/dígito comum
    # (ordinal ª/º, ligadura ﬁ/ﬀ, fullwidth ａ, matemática 𝐚,
    # ℓ/K, sobrescrito/circulado/romano No/Nl, modificadora Lm e
    # sinal micro µ) entre segmentos é o mesmo separador repetido;
    # letra comum, acento e outro alfabeto (NFKC não dobra em
    # ASCII) seguem parte do segmento, e apresentação única ou no
    # início/fim segue enumeração legítima ("1ª Fase", "ﬁnal").
    categoria = unicodedata.category(caractere)
    if categoria in {"No", "Nl", "Lm"} or caractere == "\u00b5":
        return True
    if ord(caractere) <= 127 or not categoria.startswith("L"):
        return False
    dobrado = unicodedata.normalize("NFKC", caractere)
    return bool(dobrado) and dobrado.isascii() and dobrado.isalnum()


def _dominio_separador_repetido(texto: str) -> bool:
    for token in texto.split():
        segmentos: list[str] = []
        separadores: list[str] = []
        atual: list[str] = []
        for caractere in token:
            categoria = unicodedata.category(caractere)
            # Forma de apresentação que dobra em letra/dígito comum
            # entre segmentos é o mesmo separador repetido; dígito
            # comum e marca de acento seguem parte do segmento.
            if (
                categoria[0] in "LNM"
                and not _eh_apresentacao_separador(caractere)
            ) or caractere == "_":
                atual.append(caractere)
            elif separadores and not atual:
                # Corrida de separadores ("::", "//", "##", "((",
                # "-:") é um separador só entre os segmentos: sem
                # colapsar, o segmento vazio entre os glifos
                # escondia o domínio/contato repetido.
                separadores[-1] += caractere
            else:
                segmentos.append("".join(atual))
                separadores.append(caractere)
                atual = []
        segmentos.append("".join(atual))
        uteis = [
            indice
            for indice, separador in enumerate(separadores)
            if segmentos[indice]
            and segmentos[indice + 1]
            and any(
                (
                    unicodedata.category(glifo)[0] in "PS"
                    and unicodedata.category(glifo) not in {"Pd", "Pc"}
                    and glifo not in _CONECTORES_ROTULO
                )
                or _eh_apresentacao_separador(glifo)
                for glifo in separador
            )
        ]
        if len(uteis) >= 2:
            final = segmentos[uteis[-1] + 1]
            letras = [
                c for c in final if unicodedata.category(c).startswith("L")
            ]
            if len(letras) >= 2 and len(letras) == len(
                [c for c in final if unicodedata.category(c)[0] in "LM"]
            ):
                return True
    return False


# Esquema conhecido sem barra é URL/contato ofuscado, não rótulo.
# Inequívoco ("https", "ssh", "mailto") recusa com qualquer
# pontuação colada no lugar dos dois-pontos ("https|exemplo",
# "https?exemplo", "mailto_contato") e, nos de contato/central,
# também com espaço ("mailto contato", "callto contato"); hífen e
# conector de rótulo seguem ligando palavra ("Git-Exemplo"). De
# palavra comum ("data:", "file:", "feed:", "news:", "geo:",
# "about:", "chrome:", "tag:", "tv:") só recusa na forma de
# esquema, dois-pontos colado no valor sem espaço ("file:documento",
# "geo:-23,-46", "web+exemplo:valor"); rótulo com espaço depois dos
# dois-pontos ("Data: 2026", "Feed: Sul", "Arquivo: documento") e
# palavra comum sozinha ("Feed Sul", "Git Sul") seguem legítimos.
_ESQUEMAS_INEQUIVOCOS = (
    "https", "http", "ftp", "ftps", "sftp", "mailto", "tel", "sms",
    "ws", "wss", "ssh", "git", "ldap", "ldaps", "callto", "skype",
    "magnet", "urn", "doi", "javascript", "vbscript", "blob",
    "smtp", "imap", "pop3", "bitcoin", "ethereum", "whatsapp",
    "view-source", "afp", "smb", "rtsp", "rtsps", "sip", "sips",
    "xmpp", "irc", "ircs", "gopher", "dict", "ipfs", "ipns", "dat",
    "dweb", "ssb", "intent", "market", "steam", "spotify", "slack",
    "zoommtg", "facetime", "cid", "mid", "mms", "filesystem",
    "chrome-extension", "moz-extension",
)
_ESQUEMAS_COM_ESPACO = (
    "https", "http", "ftp", "mailto", "tel", "sms", "ws", "wss",
    "callto", "skype", "whatsapp", "facetime", "sip", "sips",
    "xmpp", "mms",
)
_ESQUEMAS_PALAVRA_COMUM = (
    "data", "file", "feed", "news", "geo", "about", "chrome",
    "edge", "brave", "opera", "tag", "tv", "info", "service",
    "session", "turn", "turns", "stun", "stuns", "pres", "im",
    "go", "cap", "dav", "aaa", "aaas", "acap", "crid", "fax",
    "h323", "iax", "icap", "ipp", "iris", "jabber", "msrp",
    "mtqp", "mupdate", "nfs", "ni", "nih", "opaquelocktoken",
    "pop", "proxy", "redis", "reload", "sieve", "snmp", "tn3270",
    "tip", "vemmi", "xcon", "nntp", "prospero", "wais",
    "z39.50r", "z39.50s",
    # Esquema de aplicativo, banco ou mensagem também só recusa na
    # forma de esquema ("vscode:exemplo", "mongodb:exemplo",
    # "tg:contato", "zoom:exemplo"); nome do aplicativo sozinho ou
    # como rótulo com espaço ("Zoom: Sul", "Signal Sul",
    # "Discord: Canal", "Call: Sul") segue legítimo.
    "vscode", "vscode-insiders", "obsidian", "notion", "tg",
    "signal", "viber", "weixin", "msteams", "zoom", "webex",
    "thunderlink", "zotero", "itunes", "apt", "snap", "monero",
    "matrix", "element", "discord", "s3", "gs", "hdfs", "mongodb",
    "postgres", "postgresql", "mysql", "amqp", "mqtt", "coap",
    "dns", "cifs", "webdav", "caldav", "carddav", "call", "phone",
    # Protocolo de acesso remoto, controle de versão e proxy também
    # só recusa na forma de esquema, dois-pontos colado no valor
    # ("vnc:exemplo", "svn+ssh:exemplo", "socks5:exemplo"); rótulo
    # com espaço depois dos dois-pontos ("RDP: Sala", "SVN: Projeto",
    # "P4: Sala") e nome sozinho ("Perforce Sul") seguem legítimos.
    "vnc", "rdp", "telnet", "rlogin", "rsh", "socks", "socks4", "socks5",
    "svn", "svn+ssh", "hg", "hg+ssh", "cvs", "rsync", "bzr", "fossil",
    "perforce", "p4", "git+ssh", "git+https",
    # Variante de proxy, banco, mensagem, mídia, mapa, editor e
    # acesso remoto também só recusa na forma de esquema
    # ("socks5h:exemplo", "sqlite:exemplo", "cursor:exemplo",
    # "anydesk:exemplo"); nome sozinho ou rótulo com espaço
    # ("Cursor: Sul", "Maps: Sul", "Spice: Sul") segue legítimo.
    "socks5h", "socks4a", "podcast", "sqlite", "cassandra",
    "neo4j", "clickhouse", "mariadb", "mssql", "sqlserver",
    "couchdb", "influxdb", "duckdb", "oracle", "snowflake",
    "jdbc", "nostr", "litecoin", "dogecoin", "solana",
    "metamask", "cursor", "jetbrains", "zed", "anydesk",
    "rustdesk", "teamviewer", "citrix", "parsec", "nomachine",
    "spice", "waze", "maps", "tidal", "deezer", "soundcloud",
    # Editor, mensagem, mídia, mapa, proxy/VPN, carteira, banco e
    # acesso remoto restantes também só recusam na forma de
    # esquema ("atom:exemplo", "telegram:contato",
    # "wireguard:exemplo"); rótulo com espaço ("Atom: Sul",
    # "Telegram: Sul", "WireGuard: Sul") segue legítimo.
    "atom", "sublime", "vim", "nvim", "emacs", "idea", "grpc",
    "kafka", "telegram", "youtube", "twitch", "googlemaps",
    "applemaps", "osm", "shadowsocks", "ss", "vmess", "vless",
    "wireguard", "openvpn", "cardano", "walletconnect",
    "coinbase", "firebase", "supabase", "elasticsearch",
    "memcached", "splashtop", "remmina",
    # Esquema registrado ou de aplicativo restante também só
    # recusa na forma de esquema ("aim:contato",
    # "content:exemplo", "gemini:exemplo", "linear:exemplo",
    # "instagram:exemplo"); nome sozinho ou rótulo com espaço
    # ("Content: Sul", "Notes: Sul", "Max: Sul", "Wire: Sul")
    # segue legítimo.
    "aim", "content", "did", "finger", "fish", "gg", "hxxp",
    "hxxps", "icon", "ipn", "jar", "lastfm", "lbry", "message",
    "modem", "mumble", "notes", "oid", "onenote", "pack",
    "payment", "payto", "platform", "query", "rediss", "res",
    "resource", "rmi", "rtspu", "secondlife", "sgn", "shttp",
    "simpleledger", "snews", "spiffe", "submit", "teamspeak",
    "tftp", "things", "thismessage", "udp", "unreal", "ut2004",
    "ventrilo", "videotex", "vsls", "webcal", "wtai", "wyciwyg",
    "xfire", "xri", "ymsgr", "attachment", "barion", "beshare",
    "bitcoincash", "browserext", "com-eventbrite-attendee",
    "dhttp", "dlna-playsingle", "dpp", "dtn", "dyn", "example",
    "facetime-audio", "first-run-pen-experience", "gemini", "ham",
    "hcp", "ipps", "irc6", "itms", "jms", "keyparc", "lvlt",
    "msnim", "msrps", "mvn", "ocf", "openpgp4fpr", "palm",
    "paparazzi", "pkcs11", "pwid", "qb", "quic-transport",
    "rtmfp", "rtspt", "soldat", "teliaeid", "tool", "v-event",
    "ves", "viewpoint", "wpid", "xcon-userid",
    "linear", "figma", "miro", "canva", "trello", "asana",
    "jira", "confluence", "gitlab", "bitbucket", "docker",
    "kubernetes", "k8s", "cockroachdb", "arangodb", "etcd",
    "nats", "pulsar", "rabbitmq", "activemq", "zeromq", "zmq",
    "thrift", "http2", "h2c", "quic", "webrtc", "rtmp", "rtmps",
    "hls", "dash", "srt", "rist", "ndi", "obs", "applemusic",
    "netflix", "primevideo", "hulu", "disneyplus",
    "paramountplus", "peacock", "max", "crunchyroll", "vimeo",
    "dailymotion", "rumble", "odysee", "peertube", "mastodon",
    "bluesky", "bsky", "threads", "instagram", "facebook",
    "twitter", "linkedin", "pinterest", "reddit", "tiktok",
    "snapchat", "tumblr", "flickr", "vk", "wechat", "line",
    "kakaotalk", "threema", "briar", "simplex", "wire", "wickr",
    "tox", "jami", "nextcloud", "owncloud", "seafile",
    "syncthing", "resilio", "hyper", "ed2k", "g2", "gnutella",
    "kazaa", "dcpp", "adc", "dchub",
    # Esquema registrado restante e aplicativo de navegador,
    # editor, banco, contêiner e VPN também só recusam na forma
    # de esquema ("acct:exemplo", "weather:exemplo",
    # "firefox:exemplo", "tailscale:exemplo"); rótulo com espaço
    # ("Acct: Sul", "Weather: Sul", "Warp: Sul") e nome sozinho
    # seguem legítimos.
    "acct", "adiumxtra", "afs", "aw", "bolo", "coaps", "dis",
    "dlna-playcontainer", "dvb", "gizmoproject", "hydrazone",
    "iotdisco", "mailserver", "moz", "mss", "rtp",
    "applenews", "applenewss", "books", "ibooks", "shortcuts",
    "workflow", "weather", "comgooglemaps", "googlechrome",
    "googlechromes", "firefox", "vivaldi", "arc", "windsurf",
    "pycharm", "webstorm", "goland", "rider", "clion", "phpstorm",
    "rubymine", "datagrip", "android-studio", "xcode", "eclipse",
    "netbeans", "brackets", "textmate", "nova", "tableplus",
    "dbeaver", "pgadmin", "sequelpro", "redisinsight", "postman",
    "insomnia", "rapidapi", "podman", "rancher", "lens", "k9s",
    "minikube", "vagrant", "virtualbox", "vmware", "parallels",
    "qemu", "tailscale", "zerotier", "nebula", "headscale",
    "netbird", "cloudflare", "warp", "protonvpn", "nordvpn",
    "expressvpn", "mullvad", "surfshark", "cyberghost",
    "ipvanish", "hotspotshield", "trojan", "hysteria",
    "hysteria2", "tuic", "naive",
    # Esquema registrado restante e aplicativo de jogo, mídia,
    # mensagem, banco, nuvem, carteira e acesso remoto também
    # só recusam na forma de esquema ("dntp:exemplo",
    # "safari:exemplo", "teams:exemplo", "dropbox:exemplo");
    # rótulo com espaço ("Safari: Sul", "Teams: Sul",
    # "Origin: Sul", "Mega: Sul") e nome sozinho seguem
    # legítimos.
    "dntp", "vls", "epicgames", "origin", "uplay", "battlenet",
    "goggalaxy", "minecraft", "roblox", "teams", "gotomeeting",
    "safari", "tor", "duckduckgo", "replit", "codesandbox",
    "stackblitz", "gitpod", "orientdb", "ravendb", "rethinkdb",
    "surrealdb", "questdb", "singlestore", "planetscale", "turso",
    "libsql", "messenger", "rocketchat", "mattermost", "zulip",
    "gitter", "plex", "jellyfin", "emby", "kodi", "vlc", "mpv",
    "iina", "mapbox", "openstreetmap", "outline", "psiphon",
    "lantern", "i2p", "freenet", "yggdrasil", "cjdns", "zcash",
    "ripple", "xrp", "stellar", "tron", "polkadot", "tezos",
    "algorand", "avalanche", "cosmos", "binance", "kraken",
    "ledger", "trezor", "phantom", "trustwallet", "dropbox",
    "googledrive", "onedrive", "icloud", "mega", "pcloud",
    "arweave", "storj", "filecoin", "sia", "bittorrent",
    "logmein", "gotomypc", "screenconnect", "connectwise",
    "atera", "dameware", "remotepc", "moonlight", "sunshine",
    "steamlink",
    # Banco/busca, nuvem, mídia, jogo, editor, reunião, carteira
    # e acesso remoto restantes também só recusam na forma de
    # esquema ("couchbase:exemplo", "box:exemplo",
    # "stremio:exemplo", "kate:exemplo", "zoomus:exemplo");
    # rótulo com espaço ("Box: Sul", "Spark: Sul", "Kate: Sul",
    # "Chime: Sul", "Fleet: Sul") e nome sozinho seguem
    # legítimos.
    "couchbase", "dynamodb", "firestore", "bigquery",
    "opensearch", "solr", "typesense", "meilisearch", "algolia",
    "trino", "presto", "hive", "spark", "box", "tresorit",
    "protondrive", "stremio", "infuse", "bandcamp", "mixcloud",
    "gog", "xbox", "playstation", "nintendo", "itch",
    "dwservice", "supremo", "ultraviewer", "exodus", "electrum",
    "keplr", "rabby", "fleet", "lapce", "helix", "geany",
    "kate", "gedit", "bbedit", "zoomus", "webexteams",
    "gotowebinar", "joinme", "bluejeans", "chime",
    "ringcentral", "dialpad", "aircall",
    # Produtividade, terminal, nuvem, mídia, jogo, editor,
    # carteira, acesso remoto, reunião, backup, navegador e
    # serviço/host local restantes também só recusam na forma
    # de esquema ("clickup:exemplo", "airtable:exemplo",
    # "vercel:exemplo", "jitsi:exemplo", "grafana:exemplo",
    # "local:8080"); rótulo com espaço ("Airtable: Sul",
    # "Meet: Sul", "Local: Sul", "Camera: Sul") e nome ou
    # palavra comum sozinho seguem legítimos.
    "clickup", "smartsheet", "airtable", "evernote",
    "ulysses", "dayone", "todoist", "ticktick",
    "omnifocus", "fantastical", "airmail", "mailspring",
    "protonmail", "tutanota", "fastmail", "superhuman",
    "raycast", "alfred", "launchbar", "hammerspoon",
    "iterm", "iterm2", "alacritty", "wezterm",
    "ghostty", "mobaxterm", "putty", "winscp",
    "filezilla", "cyberduck", "totalcommander", "doublecmd",
    "railway", "flyio", "vercel", "netlify",
    "heroku", "digitalocean", "linode", "vultr",
    "hetzner", "ovh", "scaleway", "fastly",
    "akamai", "guilded", "revolt", "audible",
    "libby", "hoopla", "kanopy", "shudder",
    "britbox", "eaapp", "ubisoftconnect", "riotclient",
    "leagueoflegends", "rockstargames", "notepadplusplus", "ultraedit",
    "editplus", "coteditor", "litexl", "kakoune",
    "vscodium", "jsfiddle", "codepen", "pancakeswap",
    "magiceden", "chromeremotedesktop", "msrdc", "freerdp",
    "meshcentral", "dwagent", "aeroadmin", "zohoassist",
    "bomgar", "beyondtrust", "gotoassist", "livestorm",
    "googlemeet", "bigbluebutton", "dyte", "vonage",
    "tokbox", "opentok", "messagebird", "spideroak",
    "idrive", "carbonite", "backblaze", "sugarsync",
    "livedrive", "opendrive", "icedrive", "internxt",
    "jottacloud", "cryptomator", "duplicati", "veeam",
    "acronis", "macrium", "chromium", "librewolf",
    "waterfox", "palemoon", "basilisk", "seamonkey",
    "konqueror", "qutebrowser", "netsurf", "w3m",
    "maxthon", "slimjet", "floorp", "zenbrowser",
    "sigmaos", "wavebox", "rambox", "franz",
    "ferdium", "intranet", "gateway", "router",
    "lan", "nas", "printer", "pihole",
    "adguard", "homeassistant", "openwrt", "pfsense",
    "opnsense", "truenas", "unraid", "synology",
    "qnap", "proxmox", "esxi", "vsphere",
    "vcenter", "portainer", "grafana", "prometheus",
    "kibana", "jenkins", "gitea", "forgejo",
    "sonarqube", "nexus", "artifactory", "harbor",
    "minio", "ceph", "monday", "bear",
    "coda", "render", "neon", "humble",
    "paradox", "blur", "around", "gather",
    "daily", "meet", "agora", "local",
    "home", "host", "server", "camera",
    "registry", "micro", "nano", "observable",
    "glitch", "theia", "transmit", "forklift",
    "tabby", "kitty", "ladybird", "midori",
    "epiphany", "lynx", "borg", "kopia",
    "restic", "rclone", "filen", "koofr",
    "zalo", "mubi", "dazn", "fubo",
    "sling", "philo", "valorant", "bethesda",
    "fanatical", "rainbow", "argent", "zapper",
    "debank", "uniswap", "opensea", "rarible",
    "guacamole", "whereby", "demio", "jitsi",
    "twilio", "bandwidth", "plivo", "telnyx",
    "sync", "xfinity", "smultron", "codium", "zerion",
    "crashplan", "falkon", "nyxt", "dillo",
    # Produtividade/CRM, terminal, nuvem, mídia, jogo, editor,
    # carteira, acesso remoto, reunião, backup, navegador e
    # rede/host local restantes também só recusam na forma de
    # esquema ("basecamp:exemplo", "hubspot:exemplo",
    # "appwrite:exemplo", "switch:exemplo"); rótulo com espaço
    # ("Basecamp: Sul", "Hubspot: Sul", "Switch: Sul") e nome
    # sozinho seguem legítimos.
    "basecamp", "wrike", "teamwork", "podio",
    "nifty", "flow", "height", "cycle",
    "attio", "folk", "close", "pipedrive",
    "hubspot", "salesforce", "zendesk", "intercom",
    "drift", "crisp", "tawk", "freshdesk",
    "helpscout", "frontapp", "missive", "canary",
    "newton", "edison", "boxer", "blue",
    "terminus", "electerm", "extraterm", "blackbox",
    "pantheon", "coolretro", "appwrite", "pocketbase",
    "convex", "cockroach", "fauna", "upstash",
    "deno", "bun", "bunny", "keycdn",
    "stackpath", "limelight", "funimation", "hidive",
    "manga", "webtoon", "tapas", "inkitt",
    "wattpad", "radish", "dreame", "galatea",
    "episode", "choices", "bitlife", "fortnite",
    "genshin", "honkai", "zenless", "wuthering",
    "arknights", "azurlane", "vis", "amp",
    "xi", "oni", "vico", "cudatext",
    "mousepad", "pluma", "xed", "kwrite",
    "leafpad", "featherpad", "solflare", "backpack",
    "frame", "tally", "xdefi", "leap",
    "cosmostation", "coinbasewallet", "atomic", "guarda",
    "bluewallet", "sparrow", "wasabi", "samourai",
    "ninjaone", "syncro", "kaseya", "datto",
    "pulseway", "action1", "levelio", "tacticalrmm",
    "lifesize", "starleaf", "pexip", "enghouse",
    "vidyo", "kaltura", "brightcove", "bitchute",
    "arq", "chronosync", "goodsync", "freefilesync",
    "pydio", "filerun", "cubby", "megasync",
    "dia", "comet", "perplexity", "sidekick",
    "ghost", "stack", "shift", "station",
    "ferdi", "choosy", "finicky", "browsersaurus",
    "switch", "hub", "bridge", "repeater",
    "accesspoint", "controller", "firewall", "vpn",
    "dhcp", "samba", "iscsi", "raid",
    "ups", "kvm", "ipmi", "ilo",
    "idrac", "amt",
    # Gestão/dados, pagamento, desenvolvimento, IA, mídia,
    # editor/terminal e rede/casa conectada restantes também só
    # recusam na forma de esquema ("zoho:exemplo",
    # "stripe:exemplo", "github:exemplo", "chatgpt:exemplo",
    # "wifi:exemplo"); rótulo com espaço ("Wise: Sul",
    # "Echo: Sul", "Chef: Sul", "Rio: Sul") e nome sozinho
    # seguem legítimos.
    "zoho", "odoo", "sap", "workday",
    "servicenow", "databricks", "tableau", "looker",
    "powerbi", "metabase", "superset", "airflow",
    "dbt", "fivetran", "airbyte", "stripe",
    "paypal", "pix", "nubank", "wise",
    "revolut", "monzo", "cashapp", "venmo",
    "zelle", "alipay", "github", "codeberg",
    "sourceforge", "circleci", "travisci", "buildkite",
    "teamcity", "argocd", "helm", "terraform",
    "pulumi", "ansible", "puppet", "chef",
    "chatgpt", "claude", "copilot", "poe",
    "qq", "icq", "hbomax", "appletv",
    "discoveryplus", "espn", "globoplay", "intellij",
    "rio", "contour", "foot", "xterm",
    "konsole", "cmder", "conemu", "mintty",
    "cygwin", "chromecast", "roku", "sonos",
    "alexa", "echo", "nest", "ring",
    "arlo", "wyze", "eufy", "blink",
    "reolink", "hikvision", "dahua", "ubiquiti",
    "unifi", "mikrotik", "cisco", "juniper",
    "aruba", "fortinet", "sophos", "watchguard",
    "sonicwall", "checkpoint", "paloalto", "meraki",
    "netgear", "tplink", "dlink", "linksys",
    "asus", "wireless", "wifi", "ethernet",
    "fiber", "ont", "onu", "firestick",
    "shield", "homepod", "googlehome", "appletvplus",
    "starplus", "telecine",
    # Gestão/RH, pagamento, comércio, produto/dados,
    # observabilidade, IA, conteúdo e correio restantes também
    # só recusam na forma de esquema ("netsuite:exemplo",
    # "square:exemplo", "shopify:exemplo", "sentry:exemplo",
    # "openai:exemplo", "gmail:exemplo"); rótulo com espaço
    # ("Square: Sul", "Front: Sul", "Mode: Sul", "Heap: Sul")
    # e nome sozinho seguem legítimos.
    "netsuite", "bamboohr", "greenhouse", "lever",
    "ashby", "rippling", "gusto", "deel",
    "plaid", "mercury", "ramp", "brex",
    "n26", "bunq", "starling", "qonto",
    "sumup", "square", "lightspeed", "toast",
    "clover", "shopify", "woocommerce", "magento",
    "bigcommerce", "wix", "squarespace", "webflow",
    "framer", "bubble", "glide", "softr",
    "productboard", "amplitude", "mixpanel", "heap",
    "fullstory", "hotjar", "logrocket", "sentry",
    "datadog", "newrelic", "splunk", "pagerduty",
    "opsgenie", "launchdarkly", "optimizely", "segment",
    "rudderstack", "hightouch", "census", "mode",
    "sigma", "preset", "lightdash", "redash",
    "snowplow", "posthog", "pendo", "appcues",
    "affinity", "clay", "apollo", "outreach",
    "salesloft", "gong", "chorus", "fireflies",
    "otter", "fathom", "grain", "loom",
    "vidyard", "wistia", "mux", "cloudinary",
    "imgix", "uploadcare", "filestack", "apify",
    "modal", "replicate", "huggingface", "openai",
    "anthropic", "cohere", "mistral", "groq",
    "pinecone", "weaviate", "qdrant", "chroma",
    "milvus", "langchain", "wandb", "mlflow",
    "prefect", "dagster", "temporal", "inngest",
    "hasura", "directus", "strapi", "sanity",
    "contentful", "storyblok", "prismic", "payload",
    "keystone", "workable", "smartrecruiters", "icims",
    "taleo", "successfactors", "oraclecloud", "dynamics",
    "powerapps", "sharepoint", "outlook", "gmail",
    "yahoo", "icloudmail", "proton", "tuta",
    "freshworks", "front",
    # RH, pagamento, comércio, observabilidade, IA, conteúdo,
    # correio, agendamento/formulário e construtor restantes
    # também só recusam na forma de esquema
    # ("personio:exemplo", "adyen:exemplo",
    # "wordpress:exemplo", "grok:exemplo", "hey:exemplo");
    # rótulo com espaço ("Personio: Sul", "Adyen: Sul",
    # "Wordpress: Sul", "Hey: Sul") e nome sozinho seguem
    # legítimos.
    "personio", "factorial", "hibob", "lattice",
    "cultureamp", "bonusly", "adyen", "klarna",
    "affirm", "afterpay", "dlocal", "ebanx",
    "pagseguro", "mercadopago", "picpay", "prestashop",
    "opencart", "ecwid", "gumroad", "paddle",
    "chargebee", "recurly", "honeycomb", "dynatrace",
    "appdynamics", "instana", "sumologic", "rollbar",
    "bugsnag", "airbrake", "raygun", "grok",
    "deepseek", "qwen", "midjourney", "runway",
    "elevenlabs", "suno", "wordpress", "substack",
    "medium", "beehiiv", "mailchimp", "sendgrid",
    "postmark", "resend", "thunderbird", "emclient",
    "hey", "canarymail", "calendly", "doodle",
    "typeform", "surveymonkey", "jotform", "adalo",
    "thunkable", "flutterflow", "draftbit", "weweb",
    "plasmic", "builderio", "locofy",
    # RH/contratação, conteúdo, atendimento, agendamento/
    # formulário e construtor interno restantes também só
    # recusam na forma de esquema ("remote:exemplo",
    # "convertkit:exemplo", "livechat:exemplo",
    # "savvycal:exemplo", "retool:exemplo"); rótulo com espaço
    # ("Remote: Sul", "Retool: Sul") e nome sozinho seguem
    # legítimos.
    "remote", "convertkit", "livechat", "savvycal",
    "acuity", "setmore", "simplybook", "googleforms",
    "paperform", "cognitoforms", "appsheet", "retool",
    "appsmith", "budibase",
    # RH/contratação, atendimento, agendamento/formulário,
    # evento e construtor interno restantes também só recusam
    # na forma de esquema ("jazzhr:exemplo", "tidio:exemplo",
    # "youcanbookme:exemplo", "fillout:exemplo",
    # "tooljet:exemplo", "eventbrite:exemplo"); rótulo com
    # espaço ("Jazzhr: Sul", "Tidio: Sul", "Tooljet: Sul") e
    # nome sozinho seguem legítimos.
    "jazzhr", "breezy", "recruitee", "teamtailor",
    "pinpoint", "homerun", "freshteam", "keka",
    "olark", "smartsupp", "jivochat", "tidio",
    "chatwoot", "kayako", "gorgias", "gladly",
    "kustomer", "youcanbookme", "appointlet", "bookafy",
    "picktime", "koalendar", "tidycal", "zcal",
    "fillout", "formstack", "wufoo", "gravityforms",
    "formidable", "ninjaforms", "microsoftforms", "tooljet",
    "lowcoder", "jetadmin", "forestadmin", "internalio",
    "oysterhr", "papayaglobal", "multiplierhr", "velocityglobal",
    "heydoc", "zocdoc", "doctolib", "calendlyapp",
    "oncehub", "scheduleonce", "bookwhen", "eventbrite",
    "meetup", "luma", "partiful", "splash",
    "hopin", "airmeet", "goldcast",
    # Recrutamento, avaliação, desenho, projeto, correio,
    # identidade e cofre restantes também só recusam na forma
    # de esquema ("bullhorn:exemplo", "figjam:exemplo",
    # "shortcut:exemplo", "klaviyo:exemplo", "auth0:exemplo",
    # "bitwarden:exemplo"); rótulo com espaço ("Bullhorn: Sul",
    # "Figjam: Sul", "Auth0: Sul") e nome sozinho seguem
    # legítimos.
    "bullhorn", "jobvite", "wellfound", "crunchbase",
    "producthunt", "capterra", "trustpilot", "glassdoor",
    "indeed", "ziprecruiter", "monster", "careerbuilder",
    "simplyhired", "dice", "flexjobs", "huntr",
    "teal", "simplify", "jobscan", "kickresume",
    "novoresume", "figjam", "mural", "excalidraw",
    "tldraw", "whimsical", "lucidchart", "drawio",
    "creately", "gliffy", "smartdraw", "cacoo",
    "shortcut", "clubhouse", "pivotal", "redmine",
    "bugzilla", "mantis", "youtrack", "polymail",
    "activecampaign", "drip", "klaviyo", "mailgun",
    "sparkpost", "mandrill", "customerio", "iterable",
    "braze", "onesignal", "pusher", "ably",
    "pubnub", "clerk", "auth0", "okta",
    "onelogin", "pingidentity", "jumpcloud", "duo",
    "lastpass", "bitwarden", "dashlane", "keeper",
    "nordpass", "protonpass", "enpass",
    # Identidade, cofre, desenho, recrutamento, correio,
    # projeto e CRM restantes também só recusam na forma de
    # esquema ("keycloak:exemplo", "1password:exemplo",
    # "sketch:exemplo", "avature:exemplo", "brevo:exemplo",
    # "proofhub:exemplo"); rótulo com espaço
    # ("Keycloak: Sul", "Sketch: Sul", "Brevo: Sul") e nome
    # sozinho seguem legítimos.
    "keycloak", "authentik", "authelia", "zitadel",
    "fusionauth", "supertokens", "stytch", "workos",
    "frontegg", "cognito", "forgerock", "pingone",
    "wso2", "gluu", "kanidm", "logto",
    "descope", "hanko", "ory", "roboform",
    "passbolt", "vaultwarden", "1password", "sketch",
    "invision", "zeplin", "abstract", "marvel",
    "axure", "balsamiq", "uizard", "visily",
    "avature", "phenom", "eightfold", "beamery",
    "loxo", "manatal", "hireez", "seekout",
    "brevo", "mailjet", "elasticemail", "smtp2go",
    "sendinblue", "mailersend", "mailtrap", "sendpulse",
    "moosend", "omnisend", "getresponse", "aweber",
    "campaignmonitor", "emarsys", "sailthru", "proofhub",
    "paymo", "azendoo", "ntask", "teamworkdesk",
    "freshsales", "copper", "insightly", "nimble",
    "salesflare",
    # Identidade, recrutamento/HR e correio/CRM restantes
    # também só recusam na forma de esquema
    # ("kinde:exemplo", "magic:exemplo", "oyster:exemplo",
    # "sugarcrm:exemplo", "capsule:exemplo"); rótulo com
    # espaço ("Kinde: Sul", "Magic: Sul", "Oyster: Sul",
    # "Capsule: Sul") e nome sozinho seguem legítimos.
    "kinde", "magic", "privy", "dynamic",
    "lucia", "betterauth", "nextauth", "authjs",
    "scalekit", "propelauth", "oyster", "papaya",
    "safeguardglobal", "multiplier", "innovay", "hireology",
    "pinpointhq", "breezyhr", "applicantpro", "clearcompany",
    "hiringthing", "mightyrecruiter", "recruiterbox", "hiretual",
    "hireflow", "fetcher", "sugarcrm", "vtiger",
    "bitrix24", "streak", "nutshell", "capsule",
    "lessannoyingcrm", "constantcontact", "icontact", "verticalresponse",
    "benchmarkemail", "mailerlite", "sendfox", "flodesk",
    "convertflow", "optinmonster", "leadpages", "unbounce",
    "instapage", "clickfunnels",
    # Analítica/feature-flag, RH, financeiro/ERP, formulário e
    # pagamento restantes também só recusam na forma de esquema
    # ("clarity:exemplo", "justworks:exemplo",
    # "xero:exemplo", "qualtrics:exemplo", "stone:exemplo");
    # rótulo com espaço ("Clarity: Sul", "Xero: Sul",
    # "Stone: Sul") e nome sozinho seguem legítimos.
    "clarity", "matomo", "plausible", "statsig",
    "splitio", "vwo", "abtasty", "convert",
    "kameleoon", "growthbook", "flagsmith", "unleash",
    "configcat", "devcycle", "eppo", "gainsight",
    "userpilot", "justworks", "zenefits", "namely",
    "sesamehr", "kenjo", "kiwihr", "sagehr",
    "xero", "quickbooks", "freshbooks", "waveapps",
    "erpnext", "sage", "intacct", "billdotcom",
    "relay", "novo", "bluevine", "qualtrics",
    "xendit", "razorpay", "lemonway", "checkout",
    "stone", "cielo", "rede", "getnet",
    "safrapay", "vindi", "iugu", "asaas",
    "celcoin", "fitbank",
    # Atendimento/telefonia/mensagem, suporte/produto,
    # assinatura, RH/folha e ERP restantes também só recusam
    # na forma de esquema ("liveperson:exemplo",
    # "genesys:exemplo", "docusign:exemplo",
    # "paychex:exemplo", "dynamics365:exemplo"); rótulo com
    # espaço ("Liveperson: Sul", "Docusign: Sul",
    # "Paychex: Sul") e nome sozinho seguem legítimos.
    "liveperson", "genesys", "five9", "talkdesk",
    "nextiva", "sinch", "infobip", "kaleyra",
    "gupshup", "openphone", "justcall", "cloudtalk",
    "sakari", "textmagic", "eztexting", "simpletexting",
    "groove", "liveagent", "reamaze", "userlike",
    "helpshift", "uservoice", "canny", "prodpad",
    "airfocus", "forethought", "docusign", "hellosign",
    "pandadoc", "signnow", "adobesign", "dropboxsign",
    "ironclad", "contractbook", "adp", "ukg",
    "paychex", "paylocity", "ceridian", "dayforce",
    "dynamics365", "dolibarr", "tryton", "acumatica",
    "epicor",
    # CMS headless e agendamento/produtividade restantes também
    # só recusam na forma de esquema ("hygraph:exemplo",
    # "datocms:exemplo", "cal:exemplo", "motion:exemplo");
    # rótulo com espaço ("Hygraph: Sul", "Cal: Sul",
    # "Motion: Sul") e nome sozinho seguem legítimos.
    "hygraph", "datocms", "buttercms", "cal",
    "acuityscheduling", "chilipiper", "reclaim", "motion",
    "sunsama", "akiflow",
    # CMS/construtor, agendamento, bem-estar e serviços locais
    # restantes também só recusam na forma de esquema
    # ("builder:exemplo", "fresha:exemplo", "houzz:exemplo",
    # "booksy:exemplo"); rótulo com espaço ("Builder: Sul",
    # "Fresha: Sul", "Houzz: Sul", "Booksy: Sul") e nome
    # sozinho seguem legítimos.
    "builder", "tina", "when2meet", "fresha",
    "vagaro", "mindbody", "zenoti", "houzz",
    "thumbtack", "angi", "booksy", "treatwell",
    # Construtor, bem-estar e serviços locais restantes também
    # só recusam na forma de esquema ("duda:exemplo",
    # "glofox:exemplo", "taskrabbit:exemplo",
    # "phorest:exemplo"); rótulo com espaço ("Duda: Sul",
    # "Glofox: Sul", "Taskrabbit: Sul", "Phorest: Sul") e nome
    # sozinho seguem legítimos.
    "duda", "glofox", "classpass", "wellhub",
    "gympass", "taskrabbit", "bark", "checkatrade",
    "phorest", "squareup",
    # Agendamento, bem-estar/saúde e restaurante restantes
    # também só recusam na forma de esquema
    # ("schedulicity:exemplo", "strava:exemplo",
    # "calm:exemplo", "opentable:exemplo"); rótulo com
    # espaço ("Schedulicity: Sul", "Strava: Sul",
    # "Calm: Sul", "Opentable: Sul") e nome sozinho seguem
    # legítimos.
    "schedulicity", "vcita", "timely", "appointy",
    "supersaas", "strava", "peloton", "headspace",
    "calm", "betterhelp", "opentable", "resy",
    # Revisão follow-up 31: restaurante e bem-estar/saúde
    # restantes também só recusam na forma de esquema
    # ("sevenrooms:exemplo", "yelp:exemplo", "noom:exemplo",
    # "fitbit:exemplo"); rótulo com espaço
    # ("Sevenrooms: Sul", "Yelp: Sul", "Noom: Sul",
    # "Fitbit: Sul") e nome sozinho seguem legítimos.
    "sevenrooms", "tock", "yelp", "zomato",
    "noom", "myfitnesspal", "fitbit", "garmin",
    "whoop", "oura", "zwift", "runkeeper",
    # Viagem/hospedagem e entrega restantes também só recusam
    # na forma de esquema ("tripadvisor:exemplo",
    # "booking:exemplo", "airbnb:exemplo", "ifood:exemplo");
    # rótulo com espaço ("Tripadvisor: Sul", "Booking: Sul",
    # "Airbnb: Sul", "Ifood: Sul") e nome sozinho seguem
    # legítimos.
    "tripadvisor", "booking", "expedia", "airbnb",
    "vrbo", "skyscanner", "doordash", "grubhub",
    "deliveroo", "ifood", "rappi", "hostelworld",
    # Revisão follow-up 33: viagem, entrega, transporte e
    # marketplace restantes também só recusam na forma de
    # esquema ("priceline:exemplo", "kayak:exemplo",
    # "ubereats:exemplo", "uber:exemplo"); rótulo com espaço
    # ("Priceline: Sul", "Kayak: Sul", "Ubereats: Sul",
    # "Uber: Sul") e nome sozinho seguem legítimos.
    "priceline", "kayak", "agoda", "trivago",
    "ubereats", "justeat", "swiggy", "uber",
    "lyft", "bolt", "decolar", "shopee",
)


def _alternancia_esquemas(esquemas: tuple[str, ...]) -> str:
    return "|".join(
        re.escape(esquema)
        for esquema in sorted(esquemas, key=len, reverse=True)
    )


_RE_ESQUEMA_INEQUIVOCO = re.compile(
    r"(?i)\b(?:" + _alternancia_esquemas(_ESQUEMAS_INEQUIVOCOS) + r")"
    r"(?:_+\S|\s*[:\u2236\ua789;]\s*\S|[^\w\s\-'&+]\S)"
)
_RE_ESQUEMA_COM_ESPACO = re.compile(
    r"(?i)\b(?:" + _alternancia_esquemas(_ESQUEMAS_COM_ESPACO) + r")\s+\S"
)
_RE_ESQUEMA_PALAVRA_COMUM = re.compile(
    r"(?i)\b(?:"
    + _alternancia_esquemas(_ESQUEMAS_PALAVRA_COMUM)
    # Transporte extensível de esquema conhecido
    # ("git+foo:exemplo", "https+foo:exemplo",
    # "https-foo:exemplo", "file-foo:documento") é a mesma
    # forma de esquema; nome com mais ou hífen e espaço
    # ("Git+Foo Sul", "Git+SSH Sul", "Feed-Sul: Norte",
    # "HTTPS+Foo Sul") segue rótulo.
    + r"|web\+[a-z][a-z0-9+.-]*|ms-[a-z][a-z0-9-]*"
    + r"|(?:" + _alternancia_esquemas(
        _ESQUEMAS_INEQUIVOCOS + _ESQUEMAS_PALAVRA_COMUM
    ) + r")[-+][a-z0-9][a-z0-9+.-]*"
    # Fragmento/consulta colados ("file#documento",
    # "feed?exemplo"), ponto(s) antes dos dois-pontos
    # ("file.:documento", "file..:documento") e caminho ou
    # separador raro colado ("file/documento", "file\\documento",
    # "file~documento", "file*documento") são a mesma forma de
    # esquema; rótulo com espaço depois do separador
    # ("Feed: Sul", "Feed.: Sul", "Feed..: Sul"), atribuição
    # ("Data=2026") e pontuação de rótulo ("Feed!Sul",
    # "Feed+Sul", "Feed_Sul") seguem legítimos.
    r"|apple-[a-z][a-z0-9-]*)\.*[:\u2236\ua789;|#?/\\~^`*]\S"
)
# Esquema soletrado letra a letra com espaço, hífen ou sublinhado
# ("m a i l t o:contato", "h-t-t-p-s:exemplo", "f_t_p:exemplo") é a
# mesma URL ofuscada, inclusive esquema de duas letras soletrado
# ("t v:canal", "w s:exemplo"); palavra soletrada sem dois-pontos
# colado no valor segue rótulo legítimo.
_RE_ESQUEMA_SOLETRADO = re.compile(
    r"(?i)(?<![^\W_])(?:"
    + "|".join(
        r"(?:\s+|[-_])".join(re.escape(letra) for letra in esquema)
        for esquema in sorted(
            _ESQUEMAS_INEQUIVOCOS + _ESQUEMAS_PALAVRA_COMUM,
            key=len,
            reverse=True,
        )
        if len(esquema) >= 2 and esquema.isalpha()
    )
    + r")\s*[:;]\s*\S"
)
# Host numérico curto também é contato/URL, não rótulo: IPv4
# ("10.0.0.1", "127.0.0.1:8080"), IPv6 comprimido com dígito
# ("::1", "[::1]", "fe80::1") e "localhost" com porta ou caminho.
# Versão de três partes ("Versão 1.2.3") e de quatro anunciada como
# versão ("Versão 1.2.3.4"), hora ("12:30:45"), corrida de
# dois-pontos entre letras ("Aurora::Sul") e "Localhost Sul" ou
# "Localhost: Sul" seguem legítimos.
_RE_IPV4 = re.compile(
    r"(?i)(?<!vers\u00e3o )(?<!versao )(?<!version )(?<!v )"
    # Ponto final, parte extra ou zero à esquerda no primeiro octeto
    # ("127.0.0.1.", "1.2.3.4.5", "0177.0.0.1") não escondem o host.
    r"(?<![\w.])\d{1,4}(?:\.\d{1,3}){3,}(?![\w])"
    # IPv4 privado/loopback curto de três partes ("192.168.1",
    # "10.0.1", "127.0.1") e loopback de duas ("127.1"); versão
    # anunciada ("Versão 10.0.1") e "Projeto 10.0" seguem legítimos.
    r"|(?<!vers\u00e3o )(?<!versao )(?<!version )(?<!v )"
    r"(?<![\w.])(?:(?:10|127)\.\d{1,3}\.\d{1,3}"
    r"|(?:192\.168|169\.254|172\.(?:1[6-9]|2\d|3[01]))"
    # Ponto final de host ("127.1.", "10.0.1.", "192.168.1.")
    # não esconde o IPv4 curto; versão anunciada com ponto
    # final ("Versão 10.0.1.") segue legítima.
    r"\.\d{1,3}|127\.\d{1,3})\.?((?![\w.]))"
    # IPv4 em hexadecimal de 32 bits ("0x7f000001").
    r"|(?<![\w.])0x[0-9a-f]{8}(?![\w])"
)
_RE_IPV6_COMPRIMIDO = re.compile(r"(?i)[0-9a-f:]*::[0-9a-f:]*")
# IPv6 completo sem compressão ("fe80:0:0:0:1",
# "2001:db8:0:0:0:0:0:1") exige letra hexadecimal para não
# confundir com hora/enumeração só de dígitos; entre colchetes,
# grupo só de dígitos também é host ("[1:2:3:4:5:6:7:8]").
_RE_IPV6_COMPLETO = re.compile(
    r"(?i)(?<![\w:])(?:[0-9a-f]{1,4}:){3,}[0-9a-f]{1,4}(?![\w:])"
)
_RE_IPV6_COLCHETES = re.compile(
    r"(?i)\[(?:[0-9a-f]{1,4}:){2,}[0-9a-f]{1,4}\]"
)
_RE_LOCALHOST = re.compile(
    # "localhost" com pontuação de host colada ou no fim
    # ("localhost.", "localhost:", "localhost/", "localhost?",
    # "localhost,8080", "localhost_8080") e nome de host local
    # conhecido ("ip6-localhost", "broadcasthost"), a forma
    # com dígito ("localhost6:8080"), hífen com porta
    # ("localhost-8080", "localhost6-8080") e a grafia
    # hifenizada ("local-host:8080") são o mesmo host;
    # "Localhost Sul", "Localhost: Sul" e "Local-Host: Sul"
    # seguem legítimos.
    r"(?i)(?<!\w)(?:(?:localhost|local-host|local_host|localdomain"
    r"|loopback)\d*"
    r"(?:\.\d|[,_-]\d|[-_.]{2,}\d"
    # Outra pontuação colada na porta ("localhost+8080",
    # "localhost=8080", "localhost~8080") e grafia com
    # sublinhado ou domínio local ("local_host:8080",
    # "localdomain:8080") são o mesmo host; rótulo com espaço
    # ("Localdomain: Sul", "Localhost+ Sul") segue legítimo.
    # Fechamento colado na porta ("localhost)8080",
    # "localhost]8080"), separador repetido antes da porta
    # ("localhost--8080", "localhost..8080") ou dos dois-pontos
    # ("localhost..:8080", "localhost-:8080") e nome "loopback"
    # com porta ("loopback:8080") são o mesmo host; rótulo com
    # espaço ("Loopback: Sul", "Localhost-: Sul",
    # "Localhost..: Sul", "Localhost) Sul"), nome sozinho e ano
    # ("Loopback: 2026", "Localhost) 2026") seguem legítimos.
    r"|[,+=~*!$%^&([{<\\'\"`>)\]}._/#?;:@-]+\d"
    # Pontuação mista repetida colada na porta
    # ("localhost-=8080", "localhost!.8080", "localhost-_8080")
    # é o mesmo host; travessão de ano ("Localhost—2026") e
    # rótulo com espaço seguem legítimos.
    # Pontuação antes dos dois-pontos da porta
    # ("localhost+:8080", "localhost):8080",
    # "localhost=:8080") e pontuação repetida colada na porta
    # ("localhost++8080", "localhost))8080",
    # "localhost,,8080") são o mesmo host; rótulo com espaço
    # ("Localhost+: Sul", "Localhost++ Sul") e ano espaçado
    # seguem legítimos.
    r"|[,+=~*!$%^&([{<\\'\"`>)\]}._/#?@-]+[:;|]\S"
    r"|[-_.]*(?:[:;|]\S|[?#]\S|/\S|[:;|/?#.]$))"
    r"|(?:ip6-localhost|ip6-loopback|broadcasthost)(?![\w-])"
    # Porta espaçada depois dos dois-pontos ("localhost: 8080",
    # "localhost :443") é o mesmo host; ano de quatro dígitos
    # ("Localhost: 2026") e rótulo com espaço ("Localhost: Sul")
    # seguem legítimos.
    r"|(?:localhost|local-host|local_host|localdomain|loopback)"
    r"\d*\s*:\s*"
    r"(?:\d{1,3}|1[0-8]\d{2}|2[1-9]\d{2}|[3-9]\d{3}"
    r"|[1-6]\d{4})(?![\w])"
    # Mesma porta espaçada com outra pontuação de host
    # ("localhost; 8080", "localhost, 8080", "localhost_ 8080");
    # ano ("Localhost, 2026") e rótulo ("Localhost; Sul")
    # seguem legítimos.
    # Idem com ponto ou outra pontuação e porta espaçada
    # ("localhost. 8080", "localhost+ 8080",
    # "localhost= 8080"); ano ("Localhost. 2026",
    # "Localhost+ 2026") e rótulo ("Localhost+ Sul") seguem
    # legítimos.
    # Pontuação mista ou repetida espaçada antes da porta
    # ("localhost - = 8080", "localhost ! . 8080",
    # "localhost -= 8080", "localhost - =8080",
    # "localhost.. 8080", "localhost - - 8080",
    # "localhost : : 8080", "localhost,, 8080") é o mesmo host;
    # ano espaçado ("Localhost - - 2026", "Localhost . . 2026")
    # e rótulo ("Localhost -= Sul", "Localhost: : Sul") seguem
    # legítimos.
    r"|(?:localhost|local-host|local_host|localdomain|loopback)\d*"
    r"\s*(?:[,;|/?#_.\-+=~*!$%^&([{<\\'\"`>)\]}:]\s*)+"
    r"(?:\d{1,3}|1[0-8]\d{2}|2[1-9]\d{2}|[3-9]\d{3}"
    r"|[1-6]\d{4})(?![\w])"
    # Porta só com espaço ("localhost 8080", "loopback 443",
    # "localdomain 80") é o mesmo host; ano ("Localhost 2026",
    # "Localhost 1999"), enumeração curta ("Localhost 1",
    # "Localhost 12") e nome sozinho ou com rótulo
    # ("Localhost Sul") seguem legítimos.
    r"|(?:localhost|local-host|local_host|localdomain|loopback)\d*"
    r"\s+(?:[8-9]\d|\d{3}|1[0-8]\d{2}|2[1-9]\d{2}|[3-9]\d{3}"
    r"|[1-6]\d{4})(?![\w]))"
)
# Endereço MAC ("00:11:22:33:44:55", "aa-bb-cc-dd-ee-ff") é
# identificador de host, não rótulo; hora ("Hora 12:30:45") e
# enumeração de poucos grupos ("Fase 01:02:03:04") seguem
# legítimas.
_RE_MAC = re.compile(
    # Seis a oito grupos é MAC/EUI-64 ("aa-bb-cc-dd-ee-ff-00-11");
    # enumeração curta ("Fase aa-bb-cc") segue legítima.
    r"(?i)(?<![\w:-])(?:[0-9a-f]{2}[:-]){5,7}[0-9a-f]{2}(?![\w:-])"
    # Mesmo endereço com sublinhado ("00_11_22_33_44_55",
    # "aa_bb_cc_dd_ee_ff_00_11") ou agrupado de quatro com
    # dois-pontos, hífen ou sublinhado ("0011:2233:4455",
    # "aabb-ccdd-eeff", "aabb_ccdd_eeff"); enumeração curta
    # ("Fase 0011:2233", "Fase aabb-ccdd") segue legítima.
    r"|(?<![\w:-])(?:[0-9a-f]{2}_){5,7}[0-9a-f]{2}(?![\w:-])"
    r"|(?<![\w:-])(?:[0-9a-f]{4}[:\-_+]){2}[0-9a-f]{4}(?![\w:-])"
    # Mesmo endereço com mais ou espaço entre os grupos
    # ("aa+bb+cc+dd+ee+ff", "aa bb cc dd ee ff",
    # "aabb+ccdd+eeff", "aabb ccdd eeff"); enumeração curta
    # ("Fase aa+bb", "Fase aa bb cc", "Fase aabb ccdd") segue
    # legítima.
    r"|(?<![\w:-])(?:[0-9a-f]{2}\+){5,7}[0-9a-f]{2}(?![\w:-])"
    r"|(?<![\w:-])(?:[0-9a-f]{2} ){5,7}[0-9a-f]{2}(?![\w:-])"
    r"|(?<![\w:-])(?:[0-9a-f]{4} ){2}[0-9a-f]{4}(?![\w:-])"
    # Mesmo endereço com e-comercial ou aspas simples entre os
    # grupos ("aa&bb&cc&dd&ee&ff", "aa'bb'cc'dd'ee'ff",
    # "aabb&ccdd&eeff"), espaço duplo ("aa  bb  cc  dd  ee  ff",
    # "aabb  ccdd  eeff") ou agrupado numérico com outro
    # separador ("0011~2233~4455", "0011/2233/4455",
    # "0011=2233=4455"); enumeração curta ("Fase aa&bb",
    # "Fase aa  bb  cc", "Fase 0011/2233", "Valores 1000/2000")
    # e e-comercial/aspas de rótulo seguem legítimos.
    r"|(?<![\w:-])(?:[0-9a-f]{2}[&']){5,7}[0-9a-f]{2}(?![\w:-])"
    r"|(?<![\w:-])(?:[0-9a-f]{4}[&']){2}[0-9a-f]{4}(?![\w:-])"
    r"|(?<![\w:-])(?:[0-9a-f]{2} {2,}){5,7}[0-9a-f]{2}(?![\w:-])"
    r"|(?<![\w:-])(?:[0-9a-f]{4} {2,}){2}[0-9a-f]{4}(?![\w:-])"
    r"|(?<![\w:-])(?:[0-9a-f]{4}[~=/\\|;*?#!$%^<>\[\]{}()\"'`]){2}"
    r"[0-9a-f]{4}(?![\w:-])"
    # Mesmo endereço com separador misto, repetido ou espaçado
    # ("aa bb-cc dd-ee ff", "aa-bb cc-dd ee-ff",
    # "aa--bb--cc--dd--ee--ff", "aa__bb__cc__dd__ee__ff",
    # "aa - bb - cc - dd - ee - ff", "aa : bb : cc : dd : ee : ff",
    # "aa_ bb_ cc_ dd_ ee_ ff", "aabb ccdd-eeff",
    # "aabb--ccdd--eeff"); enumeração curta ("Fase aa bb-cc",
    # "Fase aa--bb", "Fase aabb--ccdd") segue legítima.
    r"|(?<![\w:-])(?:[0-9a-f]{2}(?:--|__|\+\+|_ | - | : |[ -]|  )){5,7}"
    r"[0-9a-f]{2}(?![\w:-])"
    r"|(?<![\w:-])(?:[0-9a-f]{4}(?:--|__|\+\+|_ | - | : |[-_ ]|  )){2}"
    r"[0-9a-f]{4}(?![\w:-])"
    # Mesmo endereço com outra pontuação espaçada, mista ou
    # repetida ("aa , bb , cc , dd , ee , ff",
    # "aa | bb | cc | dd | ee | ff",
    # "aa . . bb . . cc . . dd . . ee . . ff",
    # "aa - . bb - . cc - . dd - . ee - . ff",
    # "aabb , ccdd , eeff", "aabb . . ccdd . . eeff");
    # enumeração curta ("Fase aa , bb , cc",
    # "Fase aabb , ccdd") e hora ("Hora 12 , 30 , 45")
    # seguem legítimas.
    r"|(?<![\w:-])(?:[0-9a-f]{2} [.,;|/\\*~!=<>?#$%^&()\[\]{}'\"`+:-] ){5,7}"
    r"[0-9a-f]{2}(?![\w:-])"
    r"|(?<![\w:-])(?:[0-9a-f]{2}(?: [.,;|/\\*~!=<>?#$%^&()\[\]{}'\"`+:-]){2,} ){5,7}"
    r"[0-9a-f]{2}(?![\w:-])"
    r"|(?<![\w:-])(?:[0-9a-f]{4} [.,;|/\\*~!=<>?#$%^&()\[\]{}'\"`+:-] ){2}"
    r"[0-9a-f]{4}(?![\w:-])"
    r"|(?<![\w:-])(?:[0-9a-f]{4}(?: [.,;|/\\*~!=<>?#$%^&()\[\]{}'\"`+:-]){2,} ){2}"
    r"[0-9a-f]{4}(?![\w:-])"
    # Mesmo endereço com pontuação mista colada entre espaços
    # ("aa ., bb ., cc ., dd ., ee ., ff",
    # "aa .,. bb .,. cc .,. dd .,. ee .,. ff",
    # "aabb ., ccdd ., eeff"); enumeração curta
    # ("Fase aa ., bb ., cc", "Fase aabb ., ccdd") e hora
    # ("Hora 12 ., 30 ., 45") seguem legítimas.
    r"|(?<![\w:-])(?:[0-9a-f]{2} [.,;|/\\*~!=<>?#$%^&()\[\]{}'\"`+:-]{2,} ){5,7}"
    r"[0-9a-f]{2}(?![\w:-])"
    r"|(?<![\w:-])(?:[0-9a-f]{4} [.,;|/\\*~!=<>?#$%^&()\[\]{}'\"`+:-]{2,} ){2}"
    r"[0-9a-f]{4}(?![\w:-])"
)
# IPv4 restante do mesmo mecanismo: octeto hexadecimal ou
# binário ("0x7f.0.0.1", "127.0x0.0.1", "0x7f.1",
# "127.0b0.0.1"; binário sem ponto, "0b1010 Sul", segue
# legítimo), loopback octal curto
# ("0177.1") e privado/loopback com ponto-e-vírgula ou pipe no
# lugar do ponto ("127;0;0;1", "10|0|0|1"); enumeração com
# ponto-e-vírgula ("Fases 1;2;3;4") e versão anunciada seguem
# legítimas, e IPv4 com ponto espaçado ("8 . 8 . 8 . 8") fecha
# na cópia sem espaço ao redor do ponto, como o domínio espaçado.
_RE_IPV4_HEX_OCTETO = re.compile(
    r"(?i)(?<![\w.])(?:0x[0-9a-f]{1,2}|0b[01]{1,8}|\d{1,3})"
    r"(?:\.(?:0x[0-9a-f]{1,2}|0b[01]{1,8}|\d{1,3})){1,3}(?![\w.])"
)
_RE_IPV4_RESTANTE = re.compile(
    r"(?i)(?<![\w.])0[0-7]{2,3}\.\d{1,3}(?![\w.])"
    # Privado/loopback com outro separador no lugar do ponto
    # ("127;0;0;1", "127_0_0_1", "10-0-0-1", "127+0+0+1",
    # "10~0~0~1", "192*168*1*1", "127/0/0/1", "10=0=0=1") e
    # curto de três partes ("127_0_1", "10+0+1", "127-0-1");
    # data ("2026-12-18"), placar de duas partes
    # ("Placar 10-1"), soma de duas partes ("Soma 127+1"),
    # atribuição ("Data=2026") e enumeração comum seguem
    # legítimos.
    # Separador repetido colado também é o mesmo separador
    # ("127--0--0--1", "127++0++0++1", "127((0((0((1");
    # placar/soma de duas partes ("Placar 10--1",
    # "Soma 127++1") seguem legítimos.
    r"|(?<![\w.])(?:(?:10|127)[,;|_+~*!$%^&/\\?#=<>\-()\[\]{}'\"`]+\d{1,3}"
    r"(?:[,;|_+~*!$%^&/\\?#=<>\-()\[\]{}'\"`]+\d{1,3}){1,2}"
    r"|(?:192[,;|_+~*!$%^&/\\?#=<>\-()\[\]{}'\"`]+168"
    r"|169[,;|_+~*!$%^&/\\?#=<>\-()\[\]{}'\"`]+254"
    r"|172[,;|_+~*!$%^&/\\?#=<>\-()\[\]{}'\"`]+(?:1[6-9]|2\d|3[01]))"
    r"[,;|_+~*!$%^&/\\?#=<>\-()\[\]{}'\"`]+\d{1,3}"
    r"(?:[,;|_+~*!$%^&/\\?#=<>\-()\[\]{}'\"`]+\d{1,3})?"
    # Curto de duas partes só com separador de host
    # ("127_1", "127;1"); placar/soma ("Placar 10-1",
    # "Soma 127+1") seguem legítimos.
    r"|(?:10|127)[;|_]\d{1,3}"
    # Dois-pontos em quatro partes privadas ou loopback
    # curto ("127:0:0:1", "192:168:1:1", "127:1"); hora
    # ("Hora 12:30:45", "10:20:30:40") e enumeração
    # seguem legítimas.
    r"|(?:127:\d{1,3}:\d{1,3}:\d{1,3}"
    r"|(?:192:168|169:254|172:(?:1[6-9]|2\d|3[01]))"
    r":\d{1,3}(?::\d{1,3})?|127:\d{1,3})"
    # Separador espaçado em quatro partes privadas
    # ("127 - 0 - 0 - 1", "127 _ 0 _ 0 _ 1",
    # "127 , 0 , 0 , 1"); enumeração espaçada comum
    # ("Fases 1 - 2 - 3 - 4") e placar ("Placar 10 - 1")
    # seguem legítimos.
    # Idem com outro separador espaçado
    # ("127 + 0 + 0 + 1", "127 / 0 / 0 / 1",
    # "127 * 0 * 0 * 1", "127 = 0 = 0 = 1") e dois-pontos
    # espaçados só no privado não-hora
    # ("127 : 0 : 0 : 1", "192 : 168 : 1 : 1"); soma de duas
    # partes ("Soma 127 + 1"), enumeração espaçada comum
    # ("Fases 1 + 2 + 3 + 4") e hora espaçada
    # ("Hora 12 : 30 : 45", "10 : 20 : 30 : 40") seguem
    # legítimas. Colchete/aspas colados também são o mesmo
    # separador ("127(0(0(1", "127[0[0[1", "127'0'0'1");
    # enumeração com parênteses e aspas de rótulo seguem
    # legítimas.
    r"|(?:(?:10|127)(?:\s+[-_,;|+/\\*~!=<>?#$%^&()\[\]{}'\"`]"
    r"\s+\d{1,3}){3}"
    r"|(?:192\s+[-_,;|+/\\*~!=<>?#$%^&()\[\]{}'\"`]\s+168"
    r"|169\s+[-_,;|+/\\*~!=<>?#$%^&()\[\]{}'\"`]\s+254"
    r"|172\s+[-_,;|+/\\*~!=<>?#$%^&()\[\]{}'\"`]"
    r"\s+(?:1[6-9]|2\d|3[01]))"
    r"(?:\s+[-_,;|+/\\*~!=<>?#$%^&()\[\]{}'\"`]\s+\d{1,3}){1,2}"
    r"|127(?:\s+:\s+\d{1,3}){3}"
    r"|(?:192\s+:\s+168|169\s+:\s+254"
    r"|172\s+:\s+(?:1[6-9]|2\d|3[01]))"
    r"(?:\s+:\s+\d{1,3}){1,2}"
    # Separador espaçado repetido ("127 - - 0 - - 0 - - 1",
    # "127 + + 0 + + 0 + + 1", "127 $ $ 0 $ $ 0 $ $ 1",
    # "127 : : 0 : : 0 : : 1", "172 - - 16 - - 0 - - 1"),
    # cifrão espaçado ("127 $ 0 $ 0 $ 1"), vírgula repetida
    # colada ("127,,0,,0,,1") e só espaço, inclusive duplo,
    # entre as quatro
    # partes privadas/loopback ("127 0 0 1", "10 0 0 1",
    # "172 16 0 1") são o mesmo host; enumeração comum
    # ("Fases 1 2 3 4", "Fases 1 - - 2 - - 3 - - 4"), versão
    # anunciada ("Versão 10 0 0 1", "Versão 10.0.1."), placar
    # e soma de duas partes seguem legítimos.
    r"|(?:(?:10|127)(?:\s+(?:[-_,;|+/\\*~!=<>?#$%^&()\[\]{}'\"`:]\s+){2,}"
    r"\d{1,3}){3}"
    r"|(?:192\s+(?:[-_,;|+/\\*~!=<>?#$%^&()\[\]{}'\"`:]\s+){2,}168"
    r"|169\s+(?:[-_,;|+/\\*~!=<>?#$%^&()\[\]{}'\"`:]\s+){2,}254"
    r"|172\s+(?:[-_,;|+/\\*~!=<>?#$%^&()\[\]{}'\"`:]\s+){2,}"
    r"(?:1[6-9]|2\d|3[01]))"
    r"(?:\s+(?:[-_,;|+/\\*~!=<>?#$%^&()\[\]{}'\"`:]\s+){2,}"
    r"\d{1,3}){2})"
    # Ponto espaçado repetido ("127 . . 0 . . 0 . . 1",
    # "192 . . 168 . . 1 . . 1") é o mesmo separador; versão
    # anunciada ("Versão 10 . . 0 . . 0 . . 1") segue legítima.
    r"|(?<!vers\u00e3o )(?<!versao )(?<!version )(?<!v )"
    r"(?:(?:10|127)(?:\s+\.\s+\.\s+\d{1,3}){3}"
    r"|(?:192\s+\.\s+\.\s+168|169\s+\.\s+\.\s+254"
    r"|172\s+\.\s+\.\s+(?:1[6-9]|2\d|3[01]))"
    r"(?:\s+\.\s+\.\s+\d{1,3}){2})"
    # Ponto misto espaçado ("127 -. 0 -. 0 -. 1",
    # "127 . - 0 . - 0 . - 1", "127 - . 0 - . 0 - . 1",
    # "192 -. 168 -. 1 -. 1") é o mesmo separador; versão
    # anunciada ("Versão 10 -. 0 -. 0 -. 1"), enumeração
    # ("Fases 1 -. 2 -. 3 -. 4"), placar ("Placar 10-.1") e
    # soma de duas partes ("Soma 127 -. 1") seguem legítimos.
    r"|(?<!vers\u00e3o )(?<!versao )(?<!version )(?<!v )"
    r"(?:(?:10|127)(?:\s+(?:[-.,;|_+/\\\\*~!=<>?#$%^&()\[\]{}'\"`:]\s*){2,}\d{1,3}){3}"
    r"|(?:192\s+(?:[-.,;|_+/\\\\*~!=<>?#$%^&()\[\]{}'\"`:]\s*){2,}168"
    r"|169\s+(?:[-.,;|_+/\\\\*~!=<>?#$%^&()\[\]{}'\"`:]\s*){2,}254"
    r"|172\s+(?:[-.,;|_+/\\\\*~!=<>?#$%^&()\[\]{}'\"`:]\s*){2,}"
    r"(?:1[6-9]|2\d|3[01]))"
    r"(?:\s+(?:[-.,;|_+/\\\\*~!=<>?#$%^&()\[\]{}'\"`:]\s*){2,}\d{1,3}){2})"
    # Ponto misto colado ("127-.0-.0-.1", "127.-0.-0.-1",
    # "127;.0;.0;.1", "192-.168-.1-.1") é o mesmo separador;
    # versão anunciada ("Versão 10-.0-.0-.1"), placar
    # ("Placar 10-.1") e soma de duas partes ("Soma 127-.1")
    # seguem legítimos.
    r"|(?<!vers\u00e3o )(?<!versao )(?<!version )(?<!v )"
    r"(?:(?:10|127)(?:[-.;,|_+/\\\\*~!=<>?#$%^&()\[\]{}'\"`:]{2,}\d{1,3}){3}"
    r"|(?:192[-.;,|_+/\\\\*~!=<>?#$%^&()\[\]{}'\"`:]{2,}168"
    r"|169[-.;,|_+/\\\\*~!=<>?#$%^&()\[\]{}'\"`:]{2,}254"
    r"|172[-.;,|_+/\\\\*~!=<>?#$%^&()\[\]{}'\"`:]{2,}"
    r"(?:1[6-9]|2\d|3[01]))"
    r"(?:[-.;,|_+/\\\\*~!=<>?#$%^&()\[\]{}'\"`:]{2,}\d{1,3}){2})"
    r"|(?<!vers\u00e3o )(?<!versao )(?<!version )(?<!v )"
    r"(?:(?:10|127)(?: +\d{1,3}){3}"
    r"|(?:192 +168|169 +254|172 +(?:1[6-9]|2\d|3[01]))"
    r"(?: +\d{1,3}){2})))(?![\w])"
)
# Rótulo punycode ("xn--exemplo") é nome de host codificado, não
# rótulo; "xn--" sozinho segue símbolo legítimo.
_RE_PUNYCODE = re.compile(r"(?i)(?<![^\W_])xn--[^\W_]")


def _tem_ipv4_hex_octeto(texto: str) -> bool:
    return any(
        "0x" in trecho.casefold() or "0b" in trecho.casefold()
        for trecho in _RE_IPV4_HEX_OCTETO.findall(texto)
    )


# Separador codificado colado no valor é o mesmo separador:
# percentual ("contato%40exemplo", "file%3adocumento",
# "exemplo%2ecom", inclusive codificado duas vezes
# "contato%2540exemplo") e entidade HTML nomeada ou numérica
# ("https&colon;exemplo", "contato&commat;exemplo",
# "exemplo&period;com", "file&#58;documento"). Codificação
# espaçada ("Projeto %40 Sul", "Nota &colon; Sul"), percentual
# comum ("Desconto 50%", "Taxa 10% Sul") e e-comercial de rótulo
# ("R&D Sul", "AT&T") seguem legítimos: só decodifica o que está
# colado em caractere não-espaço de pelo menos um lado, e só
# para ASCII imprimível, repetindo para a codificação dupla.
_ENTIDADES_SEPARADOR = {
    "colon": ":", "commat": "@", "period": ".", "sol": "/",
    "bsol": "\\", "semi": ";", "vert": "|", "num": "#",
    "quest": "?", "amp": "&", "lowbar": "_", "ast": "*",
    # Separador nomeado restante ("https&equals;exemplo",
    # "https&lpar;exemplo", "https&Tab;exemplo") decodifica
    # igual; espaçado dos dois lados segue legítimo e
    # atribuição de palavra comum ("file&equals;documento",
    # "Data=2026") não vira esquema.
    "plus": "+", "equals": "=", "comma": ",", "lpar": "(",
    "rpar": ")", "lsqb": "[", "rsqb": "]", "lcub": "{",
    "rcub": "}", "dollar": "$", "percnt": "%", "excl": "!",
    "tilde": "~", "grave": "`", "apos": "'", "quot": '"',
    "lt": "<", "gt": ">", "hyphen": "-", "dash": "-",
    "Hat": "^", "Tab": "\t", "NewLine": "\n",
    # Entidade nomeada restante do mesmo separador
    # ("https&verbar;exemplo", "https&horbar;exemplo",
    # "mailto&UnderBar;contato", "https&midast;exemplo");
    # espaçada dos dois lados ("Nota &verbar; Sul") segue
    # legítima.
    "verbar": "|", "horbar": "-", "UnderBar": "_",
    "midast": "*", "star": "*",
    # Entidade real restante do mesmo separador
    # ("https&frasl;exemplo", "https&setminus;exemplo",
    # "https&ratio;exemplo"); espaçada dos dois lados
    # ("Nota &frasl; Sul", "Nota &ratio; Sul") segue legítima.
    "frasl": "/", "setminus": "\\", "smallsetminus": "\\",
    "ssetmn": "\\", "bsolhsub": "\\", "suphsol": "/",
    "solbar": "/", "solb": "/", "bsolb": "\\",
    "ratio": ":", "proportion": "::",
    # Entidade real restante do mesmo separador, inclusive
    # apelido de entidade conhecida ("https&parallel;exemplo",
    # "https&middot;exemplo", "https&lbrace;exemplo",
    # "https&mdash;exemplo", "https&prime;exemplo"); espaçada
    # dos dois lados ("Nota &middot; Sul") e pontuação de
    # rótulo colada em palavra comum ("Feed&middot;Sul")
    # seguem legítimas.
    "parallel": "∥", "middot": "·",
    "centerdot": "·", "sdot": "⋅", "circ": "∘",
    "sim": "∼", "macr": "¯", "oline": "‾",
    "mdash": "—", "ndash": "–", "hellip": "…",
    "mldr": "…", "bull": "•", "bullet": "•",
    "laquo": "«", "raquo": "»", "lsaquo": "‹",
    "rsaquo": "›", "prime": "′", "Prime": "″",
    "deg": "°", "para": "¶", "sect": "§",
    "dagger": "†", "Dagger": "‡", "permil": "‰",
    "pertenk": "‱", "lbrace": "{", "rbrace": "}",
    "lbrack": "[", "rbrack": "]", "lparen": "(", "rparen": ")",
    "lang": "⟨", "rang": "⟩", "langle": "⟨",
    "rangle": "⟩", "vellip": "⋮", "ctdot": "⋯",
    "utdot": "⋰", "dtdot": "⋱", "compfn": "∘",
    "smallcircle": "∘", "ring": "˚",
    "acute": "´", "cedil": "¸", "uml": "¨",
    "breve": "˘", "dot": "˙",
    "die": "¨",
    # Entidade real restante de símbolo/matemática/moeda
    # ("https&infin;exemplo", "https&ne;exemplo",
    # "https&times;exemplo", "https&copy;exemplo",
    # "https&euro;exemplo", "mailto&infin;contato"); espaçada
    # dos dois lados ("Nota &infin; Sul", "Nota &copy; Sul") e
    # pontuação de rótulo colada em palavra comum
    # ("Feed&infin;Sul", "Feed&copy;Sul") seguem legítimas.
    "infin": "∞", "ne": "≠", "le": "≤", "ge": "≥",
    "times": "×", "divide": "÷", "minus": "−", "plusmn": "±",
    "brvbar": "¦", "copy": "©", "reg": "®", "trade": "™",
    "euro": "€", "pound": "£", "yen": "¥", "cent": "¢",
    "curren": "¤", "iexcl": "¡", "iquest": "¿", "not": "¬",
    "shy": "\u00ad", "forall": "∀", "exist": "∃",
    "empty": "∅", "nabla": "∇", "isin": "∈", "notin": "∉",
    "ni": "∋", "lowast": "∗", "prop": "∝", "ang": "∠",
    "and": "∧", "or": "∨", "cap": "∩", "cup": "∪",
    "there4": "∴", "cong": "≅", "sub": "⊂", "sup": "⊃",
    "nsub": "⊄", "sube": "⊆", "supe": "⊇", "ominus": "⊖",
    "lceil": "⌈", "rceil": "⌉", "lfloor": "⌊", "rfloor": "⌋",
    "loz": "◊", "spades": "♠", "clubs": "♣", "hearts": "♥",
    "diams": "♦", "sum": "∑", "prod": "∏", "radic": "√", "int": "∫",
    "asymp": "≈", "equiv": "≡", "oplus": "⊕", "otimes": "⊗",
    "perp": "⊥",
    # Entidade grega, de seta, símbolo, espaço ou largura zero
    # restante ("https&alpha;exemplo", "https&rarr;exemplo",
    # "https&check;exemplo", "https&ensp;exemplo",
    # "https&zwnj;exemplo") decodifica como separador na cópia
    # de detecção; espaçada dos dois lados
    # ("Nota &alpha; Sul", "Nota &rarr; Sul") e pontuação de
    # rótulo colada em palavra comum ("Feed&alpha;Sul",
    # "Feed&rarr;Sul", "Cursor&ensp;Sul") seguem legítimas.
    "alpha": "·", "beta": "·", "gamma": "·", "delta": "·",
    "epsilon": "·", "zeta": "·", "eta": "·", "theta": "·",
    "iota": "·", "kappa": "·", "lambda": "·", "mu": "·",
    "nu": "·", "xi": "·", "omicron": "·", "pi": "·",
    "rho": "·", "sigma": "·", "sigmaf": "·", "tau": "·",
    "upsilon": "·", "phi": "·", "chi": "·", "psi": "·",
    "omega": "·", "thetasym": "·", "upsih": "·", "piv": "·",
    "varepsilon": "·", "vartheta": "·", "varpi": "·",
    "varrho": "·", "varsigma": "·", "varphi": "·",
    "Alpha": "·", "Beta": "·", "Gamma": "·", "Delta": "·",
    "Epsilon": "·", "Zeta": "·", "Eta": "·", "Theta": "·",
    "Iota": "·", "Kappa": "·", "Lambda": "·", "Mu": "·",
    "Nu": "·", "Xi": "·", "Omicron": "·", "Pi": "·",
    "Rho": "·", "Sigma": "·", "Tau": "·", "Upsilon": "·",
    "Phi": "·", "Chi": "·", "Psi": "·", "Omega": "·",
    "larr": "←", "uarr": "↑", "rarr": "→", "darr": "↓",
    "harr": "↔", "crarr": "↵", "lArr": "⇐", "uArr": "⇑",
    "rArr": "⇒", "dArr": "⇓", "hArr": "⇔",
    "leftarrow": "←", "uparrow": "↑", "rightarrow": "→",
    "downarrow": "↓", "leftrightarrow": "↔",
    "hookleftarrow": "↩", "hookrightarrow": "↪",
    "mapsto": "↦", "alefsym": "·", "weierp": "℘",
    "image": "·", "real": "·", "check": "✓",
    "checkmark": "✓", "cross": "✗", "starf": "★",
    "sung": "♪", "female": "♀", "male": "♂", "flat": "♭",
    "natural": "♮", "sharp": "♯", "clubsuit": "♣",
    "heartsuit": "♥", "spadesuit": "♠", "diamondsuit": "♦",
    "lozenge": "◊", "square": "□", "triangle": "▵",
    "bigcirc": "○", "circledast": "⊛", "circledcirc": "⊚",
    "circleddash": "⊝", "boxplus": "⊞", "boxminus": "⊟",
    "boxtimes": "⊠", "ordf": "·", "ordm": "·", "micro": "·",
    "ensp": " ", "emsp": " ", "thinsp": " ", "hairsp": " ",
    "nbsp": " ", "numsp": " ", "puncsp": " ",
    "MediumSpace": " ", "ThickSpace": " ", "ThinSpace": " ",
    "VeryThinSpace": " ", "zwnj": "·", "zwj": "·",
    "lrm": "·", "rlm": "·", "ZeroWidthSpace": "·",
    "zwsp": "·", "zwnbsp": "·",
    # Entidade restante de seta diagonal, símbolo, fração,
    # sobrescrito ou letra latina acentuada
    # ("https&nearr;exemplo", "https&envelope;exemplo",
    # "https&frac12;exemplo", "https&agrave;exemplo") decodifica
    # como separador na cópia de detecção; espaçada dos dois
    # lados ("Nota &nearr; Sul", "Nota &agrave; Sul") e
    # pontuação de rótulo colada em palavra comum
    # ("Feed&nearr;Sul", "Feed&agrave;Sul") seguem legítimas.
    "nearr": "·", "searr": "·", "swarr": "·", "nwarr": "·",
    "envelope": "·", "bigstar": "·", "sun": "·", "moon": "·",
    "cloud": "·", "umbrella": "·", "snowman": "·", "pencil": "·",
    "scissors": "·", "heart": "·", "frac12": "·", "frac14": "·",
    "frac34": "·", "sup1": "·", "sup2": "·", "sup3": "·",
    "agrave": "·", "eacute": "·", "ccedil": "·", "atilde": "·",
    "ouml": "·", "szlig": "·", "aelig": "·", "oslash": "·",
    "aring": "·", "eth": "·", "thorn": "·", "yuml": "·",
    # Entidade restante de aspas, ligadura ou letra latina
    # acentuada ("https&lsquo;exemplo", "https&OElig;exemplo",
    # "https&aacute;exemplo") decodifica como separador na
    # cópia de detecção; espaçada dos dois lados
    # ("Nota &lsquo; Sul", "Nota &aacute; Sul") e pontuação
    # de rótulo colada em palavra comum ("Feed&lsquo;Sul",
    # "Feed&aacute;Sul") seguem legítimas.
    "lsquo": "·", "rsquo": "·", "sbquo": "·", "ldquo": "·",
    "rdquo": "·", "bdquo": "·", "OElig": "·", "oelig": "·",
    "Scaron": "·", "scaron": "·", "fnof": "·", "Aacute": "·",
    "aacute": "·", "Acirc": "·", "acirc": "·", "Auml": "·",
    "auml": "·", "Egrave": "·", "egrave": "·", "Ecirc": "·",
    "ecirc": "·", "Euml": "·", "euml": "·", "Igrave": "·",
    "igrave": "·", "Iacute": "·", "iacute": "·", "Icirc": "·",
    "icirc": "·", "Iuml": "·", "iuml": "·", "Ntilde": "·",
    "ntilde": "·", "Ograve": "·", "ograve": "·", "Oacute": "·",
    "oacute": "·", "Ocirc": "·", "ocirc": "·", "Otilde": "·",
    "otilde": "·", "Ugrave": "·", "ugrave": "·", "Uacute": "·",
    "uacute": "·", "Ucirc": "·", "ucirc": "·", "Uuml": "·",
    "uuml": "·", "Yacute": "·", "yacute": "·",
    # Entidade restante de fração ou letra latina estendida
    # ("https&frac18;exemplo", "https&Abreve;exemplo",
    # "https&IJlig;exemplo") decodifica como separador na
    # cópia de detecção; espaçada dos dois lados
    # ("Nota &frac18; Sul", "Nota &Abreve; Sul") e pontuação
    # de rótulo colada em palavra comum ("Feed&frac18;Sul",
    # "Feed&Abreve;Sul") seguem legítimas.
    "frac18": "·", "frac38": "·", "frac58": "·", "frac78": "·",
    "Abreve": "·", "abreve": "·", "Amacr": "·", "amacr": "·",
    "Aogon": "·", "aogon": "·", "Cacute": "·", "cacute": "·",
    "Ccaron": "·", "ccaron": "·", "Cdot": "·", "cdot": "·",
    "Dcaron": "·", "dcaron": "·", "Dstrok": "·", "dstrok": "·",
    "Ecaron": "·", "ecaron": "·", "Edot": "·", "edot": "·",
    "Emacr": "·", "emacr": "·", "Eogon": "·", "eogon": "·",
    "Gbreve": "·", "gbreve": "·", "Gcedil": "·", "Gcirc": "·",
    "gcirc": "·", "Gdot": "·", "gdot": "·", "Hcirc": "·",
    "hcirc": "·", "Hstrok": "·", "hstrok": "·", "IJlig": "·",
    "ijlig": "·", "Idot": "·", "Itilde": "·", "itilde": "·",
    "Jcirc": "·", "jcirc": "·", "Kcedil": "·", "kcedil": "·",
    "Lacute": "·", "lacute": "·", "Lcaron": "·", "lcaron": "·",
    "Lcedil": "·", "lcedil": "·", "Lmidot": "·", "lmidot": "·",
    "Lstrok": "·", "lstrok": "·", "Nacute": "·", "nacute": "·",
    "Ncaron": "·", "ncaron": "·", "Ncedil": "·", "ncedil": "·",
    "Omacr": "·", "omacr": "·", "Odblac": "·", "odblac": "·",
    "Racute": "·", "racute": "·", "Rcaron": "·", "rcaron": "·",
    "Rcedil": "·", "rcedil": "·", "Sacute": "·", "sacute": "·",
    "Scirc": "·", "scirc": "·", "Scedil": "·", "scedil": "·",
    "Tcaron": "·", "tcaron": "·", "Tcedil": "·", "tcedil": "·",
    "Tstrok": "·", "tstrok": "·", "Ubreve": "·", "ubreve": "·",
    "Uring": "·", "uring": "·", "Utilde": "·", "utilde": "·",
    "Zacute": "·", "zacute": "·", "Zcaron": "·", "zcaron": "·",
    "Zdot": "·", "zdot": "·", "ENG": "·", "eng": "·",
    # Entidade restante de fração ou letra latina estendida
    # ("https&frac13;exemplo", "https&Imacr;exemplo",
    # "https&napos;exemplo") decodifica como separador na
    # cópia de detecção; espaçada dos dois lados
    # ("Nota &frac13; Sul") e pontuação de rótulo colada em
    # palavra comum ("Feed&frac13;Sul") seguem legítimas.
    "frac13": "·", "frac23": "·", "frac15": "·", "frac25": "·",
    "frac35": "·", "frac45": "·", "frac16": "·", "frac56": "·",
    "Imacr": "·", "imacr": "·", "Iogon": "·", "iogon": "·",
    "napos": "·", "Umacr": "·", "umacr": "·", "Udblac": "·",
    "udblac": "·", "Uogon": "·", "uogon": "·", "Ycirc": "·",
    "ycirc": "·",
    # Entidade restante de letra matemática (duplo traço,
    # script, fraktur), espaço negativo/não separável, ligadura
    # ou forma geométrica ("https&Aopf;exemplo",
    # "https&Ascr;exemplo", "https&Afr;exemplo",
    # "https&NonBreakingSpace;exemplo",
    # "https&blacksquare;exemplo") decodifica como separador
    # na cópia de detecção; espaçada dos dois lados
    # ("Nota &Aopf; Sul") e pontuação de rótulo colada em
    # palavra comum ("Feed&Aopf;Sul") seguem legítimas.
    "Aopf": "·", "Bopf": "·", "Copf": "·", "Dopf": "·",
    "Eopf": "·", "Fopf": "·", "Gopf": "·", "Hopf": "·",
    "Iopf": "·", "Jopf": "·", "Kopf": "·", "Lopf": "·",
    "Mopf": "·", "Nopf": "·", "Oopf": "·", "Popf": "·",
    "Qopf": "·", "Ropf": "·", "Sopf": "·", "Topf": "·",
    "Uopf": "·", "Vopf": "·", "Wopf": "·", "Xopf": "·",
    "Yopf": "·", "Zopf": "·", "aopf": "·", "bopf": "·",
    "copf": "·", "dopf": "·", "eopf": "·", "fopf": "·",
    "gopf": "·", "hopf": "·", "iopf": "·", "jopf": "·",
    "kopf": "·", "lopf": "·", "mopf": "·", "nopf": "·",
    "oopf": "·", "popf": "·", "qopf": "·", "ropf": "·",
    "sopf": "·", "topf": "·", "uopf": "·", "vopf": "·",
    "wopf": "·", "xopf": "·", "yopf": "·", "zopf": "·",
    "Ascr": "·", "Bscr": "·", "Cscr": "·", "Dscr": "·",
    "Escr": "·", "Fscr": "·", "Gscr": "·", "Hscr": "·",
    "Iscr": "·", "Jscr": "·", "Kscr": "·", "Lscr": "·",
    "Mscr": "·", "Nscr": "·", "Oscr": "·", "Pscr": "·",
    "Qscr": "·", "Rscr": "·", "Sscr": "·", "Tscr": "·",
    "Uscr": "·", "Vscr": "·", "Wscr": "·", "Xscr": "·",
    "Yscr": "·", "Zscr": "·", "ascr": "·", "bscr": "·",
    "cscr": "·", "dscr": "·", "escr": "·", "fscr": "·",
    "gscr": "·", "hscr": "·", "iscr": "·", "jscr": "·",
    "kscr": "·", "lscr": "·", "mscr": "·", "nscr": "·",
    "oscr": "·", "pscr": "·", "qscr": "·", "rscr": "·",
    "sscr": "·", "tscr": "·", "uscr": "·", "vscr": "·",
    "wscr": "·", "xscr": "·", "yscr": "·", "zscr": "·",
    "Afr": "·", "Bfr": "·", "Cfr": "·", "Dfr": "·",
    "Efr": "·", "Ffr": "·", "Gfr": "·", "Hfr": "·",
    "Ifr": "·", "Jfr": "·", "Kfr": "·", "Lfr": "·",
    "Mfr": "·", "Nfr": "·", "Ofr": "·", "Pfr": "·",
    "Qfr": "·", "Rfr": "·", "Sfr": "·", "Tfr": "·",
    "Ufr": "·", "Vfr": "·", "Wfr": "·", "Xfr": "·",
    "Yfr": "·", "Zfr": "·", "afr": "·", "bfr": "·",
    "cfr": "·", "dfr": "·", "efr": "·", "ffr": "·",
    "gfr": "·", "hfr": "·", "ifr": "·", "jfr": "·",
    "kfr": "·", "lfr": "·", "mfr": "·", "nfr": "·",
    "ofr": "·", "pfr": "·", "qfr": "·", "rfr": "·",
    "sfr": "·", "tfr": "·", "ufr": "·", "vfr": "·",
    "wfr": "·", "xfr": "·", "yfr": "·", "zfr": "·",
    "NonBreakingSpace": "·", "NegativeVeryThinSpace": "·", "NegativeThinSpace": "·", "NegativeMediumSpace": "·",
    "NegativeThickSpace": "·", "fjlig": "·", "blacksquare": "·", "whitesquare": "·",
    "blacktriangle": "·", "whitetriangle": "·", "blackcircle": "·", "whitecircle": "·",
    # Entidade restante de ligadura, bloco, caixa, ângulo,
    # letra hebraica/matemática, número, telefone ou forma
    # geométrica ("https&ffilig;exemplo",
    # "https&blacklozenge;exemplo", "https&angle;exemplo",
    # "https&aleph;exemplo", "https&numero;exemplo") decodifica
    # como separador na cópia de detecção; espaçada dos dois
    # lados ("Nota &ffilig; Sul") e pontuação de rótulo colada
    # em palavra comum ("Feed&ffilig;Sul") seguem legítimas.
    "ffilig": "·", "ffllig": "·", "filig": "·", "fllig": "·",
    "blacklozenge": "·", "blk12": "·", "blk14": "·", "blk34": "·",
    "block": "·", "boxH": "·", "boxV": "·", "angle": "·",
    "angrt": "·", "aleph": "·", "beth": "·", "gimel": "·",
    "daleth": "·", "wp": "·", "ell": "·", "hbar": "·",
    "planckh": "·", "numero": "·", "telrec": "·", "blank": "·",
    "squ": "·", "squf": "·", "triangledown": "·", "lozf": "·",
    "marker": "·", "target": "·", "Diamond": "·", "diamsuit": "·",
    # Entidade restante cirílica, matemática, de caixa,
    # triângulo, circulada ou cópia ("https&Acy;exemplo",
    # "https&bigcap;exemplo", "https&boxDL;exemplo",
    # "https&blacktriangledown;exemplo",
    # "https&circledR;exemplo") decodifica como separador na
    # cópia de detecção; espaçada dos dois lados
    # ("Nota &Acy; Sul") e pontuação de rótulo colada em
    # palavra comum ("Feed&Acy;Sul") seguem legítimas.
    "Acy": "·", "acy": "·", "Bcy": "·", "bcy": "·",
    "angst": "·", "approx": "·", "Assign": "·", "Backslash": "·",
    "Barwed": "·", "because": "·", "between": "·", "bigcap": "·",
    "bigcup": "·", "bigoplus": "·", "bigotimes": "·", "blacktriangledown": "·",
    "blacktriangleleft": "·", "blacktriangleright": "·", "bot": "·", "bowtie": "·",
    "boxDL": "·", "boxDR": "·", "boxUL": "·", "boxUR": "·",
    "caret": "·", "caron": "·", "Cedilla": "·", "circledR": "·",
    "circledS": "·", "copysr": "·", "coprod": "·", "ContourIntegral": "·",
    # Entidade restante cirílica, matemática, diacrítica ou
    # de seta ("https&Dcy;exemplo", "https&Dashv;exemplo",
    # "https&DiacriticalAcute;exemplo",
    # "https&ddarr;exemplo") decodifica como separador na
    # cópia de detecção; espaçada dos dois lados
    # ("Nota &Dcy; Sul") e pontuação de rótulo colada em
    # palavra comum ("Feed&Dcy;Sul") seguem legítimas.
    "Dashv": "·", "dashv": "·", "dbkarow": "·", "dblac": "·",
    "Dcy": "·", "dcy": "·", "DD": "·", "dd": "·",
    "ddagger": "·", "ddarr": "·", "DDotrahd": "·", "ddotseq": "·",
    "Del": "·", "demptyv": "·", "dfisht": "·", "dHar": "·",
    "dharl": "·", "dharr": "·", "DiacriticalAcute": "·", "DiacriticalDot": "·",
    "DiacriticalDoubleAcute": "·", "DiacriticalGrave": "·", "DiacriticalTilde": "·", "diam": "·",
    "DifferentialD": "·", "digamma": "·", "disin": "·", "div": "·",
    "divideontimes": "·", "divonx": "·", "DJcy": "·", "djcy": "·",
    "dlcorn": "·", "dlcrop": "·", "DotDot": "·", "doteq": "·",
    # Entidade restante cirílica, matemática ou de relação
    # ("https&Ecy;exemplo", "https&EE;exemplo",
    # "https&eqsim;exemplo", "https&erarr;exemplo") decodifica
    # como separador na cópia de detecção; espaçada dos dois
    # lados ("Nota &Ecy; Sul") e pontuação de rótulo colada em
    # palavra comum ("Feed&Ecy;Sul") seguem legítimas.
    "Ecy": "·", "ecy": "·", "EE": "·", "ee": "·",
    "egr": "·", "ebreve": "·", "edotseq": "·", "efDot": "·",
    "eg": "·", "egv": "·", "egs": "·", "egsdot": "·",
    "elinters": "·", "els": "·", "elsdot": "·", "emptyv": "·",
    "epar": "·", "eparsl": "·", "eplus": "·", "epsiv": "·",
    "eqcirc": "·", "eqcolon": "·", "eqsim": "·", "eqslantgtr": "·",
    "eqslantless": "·", "erarr": "·", "erDot": "·", "esdot": "·",
    "esim": "·", "esime": "·", "esiml": "·", "etha": "·",
    # Entidade restante cirílica, de forma, matemática ou de
    # relação ("https&Fcy;exemplo",
    # "https&FilledSmallSquare;exemplo",
    # "https&fork;exemplo", "https&frown;exemplo") decodifica
    # como separador na cópia de detecção; espaçada dos dois
    # lados ("Nota &Fcy; Sul") e pontuação de rótulo colada em
    # palavra comum ("Feed&Fcy;Sul") seguem legítimas.
    "Fcy": "·", "FilledSmallSquare": "·", "FilledVerySmallSquare": "·", "Fouriertrf": "·",
    "fallingdotseq": "·", "fcy": "·", "fflig": "·", "fltns": "·",
    "fork": "·", "forkv": "·", "fpartint": "·", "frown": "·",
    # Entidade restante cirílica, grega, matemática ou de
    # relação ("https&Gcy;exemplo", "https&gEl;exemplo",
    # "https&gtrsim;exemplo", "https&harrw;exemplo") decodifica
    # como separador na cópia de detecção; espaçada dos dois
    # lados ("Nota &Gcy; Sul") e pontuação de rótulo colada em
    # palavra comum ("Feed&Gcy;Sul") seguem legítimas.
    "Gcy": "·", "gcy": "·", "gEl": "·", "gel": "·",
    "ges": "·", "gtcc": "·", "gtcir": "·", "gtdot": "·",
    "gtquest": "·", "gtrarr": "·", "gtrdot": "·", "gtreqless": "·",
    "gtrless": "·", "gtrsim": "·", "gvnE": "·", "harrw": "·",
    "hercon": "·", "hslash": "·", "hybull": "·", "Gammad": "·",
    "gammad": "·", "gap": "·", "gescc": "·", "gesdot": "·",
    "gesdoto": "·", "gesdotol": "·", "gesl": "·", "gesles": "·",
    "gjcy": "·",
    # Entidade restante cirílica, diacrítica, matemática ou de
    # relação ("https&HARDcy;exemplo", "https&Hacek;exemplo",
    # "https&half;exemplo", "https&homtht;exemplo") decodifica
    # como separador na cópia de detecção; espaçada dos dois
    # lados ("Nota &HARDcy; Sul") e pontuação de rótulo colada
    # em palavra comum ("Feed&HARDcy;Sul") seguem legítimas.
    "HARDcy": "·", "Hacek": "·", "HilbertSpace": "·", "HorizontalLine": "·",
    "HumpDownHump": "·", "HumpEqual": "·", "half": "·", "hamilt": "·",
    "hardcy": "·", "harrcir": "·", "hksearow": "·", "hkswarow": "·",
    "hoarr": "·", "homtht": "·",
    # Entidade restante cirílica, matemática ou de relação
    # ("https&Icy;exemplo", "https&imath;exemplo",
    # "https&iprod;exemplo", "https&isinsv;exemplo") decodifica
    # como separador na cópia de detecção; espaçada dos dois
    # lados ("Nota &Icy; Sul") e pontuação de rótulo colada
    # em palavra comum ("Feed&Icy;Sul") seguem legítimas.
    "Icy": "·", "idcy": "·", "iecy": "·", "imath": "·",
    "inodot": "·", "iprod": "·", "isindot": "·", "isins": "·",
    "isinsv": "·", "iukcy": "·",
    # Entidade restante cirílica ou matemática
    # ("https&Jcy;exemplo", "https&jmath;exemplo",
    # "https&kappav;exemplo") decodifica como separador na
    # cópia de detecção; espaçada dos dois lados
    # ("Nota &Jcy; Sul") e pontuação de rótulo colada em
    # palavra comum ("Feed&Jcy;Sul") seguem legítimas.
    "Jcy": "·", "Jsercy": "·", "Jukcy": "·", "jcy": "·",
    "jmath": "·", "jsercy": "·", "jukcy": "·", "kappav": "·",
    "kgreen": "·",
    # Revisão follow-up 31: entidade restante cirílica,
    # matemática ou de relação ("https&Lcy;exemplo",
    # "https&langd;exemplo", "https&leq;exemplo") decodifica
    # como separador na cópia de detecção; espaçada dos dois
    # lados ("Nota &Lcy; Sul") e pontuação de rótulo colada em
    # palavra comum ("Feed&Lcy;Sul") seguem legítimas.
    "Lcy": "·", "langd": "·", "lap": "·", "larrb": "·",
    "late": "·", "lcy": "·", "leg": "·", "leq": "·",
    "ljcy": "·",
    # Entidade restante cirílica, matemática ou de relação
    # ("https&Mcy;exemplo", "https&Map;exemplo",
    # "https&mcomma;exemplo", "https&mnplus;exemplo")
    # decodifica como separador na cópia de detecção;
    # espaçada dos dois lados ("Nota &Mcy; Sul") e pontuação
    # de rótulo colada em palavra comum ("Feed&Mcy;Sul")
    # seguem legítimas.
    "Mcy": "·", "Map": "·", "mcomma": "·", "maltese": "·",
    "mcy": "·", "midcir": "·", "minusb": "·", "minusd": "·",
    "mnplus": "·",
    # Revisão follow-up 33: entidade restante cirílica,
    # matemática ou de relação ("https&Ncy;exemplo",
    # "https&ncap;exemplo", "https&nedot;exemplo",
    # "https&ngeq;exemplo") decodifica como separador na
    # cópia de detecção; espaçada dos dois lados
    # ("Nota &Ncy; Sul") e pontuação de rótulo colada em
    # palavra comum ("Feed&Ncy;Sul") seguem legítimas.
    "Ncy": "·", "NJcy": "·", "ncap": "·", "ncup": "·",
    "ncy": "·", "nedot": "·", "nequiv": "·", "ngeq": "·",
    "ngt": "·",
}
# Percentual comum ("%40") e percentual unicode antigo
# ("%u0040", "%u003a") colados são o mesmo separador.
_RE_PERCENTUAL = re.compile(r"%(?:([0-9a-fA-F]{2})|[uU]([0-9a-fA-F]{4}))")
# Entidade numérica com zeros à esquerda ("&#0058;",
# "&#x003a;") e sem ponto-e-vírgula ("&#58documento",
# "&colon exemplo") é o mesmo separador codificado; nomeada sem
# ponto-e-vírgula só fecha quando o que segue não é letra/dígito,
# para não comer palavra comum ("&colonial", "&ampersand").
# Entidade em outra caixa ("https&COLON;exemplo",
# "contato&COMMAT;exemplo", "https&TAB;exemplo") é a mesma
# codificação ofuscada; palavra que começa como entidade
# ("&colonial", "&ampersand") e espaço codificado virando
# rótulo ("Nota&TAB;Sul") seguem legítimos.
_ENTIDADES_POR_CAIXA = {
    nome.casefold(): valor
    for nome, valor in _ENTIDADES_SEPARADOR.items()
}
_RE_ENTIDADE = re.compile(
    r"&(?:#([0-9]{1,7});?|#[xX]([0-9a-fA-F]{1,6});?|("
    + "|".join(_ENTIDADES_SEPARADOR)
    + r")(?:;|(?![0-9A-Za-z=]))"
    + r")",
    re.IGNORECASE,
)
# Escape literal de separador ("\\u0040", "\\x3a", "\\u002e")
# e escape octal ("\\040", "\\072", "\\056") colados em pelo
# menos um lado são o mesmo separador codificado; espaçados
# dos dois lados seguem legítimos.
_RE_ESCAPE_LITERAL = re.compile(
    r"\\(?:u([0-9a-fA-F]{4})|x([0-9a-fA-F]{2})|([0-7]{3}))"
)


def _colado(texto: str, inicio: int, fim: int) -> bool:
    # Colado em pelo menos um lado ("contato%40 exemplo",
    # "contato %40exemplo", "https&colon; exemplo") já é o
    # separador codificado; espaçado dos dois lados
    # ("Projeto %40 Sul", "Nota &colon; Sul") segue legítimo.
    antes = inicio > 0 and not texto[inicio - 1].isspace()
    depois = fim < len(texto) and not texto[fim].isspace()
    return antes or depois


def _decodificar_separador_colado(texto: str) -> str:
    # Codificação aninhada em várias camadas
    # ("contato%25252540exemplo") decodifica até estabilizar;
    # codificação espaçada dos dois lados nunca entra.
    for _ in range(10):
        def percentual(correspondencia: re.Match[str]) -> str:
            codigo = int(
                correspondencia.group(1) or correspondencia.group(2), 16
            )
            if not _colado(
                texto, correspondencia.start(), correspondencia.end()
            ):
                return correspondencia.group(0)
            if codigo == 0x25:
                # "%25" só vira "%" se o que segue forma outra
                # codificação de separador (codificação dupla);
                # percentual comum no fim ou antes de palavra
                # segue percentual.
                seguinte = texto[correspondencia.end():][:2]
                if len(seguinte) == 2 and all(
                    c in "0123456789abcdefABCDEF" for c in seguinte
                ) and 0x21 <= int(seguinte, 16) <= 0x7E:
                    return "%"
                return correspondencia.group(0)
            if 0x21 <= codigo <= 0x7E or codigo in {9, 10, 13, 32}:
                return chr(codigo)
            return correspondencia.group(0)

        def entidade(correspondencia: re.Match[str]) -> str:
            if not _colado(
                texto, correspondencia.start(), correspondencia.end()
            ):
                return correspondencia.group(0)
            if correspondencia.group(1) or correspondencia.group(2):
                codigo = int(
                    correspondencia.group(1)
                    or correspondencia.group(2),
                    10 if correspondencia.group(1) else 16,
                )
                if 0x21 <= codigo <= 0x7E or codigo in {9, 10, 13, 32}:
                    return chr(codigo)
                return correspondencia.group(0)
            return _ENTIDADES_POR_CAIXA[
                correspondencia.group(3).casefold()
            ]

        def escape_literal(correspondencia: re.Match[str]) -> str:
            if not _colado(
                texto, correspondencia.start(), correspondencia.end()
            ):
                return correspondencia.group(0)
            if correspondencia.group(3):
                codigo = int(correspondencia.group(3), 8)
            else:
                codigo = int(
                    correspondencia.group(1) or correspondencia.group(2),
                    16,
                )
            if 0x21 <= codigo <= 0x7E or codigo in {9, 10, 13, 32}:
                return chr(codigo)
            return correspondencia.group(0)

        decodificado = _RE_ESCAPE_LITERAL.sub(
            escape_literal,
            _RE_ENTIDADE.sub(
                entidade, _RE_PERCENTUAL.sub(percentual, texto)
            ),
        )
        if decodificado == texto:
            break
        texto = decodificado
    return texto


def _tem_ipv6_comprimido(texto: str) -> bool:
    for trecho in _RE_IPV6_COMPRIMIDO.findall(texto):
        if any(caractere.isdigit() for caractere in trecho):
            return True
        # Comprimido só de letras hexadecimais com grupo de três
        # ou mais ("dead::beef", "::ffff", "ffff::") é o mesmo
        # host; enumeração curta ("A::B", "a::b") segue legítima.
        if any(len(grupo) >= 3 for grupo in trecho.split(":")):
            return True
    # Entre colchetes, até a forma comprimida curta e o endereço
    # não especificado são host ("[a::b]", "[::]").
    if re.search(r"(?i)\[[0-9a-f:]*::[0-9a-f:]*\]", texto):
        return True
    if _RE_IPV6_COLCHETES.search(texto):
        return True
    # Completo de oito grupos só de dígitos também é host
    # ("1:2:3:4:5:6:7:8"); hora e enumeração de poucos grupos
    # ("12:30:45", "10:20:30:40") seguem legítimas.
    if re.search(
        r"(?<![\w:])(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}(?![\w:])",
        texto,
    ):
        return True
    return any(
        any(caractere in "abcdefABCDEF" for caractere in trecho)
        for trecho in _RE_IPV6_COMPLETO.findall(texto)
    )


def _validar_apelido(apelido: Any) -> str:
    """Apelido é rótulo curto por código, nunca contato, URL ou documento.

    Controle/formatação invisível (zero-width, bidi, quebra de linha) é
    recusado: dois apelidos visualmente iguais não podem coexistir nem um
    apelido pode injetar linhas falsas no painel.
    """
    if (
        not isinstance(apelido, str)
        or apelido != apelido.strip()
        or not apelido
        or len(apelido) > 60
        or _tem_caractere_oculto(apelido)
        # Glifo sem atribuição ou de uso privado (Cn/Co) não tem
        # identidade visual conhecida: não pode ser rótulo nem
        # separador disfarçado.
        or any(unicodedata.category(c) in {"Cn", "Co"} for c in apelido)
    ):
        raise ErroGeracao("apelido de projeto inválido")
    # Cópia de detecção: NFKC fecha fullwidth (＠, ．, ｗｗｗ) e o ponto
    # ideográfico/meio-largo (U+3002/U+FF61), que o NFKC não converte,
    # vira ponto comum — "cliente。exemplo。com" é o mesmo domínio.
    # A maiúsculo circulado/quadrado/parentesado e small caps entre
    # caracteres sem espaço é o mesmo contato ("contato\u24b6exemplo");
    # espaçado segue enumeração legítima ("Projeto \u24b6 Sul").
    apelido_deteccao = re.sub(
        r"(?<=\S)[\u24b6\U0001f130\U0001f110\U0001f150\U0001f170\u1d00](?=\S)", "@", apelido
    )
    # A/a em qualquer grafia com marca envolvente combinante entre
    # caracteres sem espaço é o mesmo contato decorado; espaçado
    # segue enumeração legítima.
    # Antes de qualquer NFKC: pontuação de frase que ele converteria
    # em ASCII (grego U+037E, dupla interrogação U+2047) também é
    # separador de domínio entre letras.
    apelido_deteccao = _separador_dominio_outro_alfabeto(apelido_deteccao)
    # Grafias que o NFKC do contato envolvente converteria (℀/℁/ⓐ/⒜
    # e ponto acima) viram contato/separador antes dele.
    apelido_deteccao = (
        apelido_deteccao.replace("\u2100", "@")
        .replace("\u2101", "@")
        .replace("\u02d9", ".")
        .replace("\u24d0", "@")
        .replace("\u249c", "@")
    )
    apelido_deteccao = _contato_a_envolvente(apelido_deteccao)
    deteccao = (
        unicodedata.normalize(
            "NFKC",
            apelido_deteccao.replace("\u2100", "@")
            .replace("\u2101", "@")
            .replace("\u02d9", ".")
            .replace("\u24d0", "@")
            .replace("\u249c", "@"),
        )
        .replace("\u3002", ".")
        .replace("\uff61", ".")
    )
    # Ponto médio/grego/katakana/rúnico/bullet/operador, vírgula
    # ideográfica/fullwidth/árabe/baixa/armênia/invertida, ponto
    # acima, elipse e ponto final de outro alfabeto (siríaco,
    # hebraico, armênio, birmanês, etíope, mongol, árabe, vai,
    # tibetano, khmer, rúnico) e bullet entre letras são o mesmo
    # separador de domínio ("cliente·exemplo·com"); espaçado
    # ("Aurora · Sul") segue separador legítimo de rótulo. Barras de
    # fração/divisão e contrabarra de operador são a mesma barra.
    deteccao = re.sub(
        r"(?<=[^\W_])[\u00b7\u0387\u2027\u22c5\u30fb\u16eb\u2022"
        r"\u0701\u0702\u05c3\u0589\u104a\u104b\u1361\u1362\u1802\u1803"
        r"\u2e33\u066b\u06d4\ua60e\u2e31"
        # Pontuação de frase dos mesmos alfabetos e afins (siríaco,
        # rúnico, etíope, mongol, tibetano, khmer, vai, árabe) e
        # bullet triangular/hífen/vazio/quadrado entre letras.
        r"\u0700\u0703\u0704\u0705\u16ec\u16ed\u1360\u1363\u1364"
        r"\u1365\u1368\u1801\u1804\u1805\u1808\u1809\u0f0b\u0f0d"
        r"\u0f0e\u17d4\u17d5\ua60d\u061b\u2023\u2043\u25e6\u25aa"
        r"\u2219\u3001\u2026\u2025\u060c\u201a\u055d\u2e41\u2e32"
        # Pontuação de frase de outros alfabetos (devanágari,
        # hebraico, tifinague, nko, samaritano, mandaico, tailandês,
        # birmanês, georgiano, filipino, balinês, kayah li, javanês,
        # cham, tai tham) entre letras é o mesmo separador.
        r"\u0964\u0965\u05c0\u2d70\u07f7\u0830\u0831\u0832\u085e"
        r"\u0e4f\u0e5a\u104e\u10fb\u1735\u1736\u1b5e\u1b5f\ua92e"
        r"\ua9de\uaa5c\uaa5d\uaa5e\uaa5f\u1aa8\u1aa9\u1aaa\u1aab"
        r"\u1aac\u1aad"
        # Pontuação de frase dos alfabetos restantes sondados pelo
        # revisor (canadense, limbu, buginês, lepcha, ol chiki,
        # cingalês, copta antigo, lisu, vai, bamum, phags-pa,
        # saurastra, kayah li, rejang, javanês, tai viet, meetei).
        r"\u166e\u1944\u1945\u1a1e\u1c3b\u1c3c\u1c3d\u1c3e\u1c3f"
        r"\u1c7e\u1c7f\u0df4\u2cf9\u2cfa\ua4fe\ua4ff\ua60f"
        r"\ua6f2\ua6f3\ua6f4\ua6f5\ua6f6\ua6f7\ua874\ua875"
        r"\ua876\ua877\ua8ce\ua8cf\ua92f\ua95f\ua9c1\uaade"
        r"\uaadf\uaaf0\uaaf1,]"
        r"(?=[^\W_])",
        ".",
        deteccao,
    ).translate(
        {0x2044: "/", 0x2215: "/", 0x29F8: "/", 0x29F6: "/", 0x29F5: "\\"}
    )
    deteccao = _separador_dominio_outro_alfabeto(deteccao)
    # Separador codificado colado ("contato%40exemplo",
    # "file%3adocumento", "https&colon;exemplo") decodifica na
    # cópia de detecção e fecha pelas mesmas regras; codificação
    # espaçada e percentual comum seguem legítimos.
    deteccao = _decodificar_separador_colado(deteccao)
    if (
        "@" in deteccao
        or "://" in deteccao
        or deteccao.casefold().startswith("www.")
        # Esquema com uma barra/contrabarra ou protocol-relative
        # ("https:/exemplo", "https:\\exemplo", "//exemplo") e
        # contato ofuscado de rótulo único ("contato [at]/{at}/<at> exemplo",
        # "contato arroba exemplo") são o mesmo contato/URL.
        or re.search(r"(?i)\b[a-z][a-z0-9+.-]*\s*:\s*[/\\]", deteccao)
        # Esquema conhecido sem barra ("https:exemplo",
        # "mailto:contato", "ssh:exemplo", "urn:exemplo"), esquema
        # de palavra comum na forma de esquema ("file:documento",
        # "geo:-23,-46"), esquema inequívoco com outra pontuação
        # ou soletrado ("https|exemplo", "m a i l t o:contato"),
        # host numérico curto ("10.0.0.1", "::1", "localhost:8080")
        # e "www"/"vvv" com espaço ou outro separador ou soletrado
        # ("www exemplo", "w-w-w exemplo", "vvv exemplo") são a
        # mesma URL ofuscada; "Projeto WWW", "www" sozinho, versão,
        # hora e rótulo com dois-pontos de palavra comum
        # ("Nota: Sul", "Data: 2026", "Feed: Sul") seguem legítimos.
        or _RE_ESQUEMA_INEQUIVOCO.search(deteccao)
        or _RE_ESQUEMA_COM_ESPACO.search(deteccao)
        or _RE_ESQUEMA_PALAVRA_COMUM.search(deteccao)
        or _RE_ESQUEMA_SOLETRADO.search(deteccao)
        or _RE_IPV4.search(deteccao)
        or _tem_ipv4_hex_octeto(deteccao)
        or _RE_IPV4_RESTANTE.search(deteccao)
        or _RE_PUNYCODE.search(deteccao)
        or _tem_ipv6_comprimido(deteccao)
        or _RE_LOCALHOST.search(deteccao)
        or _RE_MAC.search(deteccao)
        # No original: percentual do agrupado numérico
        # ("0011%2233%4455") decodificaria antes da busca.
        or _RE_MAC.search(apelido)
        or re.search(
            # "www" com quatro ou mais letras ("wwww exemplo",
            # "vvvv exemplo") e sublinhado espaçado
            # ("www_ exemplo") são o mesmo prefixo de host;
            # "Projeto WWWW" e "WWWW" sozinhos ou no fim seguem
            # legítimos.
            r"(?i)(?<![^\W_])(?:(?:w{3,}|v{3,}|vvw|wvv|wvw|vwv)\d*"
            r"|w(?:\s+|[-_.])w(?:\s+|[-_.])w"
            r"|v(?:\s+|[-_.])v(?:\s+|[-_.])v)"
            r"(?:\s*[^\w\s]\s*|_+\s*|\s+)[^\W_]",
            deteccao,
        )
        or deteccao.startswith(("//", "\\\\"))
        or re.search(
            r"(?i)\S\s*(?:[\[\(\{<\u3010\u27e6\u00ab\u2039]\s*a\s*t"
            r"\s*[\]\)\}>\u3011\u27e7\u00bb\u203a]"
            r"|[\[\(\{<\u3010\u27e6\u00ab\u2039]\s*arroba"
            r"\s*[\]\)\}>\u3011\u27e7\u00bb\u203a]"
            r"|\barroba\b|\bat\b|\ba\s+t\b|[-_]at[-_]|\bat[\s_-]*signs?\b|\u2100)\s*\S",
            deteccao,
        )
    ):
        raise ErroGeracao("apelido não pode ser contato nem URL")
    # Domínio nu ou espaçado também é contato/URL, não rótulo:
    # "cliente.exemplo.com", "cliente . exemplo . com",
    # "cliente_exemplo.com" e domínio unicode não passam. A cópia
    # normalizada fecha o espaço ao redor do ponto antes da busca.
    # Elipse entre letras vira "..." no NFKC: colapsa para o ponto
    # do domínio sem tocar elipse espaçada de rótulo.
    deteccao = re.sub(r"(?<=[^\W_])\.{2,}(?=[^\W_])", ".", deteccao)
    sem_espaco_ponto = re.sub(r"\s*\.\s*", ".", deteccao)
    if (
        # IPv4 com ponto espaçado ("8 . 8 . 8 . 8") fecha na
        # cópia sem espaço ao redor do ponto, como o domínio
        # espaçado; versão anunciada espaçada segue legítima
        # pela mesma exceção do IPv4 comum.
        _RE_IPV4.search(sem_espaco_ponto)
        or _dominio_separador_repetido(deteccao)
        # No original, antes de o NFKC dobrar forma de apresentação
        # em letra/dígito comum: circulado/quadrado/parentesado e
        # sobrescrito/romano repetidos entre segmentos são o mesmo
        # separador; espaçado ou único segue enumeração legítima.
        # Separador codificado decodifica antes desta cópia para a
        # sintaxe da entidade não virar separador repetido
        # ("Nota&#32;Sul" é rótulo com espaço; o decodificado
        # "exemplo.com"/"contato@exemplo" fecha nas regras acima).
        or _dominio_separador_repetido(
            _decodificar_separador_colado(apelido)
        )
        or re.search(r"(?i)\bwww\s*\.", deteccao)
        or re.search(
        # Hífen na borda do segmento ("exemplo-.com",
        # "Aurora-.Sul") não esconde o domínio.
        r"(?i)(?<![^\W_])[^\W_](?:[^\W_]|-(?=[^\W_]))*-?"
        r"(?:\.[^\W_](?:[^\W_]|-(?=[^\W_]))*-?)*"
        r"\.[^\W\d_]{2,}(?![^\W_])",
            sem_espaco_ponto,
        )
    ):
        raise ErroGeracao("apelido não pode ser contato nem URL")
    # Na cópia NFKC: dígito circulado/sobrescrito vira dígito comum,
    # então documento/telefone nessas grafias conta igual.
    for sequencia in re.findall(r"\d[\d\s().-]*\d|\d", deteccao):
        if sum(c.isdigit() for c in sequencia) >= 8:
            raise ErroGeracao("apelido não pode conter documento nem telefone")
    _validar_texto(apelido, "projeto.apelido")
    return apelido


# Homóglifos cirílicos/gregos de letras latinas: só para a chave de
# duplicidade — apelido legítimo em outro alfabeto continua aceito,
# mas "Аurora" (А cirílico) não coexiste com "Aurora".
_HOMOGLIFOS = str.maketrans(
    {
        "\u0410": "A", "\u0430": "a", "\u0412": "B", "\u0415": "E",
        "\u0435": "e", "\u041a": "K", "\u043a": "k", "\u041c": "M",
        "\u041d": "H", "\u041e": "O", "\u043e": "o", "\u0420": "P",
        "\u0440": "p", "\u0421": "C", "\u0441": "c", "\u0422": "T",
        "\u0442": "t", "\u0425": "X", "\u0445": "x", "\u0443": "y",
        "\u0391": "A", "\u03b1": "a", "\u0392": "B", "\u0395": "E",
        "\u0397": "H", "\u0399": "I", "\u039a": "K", "\u039c": "M",
        "\u039d": "N", "\u039f": "O", "\u03bf": "o", "\u03a1": "P",
        "\u03c1": "p", "\u03a4": "T", "\u03c4": "t", "\u03a7": "X",
        "\u03c7": "x", "\u0396": "Z",
        # Small caps: "\u1d00urora" é o mesmo apelido que "Aurora".
        "\u1d00": "A", "\u0299": "B", "\u1d04": "C", "\u1d05": "D",
        "\u1d07": "E", "\ua730": "F", "\u0262": "G", "\u029c": "H",
        "\u026a": "I", "\u1d0a": "J", "\u1d0b": "K", "\u029f": "L",
        "\u1d0d": "M", "\u0274": "N", "\u1d0f": "O", "\u1d18": "P",
        "\ua7af": "Q", "\u0280": "R", "\ua731": "S", "\u1d1b": "T",
        "\u1d1c": "U", "\u1d20": "V", "\u1d21": "W", "\u028f": "Y",
        "\u1d22": "Z", "\uab53": "X",
        # Homóglifos restantes: cherokee, grego upsilon/nu/omega e
        # cirílico ucraniano/dze/ha/je.
        "\u13aa": "A", "\u03c5": "u", "\u03bd": "v", "\u03c9": "w",
        "\u0406": "I", "\u0456": "i", "\u0405": "S", "\u0455": "s",
        "\u04bb": "h", "\u0408": "J", "\u0458": "j",
        # Restantes do mesmo mecanismo: sigma lunado, cirílico
        # qa/we/u reto/ha com descendente/palochka, alfa e g
        # latinos, armênio oh/seh, cherokee e lisu latinos.
        "\u03f2": "c", "\u03f9": "C", "\u051b": "q", "\u051a": "Q",
        "\u051d": "w", "\u051c": "W", "\u04ae": "Y", "\u04af": "y",
        "\u04b2": "X", "\u04b3": "x", "\u04c0": "I", "\u04cf": "l",
        "\u0251": "a", "\u0261": "g", "\u0585": "o", "\u0555": "O",
        "\u057d": "u", "\u13a0": "D", "\u13a1": "R", "\u13bb": "H",
        "\ua4ee": "A", "\ua4d0": "B", "\ua4d8": "K",
        # Restantes do mesmo mecanismo: cirílico shha, grego
        # digamma/koppa arcaico/yot e armênio seh/tiwn/vew/vo.
        "\u04ba": "H", "\u03dc": "F", "\u03dd": "f",
        "\u03d8": "Q", "\u03d9": "q", "\u03f3": "j",
        "\u054d": "S", "\u054f": "T", "\u057f": "t",
        "\u054e": "V", "\u057e": "v", "\u0548": "U",
        "\u0578": "n",
        # Copta latino-visual: alfa/vida/eie/zata/hate/iauda/kapa/
        # laula/mi/ni/o/ro/sima/tau/upsilon/khi/omega.
        "\u2c80": "A", "\u2c81": "a", "\u2c82": "B", "\u2c83": "b",
        "\u2c88": "E", "\u2c89": "e", "\u2c8c": "Z", "\u2c8d": "z",
        "\u2c8e": "H", "\u2c8f": "h", "\u2c92": "I", "\u2c93": "i",
        "\u2c94": "K", "\u2c95": "k", "\u2c96": "L", "\u2c97": "l",
        "\u2c98": "M", "\u2c99": "m", "\u2c9a": "N", "\u2c9b": "n",
        "\u2c9e": "O", "\u2c9f": "o", "\u2ca2": "P", "\u2ca3": "p",
        "\u2ca4": "C", "\u2ca5": "c", "\u2ca6": "T", "\u2ca7": "t",
        "\u2ca8": "Y", "\u2ca9": "y", "\u2cac": "X", "\u2cad": "x",
        "\u2cb0": "W", "\u2cb1": "w",
        # Restantes do mesmo mecanismo: letras modificadoras
        # maiúsculas/minúsculas, cherokee e lisu latinos, símbolos
        # gregos e armênio men/feh duplicando o comum.
        "\u1d2c": "A", "\u1d2e": "B", "\u1d30": "D",
        "\u1d31": "E", "\u1d33": "G", "\u1d34": "H",
        "\u1d35": "I", "\u1d36": "J", "\u1d37": "K",
        "\u1d38": "L", "\u1d39": "M", "\u1d3a": "N",
        "\u1d3c": "O", "\u1d3e": "P", "\u1d3f": "R",
        "\u1d40": "T", "\u1d41": "U", "\u2c7d": "V",
        "\u1d42": "W", "\u1d43": "a", "\u1d47": "b",
        "\u1d9c": "c", "\u1d48": "d", "\u1d49": "e",
        "\u1da0": "f", "\u1d4d": "g", "\u02b0": "h",
        "\u2071": "i", "\u02b2": "j", "\u1d4f": "k",
        "\u02e1": "l", "\u1d50": "m", "\u207f": "n",
        "\u1d52": "o", "\u1d56": "p", "\u02b3": "r",
        "\u02e2": "s", "\u1d57": "t", "\u1d58": "u",
        "\u1d5b": "v", "\u02b7": "w", "\u02e3": "x",
        "\u02b8": "y", "\u1dbb": "z",
        "\u13a0": "D", "\u13a1": "R", "\u13a3": "O",
        "\u13a5": "V", "\u13ac": "E", "\u13ad": "H",
        "\u13b3": "W", "\u13cd": "S", "\u13d4": "W",
        "\u13d8": "J", "\u13d9": "V", "\u13dd": "L",
        "\u13e2": "P", "\u13e3": "G", "\u13e6": "K",
        "\u13f4": "B", "\ua4d4": "T", "\ua4df": "M",
        "\ua4e0": "N", "\ua4e2": "S", "\ua4f0": "E",
        "\ua4f2": "I", "\ua4f3": "O", "\ua4f4": "U",
        "\u03fd": "C", "\u03f0": "k", "\u03f1": "p",
        "\u03fa": "M", "\u0544": "M", "\u0556": "F",
        # Caixa oposta do mesmo homóglifo: a chave é sem caixa, então
        # mapear só uma caixa deixava a outra duplicar o comum
        # (cherokee minúsculo, grego/cirílico/armênio minúsculo,
        # alfa maiúsculo, script G e chi maiúsculos).
        "\u2c6d": "A", "\ua7ac": "G", "\ua7ae": "I",
        "\u01a6": "R", "\ua7b3": "X",
        "\u03b2": "b", "\u03b5": "e", "\u03b6": "z",
        "\u03b7": "h", "\u03b9": "i", "\u03ba": "k",
        "\u03bc": "m", "\u03a5": "U", "\u03a9": "W",
        "\u037f": "J", "\u03fb": "m", "\u037b": "c",
        "\u0432": "b", "\u043c": "m", "\u043d": "h",
        "\u0423": "Y", "\u0574": "m", "\u0586": "f",
        "\uab70": "d", "\uab71": "r", "\uab73": "o",
        "\uab75": "v", "\uab7a": "a", "\uab7c": "e",
        "\uab7d": "h", "\uab83": "w", "\uab8b": "h",
        "\uab9d": "s", "\uaba4": "w", "\uaba8": "j",
        "\uaba9": "v", "\uabad": "l", "\uabb2": "p",
        "\uabb3": "g", "\uabb6": "k", "\u13fc": "b",
    }
)


def _chave_apelido(apelido: str) -> str:
    # NFKC: "Ａurora" fullwidth é o mesmo apelido que "Aurora".
    normalizado = unicodedata.normalize("NFKC", apelido)
    return " ".join(normalizado.translate(_HOMOGLIFOS).split()).casefold()


def _letra_nao_latina(caractere: str) -> bool:
    return unicodedata.category(caractere).startswith(
        "L"
    ) and "LATIN" not in unicodedata.name(caractere, "")


def _apelidos_confundiveis(um: str, outro: str) -> bool:
    # Homóglifo de alfabeto ainda não mapeado: dois apelidos do mesmo
    # tamanho que só diferem em posições de letra de outro alfabeto
    # (georgiano, delta grego, cherokee) são o mesmo rótulo visual e
    # não coexistem, sem enumerar alfabeto a alfabeto. Sozinho, o
    # apelido em outro alfabeto segue legítimo; diferença só entre
    # letras latinas (acento, outra letra) não é confundível aqui.
    chave_um = _chave_apelido(um)
    chave_outro = _chave_apelido(outro)
    if len(chave_um) != len(chave_outro) or chave_um == chave_outro:
        return chave_um == chave_outro
    diferentes = [
        (a, b) for a, b in zip(chave_um, chave_outro) if a != b
    ]
    iguais = len(chave_um) - len(diferentes)
    return (
        iguais >= 1
        and len(diferentes) <= iguais
        and all(
            (
                unicodedata.category(a).startswith("L")
                and unicodedata.category(b).startswith("L")
                and (_letra_nao_latina(a) or _letra_nao_latina(b))
            )
            # Dígito de outro alfabeto na posição do dígito comum
            # ("Projeto1" com dígito bengali/árabe) é o mesmo
            # homóglifo não mapeado; dígito comum diferente
            # ("Projeto1"/"Projeto2") segue distinto.
            or (
                unicodedata.category(a).startswith("N")
                and unicodedata.category(b).startswith("N")
                and (not a.isascii() or not b.isascii())
            )
            for a, b in diferentes
        )
    )


def _validar_nome_repositorio(nome: Any) -> str:
    if not isinstance(nome, str) or nome.count("/") != 1:
        raise ErroGeracao("repositório deve usar identificador owner/name, sem URL")
    dono, repo = nome.split("/")
    if (
        not DONO_REPOSITORIO.fullmatch(dono)
        or not NOME_REPOSITORIO.fullmatch(repo)
        or ".." in repo
        or repo.endswith(".")
        or repo.casefold().endswith(".git")
    ):
        raise ErroGeracao("repositório deve usar identificador owner/name, sem URL")
    _validar_texto(nome, "repositório")
    return nome


def _validar_caminho_relativo(caminho: Any) -> Path:
    if not isinstance(caminho, str) or not caminho or caminho != caminho.strip():
        raise ErroGeracao("caminho local do repositório ausente")
    if "\\" in caminho or ":" in caminho or _tem_caractere_oculto(caminho):
        raise ErroGeracao("caminho local deve usar separadores relativos POSIX")
    partes = caminho.split("/")
    if any(
        parte in {"", ".", ".."}
        or parte.endswith((".", " "))
        or (indice == 0 and parte.startswith("~"))
        for indice, parte in enumerate(partes)
    ):
        raise ErroGeracao("caminho do repositório deve ser relativo e canônico")
    return Path(caminho)


def _carregar_manifesto_projetos(caminho: Path, modulo: Any) -> dict[str, Any]:
    # Arquivo regular e com teto: FIFO/dispositivo não trava o gerador e
    # manifesto gigante não vira expansão YAML sem limite.
    try:
        if not caminho.is_file() or caminho.stat().st_size > 1_000_000:
            raise ErroGeracao("manifesto de projetos ausente ou inválido")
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


def _ler_yaml_snapshot(arquivo: Path, modulo: Any, identificador: str) -> Any:
    """Lê um YAML do snapshot recusando arquivo especial, hardlink e excesso.

    Hardlink para fora do snapshot escaparia da contenção que o symlink já
    respeita: o conteúdo viria de fora sem o caminho sair da raiz.
    """
    # Link simbólico é recusado mesmo apontando para dentro do
    # snapshot: diário linkado duplica o dia e mestre linkado troca a
    # fonte sem o caminho declarado mudar.
    if arquivo.is_symlink():
        raise ErroGeracao("arquivo de backlog inválido no snapshot: " + identificador)
    try:
        info = arquivo.stat()
    except OSError as erro:
        raise ErroGeracao("backlog ausente no snapshot local: " + identificador) from erro
    if (
        not arquivo.is_file()
        or info.st_nlink > 1
        or info.st_size > 10_000_000
    ):
        raise ErroGeracao("arquivo de backlog inválido no snapshot: " + identificador)
    try:
        with arquivo.open(encoding="utf-8") as aberto:
            return modulo.ler_yaml(aberto)
    except (OSError, yaml.YAMLError, UnicodeDecodeError) as erro:
        raise ErroGeracao("backlog inválido no snapshot: " + identificador) from erro


def _validar_snapshot(backlog: Path, modulo: Any, identificador: str) -> None:
    """Valida a estrutura do snapshot antes da consolidação canônica.

    Sem isto, snapshot sem ``projeto.yaml`` exportava repositório vazio,
    fase/tarefa malformada era filtrada ou derrubava o gerador com erro
    cru, id duplicado sobrescrevia em silêncio e status desconhecido do
    mestre era coagido para "a fazer" pela biblioteca canônica.
    """
    # Nome de arquivo em grafia divergente (caixa, .yml, dígitos
    # fullwidth) seria ignorado em silêncio pelo padrão canônico:
    # diário/mestre assim não pode fingir que não existe.
    for arquivo in backlog.iterdir():
        nome = unicodedata.normalize("NFKC", arquivo.name)
        if arquivo.name != nome and (
            nome.casefold() == "projeto.yaml"
            or re.fullmatch(r"\d{4}-\d{2}-\d{2}\.ya?ml", nome.casefold())
        ):
            raise ErroGeracao(
                "arquivo de backlog em grafia divergente: " + identificador
            )
        if arquivo.name.casefold() == "projeto.yaml" and arquivo.name != (
            "projeto.yaml"
        ):
            raise ErroGeracao(
                "arquivo de backlog em grafia divergente: " + identificador
            )
        if re.fullmatch(
            r"\d{4}-\d{2}-\d{2}\.ya?ml", arquivo.name.casefold()
        ) and not re.fullmatch(r"\d{4}-\d{2}-\d{2}\.yaml", arquivo.name):
            raise ErroGeracao(
                "arquivo de backlog em grafia divergente: " + identificador
            )
    mestre = _ler_yaml_snapshot(backlog / "projeto.yaml", modulo, identificador)
    if not isinstance(mestre, dict):
        raise ErroGeracao("backlog mestre inválido no snapshot: " + identificador)
    fases = _sanitizar_fases(
        mestre.get("fases") if mestre.get("fases") is not None else []
    )
    tarefas = mestre.get("tarefas") if mestre.get("tarefas") is not None else []
    if not isinstance(tarefas, list):
        raise ErroGeracao("tarefas inválidas no snapshot: " + identificador)
    for tarefa in tarefas:
        if not isinstance(tarefa, dict):
            raise ErroGeracao("tarefa malformada no snapshot: " + identificador)
        if "status" in tarefa and _status_canonico(tarefa["status"]) is None:
            raise ErroGeracao("status inválido no snapshot: " + identificador)
    _sanitizar_tarefas(tarefas)
    ids_mestre = {tarefa["id"] for tarefa in tarefas}
    # No snapshot do catálogo a referência tem de casar exatamente:
    # dependência inexistente ou em caixa divergente viraria elo
    # quebrado no painel em silêncio. O documento base admite
    # dependência externa ao recorte, por isso a exigência é daqui.
    ids_fases = {fase["id"] for fase in fases}
    for tarefa in tarefas:
        # Referência de fase também casa exatamente: fullwidth, caixa
        # divergente ou fase inexistente viraria elo quebrado.
        if "fase" in tarefa and tarefa["fase"] not in ids_fases:
            raise ErroGeracao(
                "fase sem correspondente no snapshot: " + identificador
            )
        for dependencia in tarefa.get("depende_de") or []:
            if dependencia not in ids_mestre:
                raise ErroGeracao(
                    "depende_de sem tarefa correspondente no snapshot: "
                    + identificador
                )
    for diario in sorted(
        backlog.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].yaml")
    ):
        documento_dia = _ler_yaml_snapshot(diario, modulo, identificador)
        if documento_dia is None:
            continue
        if not isinstance(documento_dia, dict):
            raise ErroGeracao("diário inválido no snapshot: " + identificador)
        # A data declarada é a do nome do arquivo: diário retrodatado
        # ou pós-datado mudaria a precedência temporal da consolidação.
        data = documento_dia.get("data")
        try:
            data_valida = (
                isinstance(data, str)
                and data == diario.stem
                and dt.date.fromisoformat(data).isoformat() == data
            )
        except ValueError:
            data_valida = False
        if not data_valida:
            raise ErroGeracao("diário malformado no snapshot: " + identificador)
        entradas = documento_dia.get("tarefas") if documento_dia.get("tarefas") is not None else []
        if not isinstance(entradas, list):
            raise ErroGeracao("diário malformado no snapshot: " + identificador)
        vistos: set[str] = set()
        for entrada in entradas:
            # Status ausente/inválido no diário sobrescreveria o mestre
            # e a biblioteca canônica coagiria para "a fazer",
            # mascarando tarefa concluída; duplicado no mesmo dia
            # faria o último vencer em silêncio.
            if (
                not isinstance(entrada, dict)
                or not isinstance(entrada.get("id"), str)
                or not ID_CANONICO.fullmatch(entrada["id"])
                or _status_canonico(entrada.get("status")) is None
                # Id fora do mestre (ou em caixa divergente) seria
                # ignorado em silêncio pela consolidação canônica.
                or entrada["id"] not in ids_mestre
                or entrada["id"].casefold() in vistos
            ):
                raise ErroGeracao("diário malformado no snapshot: " + identificador)
            vistos.add(entrada["id"].casefold())


def agregar_repositorios(
    documento: dict[str, Any],
    manifesto_path: Path,
    repos_root: Path,
    backlog_lib: Path,
) -> dict[str, Any]:
    """Agrega snapshots locais explicitamente listados; não descobre nem clona repos."""
    if (
        not isinstance(documento, dict)
        or not isinstance(documento.get("meta"), dict)
        or "projetos" in documento
    ):
        raise ErroGeracao("documento base inválido para o catálogo de projetos")
    modulo = _carregar_backlog_lib(backlog_lib)
    manifesto = _carregar_manifesto_projetos(manifesto_path, modulo)
    raiz = repos_root.expanduser().resolve()
    if not raiz.is_dir():
        raise ErroGeracao("raiz de repositórios locais não existe")
    codigos: set[str] = set()
    apelidos: set[str] = set()
    apelidos_vistos: list[str] = []
    nomes_repos: set[str] = set()
    caminhos: set[Path] = set()
    caminhos_chaves: set[str] = set()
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
        apelido = _validar_apelido(apelido)
        chave_apelido = _chave_apelido(apelido)
        if chave_apelido in apelidos or any(
            _apelidos_confundiveis(apelido, visto)
            for visto in apelidos_vistos
        ):
            raise ErroGeracao("apelido de projeto duplicado: " + apelido)
        if not isinstance(tipo, str) or tipo not in {"interno", "cliente"}:
            raise ErroGeracao("tipo de projeto deve ser interno ou cliente")
        repositorios = projeto.get("repositorios")
        if not isinstance(repositorios, list) or not repositorios or len(repositorios) > 20:
            raise ErroGeracao("cada projeto deve declarar de 1 a 20 repositórios")
        codigos.add(codigo)
        apelidos.add(chave_apelido)
        apelidos_vistos.append(apelido)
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
            nome = _validar_nome_repositorio(nome)
            if identificador in ids_repos_projeto:
                raise ErroGeracao("id local de repositório duplicado: " + identificador)
            ids_repos_projeto.add(identificador)
            if nome.casefold() in nomes_repos:
                raise ErroGeracao("repositório duplicado no manifesto: " + nome)
            relativo = _validar_caminho_relativo(caminho_relativo)
            # Link simbólico em qualquer componente é recusado mesmo
            # dentro da raiz: caminho declarado leria outro snapshot e
            # atribuiria as tarefas ao repositório errado.
            acumulado = raiz
            for parte in relativo.parts:
                acumulado = acumulado / parte
                if acumulado.is_symlink():
                    raise ErroGeracao(
                        "caminho local contém link simbólico: " + identificador
                    )
            pasta = (raiz / relativo).resolve()
            try:
                pasta.relative_to(raiz)
            except ValueError as erro:
                raise ErroGeracao("caminho local escapa da raiz de repositórios") from erro
            # Duplicidade também sem caixa/normalização: em sistema de
            # arquivos que ignora caixa, grafias distintas são a mesma pasta.
            chave_caminho = unicodedata.normalize("NFKC", str(pasta)).casefold()
            if pasta in caminhos or chave_caminho in caminhos_chaves:
                raise ErroGeracao("caminho local de repositório duplicado")
            backlog_dir = pasta / "backlog"
            if backlog_dir.is_symlink() or not backlog_dir.is_dir():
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
            _validar_snapshot(backlog_resolvido, modulo, identificador)
            projeto_repo, dias = modulo.carregar(str(backlog_resolvido))
            if not isinstance(projeto_repo, dict) or not isinstance(dias, list):
                raise ErroGeracao("estrutura de backlog inválida: " + identificador)
            diarios_repo = []
            for dia in dias:
                if not isinstance(dia, dict) or not isinstance(dia.get("data"), str):
                    raise ErroGeracao("diário sem data textual: " + identificador)
                diarios_repo.append(dia["data"])
            repo_doc = {
                "id": identificador,
                "nome": nome,
                "fases": _sanitizar_fases(projeto_repo.get("fases") if projeto_repo.get("fases") is not None else []),
                "tarefas": _sanitizar_tarefas(projeto_repo.get("tarefas") if projeto_repo.get("tarefas") is not None else []),
                "diarios_considerados": diarios_repo,
            }
            titulos_repo = {
                tarefa["id"]: tarefa["titulo"]
                for tarefa in repo_doc["tarefas"]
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
            caminhos_chaves.add(chave_caminho)

        resultado.append({
            "codigo": codigo,
            "apelido": apelido,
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

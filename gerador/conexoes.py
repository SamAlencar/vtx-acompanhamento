"""Fonte operacional de ferramentas e conexões por projeto (VTX-118).

Lê manifestos declarativos no contrato VTX-115 do ``vtx-core``
(``projects/<projeto>/conexoes.yaml``, schema_version 1) explicitamente
listados na linha de comando e um payload de catálogo declarado
(``{"catalog": [{"id", "name", "url"}, ...]}``, com links para as fichas
F12), e gera o JSON privado consumido pela aba "Ferramentas e conexões"
(``web/conexoes-logica.js``, kind ``private-project-connections``).

Limites: somente leitura e somente metadados declarados. O
``segredo_ref`` do manifesto é validado no formato do contrato e
**descartado** — nunca entra na saída, nem como presença/ausência.
Nenhuma conexão é ativada, testada ou consultada; o estado exibido é
declarativo, não medição de saúde. Sem manifesto declarado não há
fonte: a CLI exige ao menos um ``--manifesto`` e recusa inventar
projetos. A saída é privada (fora da árvore Git, modo 0600) e só deve
ser servida atrás do Access da VTX-096; a prévia pública continua com
a fixture sintética ``data/conexoes.synthetic.json``.

Validação fail-closed, espelhando o schema VTX-115 e o validador web:
campo desconhecido, enum fora do contrato (inclusive em tipo não
textual, que escapava como ``TypeError``), id duplicado, ferramenta
fora do catálogo, escopo fora do formato ``recurso:ação`` ou acima
dos tetos do contrato, chave JSON duplicada no catálogo, nome com
conteúdo sensível ou caractere de controle e catálogo/carimbo fora
do contrato também quando passados direto a ``construir_conexoes``
recusam a fonte inteira, sem ecoar o valor recusado.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

import yaml

try:
    from gerador.gerar import ErroGeracao, gravar_privado
except ModuleNotFoundError:  # execução direta: python3 gerador/conexoes.py
    from gerar import ErroGeracao, gravar_privado  # type: ignore[no-redef]

TIPOS = {"api", "mcp", "webhook", "oauth", "storage", "database"}
AMBIENTES = {"dev", "staging", "producao"}
ESTADOS = {"planejada", "ativa", "desativada"}
ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
ESCOPO = re.compile(r"^[a-z][a-z0-9_-]*:[a-z][a-z0-9_-]*$")
SEGREDO_REF = re.compile(r"^(env|github_secret|vault):[A-Z0-9_./-]+$")
URL_CATALOGO = re.compile(
    r"^https://github\.com/SamAlencar/vtx-core/blob/main/"
    r"knowledge/ferramentas/[a-z0-9-]+/[a-z0-9-]+\.md$"
)
# Mesmos padrões de gerador/gerar.py: segredo conhecido bloqueia a fonte.
PADROES_SEGREDO = (
    re.compile(r"(?i)\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    re.compile(r"(?i)\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    re.compile(r"(?i)\b(?:Bearer|Basic|Token)\s+[A-Za-z0-9._~+/=-]{12,}"),
    re.compile(r"(?i)\bAuthorization\s*:\s*Token\s+[A-Za-z0-9._~+/=-]{12,}"),
    re.compile(r"(?i)-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----"),
    re.compile(r"(?i)\b(?:secret|senha|password|passwd|token|chave[_-]?(?:api|secreta|privada)|(?:client|access|api|private|auth)[_-]?(?:secret|token|key))(?:[_-]?(?:key|value))?\s*[:=]\s*[^\s]{6,}"),
    re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"\bglpat-[A-Za-z0-9_-]{15,}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{4,}\b"),
    re.compile(
        r"(?i)\b(?:senha|password|passwd|token|api[_-]?key|secret|segredo)"
        r"\s*[:=]\s*\S+"
    ),
)
PADROES_PESSOAIS = (
    re.compile(r"(?i)\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),
    re.compile(r"(?i)\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"),
    re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b"),
    re.compile(r"\(\d{2}\)\s*9?\d{4}-\d{4}\b"),
)
# Controle, bidi e largura zero escondem texto do leitor sem mudar o
# valor exibido; nome de ferramenta não precisa de nenhum deles.
CONTROLE = re.compile(r"[\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2060\ufeff]")
TAMANHO_MAXIMO_ARQUIVO = 1024 * 1024
MAX_MANIFESTOS = 50
MAX_CONEXOES_POR_PROJETO = 50
MAX_CATALOGO = 200
MAX_ESCOPOS = 100
MAX_ESCOPO_CARACTERES = 80  # maxLength do schema VTX-115


class ErroConexoes(ValueError):
    """Manifesto ou catálogo inválido ou não exportável."""


def _texto(valor: Any, campo: str, limite: int = 120) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ErroConexoes(f"{campo} deve ser texto não vazio")
    texto = unicodedata.normalize("NFKC", valor.strip())
    # Recusa todo caractere de formatação Unicode (categoria Cf),
    # grapheme joiner e seletores de variação; a lista explícita
    # anterior deixava invisíveis fora dela fragmentarem padrões.
    if any(
        unicodedata.category(caractere) == "Cf"
        or caractere == "\u034f"
        or "\ufe00" <= caractere <= "\ufe0f"
        or "\U000e0100" <= caractere <= "\U000e01ef"
        for caractere in texto
    ):
        raise ErroConexoes(f"{campo} contém caractere de formatação")
    try:
        texto.encode("utf-8")
    except UnicodeEncodeError as erro:
        raise ErroConexoes(f"{campo} deve ser texto UTF-8 válido") from erro
    if len(texto) > limite:
        raise ErroConexoes(f"{campo} excede {limite} caracteres")
    if CONTROLE.search(texto):
        raise ErroConexoes(f"{campo} contém caractere de controle")
    for padrao in PADROES_SEGREDO + PADROES_PESSOAIS:
        if padrao.search(texto):
            raise ErroConexoes(f"conteúdo sensível bloqueado em {campo}")
    return texto


def _sensivel(valor: str) -> bool:
    """Padrão de segredo/dado pessoal conhecido, mesmo em campo de id."""
    return any(
        padrao.search(valor) for padrao in PADROES_SEGREDO + PADROES_PESSOAIS
    )


def _sem_chaves_duplicadas(no: Any, visitados: set[int] | None = None) -> None:
    """Recusa chaves duplicadas e âncoras/aliases YAML (fail-closed).

    Alias reusa o mesmo nó composto: sem esta recusa, âncoras aninhadas
    expandem exponencialmente na leitura (arquivo pequeno, memória e
    tempo sem teto) antes de qualquer validação de campos. Manifesto
    VTX-115 não precisa de âncora nem de chave de mescla.
    """
    if visitados is None:
        visitados = set()
    if id(no) in visitados:
        raise ErroConexoes("âncora ou alias YAML não permitido no manifesto")
    visitados.add(id(no))
    if isinstance(no, yaml.MappingNode):
        vistos: set[str] = set()
        for chave, valor in no.value:
            if isinstance(chave, yaml.ScalarNode):
                if chave.value in vistos:
                    raise ErroConexoes("chave YAML duplicada no manifesto")
                vistos.add(chave.value)
            _sem_chaves_duplicadas(chave, visitados)
            _sem_chaves_duplicadas(valor, visitados)
    elif isinstance(no, yaml.SequenceNode):
        for item in no.value:
            _sem_chaves_duplicadas(item, visitados)


def _ler_limitado(caminho: Any, rotulo: str) -> bytes:
    """Lê no máximo o teto + 1 byte: arquivo gigante não entra inteiro."""
    if not isinstance(caminho, (str, Path)):
        raise ErroConexoes(f"{rotulo} deve ser um caminho")
    try:
        with Path(caminho).open("rb") as arquivo:
            bruto = arquivo.read(TAMANHO_MAXIMO_ARQUIVO + 1)
    except OSError as erro:
        raise ErroConexoes(f"{rotulo} ausente ou ilegível") from erro
    if len(bruto) > TAMANHO_MAXIMO_ARQUIVO:
        raise ErroConexoes(f"{rotulo} excede o tamanho máximo")
    return bruto


def carregar_manifesto(caminho: Path) -> dict[str, Any]:
    """Lê e valida um manifesto VTX-115; devolve só metadados exportáveis."""
    bruto = _ler_limitado(caminho, "manifesto")
    try:
        texto = bruto.decode("utf-8")
        _sem_chaves_duplicadas(yaml.compose(texto))
        manifesto = yaml.safe_load(texto)
    except ErroConexoes:
        raise
    except (yaml.YAMLError, ValueError, RecursionError) as erro:
        # ValueError cobre UTF-8 inválido e o limite de dígitos de
        # inteiro do Python; RecursionError, o aninhamento excessivo.
        # Sem isto, escapavam como traceback, não erro nomeado.
        raise ErroConexoes("manifesto YAML inválido") from erro
    if (
        not isinstance(manifesto, dict)
        or set(manifesto) != {"schema_version", "projeto_id", "conexoes"}
        or type(manifesto.get("schema_version")) is not int
        or manifesto.get("schema_version") != 1
    ):
        raise ErroConexoes("manifesto deve usar schema_version 1 e campos exatos")
    projeto_id = manifesto.get("projeto_id")
    if (
        not isinstance(projeto_id, str)
        or not ID.fullmatch(projeto_id)
        or _sensivel(projeto_id)
    ):
        raise ErroConexoes("projeto_id inválido no manifesto")
    conexoes = manifesto.get("conexoes")
    if not isinstance(conexoes, list) or len(conexoes) > MAX_CONEXOES_POR_PROJETO:
        raise ErroConexoes("conexoes deve ser lista de até 50 itens")
    saida: list[dict[str, Any]] = []
    ids: set[str] = set()
    for conexao in conexoes:
        if not isinstance(conexao, dict) or not {
            "id", "ferramenta_id", "tipo", "ambiente", "status",
        } <= set(conexao) <= {
            "id", "ferramenta_id", "tipo", "ambiente", "status",
            "segredo_ref", "escopos",
        }:
            raise ErroConexoes("conexão com campos fora do contrato VTX-115")
        identificador = conexao.get("id")
        ferramenta = conexao.get("ferramenta_id")
        if (
            not isinstance(identificador, str)
            or not ID.fullmatch(identificador)
            or _sensivel(identificador)
        ):
            raise ErroConexoes("id de conexão inválido")
        if identificador in ids:
            raise ErroConexoes("id de conexão duplicado no projeto")
        ids.add(identificador)
        if (
            not isinstance(ferramenta, str)
            or not ID.fullmatch(ferramenta)
            or _sensivel(ferramenta)
        ):
            raise ErroConexoes("ferramenta_id inválido")
        # Tipo não textual (lista/mapa YAML) não é hashable e escapava
        # como TypeError/traceback na consulta ao conjunto do enum.
        if not isinstance(conexao.get("tipo"), str) or conexao["tipo"] not in TIPOS:
            raise ErroConexoes("tipo de conexão fora do contrato")
        if (
            not isinstance(conexao.get("ambiente"), str)
            or conexao["ambiente"] not in AMBIENTES
        ):
            raise ErroConexoes("ambiente fora do contrato")
        if (
            not isinstance(conexao.get("status"), str)
            or conexao["status"] not in ESTADOS
        ):
            raise ErroConexoes("status fora do contrato")
        if "segredo_ref" in conexao:
            referencia = conexao["segredo_ref"]
            if (
                not isinstance(referencia, str)
                or len(referencia) > 160
                or not SEGREDO_REF.fullmatch(referencia)
            ):
                raise ErroConexoes("segredo_ref fora do formato do contrato")
            # Validado e descartado: nunca entra na saída.
        escopos = conexao.get("escopos", [])
        if (
            not isinstance(escopos, list)
            or len(escopos) > MAX_ESCOPOS
            or any(
                not isinstance(escopo, str)
                or len(escopo) > MAX_ESCOPO_CARACTERES
                or not ESCOPO.fullmatch(escopo)
                or _sensivel(escopo)
                for escopo in escopos
            )
            or len(set(escopos)) != len(escopos)
        ):
            raise ErroConexoes("escopos fora do formato recurso:ação")
        saida.append({
            "id": identificador,
            "tool_id": ferramenta,
            "type": conexao["tipo"],
            "environment": conexao["ambiente"],
            "status": conexao["status"],
            "scopes": list(escopos),
        })
    return {"id": projeto_id, "name": projeto_id, "connections": saida}


def _objeto_json_sem_duplicadas(pares: list[tuple[str, Any]]) -> dict[str, Any]:
    """Recusa chave JSON duplicada em qualquer nível, sem ecoar a chave.

    Sem isto, ``json.loads`` mantém só o último valor: um primeiro
    ``catalog``/``url``/``id`` inválido ficaria escondido atrás do
    segundo e a fonte seria aceita como se ele não existisse. A chave
    já chega decodificada, então a forma escapada (``\u0063atalog``)
    também é detectada.
    """
    objeto: dict[str, Any] = {}
    for chave, valor in pares:
        if chave in objeto:
            raise ErroConexoes("chave JSON duplicada no catálogo")
        objeto[chave] = valor
    return objeto


def _constante_json_recusada(_constante: str) -> Any:
    """Recusa NaN/Infinity/-Infinity, que não são JSON válido."""
    raise ErroConexoes("catálogo JSON inválido")


def carregar_catalogo(caminho: Path) -> list[dict[str, Any]]:
    """Lê o payload declarado do catálogo F12 (id, name, url da ficha)."""
    bruto = _ler_limitado(caminho, "catálogo")
    try:
        payload = json.loads(
            bruto.decode("utf-8"),
            object_pairs_hook=_objeto_json_sem_duplicadas,
            parse_constant=_constante_json_recusada,
        )
    except ErroConexoes:
        raise
    except (ValueError, RecursionError) as erro:
        # ValueError cobre JSONDecodeError, UTF-8 inválido e o limite
        # de dígitos de inteiro do Python (>4300 dígitos escapava como
        # traceback); RecursionError, o aninhamento excessivo.
        raise ErroConexoes("catálogo JSON inválido") from erro
    if not isinstance(payload, dict) or set(payload) != {"catalog"}:
        raise ErroConexoes("catálogo deve ser objeto com a chave catalog")
    return _validar_catalogo(payload["catalog"])


def _validar_catalogo(catalogo: Any) -> list[dict[str, Any]]:
    """Valida a lista do catálogo já decodificada e devolve cópia limpa."""
    if not isinstance(catalogo, list) or not catalogo or len(catalogo) > MAX_CATALOGO:
        raise ErroConexoes("catalog deve conter de 1 a 200 ferramentas")
    saida: list[dict[str, Any]] = []
    ids: set[str] = set()
    for ferramenta in catalogo:
        if not isinstance(ferramenta, dict) or set(ferramenta) != {"id", "name", "url"}:
            raise ErroConexoes("ferramenta do catálogo com campos fora do contrato")
        identificador = ferramenta.get("id")
        if not isinstance(identificador, str) or not ID.fullmatch(identificador):
            raise ErroConexoes("id de ferramenta inválido no catálogo")
        if identificador in ids:
            raise ErroConexoes("id de ferramenta duplicado no catálogo")
        ids.add(identificador)
        url = ferramenta.get("url")
        if not isinstance(url, str) or not URL_CATALOGO.fullmatch(url):
            raise ErroConexoes("url de ficha fora do catálogo F12")
        saida.append({
            "id": identificador,
            "name": _texto(ferramenta.get("name"), "nome da ferramenta"),
            "url": url,
        })
    return saida


def construir_conexoes(
    manifestos: list[Path],
    catalogo: list[dict[str, Any]],
    *,
    gerado_em: str | None = None,
) -> dict[str, Any]:
    """Consolida os manifestos declarados no documento privado da aba."""
    if (
        not isinstance(manifestos, list)
        or not manifestos
        or len(manifestos) > MAX_MANIFESTOS
    ):
        raise ErroConexoes("declare de 1 a 50 manifestos")
    # Catálogo passado direto (sem carregar_catalogo) passa pela mesma
    # validação: URL externa, campo extra, id duplicado ou nome
    # sensível não entram na saída privada por esta porta.
    catalogo = _validar_catalogo(catalogo)
    if gerado_em is not None:
        try:
            carimbo = dt.datetime.fromisoformat(gerado_em)
        except (TypeError, ValueError) as erro:
            raise ErroConexoes("gerado_em deve ser instante ISO com fuso") from erro
        if carimbo.tzinfo is None:
            raise ErroConexoes("gerado_em deve ser instante ISO com fuso")
    ferramentas = {ferramenta["id"] for ferramenta in catalogo}
    projetos: list[dict[str, Any]] = []
    ids_projetos: set[str] = set()
    for caminho in manifestos:
        projeto = carregar_manifesto(caminho)
        if projeto["id"] in ids_projetos:
            raise ErroConexoes("projeto duplicado entre manifestos")
        ids_projetos.add(projeto["id"])
        for conexao in projeto["connections"]:
            if conexao["tool_id"] not in ferramentas:
                raise ErroConexoes("conexão referencia ferramenta fora do catálogo")
        projetos.append(projeto)
    return {
        "meta": {
            "kind": "private-project-connections",
            "contract_version": 1,
            "generated_at": gerado_em
            or dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "notice": (
                "Fonte privada declarativa dos manifestos VTX-115; estados "
                "são declarações, não verificações de saúde. Servir somente "
                "atrás do Access (VTX-096)."
            ),
        },
        "catalog": catalogo,
        "projects": projetos,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manifesto", type=Path, action="append", required=True,
        help="manifesto conexoes.yaml declarado (repetível)",
    )
    parser.add_argument(
        "--catalogo-json", type=Path, required=True,
        help="payload declarado do catálogo F12 (id, name, url)",
    )
    parser.add_argument(
        "--output", type=Path, required=True,
        help="destino do JSON privado, fora deste repositório",
    )
    args = parser.parse_args(argv)
    raiz_repo = Path(__file__).resolve().parents[1]
    try:
        documento = construir_conexoes(
            args.manifesto, carregar_catalogo(args.catalogo_json)
        )
        destino = gravar_privado(documento, args.output, raiz_repo)
    except (ErroConexoes, ErroGeracao, OSError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 2
    total = sum(len(p["connections"]) for p in documento["projects"])
    print(
        f"JSON privado de conexões gerado: {destino} "
        f"({len(documento['projects'])} projetos, {total} conexões declaradas)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

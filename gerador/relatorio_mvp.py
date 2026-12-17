"""Avaliador do relatório do MVP (VTX-094): hipóteses H1–H4 do PRD.

Prepara a semana de uso real sem executá-la: valida um registro de
avaliação (sintético ou real, sem dado pessoal nem segredo) de forma
fail-closed e aplica os limiares aprovados por Samuel em 14/12/2026
(docs/prd-mvp.md §5–§6). A saída é uma recomendação sugerida
(continuar, pivotar, parar ou incompleto); a decisão é de Samuel
(etapa 6 do fluxo mvp-poc) e nada aqui a substitui, publica, contrata
serviço ou cria conta.

Uso:
    python3 -m gerador.relatorio_mvp data/relatorio-mvp.synthetic.json
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

CHAVES_REGISTRO = {
    "origem",
    "h1_dias",
    "h2",
    "h3",
    "h4",
    "custo_total_reais",
    "supabase",
    "debitos",
}
CHAVES_DIA = {
    "dia",
    "minutos",
    "reconstrucao_manual",
    "informacao_essencial_ausente",
    "bloqueios_encontrados",
}
CHAVES_H2 = {
    "total",
    "concordantes",
    "com_fonte",
    "divergencias_silenciosas",
    "falsos_positivos_saude",
}
CHAVES_H3 = {
    "telas_total",
    "telas_com_timestamp",
    "atualizacao_detectavel",
    "falha_apresentada_como_atual",
}
CHAVES_H4 = {
    "estado",
    "aprovacao_publicacao",
    "custo_adicional_reais",
    "vazamento",
    "caminho_para_painel_interno",
}
CHAVES_SUPABASE = {
    "necessidade_historico_consultavel",
    "necessidade_acoes_gravadas",
    "alternativa_arquivos_insuficiente",
    "justificativa",
}

DIAS_TIMEBOX = 5
MINUTOS_H1 = 5
DIAS_OK_H1 = 4
AMOSTRA_MINIMA_H2 = 20


def _erro(mensagem: str) -> ValueError:
    return ValueError(mensagem)


def _exigir_chaves(objeto: object, chaves: set[str], onde: str) -> dict:
    if not isinstance(objeto, dict):
        raise _erro(f"{onde}: esperado objeto")
    if set(objeto) != chaves:
        raise _erro(
            f"{onde}: chaves exatas {sorted(chaves)}, "
            f"recebidas {sorted(objeto)}"
        )
    return objeto


def _inteiro(valor: object, onde: str) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
        raise _erro(f"{onde}: esperado inteiro >= 0")
    return valor


def _numero(valor: object, onde: str) -> float:
    if (
        isinstance(valor, bool)
        or not isinstance(valor, (int, float))
        or not math.isfinite(valor)
        or valor < 0
    ):
        raise _erro(f"{onde}: esperado número finito >= 0")
    return float(valor)


def _booleano(valor: object, onde: str) -> bool:
    if not isinstance(valor, bool):
        raise _erro(f"{onde}: esperado booleano")
    return valor


def validar_registro(registro: object) -> dict:
    """Valida a forma do registro; qualquer desvio recusa o registro inteiro."""
    reg = _exigir_chaves(registro, CHAVES_REGISTRO, "registro")
    if reg["origem"] not in ("sintetico", "real"):
        raise _erro("origem: esperado 'sintetico' ou 'real'")

    dias = reg["h1_dias"]
    if not isinstance(dias, list) or len(dias) > DIAS_TIMEBOX:
        raise _erro(f"h1_dias: esperado lista com até {DIAS_TIMEBOX} dias")
    for indice, bruto in enumerate(dias, 1):
        dia = _exigir_chaves(bruto, CHAVES_DIA, f"h1_dias[{indice}]")
        if _inteiro(dia["dia"], "dia") != indice:
            raise _erro("h1_dias: dias sequenciais a partir de 1")
        _numero(dia["minutos"], "minutos")
        _booleano(dia["reconstrucao_manual"], "reconstrucao_manual")
        _booleano(
            dia["informacao_essencial_ausente"], "informacao_essencial_ausente"
        )
        _inteiro(dia["bloqueios_encontrados"], "bloqueios_encontrados")

    h2 = _exigir_chaves(reg["h2"], CHAVES_H2, "h2")
    for chave in CHAVES_H2:
        _inteiro(h2[chave], f"h2.{chave}")
    if h2["concordantes"] > h2["total"] or h2["com_fonte"] > h2["total"]:
        raise _erro("h2: concordantes/com_fonte não excedem o total")

    h3 = _exigir_chaves(reg["h3"], CHAVES_H3, "h3")
    _inteiro(h3["telas_total"], "h3.telas_total")
    _inteiro(h3["telas_com_timestamp"], "h3.telas_com_timestamp")
    if h3["telas_com_timestamp"] > h3["telas_total"]:
        raise _erro("h3: telas_com_timestamp não excede telas_total")
    _booleano(h3["atualizacao_detectavel"], "h3.atualizacao_detectavel")
    _booleano(
        h3["falha_apresentada_como_atual"], "h3.falha_apresentada_como_atual"
    )

    h4 = _exigir_chaves(reg["h4"], CHAVES_H4, "h4")
    if h4["estado"] not in ("nao_avaliado", "avaliado"):
        raise _erro("h4.estado: esperado 'nao_avaliado' ou 'avaliado'")
    _booleano(h4["aprovacao_publicacao"], "h4.aprovacao_publicacao")
    _numero(h4["custo_adicional_reais"], "h4.custo_adicional_reais")
    _booleano(h4["vazamento"], "h4.vazamento")
    _booleano(h4["caminho_para_painel_interno"], "h4.caminho_para_painel_interno")
    if h4["estado"] == "avaliado" and not h4["aprovacao_publicacao"]:
        raise _erro(
            "h4: prévia só pode ser avaliada após aprovação específica "
            "de publicação (PRD §6); sem ela, estado é 'nao_avaliado'"
        )
    if h4["estado"] == "nao_avaliado" and (
        h4["custo_adicional_reais"] != 0
        or h4["vazamento"]
        or h4["caminho_para_painel_interno"]
    ):
        raise _erro("h4 nao_avaliado: custo/vazamento/caminho devem ser zero/falso")

    _numero(reg["custo_total_reais"], "custo_total_reais")

    supabase = _exigir_chaves(reg["supabase"], CHAVES_SUPABASE, "supabase")
    for chave in CHAVES_SUPABASE - {"justificativa"}:
        _booleano(supabase[chave], f"supabase.{chave}")
    if not isinstance(supabase["justificativa"], str):
        raise _erro("supabase.justificativa: esperado texto")

    debitos = reg["debitos"]
    if not isinstance(debitos, list) or any(
        not isinstance(item, str) or not item.strip() for item in debitos
    ):
        raise _erro("debitos: esperado lista de textos não vazios")
    return reg


def _avaliar_h1(dias: list[dict]) -> dict:
    if len(dias) < DIAS_TIMEBOX:
        return {
            "resultado": "incompleta",
            "detalhe": f"{len(dias)}/{DIAS_TIMEBOX} dias registrados",
        }
    if any(dia["informacao_essencial_ausente"] for dia in dias):
        return {
            "resultado": "reprovada",
            "detalhe": "informação essencial ausente em ao menos um dia",
        }
    dias_ok = sum(
        1
        for dia in dias
        if dia["minutos"] <= MINUTOS_H1 and not dia["reconstrucao_manual"]
    )
    aprovada = dias_ok >= DIAS_OK_H1
    return {
        "resultado": "aprovada" if aprovada else "reprovada",
        "detalhe": (
            f"{dias_ok}/{DIAS_TIMEBOX} dias em até {MINUTOS_H1} minutos "
            "sem reconstrução manual"
        ),
    }


def _avaliar_h2(h2: dict) -> dict:
    if h2["total"] < AMOSTRA_MINIMA_H2:
        return {
            "resultado": "incompleta",
            "detalhe": f"amostra {h2['total']}/{AMOSTRA_MINIMA_H2} itens",
        }
    aprovada = (
        h2["concordantes"] == h2["total"]
        and h2["com_fonte"] == h2["total"]
        and h2["divergencias_silenciosas"] == 0
        and h2["falsos_positivos_saude"] == 0
    )
    return {
        "resultado": "aprovada" if aprovada else "reprovada",
        "detalhe": (
            f"{h2['concordantes']}/{h2['total']} concordantes, "
            f"{h2['com_fonte']}/{h2['total']} com fonte, "
            f"{h2['divergencias_silenciosas']} divergências silenciosas, "
            f"{h2['falsos_positivos_saude']} falsos positivos de saúde"
        ),
    }


def _avaliar_h3(h3: dict) -> dict:
    if h3["telas_total"] == 0:
        return {"resultado": "incompleta", "detalhe": "nenhuma tela conferida"}
    aprovada = (
        h3["telas_com_timestamp"] == h3["telas_total"]
        and h3["atualizacao_detectavel"]
        and not h3["falha_apresentada_como_atual"]
    )
    return {
        "resultado": "aprovada" if aprovada else "reprovada",
        "detalhe": (
            f"timestamp em {h3['telas_com_timestamp']}/{h3['telas_total']} "
            f"telas; atualização detectável: {h3['atualizacao_detectavel']}; "
            "falha apresentada como atual: "
            f"{h3['falha_apresentada_como_atual']}"
        ),
    }


def _avaliar_h4(h4: dict) -> dict:
    if h4["estado"] == "nao_avaliado":
        return {
            "resultado": "nao_avaliada",
            "detalhe": "prévia pública sintética sem aprovação de publicação",
        }
    aprovada = (
        h4["custo_adicional_reais"] == 0
        and not h4["vazamento"]
        and not h4["caminho_para_painel_interno"]
    )
    return {
        "resultado": "aprovada" if aprovada else "reprovada",
        "detalhe": (
            f"custo adicional R$ {h4['custo_adicional_reais']:.2f}; "
            f"vazamento: {h4['vazamento']}; caminho para o painel interno: "
            f"{h4['caminho_para_painel_interno']}"
        ),
    }


def _avaliar_supabase(supabase: dict) -> dict:
    necessidade = (
        supabase["necessidade_historico_consultavel"]
        or supabase["necessidade_acoes_gravadas"]
    )
    justificado = bool(
        necessidade
        and supabase["alternativa_arquivos_insuficiente"]
        and supabase["justificativa"].strip()
    )
    if justificado:
        motivo = (
            "necessidade comprovada de histórico consultável ou ações "
            "gravadas, com arquivos no repositório insuficientes; "
            "conta/custo seguem decisão de Samuel"
        )
    elif not necessidade:
        motivo = "sem necessidade comprovada de histórico consultável ou ações gravadas"
    elif not supabase["alternativa_arquivos_insuficiente"]:
        motivo = "histórico em arquivos no repositório ainda basta"
    else:
        motivo = "justificativa vazia"
    return {"justificado": justificado, "motivo": motivo}


def avaliar(registro: object) -> dict:
    """Aplica os limiares do PRD e sugere continuar/pivotar/parar."""
    reg = validar_registro(registro)
    hipoteses = {
        "H1": _avaliar_h1(reg["h1_dias"]),
        "H2": _avaliar_h2(reg["h2"]),
        "H3": _avaliar_h3(reg["h3"]),
        "H4": _avaliar_h4(reg["h4"]),
    }
    custo = float(reg["custo_total_reais"])
    motivos: list[str] = []
    if any(hipoteses[h]["resultado"] == "incompleta" for h in ("H1", "H2", "H3")):
        recomendacao = "incompleto"
        motivos.append("semana/amostra incompleta: nenhuma conclusão é válida")
    elif (
        hipoteses["H2"]["resultado"] == "reprovada"
        or hipoteses["H3"]["resultado"] == "reprovada"
        or hipoteses["H4"]["resultado"] == "reprovada"
        or custo > 0
    ):
        recomendacao = "parar"
        if hipoteses["H2"]["resultado"] == "reprovada":
            motivos.append("H2 reprovada: resumo não é fiel à fonte")
        if hipoteses["H3"]["resultado"] == "reprovada":
            motivos.append("H3 reprovada: frescor não é confiável")
        if hipoteses["H4"]["resultado"] == "reprovada":
            motivos.append("H4 reprovada: prévia viola custo/separação")
        if custo > 0:
            motivos.append("custo acima do apetite aprovado de R$ 0")
        motivos.append("corrigir e repetir a medição, ou encerrar; Samuel decide")
    elif hipoteses["H1"]["resultado"] == "reprovada":
        recomendacao = "pivotar"
        motivos.append(
            "H1 reprovada com H2/H3 aprovadas: base confiável, "
            "valor não provado no formato atual"
        )
    else:
        recomendacao = "continuar"
        motivos.append(
            "H1 e H2 aprovadas, H3 sem falha silenciosa e custo R$ 0 "
            "(critérios do PRD §6); H4 não bloqueia sem publicação aprovada"
        )
    return {
        "origem": reg["origem"],
        "hipoteses": hipoteses,
        "custo_total_reais": custo,
        "debitos": list(reg["debitos"]),
        "supabase_auth": _avaliar_supabase(reg["supabase"]),
        "recomendacao_sugerida": recomendacao,
        "motivos": motivos,
        "decisao": "pendente — Samuel decide (portão da VTX-094)",
    }


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("uso: python3 -m gerador.relatorio_mvp <registro.json>", file=sys.stderr)
        return 2
    try:
        registro = json.loads(Path(args[0]).read_text(encoding="utf-8"))
        resultado = avaliar(registro)
    except (OSError, ValueError) as exc:
        print(f"registro recusado: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

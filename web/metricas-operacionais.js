import {
  avaliarAlertas, custosPorProjeto, filtrarSemanas, projetos, resumir, validarDados,
} from "./metricas-operacionais-logica.js";

const $ = (id) => document.getElementById(id);
const moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const numeroFmt = new Intl.NumberFormat("pt-BR");
const ROTULO_SEVERIDADE = { critico: "Crítico", atencao: "Atenção" };
const ROTULO_CATEGORIA = {
  ci: "CI", retrabalho: "Retrabalho", lead_time: "Lead time",
  custo: "Custo", cota_tokens: "Cota de tokens", plano: "Plano ativo",
};
const ROTULO_ESTADO_PLANO = { ativo: "Ativo", cancelamento_agendado: "Cancelamento agendado" };

function el(tag, className, text) {
  const item = document.createElement(tag);
  if (className) item.className = className;
  if (text !== undefined) item.textContent = String(text);
  return item;
}

function percentual(valor) {
  return valor === null ? "—" : valor.toFixed(1).replace(".", ",") + "%";
}

function tabela(cabecalhos, linhas) {
  const wrap = el("div", "table-wrap");
  const table = el("table", "table");
  const thead = el("thead");
  const headRow = el("tr");
  for (const cabecalho of cabecalhos) headRow.append(el("th", "", cabecalho));
  thead.append(headRow);
  const tbody = el("tbody");
  for (const linha of linhas) {
    const row = el("tr");
    for (const celula of linha) row.append(el("td", "", celula));
    tbody.append(row);
  }
  table.append(thead, tbody);
  wrap.append(table);
  return wrap;
}

function render(dados) {
  const selectProjeto = $("filtro-operacional-projeto");
  for (const projeto of projetos(dados)) {
    const opcao = el("option", "", projeto);
    opcao.value = projeto;
    selectProjeto.append(opcao);
  }

  function desenhar() {
    const projeto = selectProjeto.value;
    const severidade = $("filtro-alerta-severidade").value;
    const resumo = resumir(dados, projeto);
    $("metric-vazao").textContent = resumo.vazaoMediaSemanal === null
      ? "—" : resumo.vazaoMediaSemanal.toFixed(1).replace(".", ",") + " tarefas/semana";
    $("metric-lead").textContent = resumo.leadMedianaHoras === null
      ? "—" : resumo.leadMedianaHoras.toFixed(1).replace(".", ",") + " h (p85 máx. " +
        resumo.leadP85MaximoHoras + " h)";
    $("metric-retrabalho").textContent = percentual(resumo.retrabalhoPercentual);
    $("metric-ci").textContent = percentual(resumo.ciSucessoPercentual) +
      " (" + resumo.ciExecucoes + " execuções)";
    $("metric-custo").textContent = moeda.format(resumo.custoTotalBrl);
    $("metric-cota").textContent = percentual(resumo.cotaPercentual) +
      " (" + numeroFmt.format(dados.cota_tokens.usado_periodo) + " de " +
      numeroFmt.format(dados.cota_tokens.limite_periodo) + " tokens)";
    $("metric-planos").textContent = resumo.planosAtivos + " plano(s) · " +
      moeda.format(resumo.custoMensalPlanosBrl) + "/mês";

    const alertas = avaliarAlertas(dados, projeto)
      .filter((a) => severidade === "todos" || a.severidade === severidade);
    const alvoAlertas = $("alertas-operacionais");
    alvoAlertas.replaceChildren(...alertas.map((alerta) => {
      const card = el("article", "card alert-" + alerta.severidade);
      const top = el("div");
      top.append(el("span", "tag", ROTULO_SEVERIDADE[alerta.severidade]),
        document.createTextNode(" "), el("span", "tag", ROTULO_CATEGORIA[alerta.categoria]));
      card.append(top, el("h3", "", alerta.titulo), el("p", "muted", alerta.detalhe),
        el("p", "muted", "Somente leitura: nenhum alerta executa ação nesta plataforma."));
      return card;
    }));
    if (!alertas.length) {
      alvoAlertas.append(el("p", "muted", "Nenhum alerta corresponde aos filtros."));
    }

    const semanas = filtrarSemanas(dados, projeto);
    $("semanas-operacionais").replaceChildren(tabela(
      ["Semana", "Projeto", "Vazão", "Lead mediana/p85", "Retrabalho", "CI", "Custo", "Tokens"],
      semanas.map((s) => [
        s.semana_inicio, s.projeto, s.tarefas_concluidas + " tarefa(s)",
        s.lead_time_mediana_horas + " h / " + s.lead_time_p85_horas + " h",
        s.prs_com_retrabalho + " de " + s.prs_mesclados + " PRs",
        s.ci_sucessos + " de " + s.ci_execucoes + " (" + s.ci_duracao_mediana_min + " min)",
        moeda.format(s.custo_brl), numeroFmt.format(s.tokens_usados),
      ])));

    const custos = custosPorProjeto(dados)
      .filter((c) => projeto === "todos" || c.projeto === projeto);
    $("custos-projetos").replaceChildren(tabela(
      ["Projeto", "Custo no período", "Tokens nas semanas", "Planos ativos", "Custo mensal dos planos"],
      custos.map((c) => [
        c.projeto, moeda.format(c.custoPeriodoBrl), numeroFmt.format(c.tokensUsados),
        c.planosAtivos, moeda.format(c.custoMensalPlanosBrl),
      ])));

    const planos = dados.planos_ativos
      .filter((p) => projeto === "todos" || p.projeto === projeto)
      .sort((a, b) => a.renova_em.localeCompare(b.renova_em));
    $("planos-ativos").replaceChildren(tabela(
      ["Plano", "Projeto", "Custo mensal", "Renova em", "Estado"],
      planos.map((p) => [
        p.nome, p.projeto, moeda.format(p.custo_mensal_brl), p.renova_em,
        ROTULO_ESTADO_PLANO[p.estado],
      ])));
    if (!planos.length) {
      $("planos-ativos").append(el("p", "muted", "Nenhum plano corresponde ao filtro."));
    }
  }

  selectProjeto.addEventListener("change", desenhar);
  $("filtro-alerta-severidade").addEventListener("change", desenhar);
  desenhar();
}

async function start() {
  try {
    const response = await fetch("./data/metricas-operacionais.synthetic.json", { cache: "no-store" });
    if (!response.ok) throw new Error("Falha ao carregar fixture (" + response.status + ").");
    const dados = validarDados(await response.json());
    render(dados);
    $("operacional-notice").textContent =
      "Amostra sintética carregada (" + dados.periodo.inicio + " a " + dados.periodo.fim +
      "). Somente leitura: custos, cota e planos reais só atrás do Access.";
  } catch (error) {
    const notice = $("operacional-notice");
    notice.classList.add("error");
    notice.textContent = "Métricas, custos e alertas indisponíveis: " + error.message;
  }
}
start();

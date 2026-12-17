// Lógica pura de métricas operacionais, custos e alertas (VTX-093).
// Sem DOM e sem rede: valida a fixture sintética (fail-closed),
// agrega vazão, lead time, retrabalho, CI, custos e cota de tokens,
// e deriva alertas dos limiares declarados na fonte.
// Somente leitura: nenhum alerta executa ação nem altera plano/cota.

export const ESTADOS_PLANO = ["ativo", "cancelamento_agendado"];
export const SEVERIDADES = ["critico", "atencao"];

const PROJETO = /^demo-[a-z0-9]+(?:-[a-z0-9]+)*$/;
const DATA = /^\d{4}-\d{2}-\d{2}$/;

function objeto(valor, campo) {
  if (!valor || typeof valor !== "object" || Array.isArray(valor)) {
    throw new Error("Objeto inválido: " + campo);
  }
  return valor;
}

function chavesExatas(valor, esperadas, campo) {
  objeto(valor, campo);
  const atuais = Object.keys(valor).sort();
  const alvo = [...esperadas].sort();
  if (atuais.length !== alvo.length || atuais.some((c, i) => c !== alvo[i])) {
    throw new Error("Campos inválidos em " + campo + ": " + atuais.join(","));
  }
}

function texto(valor, campo) {
  if (typeof valor !== "string" || !valor.trim() || valor !== valor.trim()) {
    throw new Error("Campo obrigatório ausente ou vazio: " + campo);
  }
  return valor;
}

function numero(valor, campo, { inteiro = false, minimo = 0, maximo = Infinity } = {}) {
  if (typeof valor !== "number" || !Number.isFinite(valor) ||
      valor < minimo || valor > maximo || (inteiro && !Number.isInteger(valor))) {
    throw new Error("Número inválido: " + campo);
  }
  return valor;
}

function data(valor, campo) {
  texto(valor, campo);
  if (!DATA.test(valor) || Number.isNaN(Date.parse(valor + "T00:00:00Z"))) {
    throw new Error("Data inválida: " + campo);
  }
  // Recusa datas inexistentes normalizadas pelo parser (ex.: 2026-02-31).
  if (new Date(valor + "T00:00:00Z").toISOString().slice(0, 10) !== valor) {
    throw new Error("Data inválida: " + campo);
  }
  return valor;
}

function projeto(valor, campo) {
  texto(valor, campo);
  if (!PROJETO.test(valor)) {
    throw new Error("Projeto fora do padrão sintético demo-*: " + campo);
  }
  return valor;
}

function validarSemana(semana, chaves) {
  chavesExatas(semana, [
    "semana_inicio", "projeto", "tarefas_concluidas", "prs_mesclados",
    "lead_time_mediana_horas", "lead_time_p85_horas", "prs_com_retrabalho",
    "ci_execucoes", "ci_sucessos", "ci_duracao_mediana_min",
    "custo_brl", "tokens_usados",
  ], "semanas[]");
  data(semana.semana_inicio, "semanas.semana_inicio");
  projeto(semana.projeto, "semanas.projeto");
  const chave = semana.semana_inicio + "|" + semana.projeto;
  if (chaves.has(chave)) throw new Error("Semana duplicada para o projeto: " + chave);
  chaves.add(chave);
  numero(semana.tarefas_concluidas, "semanas.tarefas_concluidas", { inteiro: true });
  numero(semana.prs_mesclados, "semanas.prs_mesclados", { inteiro: true });
  numero(semana.lead_time_mediana_horas, "semanas.lead_time_mediana_horas");
  numero(semana.lead_time_p85_horas, "semanas.lead_time_p85_horas");
  if (semana.lead_time_p85_horas < semana.lead_time_mediana_horas) {
    throw new Error("Lead time p85 menor que a mediana: " + chave);
  }
  numero(semana.prs_com_retrabalho, "semanas.prs_com_retrabalho", { inteiro: true });
  if (semana.prs_com_retrabalho > semana.prs_mesclados) {
    throw new Error("Retrabalho maior que PRs mesclados: " + chave);
  }
  numero(semana.ci_execucoes, "semanas.ci_execucoes", { inteiro: true });
  numero(semana.ci_sucessos, "semanas.ci_sucessos", { inteiro: true });
  if (semana.ci_sucessos > semana.ci_execucoes) {
    throw new Error("Sucessos de CI maiores que execuções: " + chave);
  }
  numero(semana.ci_duracao_mediana_min, "semanas.ci_duracao_mediana_min");
  numero(semana.custo_brl, "semanas.custo_brl");
  numero(semana.tokens_usados, "semanas.tokens_usados", { inteiro: true });
}

function validarPlano(plano, ids) {
  chavesExatas(plano, [
    "id", "nome", "projeto", "custo_mensal_brl", "renova_em", "estado",
  ], "planos_ativos[]");
  const id = texto(plano.id, "planos_ativos.id");
  if (ids.has(id)) throw new Error("Id de plano duplicado: " + id);
  ids.add(id);
  texto(plano.nome, "planos_ativos.nome");
  projeto(plano.projeto, "planos_ativos.projeto");
  numero(plano.custo_mensal_brl, "planos_ativos.custo_mensal_brl");
  data(plano.renova_em, "planos_ativos.renova_em");
  if (!ESTADOS_PLANO.includes(plano.estado)) {
    throw new Error("Estado de plano inválido: " + id);
  }
}

export function validarDados(dados) {
  chavesExatas(dados, [
    "meta", "periodo", "limiares", "cota_tokens", "semanas", "planos_ativos",
  ], "raiz");
  chavesExatas(dados.meta, ["kind", "contract_version", "generated_at", "notice"], "meta");
  if (dados.meta.kind !== "synthetic-operational-metrics") {
    throw new Error("Fonte não identificada como fixture sintética de métricas operacionais.");
  }
  if (dados.meta.contract_version !== 1) throw new Error("Versão de contrato não suportada.");
  texto(dados.meta.generated_at, "meta.generated_at");
  if (Number.isNaN(Date.parse(dados.meta.generated_at))) {
    throw new Error("Data inválida: meta.generated_at");
  }
  if (!texto(dados.meta.notice, "meta.notice").includes("sintética")) {
    throw new Error("Aviso da fonte não declara dado sintético.");
  }
  chavesExatas(dados.periodo, ["inicio", "fim"], "periodo");
  data(dados.periodo.inicio, "periodo.inicio");
  data(dados.periodo.fim, "periodo.fim");
  if (dados.periodo.fim < dados.periodo.inicio) throw new Error("Período invertido.");

  chavesExatas(dados.limiares, [
    "ci_sucesso_minimo_percentual", "retrabalho_maximo_percentual",
    "lead_time_p85_maximo_horas", "cota_tokens_atencao_percentual",
    "cota_tokens_critico_percentual", "custo_semanal_projeto_maximo_brl",
    "plano_renovacao_dias",
  ], "limiares");
  numero(dados.limiares.ci_sucesso_minimo_percentual, "limiares.ci", { maximo: 100 });
  numero(dados.limiares.retrabalho_maximo_percentual, "limiares.retrabalho", { maximo: 100 });
  numero(dados.limiares.lead_time_p85_maximo_horas, "limiares.lead_time_p85");
  numero(dados.limiares.cota_tokens_atencao_percentual, "limiares.cota_atencao", { maximo: 100 });
  numero(dados.limiares.cota_tokens_critico_percentual, "limiares.cota_critico", { maximo: 100 });
  if (dados.limiares.cota_tokens_critico_percentual <
      dados.limiares.cota_tokens_atencao_percentual) {
    throw new Error("Limiar crítico da cota menor que o de atenção.");
  }
  numero(dados.limiares.custo_semanal_projeto_maximo_brl, "limiares.custo_semanal");
  numero(dados.limiares.plano_renovacao_dias, "limiares.plano_renovacao_dias", { inteiro: true });

  chavesExatas(dados.cota_tokens, ["limite_periodo", "usado_periodo", "renova_em"], "cota_tokens");
  numero(dados.cota_tokens.limite_periodo, "cota_tokens.limite_periodo",
    { inteiro: true, minimo: 1 });
  numero(dados.cota_tokens.usado_periodo, "cota_tokens.usado_periodo", { inteiro: true });
  data(dados.cota_tokens.renova_em, "cota_tokens.renova_em");

  if (!Array.isArray(dados.semanas) || !dados.semanas.length) {
    throw new Error("Coleção inválida: semanas");
  }
  const chaves = new Set();
  for (const semana of dados.semanas) {
    validarSemana(semana, chaves);
    if (semana.semana_inicio < dados.periodo.inicio ||
        semana.semana_inicio > dados.periodo.fim) {
      throw new Error("Semana fora do período declarado: " + semana.semana_inicio);
    }
  }
  if (!Array.isArray(dados.planos_ativos)) throw new Error("Coleção inválida: planos_ativos");
  const ids = new Set();
  for (const plano of dados.planos_ativos) validarPlano(plano, ids);
  return dados;
}

export function projetos(dados) {
  return [...new Set([
    ...dados.semanas.map((s) => s.projeto),
    ...dados.planos_ativos.map((p) => p.projeto),
  ])].sort((a, b) => a.localeCompare(b, "pt-BR"));
}

export function filtrarSemanas(dados, projetoSelecionado = "todos") {
  return dados.semanas
    .filter((s) => projetoSelecionado === "todos" || s.projeto === projetoSelecionado)
    .sort((a, b) => a.semana_inicio.localeCompare(b.semana_inicio) ||
      a.projeto.localeCompare(b.projeto, "pt-BR"));
}

function soma(itens, campo) {
  return itens.reduce((total, item) => total + item[campo], 0);
}

function mediaPonderada(itens, valor, peso) {
  const pesos = soma(itens, peso);
  if (!pesos) return null;
  return itens.reduce((total, item) => total + item[valor] * item[peso], 0) / pesos;
}

export function resumir(dados, projetoSelecionado = "todos") {
  const semanas = filtrarSemanas(dados, projetoSelecionado);
  const planos = dados.planos_ativos.filter(
    (p) => projetoSelecionado === "todos" || p.projeto === projetoSelecionado);
  const semanasDistintas = new Set(semanas.map((s) => s.semana_inicio)).size;
  const prs = soma(semanas, "prs_mesclados");
  const ciExecucoes = soma(semanas, "ci_execucoes");
  const custoTotal = soma(semanas, "custo_brl");
  return {
    registros: semanas.length,
    semanasDistintas,
    tarefasConcluidas: soma(semanas, "tarefas_concluidas"),
    vazaoMediaSemanal: semanasDistintas
      ? soma(semanas, "tarefas_concluidas") / semanasDistintas : null,
    prsMesclados: prs,
    // Mediana das medianas semanais ponderada por PRs: aproximação
    // declarada, não mediana bruta dos lead times individuais.
    leadMedianaHoras: mediaPonderada(semanas, "lead_time_mediana_horas", "prs_mesclados"),
    leadP85MaximoHoras: semanas.length
      ? Math.max(...semanas.map((s) => s.lead_time_p85_horas)) : null,
    retrabalhoPercentual: prs ? (soma(semanas, "prs_com_retrabalho") / prs) * 100 : null,
    ciExecucoes,
    ciSucessoPercentual: ciExecucoes
      ? (soma(semanas, "ci_sucessos") / ciExecucoes) * 100 : null,
    ciDuracaoMedianaMin: mediaPonderada(semanas, "ci_duracao_mediana_min", "ci_execucoes"),
    custoTotalBrl: custoTotal,
    custoMedioSemanalBrl: semanasDistintas ? custoTotal / semanasDistintas : null,
    tokensUsadosSemanas: soma(semanas, "tokens_usados"),
    cotaPercentual: (dados.cota_tokens.usado_periodo / dados.cota_tokens.limite_periodo) * 100,
    planosAtivos: planos.filter((p) => p.estado === "ativo").length,
    custoMensalPlanosBrl: soma(
      planos.filter((p) => p.estado === "ativo"), "custo_mensal_brl"),
  };
}

export function custosPorProjeto(dados) {
  return projetos(dados).map((nome) => {
    const semanas = filtrarSemanas(dados, nome);
    const planos = dados.planos_ativos.filter(
      (p) => p.projeto === nome && p.estado === "ativo");
    return {
      projeto: nome,
      custoPeriodoBrl: soma(semanas, "custo_brl"),
      tokensUsados: soma(semanas, "tokens_usados"),
      custoMensalPlanosBrl: soma(planos, "custo_mensal_brl"),
      planosAtivos: planos.length,
    };
  }).sort((a, b) => b.custoPeriodoBrl - a.custoPeriodoBrl ||
    a.projeto.localeCompare(b.projeto, "pt-BR"));
}

function alerta(severidade, categoria, titulo, detalhe) {
  return { severidade, categoria, titulo, detalhe };
}

export function avaliarAlertas(dados, projetoSelecionado = "todos") {
  const resumo = resumir(dados, projetoSelecionado);
  const limiares = dados.limiares;
  const escopo = projetoSelecionado === "todos" ? "todos os projetos" : projetoSelecionado;
  const alertas = [];
  if (resumo.ciSucessoPercentual !== null &&
      resumo.ciSucessoPercentual < limiares.ci_sucesso_minimo_percentual) {
    alertas.push(alerta("atencao", "ci", "Sucesso de CI abaixo do limiar",
      escopo + ": " + resumo.ciSucessoPercentual.toFixed(1) + "% de sucesso, limiar mínimo de " +
      limiares.ci_sucesso_minimo_percentual + "%."));
  }
  if (resumo.retrabalhoPercentual !== null &&
      resumo.retrabalhoPercentual > limiares.retrabalho_maximo_percentual) {
    alertas.push(alerta("atencao", "retrabalho", "Retrabalho acima do limiar",
      escopo + ": " + resumo.retrabalhoPercentual.toFixed(1) +
      "% dos PRs mesclados tiveram retrabalho, limiar máximo de " +
      limiares.retrabalho_maximo_percentual + "%."));
  }
  if (resumo.leadP85MaximoHoras !== null &&
      resumo.leadP85MaximoHoras > limiares.lead_time_p85_maximo_horas) {
    alertas.push(alerta("atencao", "lead_time", "Lead time p85 acima do limiar",
      escopo + ": p85 máximo de " + resumo.leadP85MaximoHoras +
      " h, limiar máximo de " + limiares.lead_time_p85_maximo_horas + " h."));
  }
  for (const semana of filtrarSemanas(dados, projetoSelecionado)) {
    if (semana.custo_brl > limiares.custo_semanal_projeto_maximo_brl) {
      alertas.push(alerta("atencao", "custo", "Custo semanal de projeto acima do limiar",
        semana.projeto + " na semana de " + semana.semana_inicio + ": R$ " +
        semana.custo_brl.toFixed(2) + ", limiar máximo de R$ " +
        limiares.custo_semanal_projeto_maximo_brl.toFixed(2) + "."));
    }
  }
  if (resumo.cotaPercentual >= limiares.cota_tokens_critico_percentual) {
    alertas.push(alerta("critico", "cota_tokens", "Cota de tokens em nível crítico",
      "Uso global de " + resumo.cotaPercentual.toFixed(1) + "% da cota do período, limiar crítico de " +
      limiares.cota_tokens_critico_percentual + "%; renova em " + dados.cota_tokens.renova_em + "."));
  } else if (resumo.cotaPercentual >= limiares.cota_tokens_atencao_percentual) {
    alertas.push(alerta("atencao", "cota_tokens", "Cota de tokens em nível de atenção",
      "Uso global de " + resumo.cotaPercentual.toFixed(1) + "% da cota do período, limiar de atenção de " +
      limiares.cota_tokens_atencao_percentual + "%; renova em " + dados.cota_tokens.renova_em + "."));
  }
  const referencia = Date.parse(dados.meta.generated_at);
  for (const plano of dados.planos_ativos) {
    if (plano.estado !== "ativo") continue;
    if (projetoSelecionado !== "todos" && plano.projeto !== projetoSelecionado) continue;
    const dias = Math.ceil(
      (Date.parse(plano.renova_em + "T00:00:00Z") - referencia) / 86400000);
    if (dias <= limiares.plano_renovacao_dias) {
      alertas.push(alerta(dias < 0 ? "critico" : "atencao", "plano",
        dias < 0 ? "Plano ativo com renovação vencida" : "Plano ativo renovando em breve",
        plano.nome + " (" + plano.projeto + ") renova em " + plano.renova_em +
        " por R$ " + plano.custo_mensal_brl.toFixed(2) + "/mês; decisão de manter ou cancelar é do gestor."));
    }
  }
  const peso = new Map(SEVERIDADES.map((s, i) => [s, i]));
  return alertas.sort((a, b) => peso.get(a.severidade) - peso.get(b.severidade) ||
    a.categoria.localeCompare(b.categoria) || a.titulo.localeCompare(b.titulo, "pt-BR") ||
    a.detalhe.localeCompare(b.detalhe, "pt-BR"));
}

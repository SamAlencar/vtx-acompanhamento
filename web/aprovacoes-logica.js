// Lógica pura da fila de aprovações e do registro de decisões (VTX-092).
// Sem DOM e sem rede: valida a fixture, ordena, filtra e resume.
// A plataforma é somente leitura: aprovar acontece no GitHub, pelo link.

export const TIPOS_FILA = ["pr", "decisao_a2"];
export const PRIORIDADES = ["alta", "media", "baixa"];
export const RESULTADOS_DECISAO = ["aprovada", "recusada", "adiada"];

const URL_GITHUB = /^https:\/\/github\.com\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+\/(pull|issues)\/[0-9]+$/;

function texto(valor, campo) {
  if (typeof valor !== "string" || !valor.trim()) {
    throw new Error("Campo obrigatório ausente ou vazio: " + campo);
  }
  return valor;
}

function dataValida(valor, campo) {
  texto(valor, campo);
  const data = new Date(valor);
  if (Number.isNaN(data.getTime())) throw new Error("Data inválida: " + campo);
  return data;
}

export function urlGithubSegura(valor) {
  // Só link de PR/issue do GitHub, sem credencial, query ou fragmento:
  // é o destino onde a aprovação acontece; qualquer outro é recusado.
  return typeof valor === "string" && URL_GITHUB.test(valor);
}

function validarItemFila(item, ids) {
  if (!item || typeof item !== "object") throw new Error("Item da fila inválido.");
  const id = texto(item.id, "fila.id");
  if (ids.has(id)) throw new Error("Id duplicado na fila: " + id);
  ids.add(id);
  if (!TIPOS_FILA.includes(item.tipo)) throw new Error("Tipo de fila inválido: " + id);
  if (!PRIORIDADES.includes(item.prioridade)) throw new Error("Prioridade inválida: " + id);
  if (item.estado !== "aguardando") throw new Error("Item da fila deve estar aguardando: " + id);
  texto(item.titulo, "fila.titulo");
  texto(item.projeto, "fila.projeto");
  texto(item.tarefa, "fila.tarefa");
  texto(item.solicitante_papel, "fila.solicitante_papel");
  texto(item.contexto, "fila.contexto");
  texto(item.recomendacao, "fila.recomendacao");
  dataValida(item.criado_em, "fila.criado_em");
  if (!Array.isArray(item.opcoes) || item.opcoes.length < 2) {
    throw new Error("Item da fila precisa de ao menos duas opções: " + id);
  }
  for (const opcao of item.opcoes) texto(opcao, "fila.opcoes");
  if (!urlGithubSegura(item.github_url)) {
    throw new Error("Link de aprovação fora do GitHub recusado: " + id);
  }
}

function validarDecisao(decisao, ids) {
  if (!decisao || typeof decisao !== "object") throw new Error("Decisão inválida.");
  const id = texto(decisao.id, "decisoes.id");
  if (ids.has(id)) throw new Error("Id duplicado no registro: " + id);
  ids.add(id);
  if (!RESULTADOS_DECISAO.includes(decisao.resultado)) {
    throw new Error("Resultado de decisão inválido: " + id);
  }
  texto(decisao.titulo, "decisoes.titulo");
  texto(decisao.projeto, "decisoes.projeto");
  texto(decisao.tarefa, "decisoes.tarefa");
  texto(decisao.decisor_papel, "decisoes.decisor_papel");
  texto(decisao.contexto, "decisoes.contexto");
  texto(decisao.opcao_escolhida, "decisoes.opcao_escolhida");
  texto(decisao.justificativa, "decisoes.justificativa");
  dataValida(decisao.decidido_em, "decisoes.decidido_em");
  if (!urlGithubSegura(decisao.github_url)) {
    throw new Error("Link de evidência fora do GitHub recusado: " + id);
  }
}

export function validarDados(dados) {
  if (dados?.meta?.kind !== "synthetic-approvals") {
    throw new Error("Fonte não identificada como fixture sintética de aprovações.");
  }
  if (dados.meta.contract_version !== 1) throw new Error("Versão de contrato não suportada.");
  dataValida(dados.meta.generated_at, "meta.generated_at");
  if (!Array.isArray(dados.fila)) throw new Error("Coleção inválida: fila");
  if (!Array.isArray(dados.decisoes)) throw new Error("Coleção inválida: decisoes");
  const ids = new Set();
  for (const item of dados.fila) validarItemFila(item, ids);
  for (const decisao of dados.decisoes) validarDecisao(decisao, ids);
  return dados;
}

export function ordenarFila(fila) {
  const peso = new Map(PRIORIDADES.map((p, i) => [p, i]));
  return [...fila].sort((a, b) =>
    peso.get(a.prioridade) - peso.get(b.prioridade) ||
    new Date(a.criado_em) - new Date(b.criado_em) ||
    a.id.localeCompare(b.id));
}

export function ordenarDecisoes(decisoes) {
  return [...decisoes].sort((a, b) =>
    new Date(b.decidido_em) - new Date(a.decidido_em) || a.id.localeCompare(b.id));
}

export function filtrarFila(fila, { tipo = "todos", projeto = "todos", busca = "" } = {}) {
  const termo = busca.trim().toLocaleLowerCase("pt-BR");
  return ordenarFila(fila).filter((item) =>
    (tipo === "todos" || item.tipo === tipo) &&
    (projeto === "todos" || item.projeto === projeto) &&
    (!termo || [item.titulo, item.tarefa, item.contexto]
      .some((campo) => campo.toLocaleLowerCase("pt-BR").includes(termo))));
}

export function resumir(dados) {
  const referencia = new Date(dados.meta.generated_at);
  const fila = ordenarFila(dados.fila);
  const esperaDias = fila.length
    ? Math.max(...fila.map((item) =>
        Math.floor((referencia - new Date(item.criado_em)) / 86400000)))
    : 0;
  return {
    aguardando: fila.length,
    aguardandoPr: fila.filter((i) => i.tipo === "pr").length,
    aguardandoA2: fila.filter((i) => i.tipo === "decisao_a2").length,
    decisoesRegistradas: dados.decisoes.length,
    esperaMaximaDias: esperaDias,
  };
}

export function projetosDaFila(dados) {
  return [...new Set([...dados.fila, ...dados.decisoes].map((i) => i.projeto))]
    .sort((a, b) => a.localeCompare(b, "pt-BR"));
}

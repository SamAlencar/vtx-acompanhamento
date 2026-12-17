// Tela de métricas de uso de recursos: somente leitura, fixture sintética.
// Renderização só com createElement/textContent (sem HTML montado a partir de dado).
import {
  TIPOS_ARQUIVO, agregar, filtrarCatalogo, filtrarRegistros, janelaPeriodo,
  validarContrato, valoresDistintos,
} from "./metricas-logica.js";

const $ = (id) => document.getElementById(id);
const pct = (v) => Math.round(v * 100) + "%";

function el(tag, className, text) {
  const item = document.createElement(tag);
  if (className) item.className = className;
  if (text !== undefined) item.textContent = String(text);
  return item;
}

function tabela(cabecalhos, linhas) {
  const table = el("table", "table");
  const thead = el("thead"), headRow = el("tr");
  for (const h of cabecalhos) {
    const th = el("th", "", h);
    th.scope = "col";
    headRow.append(th);
  }
  thead.append(headRow);
  const tbody = el("tbody");
  for (const linha of linhas) {
    const tr = el("tr");
    for (const celula of linha) tr.append(el("td", "", celula));
    tbody.append(tr);
  }
  table.append(thead, tbody);
  const wrap = el("div", "table-wrap");
  wrap.append(table);
  return wrap;
}

function secao(titulo, conteudo) {
  const section = el("section", "block");
  section.append(el("h2", "", titulo), conteudo);
  return section;
}

function preencherSelect(id, valores, rotuloTodos) {
  const select = $(id);
  select.replaceChildren();
  const todos = el("option", "", rotuloTodos);
  todos.value = "todos";
  select.append(todos);
  for (const valor of valores) {
    const option = el("option", "", valor);
    option.value = valor;
    select.append(option);
  }
}

function render(dados) {
  const filtros = {
    projeto: $("filtro-projeto").value,
    papel: $("filtro-papel").value,
    tipo: $("filtro-tipo").value,
    ...janelaPeriodo(dados.registros, $("filtro-periodo").value),
  };
  const registros = filtrarRegistros(dados.registros, filtros);
  const agg = agregar(registros, filtrarCatalogo(dados.catalogo_arquivos, filtros.tipo));
  const alvo = $("metricas-resultado");
  alvo.replaceChildren();

  const resumo = el("div", "metrics");
  const cards = [
    ["Registros no recorte", agg.total_registros],
    ["Acessos declarados", agg.total_acessos],
    ["Reaproveitados", agg.utilidade.reaproveitado + " (" + pct(agg.utilidade.taxa_reaproveitamento) + ")"],
    ["Só consultados", agg.utilidade.consultado],
    ["Úteis / neutros / não úteis", agg.utilidade.util + " / " + agg.utilidade.neutro + " / " + agg.utilidade.nao_util],
    ["Lacunas declaradas", agg.lacunas.reduce((n, l) => n + l.ocorrencias, 0)],
  ];
  for (const [rotulo, valor] of cards) {
    const card = el("article", "metric");
    card.append(el("span", "", rotulo), el("strong", "", valor));
    resumo.append(card);
  }
  alvo.append(resumo);

  if (!agg.total_registros) {
    alvo.append(el("p", "muted", "Nenhum registro corresponde aos filtros. Ajuste projeto, papel, tipo ou período."));
    return;
  }

  alvo.append(secao("Frequência por arquivo", tabela(
    ["Arquivo", "Tipo", "Acessos", "Reaproveitado", "Só consultado", "Útil", "Neutro", "Não útil", "Taxa de reaproveitamento"],
    agg.arquivos.map((f) => [f.caminho, f.tipo, f.acessos, f.reaproveitados, f.consultados, f.uteis, f.neutros, f.nao_uteis, pct(f.taxa_reaproveitamento)]),
  )));

  const s = agg.sucesso;
  alvo.append(secao("Sucesso do fluxo (por registro)", tabela(
    ["Fechada", "Parcial", "Falha", "Em andamento", "CI verde", "CI vermelho", "CI não aplicável", "CI desconhecido", "Retrabalho (total observado)", "Retrabalho médio (observados)"],
    [[s.fechada, s.parcial, s.falha, s.em_andamento, s.ci_verde, s.ci_vermelho, s.ci_nao_aplicavel, s.ci_desconhecido, s.retrabalho_total, s.retrabalho_medio === null ? "não observável" : s.retrabalho_medio.toFixed(2) + " em " + s.retrabalho_observados]],
  )));

  alvo.append(secao("Por projeto", tabela(
    ["Projeto", "Registros", "Acessos", "Reaproveitados", "Fechadas", "Parciais", "Falhas", "Em andamento", "Lacunas"],
    agg.por_projeto.map((g) => [g.nome, g.registros, g.acessos, g.reaproveitados, g.fechadas, g.parciais, g.falhas, g.em_andamento, g.lacunas]),
  )));
  alvo.append(secao("Por agente/papel", tabela(
    ["Papel", "Registros", "Acessos", "Reaproveitados", "Fechadas", "Parciais", "Falhas", "Em andamento", "Lacunas"],
    agg.por_papel.map((g) => [g.nome, g.registros, g.acessos, g.reaproveitados, g.fechadas, g.parciais, g.falhas, g.em_andamento, g.lacunas]),
  )));

  alvo.append(secao("Lacunas recorrentes", agg.lacunas.length
    ? tabela(["Lacuna", "Tipo", "Ocorrências", "Projetos", "Papéis"],
        agg.lacunas.map((l) => [l.procurado, { nao_encontrado: "procurou e não achou", desatualizado: "achou desatualizado", incompleto: "achou incompleto", conflitante: "achou conflitante" }[l.tipo] || l.tipo,
          l.ocorrencias, l.projetos.join(", "), l.papeis.join(", ")]))
    : el("p", "muted", "Nenhuma lacuna declarada neste recorte.")));

  alvo.append(secao("Arquivos do catálogo sem acesso declarado no recorte", agg.nunca_acessados.length
    ? tabela(["Arquivo", "Tipo"], agg.nunca_acessados.map((c) => [c.caminho, c.tipo]))
    : el("p", "muted", "Todos os arquivos do catálogo têm ao menos um acesso declarado neste recorte.")));
}

async function start() {
  const notice = $("metricas-notice");
  try {
    const response = await fetch("./data/uso-recursos.synthetic.json", { cache: "no-store" });
    if (!response.ok) throw new Error("Falha ao carregar fixture (" + response.status + ").");
    const dados = validarContrato(await response.json());
    preencherSelect("filtro-projeto", valoresDistintos(dados.registros, "projeto"), "Todos os projetos");
    preencherSelect("filtro-papel", valoresDistintos(dados.registros, "papel"), "Todos os papéis");
    preencherSelect("filtro-tipo", TIPOS_ARQUIVO, "Todos os tipos");
    for (const id of ["filtro-projeto", "filtro-papel", "filtro-tipo", "filtro-periodo"]) {
      $(id).addEventListener("change", () => render(dados));
    }
    render(dados);
    notice.textContent = "Fixture sintética carregada (" + dados.registros.length
      + " registros fictícios). Nenhum dado real de uso nesta etapa.";
  } catch (error) {
    notice.classList.add("error");
    notice.textContent = "Métricas indisponíveis: " + error.message;
    $("metricas-resultado").replaceChildren(
      el("p", "muted", "Não foi possível carregar a fixture sintética de uso de recursos."));
  }
}

start();

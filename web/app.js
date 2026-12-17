import { validarDados as validarAprovacoes } from "./aprovacoes-logica.js";
import { pendentesDoProjeto } from "./cartao-decisao-logica.js";

const $ = (id) => document.getElementById(id);
const dateTime = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" });
function el(tag, className, text) {
  const item = document.createElement(tag);
  if (className) item.className = className;
  if (text !== undefined) item.textContent = String(text);
  return item;
}
function validate(data) {
  if (data?.meta?.kind !== "synthetic-demo") throw new Error("Fonte não identificada como fixture sintética.");
  for (const key of ["projects", "events", "decisions", "costs"]) if (!Array.isArray(data[key])) throw new Error("Coleção inválida: " + key);
  for (const project of data.projects) if (typeof project.name !== "string" || !Number.isFinite(project.progress) || project.progress < 0 || project.progress > 100) throw new Error("Projeto inválido.");
  for (const event of data.events) {
    if (typeof event.id !== "string" || !event.id || typeof event.title !== "string" || !event.title || typeof event.detail !== "string") throw new Error("Evento inválido.");
    if (event.kind !== "event" && event.kind !== "handoff") throw new Error("Tipo de evento desconhecido.");
    if (typeof event.at !== "string" || !Number.isFinite(Date.parse(event.at))) throw new Error("Evento sem data válida.");
    if (!data.projects.some(project => project.name === event.project)) throw new Error("Evento sem projeto correspondente.");
    if (event.kind === "handoff" && ["from_role", "to_role", "handoff_state", "work_item"].some(field => typeof event[field] !== "string" || !event[field].trim())) throw new Error("Handoff sem origem, destino, estado ou item de trabalho.");
  }
}
function cartaoDecisao(projeto, fila) {
  const pendentes = pendentesDoProjeto(fila, projeto);
  if (!pendentes.length) return null;
  const bloco = el("section", "decision-preview");
  bloco.append(
    el("p", "eyebrow", "DECISÃO PENDENTE · PRÉVIA TÉCNICA"),
    el("p", "muted", "Exploratório — desenho final ainda não aprovado."),
  );
  for (const item of pendentes) {
    const card = el("article", "decision-preview__item");
    const opcoes = el("ul", "options");
    for (const opcao of item.opcoes) opcoes.append(el("li", "", opcao));
    const link = el("a", "approve-link", "Abrir no GitHub para decidir →");
    link.href = item.github_url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    card.append(
      el("h4", "", item.titulo),
      el("p", "muted", item.tarefa),
      el("p", "", item.contexto),
      el("p", "", "Opções:"),
      opcoes,
      el("p", "", "Recomendação: " + item.recomendacao),
      link,
      el("p", "muted", "A plataforma não aprova nem registra decisões."),
    );
    bloco.append(card);
  }
  return bloco;
}
function projects(data, filter = "", fila = []) {
  const target = $("projects"); target.replaceChildren();
  const rows = data.projects.filter(p => p.name.toLocaleLowerCase("pt-BR").includes(filter.toLocaleLowerCase("pt-BR")));
  for (const p of rows) {
    const card = el("article", "card"), top = el("div");
    top.append(el("span", "tag", p.phase), document.createTextNode(" "), el("span", "tag", p.status));
    const bar = el("div", "bar"), fill = el("span"); fill.style.width = p.progress + "%"; bar.append(fill);
    card.append(top, el("h3", "", p.name), el("p", "", p.active_items + " itens ativos na amostra"),
      el("p", "", "Progresso demonstrativo · " + p.progress + "%"), bar,
      el("p", "", "Próxima etapa: " + p.next));
    const decisao = cartaoDecisao(p.name, fila);
    if (decisao) card.append(decisao);
    target.append(card);
  }
  if (!rows.length) target.append(el("p", "muted", "Nenhum projeto corresponde ao filtro."));
}
function activity(data, project = "todos") {
  const target = $("activity"); target.replaceChildren();
  const events = [...data.events]
    .filter(event => project === "todos" || event.project === project)
    .sort((a, b) => Date.parse(b.at) - Date.parse(a.at));
  for (const event of events) {
    const item = el("li", "timeline-item");
    const meta = el("div", "timeline-meta");
    meta.append(el("span", "tag", event.kind === "handoff" ? "Handoff" : "Evento"),
      el("time", "", dateTime.format(new Date(event.at))));
    item.append(meta, el("h3", "", event.title), el("p", "", event.detail),
      el("p", "timeline-context", event.project));
    if (event.kind === "handoff") {
      const handoff = el("div", "handoff");
      handoff.append(el("span", "tag", "De: " + event.from_role),
        el("span", "handoff-arrow", "→"), el("span", "tag", "Para: " + event.to_role),
        el("span", "handoff-state", "Estado demonstrativo: " + event.handoff_state),
        el("span", "handoff-work", "Item: " + event.work_item));
      item.append(handoff);
    }
    target.append(item);
  }
  if (!events.length) target.append(el("li", "muted", "Nenhuma atividade corresponde ao filtro."));
}
function render(data, fila) {
  $("metric-projects").textContent = data.projects.length;
  $("metric-active").textContent = data.projects.reduce((n, p) => n + p.active_items, 0);
  $("metric-decisions").textContent = data.decisions.filter(d => d.state === "Aguardando").length;
  $("updated-at").textContent = "Amostra gerada em " + dateTime.format(new Date(data.meta.generated_at));
  projects(data, "", fila);
  $("filter").addEventListener("input", e => projects(data, e.target.value, fila));
  const projectFilter = $("activity-project");
  for (const project of data.projects) {
    const option = el("option", "", project.name); option.value = project.name; projectFilter.append(option);
  }
  activity(data);
  projectFilter.addEventListener("change", e => activity(data, e.target.value));
  $("activity-notice").textContent = data.events.length + " registros sintéticos carregados; " + data.events.filter(event => event.kind === "handoff").length + " handoffs demonstrativos.";
}
async function start() {
  try {
    const response = await fetch("./data/preview.synthetic.json", { cache: "no-store" });
    if (!response.ok) throw new Error("Falha ao carregar fixture ( " + response.status + ").");
    const data = await response.json();
    validate(data);
    let fila = [];
    let avisoDecisoes = "Cartões de decisão ocultos: nenhuma fonte pendente disponível.";
    try {
      const aprovacoesResponse = await fetch("./data/aprovacoes.synthetic.json", { cache: "no-store" });
      if (!aprovacoesResponse.ok) throw new Error("Falha ao carregar fila sintética (" + aprovacoesResponse.status + ").");
      const aprovacoes = validarAprovacoes(await aprovacoesResponse.json());
      fila = aprovacoes.fila;
      avisoDecisoes = fila.some(item => item.estado === "aguardando")
        ? "Cartões exploratórios carregados somente com decisões sintéticas; desenho final pendente de aprovação."
        : "Nenhuma decisão pendente; blocos de decisão ocultos.";
    } catch (error) {
      avisoDecisoes = "Cartões de decisão indisponíveis: " + error.message;
    }
    render(data, fila);
    $("notice").textContent = "Amostra sintética carregada. Somente leitura; nenhuma fonte externa foi consultada. " + avisoDecisoes;
  } catch (error) {
    $("notice").classList.add("error");
    $("notice").textContent = "Interface indisponível: " + error.message;
    $("updated-at").textContent = "Dados indisponíveis";
    $("activity-notice").classList.add("error");
    $("activity-notice").textContent = "Atividade indisponível: " + error.message;
  }
}
start();
function tabs() {
  const list = [...document.querySelectorAll('[role="tab"]')];
  function activate(tab, focus) {
    for (const item of list) {
      const selected = item === tab;
      item.setAttribute("aria-selected", String(selected));
      item.tabIndex = selected ? 0 : -1;
      document.getElementById(item.getAttribute("aria-controls")).hidden = !selected;
    }
    if (focus) tab.focus();
  }
  list.forEach((tab, index) => {
    tab.addEventListener("click", () => activate(tab, false));
    tab.addEventListener("keydown", (event) => {
      if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
      const step = event.key === "ArrowRight" ? 1 : -1;
      activate(list[(index + step + list.length) % list.length], true);
    });
  });
}
tabs();

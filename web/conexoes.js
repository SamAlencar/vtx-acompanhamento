import { validateConnections, filterConnections, summarizeConnections } from "./conexoes-logica.js";

const $ = (id) => document.getElementById(id);
function node(tag, className, value) {
  const item = document.createElement(tag);
  if (className) item.className = className;
  if (value !== undefined) item.textContent = String(value);
  return item;
}
function option(select, value, label) {
  const item = node("option", "", label);
  item.value = value;
  select.append(item);
}
function render(data) {
  const projects = $("conexoes-projeto");
  const tools = $("conexoes-ferramenta");
  const environments = $("conexoes-ambiente");
  const statuses = $("conexoes-estado");
  for (const project of data.projects) option(projects, project.id, project.name);
  for (const tool of data.catalog) option(tools, tool.id, tool.name);
  for (const value of ["dev", "staging", "producao"]) option(environments, value, value);
  for (const value of ["planejada", "ativa", "desativada"]) option(statuses, value, value);
  const update = () => {
    const rows = filterConnections(data, {
      project: projects.value, tool: tools.value,
      environment: environments.value, status: statuses.value
    });
    const summary = summarizeConnections(rows);
    $("conexoes-total").textContent = String(summary.total);
    $("conexoes-planejadas").textContent = String(summary.planejada);
    $("conexoes-ativas").textContent = String(summary.ativa);
    $("conexoes-desativadas").textContent = String(summary.desativada);
    const target = $("conexoes-lista");
    target.replaceChildren();
    for (const row of rows) {
      const card = node("article", "card connection-card");
      const top = node("div", "connection-meta");
      top.append(node("span", "tag", row.environment), node("span", "tag", row.status));
      const title = node("h3", "", row.tool.name);
      const details = node("p", "muted", row.project.name + " · " + row.id + " · " + row.type);
      const scopes = node("p", "connection-scopes", row.scopes.length ? "Escopos declarados: " + row.scopes.join(", ") : "Sem escopos declarados");
      const link = node("a", "approve-link", "Abrir ficha no catálogo ↗");
      link.href = row.tool.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      card.append(top, title, details, scopes, link);
      target.append(card);
    }
    if (!rows.length) target.append(node("p", "muted", "Nenhuma conexão corresponde aos filtros."));
    $("conexoes-notice").textContent = rows.length + " conexões demonstrativas; os estados são declarações fictícias, não verificações de saúde.";
  };
  for (const select of [projects, tools, environments, statuses]) select.addEventListener("change", update);
  update();
}
async function start() {
  try {
    const response = await fetch("./data/conexoes.synthetic.json", { cache: "no-store" });
    if (!response.ok) throw new Error("Falha ao carregar fixture (" + response.status + ").");
    const data = await response.json();
    validateConnections(data);
    render(data);
  } catch (error) {
    $("conexoes-notice").classList.add("error");
    $("conexoes-notice").textContent = "Conexões indisponíveis: " + error.message;
  }
}
start();

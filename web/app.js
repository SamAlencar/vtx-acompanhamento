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
}
function projects(data, filter = "") {
  const target = $("projects"); target.replaceChildren();
  const rows = data.projects.filter(p => p.name.toLocaleLowerCase("pt-BR").includes(filter.toLocaleLowerCase("pt-BR")));
  for (const p of rows) {
    const card = el("article", "card"), top = el("div");
    top.append(el("span", "tag", p.phase), document.createTextNode(" "), el("span", "tag", p.status));
    const bar = el("div", "bar"), fill = el("span"); fill.style.width = p.progress + "%"; bar.append(fill);
    card.append(top, el("h3", "", p.name), el("p", "", p.active_items + " itens ativos na amostra"),
      el("p", "", "Progresso demonstrativo · " + p.progress + "%"), bar,
      el("p", "", "Próxima etapa: " + p.next));
    target.append(card);
  }
  if (!rows.length) target.append(el("p", "muted", "Nenhum projeto corresponde ao filtro."));
}
function render(data) {
  $("metric-projects").textContent = data.projects.length;
  $("metric-active").textContent = data.projects.reduce((n, p) => n + p.active_items, 0);
  $("metric-decisions").textContent = data.decisions.filter(d => d.state === "Aguardando").length;
  $("updated-at").textContent = "Amostra gerada em " + dateTime.format(new Date(data.meta.generated_at));
  projects(data);
  $("filter").addEventListener("input", e => projects(data, e.target.value));
}
async function start() {
  try {
    const response = await fetch("./data/preview.synthetic.json", { cache: "no-store" });
    if (!response.ok) throw new Error("Falha ao carregar fixture (" + response.status + ").");
    const data = await response.json(); validate(data); render(data);
    $("notice").textContent = "Amostra sintética carregada. Somente leitura; nenhuma fonte externa foi consultada.";
  } catch (error) {
    $("notice").classList.add("error");
    $("notice").textContent = "Interface indisponível: " + error.message;
    $("updated-at").textContent = "Dados indisponíveis";
  }
}
start();

// Abas Portfólio / Métricas de uso (teclado: setas esquerda/direita).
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

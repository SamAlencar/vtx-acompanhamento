const $ = (id) => document.getElementById(id);
const brl = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const dateTime = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" });
function el(tag, className, text) {
  const item = document.createElement(tag);
  if (className) item.className = className;
  if (text !== undefined) item.textContent = String(text);
  return item;
}
function validate(data) {
  if (data?.meta?.kind !== "synthetic-demo") throw new Error("Fonte não identificada como fixture sintética.");
  for (const key of ["projects","events","decisions","costs"]) if (!Array.isArray(data[key])) throw new Error("Coleção inválida: " + key);
  for (const project of data.projects) if (typeof project.name !== "string" || !Number.isFinite(project.progress) || project.progress < 0 || project.progress > 100) throw new Error("Projeto inválido.");
  for (const cost of data.costs) if (!Number.isFinite(cost.amount_brl) || cost.amount_brl < 0) throw new Error("Custo demonstrativo inválido.");
}
function projects(data, filter = "") {
  const target = $("projects"); target.replaceChildren();
  const rows = data.projects.filter(p => p.name.toLocaleLowerCase("pt-BR").includes(filter.toLocaleLowerCase("pt-BR")));
  for (const p of rows) {
    const card = el("article","card"), top = el("div");
    top.append(el("span","tag",p.phase), document.createTextNode(" "), el("span","tag",p.status));
    const progress = el("p","", "Progresso demonstrativo · " + p.progress + "%");
    const bar = el("div","bar"), fill = el("span"); fill.style.width = p.progress + "%"; bar.append(fill);
    card.append(top,el("h3","",p.name),el("p","",p.active_items + " itens ativos na amostra"),progress,bar,el("p","", "Próxima etapa: " + p.next)); target.append(card);
  }
  if (!rows.length) target.append(el("p","muted","Nenhum projeto corresponde ao filtro."));
}
function render(data) {
  $("metric-projects").textContent = data.projects.length;
  $("metric-active").textContent = data.projects.reduce((n,p) => n + p.active_items,0);
  $("metric-decisions").textContent = data.decisions.filter(d => d.state === "Aguardando").length;
  $("metric-costs").textContent = brl.format(data.costs.reduce((n,c) => n + c.amount_brl,0));
  $("updated-at").textContent = "Amostra gerada em " + dateTime.format(new Date(data.meta.generated_at));
  projects(data);
  const events = $("events"); events.replaceChildren();
  for (const event of data.events) { const li=el("li"); li.append(el("strong","",event.title),el("p","",event.project+" · "+event.detail),el("time","",dateTime.format(new Date(event.at)))); events.append(li); }
  const decisions = $("decisions"); decisions.replaceChildren();
  for (const d of data.decisions) { const li=el("li"), top=el("div"); top.append(el("strong","",d.title),document.createTextNode(" "),el("span","state",d.state)); li.append(top,el("p","",d.project+" · "+d.context)); decisions.append(li); }
  const costs = $("costs"); costs.replaceChildren();
  for (const c of data.costs) { const li=el("li"); li.append(el("span","",c.label+" · "+c.period),el("strong","",brl.format(c.amount_brl))); costs.append(li); }
  $("filter").addEventListener("input", e => projects(data,e.target.value));
}
async function start() {
  try {
    const response = await fetch("./data/preview.synthetic.json",{cache:"no-store"});
    if (!response.ok) throw new Error("Falha ao carregar fixture ("+response.status+").");
    const data=await response.json(); validate(data); render(data);
    $("notice").textContent="Amostra sintética carregada. Somente leitura; nenhuma fonte externa foi consultada.";
  } catch (error) { $("notice").classList.add("error"); $("notice").textContent="Prévia indisponível: "+error.message; $("updated-at").textContent="Dados indisponíveis"; }
}
start();
import {
  filtrarFila, ordenarDecisoes, projetosDaFila, resumir, validarDados,
} from "./aprovacoes-logica.js";

const $ = (id) => document.getElementById(id);
const dateTime = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" });
const ROTULO_TIPO = { pr: "PR para aprovar", decisao_a2: "Decisão aguardando o gestor" };
const ROTULO_PRIORIDADE = { alta: "Prioridade alta", media: "Prioridade média", baixa: "Prioridade baixa" };
const ROTULO_RESULTADO = { aprovada: "Aprovada", recusada: "Recusada", adiada: "Adiada" };

function el(tag, className, text) {
  const item = document.createElement(tag);
  if (className) item.className = className;
  if (text !== undefined) item.textContent = String(text);
  return item;
}

function linkGithub(url, rotulo) {
  const link = el("a", "approve-link", rotulo);
  link.href = url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  return link;
}

function cartaoFila(item) {
  const card = el("article", "card");
  const top = el("div");
  top.append(
    el("span", "tag", ROTULO_TIPO[item.tipo]), document.createTextNode(" "),
    el("span", "tag", ROTULO_PRIORIDADE[item.prioridade]), document.createTextNode(" "),
    el("span", "tag", item.tarefa),
  );
  const opcoes = el("ul", "options");
  for (const opcao of item.opcoes) opcoes.append(el("li", "", opcao));
  card.append(
    top,
    el("h3", "", item.titulo),
    el("p", "muted", item.projeto + " · pedido por " + item.solicitante_papel +
      " em " + dateTime.format(new Date(item.criado_em))),
    el("p", "", item.contexto),
    el("p", "", "Opções:"),
    opcoes,
    el("p", "", "Recomendação: " + item.recomendacao),
    linkGithub(item.github_url, "Abrir no GitHub para decidir →"),
    el("p", "muted", "A decisão é registrada no GitHub; esta plataforma não aprova nada."),
  );
  return card;
}

function linhaDecisao(decisao) {
  const item = el("article", "card");
  const top = el("div");
  top.append(
    el("span", "tag", ROTULO_RESULTADO[decisao.resultado]), document.createTextNode(" "),
    el("span", "tag", decisao.tarefa),
  );
  item.append(
    top,
    el("h3", "", decisao.titulo),
    el("p", "muted", decisao.projeto + " · decidido por " + decisao.decisor_papel +
      " em " + dateTime.format(new Date(decisao.decidido_em))),
    el("p", "", decisao.contexto),
    el("p", "", "Escolha: " + decisao.opcao_escolhida),
    el("p", "", "Justificativa: " + decisao.justificativa),
    linkGithub(decisao.github_url, "Ver evidência no GitHub →"),
  );
  return item;
}

function render(dados) {
  const resumo = resumir(dados);
  $("metric-aguardando").textContent = resumo.aguardando;
  $("metric-aguardando-a2").textContent = resumo.aguardandoA2;
  $("metric-decisoes").textContent = resumo.decisoesRegistradas;
  $("metric-espera").textContent = resumo.esperaMaximaDias + " dia(s)";

  const selectProjeto = $("filtro-aprovacao-projeto");
  for (const projeto of projetosDaFila(dados)) {
    const opcao = el("option", "", projeto);
    opcao.value = projeto;
    selectProjeto.append(opcao);
  }

  function desenharFila() {
    const itens = filtrarFila(dados.fila, {
      tipo: $("filtro-aprovacao-tipo").value,
      projeto: selectProjeto.value,
      busca: $("busca-aprovacoes").value,
    });
    const alvo = $("fila-aprovacoes");
    alvo.replaceChildren(...itens.map(cartaoFila));
    if (!itens.length) {
      alvo.append(el("p", "muted", "Nenhum item aguardando corresponde aos filtros."));
    }
  }
  for (const id of ["filtro-aprovacao-tipo", "filtro-aprovacao-projeto"]) {
    $(id).addEventListener("change", desenharFila);
  }
  $("busca-aprovacoes").addEventListener("input", desenharFila);
  desenharFila();

  const registro = $("registro-decisoes");
  registro.replaceChildren(...ordenarDecisoes(dados.decisoes).map(linhaDecisao));
  if (!dados.decisoes.length) {
    registro.append(el("p", "muted", "Nenhuma decisão registrada nesta fonte."));
  }
}

async function start() {
  try {
    const response = await fetch("./data/aprovacoes.synthetic.json", { cache: "no-store" });
    if (!response.ok) throw new Error("Falha ao carregar fixture (" + response.status + ").");
    const dados = validarDados(await response.json());
    render(dados);
    $("aprovacoes-notice").textContent =
      "Amostra sintética carregada. Somente leitura: aprovar e registrar acontecem no GitHub, pelos links.";
  } catch (error) {
    const notice = $("aprovacoes-notice");
    notice.classList.add("error");
    notice.textContent = "Aprovações indisponíveis: " + error.message;
  }
}
start();

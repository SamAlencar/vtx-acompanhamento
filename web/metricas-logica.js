// Lógica pura das métricas de uso de recursos (sem DOM, sem rede).
// Contrato consumido: docs/contrato-metricas-uso-recursos.md (versão 1).
// Testada em tests/metricas.test.mjs com `node --test`.

export const TIPOS_ARQUIVO = ["skill", "knowledge", "script", "template", "prompt", "codigo", "backlog", "outro"];
export const USOS = ["reaproveitado", "consultado"];
export const UTILIDADES = ["util", "neutro", "nao_util"];
export const ESTADOS = ["fechada", "parcial", "falha", "em_andamento"];
export const CI = ["verde", "vermelho", "nao_aplicavel", "desconhecido"];
export const LACUNAS = ["nao_encontrado", "desatualizado", "incompleto", "conflitante"];
export const PAPEIS = ["produtor", "revisor", "orquestrador", "qa", "arquiteto", "produto",
  "devops-sre", "dev-backend", "dev-frontend-mobile", "outro"];
export const RESULTADOS = ["pr_aberto", "aprovado", "correcao_solicitada", "mesclado",
  "bloqueado", "concluido_sem_pr", "em_andamento"];
export const ORIGENS = ["declarado", "retrospectivo"];

function texto(valor) {
  return typeof valor === "string" && valor.trim() !== "";
}

// Mesmos padrões/limites de registro/frequencia-acesso/esquema.json do
// vtx-core (PR #605) e do validador canônico validar_registro_acesso.
const RE_SLUG = /^[a-z0-9]+(?:[-_][a-z0-9]+)*$/;
const RE_TAREFA = /^[A-Z]+-[0-9]+$/;
const CAMPOS_REGISTRO = ["versao", "id", "data", "tarefa", "projeto", "papel",
  "origem", "pr", "resultado", "fonte", "arquivos", "lacunas", "sucesso_fluxo"];

function caminhoRelativo(valor) {
  if (!texto(valor) || valor.length > 256) return false;
  const caminho = valor.split("#")[0];
  return !caminho.startsWith("/") && !caminho.startsWith("~")
    && !caminho.split("/").includes("..")
    && !caminho.includes("\\") && !caminho.includes(":");
}

function dataValida(valor) {
  // AAAA-MM-DD real: Date.parse sozinho aceita 2026-02-30 (vira 02/03).
  if (typeof valor !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(valor)) return false;
  const parsed = new Date(valor + "T00:00:00Z");
  return !Number.isNaN(parsed.getTime()) && parsed.toISOString().slice(0, 10) === valor;
}

function semCamposExtras(objeto, permitidos) {
  return objeto !== null && typeof objeto === "object" && !Array.isArray(objeto)
    && Object.keys(objeto).every((chave) => permitidos.includes(chave));
}

export function validarContrato(dados) {
  if (dados?.meta?.kind !== "synthetic-usage-metrics") {
    throw new Error("Fonte não identificada como fixture sintética de uso de recursos.");
  }
  if (dados.meta.contract_version !== 1) throw new Error("Versão de contrato não suportada.");
  if (!Array.isArray(dados.catalogo_arquivos) || !Array.isArray(dados.registros)) {
    throw new Error("Coleções catalogo_arquivos/registros inválidas.");
  }
  const catalogo = new Set();
  for (const item of dados.catalogo_arquivos) {
    if (!caminhoRelativo(item?.caminho) || !TIPOS_ARQUIVO.includes(item.tipo)) {
      throw new Error("Item de catálogo inválido.");
    }
    if (catalogo.has(item.caminho)) throw new Error("Catálogo com caminho repetido: " + item.caminho);
    catalogo.add(item.caminho);
  }
  const ids = new Set();
  for (const r of dados.registros) {
    if (!texto(r?.id) || !RE_SLUG.test(r.id) || ids.has(r.id)) {
      throw new Error("Registro sem id único válido.");
    }
    ids.add(r.id);
    if (!semCamposExtras(r, CAMPOS_REGISTRO)
        || r.versao !== 1 || !RE_TAREFA.test(r.tarefa ?? "")
        || !RE_SLUG.test(r.projeto ?? "")
        || !PAPEIS.includes(r.papel) || !ORIGENS.includes(r.origem)
        || !RESULTADOS.includes(r.resultado) || !dataValida(r.data)) {
      throw new Error("Registro " + r.id + " fora do esquema do vtx-core.");
    }
    if (!(r.pr === undefined || r.pr === null
          || (Number.isInteger(r.pr) && r.pr >= 1))) {
      throw new Error("Registro " + r.id + " com pr inválido.");
    }
    if (r.origem === "retrospectivo" && !caminhoRelativo(r.fonte)) {
      throw new Error("Registro " + r.id + " retrospectivo sem fonte.");
    }
    if (r.fonte !== undefined && r.fonte !== null && !caminhoRelativo(r.fonte)) {
      throw new Error("Registro " + r.id + " com fonte inválida.");
    }
    // lacunas é opcional no esquema (ausente = nenhuma); arquivos exige >= 1.
    if (r.lacunas === undefined) r.lacunas = [];
    if (!Array.isArray(r.arquivos) || !r.arquivos.length || !Array.isArray(r.lacunas)) {
      throw new Error("Registro " + r.id + " sem arquivos/lacunas.");
    }
    const vistos = new Set();
    for (const a of r.arquivos) {
      if (!semCamposExtras(a, ["caminho", "tipo", "uso", "utilidade"])
          || !caminhoRelativo(a.caminho) || vistos.has(a.caminho)
          || !TIPOS_ARQUIVO.includes(a.tipo) || !USOS.includes(a.uso)
          || !UTILIDADES.includes(a.utilidade)) {
        throw new Error("Arquivo inválido no registro " + r.id + ".");
      }
      vistos.add(a.caminho);
    }
    for (const l of r.lacunas) {
      if (!semCamposExtras(l, ["tipo", "procurado", "descricao"])
          || !LACUNAS.includes(l.tipo)
          || !texto(l.procurado) || l.procurado.length > 160
          || !texto(l.descricao) || l.descricao.length > 240) {
        throw new Error("Lacuna inválida no registro " + r.id + ".");
      }
    }
    const res = r.sucesso_fluxo;
    if (!semCamposExtras(res, ["desfecho_tarefa", "ci", "retrabalho_revisao"])
        || !ESTADOS.includes(res.desfecho_tarefa) || !CI.includes(res.ci)
        || !(res.retrabalho_revisao === null
             || (Number.isInteger(res.retrabalho_revisao) && res.retrabalho_revisao >= 0))) {
      throw new Error("Sucesso do fluxo inválido no registro " + r.id + ".");
    }
  }
  return dados;
}

// filtros: { projeto, papel, tipo, desde, ate } — "todos"/ausente não filtra;
// desde/ate são instantes ISO inclusivos. Filtrar por tipo restringe os
// arquivos contados e mantém só registros com ao menos um arquivo do tipo
// (o resultado/sucesso do registro conta uma vez, sem duplicar).
export function filtrarRegistros(registros, filtros = {}) {
  const { projeto, papel, tipo, desde, ate } = filtros;
  const inicio = desde ? Date.parse(desde) : null;
  const fim = ate ? Date.parse(ate) : null;
  const saida = [];
  for (const r of registros) {
    if (projeto && projeto !== "todos" && r.projeto !== projeto) continue;
    if (papel && papel !== "todos" && r.papel !== papel) continue;
    const quando = Date.parse(r.data);
    if (inicio !== null && quando < inicio) continue;
    if (fim !== null && quando > fim) continue;
    if (tipo && tipo !== "todos") {
      const arquivos = r.arquivos.filter((a) => a.tipo === tipo);
      if (!arquivos.length) continue;
      saida.push({ ...r, arquivos });
    } else {
      saida.push(r);
    }
  }
  return saida;
}

// Janela de período relativa ao registro mais recente da fonte (determinística,
// não depende do relógio de quem abre a tela).
export function janelaPeriodo(registros, dias) {
  if (!dias || dias === "todos" || !registros.length) return {};
  const fim = Math.max(...registros.map((r) => Date.parse(r.data)));
  const inicio = fim - (Number(dias) - 1) * 24 * 60 * 60 * 1000;
  return { desde: new Date(inicio).toISOString(), ate: new Date(fim).toISOString() };
}

function agrupar(registros, chave) {
  const mapa = new Map();
  for (const r of registros) {
    const nome = r[chave];
    if (!mapa.has(nome)) {
      mapa.set(nome, { nome, registros: 0, acessos: 0, reaproveitados: 0, fechadas: 0, parciais: 0, falhas: 0, em_andamento: 0, lacunas: 0 });
    }
    const g = mapa.get(nome);
    g.registros += 1;
    g.acessos += r.arquivos.length;
    g.reaproveitados += r.arquivos.filter((a) => a.uso === "reaproveitado").length;
    if (r.sucesso_fluxo.desfecho_tarefa === "fechada") g.fechadas += 1;
    if (r.sucesso_fluxo.desfecho_tarefa === "parcial") g.parciais += 1;
    if (r.sucesso_fluxo.desfecho_tarefa === "falha") g.falhas += 1;
    if (r.sucesso_fluxo.desfecho_tarefa === "em_andamento") g.em_andamento += 1;
    g.lacunas += r.lacunas.length;
  }
  return [...mapa.values()].sort((a, b) => b.registros - a.registros || a.nome.localeCompare(b.nome));
}

export function agregar(registros, catalogo = []) {
  const porArquivo = new Map();
  const utilidade = { reaproveitado: 0, consultado: 0, util: 0, neutro: 0, nao_util: 0 };
  const sucesso = {
    fechada: 0, parcial: 0, falha: 0, em_andamento: 0,
    ci_verde: 0, ci_vermelho: 0, ci_nao_aplicavel: 0, ci_desconhecido: 0,
    retrabalho_total: 0, retrabalho_observados: 0, retrabalho_medio: null,
  };
  const lacunas = new Map();
  let acessos = 0;
  for (const r of registros) {
    sucesso[r.sucesso_fluxo.desfecho_tarefa] += 1;
    sucesso["ci_" + r.sucesso_fluxo.ci] += 1;
    // retrabalho null = não observável: fora do total e da média, nunca zero.
    if (r.sucesso_fluxo.retrabalho_revisao !== null) {
      sucesso.retrabalho_total += r.sucesso_fluxo.retrabalho_revisao;
      sucesso.retrabalho_observados += 1;
    }
    for (const a of r.arquivos) {
      acessos += 1;
      utilidade[a.uso] += 1;
      utilidade[a.utilidade] += 1;
      if (!porArquivo.has(a.caminho)) {
        porArquivo.set(a.caminho, {
          caminho: a.caminho, tipo: a.tipo, acessos: 0,
          reaproveitados: 0, consultados: 0, uteis: 0, neutros: 0, nao_uteis: 0,
          projetos: new Set(), papeis: new Set(),
        });
      }
      const f = porArquivo.get(a.caminho);
      f.acessos += 1;
      if (a.uso === "reaproveitado") f.reaproveitados += 1; else f.consultados += 1;
      if (a.utilidade === "util") f.uteis += 1;
      else if (a.utilidade === "neutro") f.neutros += 1;
      else f.nao_uteis += 1;
      f.projetos.add(r.projeto);
      f.papeis.add(r.papel);
    }
    for (const l of r.lacunas) {
      const chave = l.tipo + "|" + l.procurado;
      if (!lacunas.has(chave)) {
        lacunas.set(chave, { tipo: l.tipo, procurado: l.procurado, descricao: l.descricao, ocorrencias: 0, projetos: new Set(), papeis: new Set() });
      }
      const g = lacunas.get(chave);
      g.ocorrencias += 1;
      g.projetos.add(r.projeto);
      g.papeis.add(r.papel);
    }
  }
  // Sem nenhum observado, a média é null (não observável), nunca 0.
  sucesso.retrabalho_medio = sucesso.retrabalho_observados
    ? sucesso.retrabalho_total / sucesso.retrabalho_observados : null;
  const arquivos = [...porArquivo.values()]
    .map((f) => ({
      ...f,
      projetos: [...f.projetos].sort(),
      papeis: [...f.papeis].sort(),
      taxa_reaproveitamento: f.acessos ? f.reaproveitados / f.acessos : 0,
    }))
    .sort((a, b) => b.acessos - a.acessos || a.caminho.localeCompare(b.caminho));
  const acessados = new Set(arquivos.map((f) => f.caminho));
  return {
    total_registros: registros.length,
    total_acessos: acessos,
    arquivos,
    utilidade: {
      ...utilidade,
      taxa_reaproveitamento: acessos ? utilidade.reaproveitado / acessos : 0,
      taxa_util: acessos ? utilidade.util / acessos : 0,
    },
    sucesso,
    lacunas: [...lacunas.values()]
      .map((g) => ({ ...g, projetos: [...g.projetos].sort(), papeis: [...g.papeis].sort() }))
      .sort((a, b) => b.ocorrencias - a.ocorrencias || a.procurado.localeCompare(b.procurado)),
    // "Nunca acessados" é relativo ao recorte filtrado e ao catálogo da fonte:
    // sem catálogo completo da base, ausência aqui não prova arquivo morto.
    nunca_acessados: catalogo.filter((c) => !acessados.has(c.caminho)),
    por_projeto: agrupar(registros, "projeto"),
    por_papel: agrupar(registros, "papel"),
  };
}

// Com filtro de tipo, o universo "sem acesso declarado" é só daquele tipo:
// listar arquivo de outro tipo como nunca acessado no recorte induz a erro.
export function filtrarCatalogo(catalogo, tipo) {
  if (!tipo || tipo === "todos") return catalogo;
  return catalogo.filter((c) => c.tipo === tipo);
}

export function valoresDistintos(registros, chave) {
  return [...new Set(registros.map((r) => r[chave]))].sort((a, b) => a.localeCompare(b));
}

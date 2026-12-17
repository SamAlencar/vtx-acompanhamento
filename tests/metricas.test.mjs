// Testes da lógica pura das métricas de uso (node --test tests/metricas.test.mjs).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import {
  agregar, filtrarCatalogo, filtrarRegistros, janelaPeriodo, validarContrato,
  valoresDistintos,
} from "../web/metricas-logica.js";

const fixture = JSON.parse(readFileSync(
  new URL("../data/uso-recursos.synthetic.json", import.meta.url), "utf-8"));

const registro = (id, projeto, papel, data, arquivos, lacunas, sucesso) => ({
  versao: 1, id, projeto, papel, data, tarefa: "DEMO-" + id,
  origem: "declarado", pr: null, resultado: "pr_aberto", fonte: null,
  arquivos, lacunas, sucesso_fluxo: sucesso,
});
const arquivo = (caminho, tipo, uso, utilidade) => ({ caminho, tipo, uso, utilidade });

const amostra = [
  registro("1", "projeto-aurora", "produtor", "2026-12-01",
    [arquivo("skills/a.md", "skill", "reaproveitado", "util"),
     arquivo("templates/b.md", "template", "consultado", "nao_util")],
    [{ tipo: "nao_encontrado", procurado: "guia x", descricao: "Guia X" }],
    { desfecho_tarefa: "fechada", ci: "verde", retrabalho_revisao: 0 }),
  registro("2", "projeto-aurora", "revisor", "2026-12-10",
    [arquivo("skills/a.md", "skill", "consultado", "util")],
    [{ tipo: "nao_encontrado", procurado: "guia x", descricao: "Guia X" }],
    { desfecho_tarefa: "parcial", ci: "vermelho", retrabalho_revisao: 2 }),
  registro("3", "projeto-raiz", "produtor", "2026-12-15",
    [arquivo("scripts/c.py", "script", "reaproveitado", "util")],
    [],
    { desfecho_tarefa: "falha", ci: "nao_aplicavel", retrabalho_revisao: 1 }),
];
const catalogo = [
  { caminho: "skills/a.md", tipo: "skill" },
  { caminho: "templates/b.md", tipo: "template" },
  { caminho: "scripts/c.py", tipo: "script" },
  { caminho: "prompts/d.md", tipo: "prompt" },
];

test("fixture sintética passa no contrato e tem arquivo nunca acessado", () => {
  assert.equal(validarContrato(fixture).meta.kind, "synthetic-usage-metrics");
  const agg = agregar(fixture.registros, fixture.catalogo_arquivos);
  assert.ok(agg.nunca_acessados.length >= 1);
  assert.ok(agg.total_registros >= 10);
  assert.deepEqual(valoresDistintos(fixture.registros, "papel"),
    ["orquestrador", "produtor", "revisor"]);
});

test("contrato rejeita fonte não sintética e enum inválido", () => {
  assert.throws(() => validarContrato({ meta: { kind: "real" } }), /sintética/);
  const quebrado = structuredClone(fixture);
  quebrado.registros[0].arquivos[0].uso = "olhou";
  assert.throws(() => validarContrato(quebrado), /Arquivo inválido/);
  const semResultado = structuredClone(fixture);
  semResultado.registros[0].sucesso_fluxo.retrabalho_revisao = -1;
  assert.throws(() => validarContrato(semResultado), /Sucesso do fluxo inválido/);
});

test("filtros por projeto e papel fragmentam os registros", () => {
  assert.equal(filtrarRegistros(amostra, { projeto: "projeto-aurora" }).length, 2);
  assert.equal(filtrarRegistros(amostra, { papel: "produtor" }).length, 2);
  assert.equal(filtrarRegistros(amostra, { projeto: "projeto-aurora", papel: "produtor" }).length, 1);
  assert.equal(filtrarRegistros(amostra, { projeto: "todos", papel: "todos" }).length, 3);
  assert.equal(filtrarRegistros(amostra, { projeto: "inexistente" }).length, 0);
});

test("filtro por tipo restringe arquivos contados sem duplicar sucesso", () => {
  const filtrados = filtrarRegistros(amostra, { tipo: "skill" });
  assert.equal(filtrados.length, 2);
  const agg = agregar(filtrados, catalogo);
  assert.equal(agg.total_acessos, 2);
  assert.equal(agg.sucesso.fechada + agg.sucesso.parcial, 2);
  assert.deepEqual(agg.arquivos.map((f) => f.caminho), ["skills/a.md"]);
});

test("filtro por período usa a janela relativa ao registro mais recente", () => {
  const janela = janelaPeriodo(amostra, "7");
  const filtrados = filtrarRegistros(amostra, janela);
  assert.deepEqual(filtrados.map((r) => r.id), ["2", "3"]);
  assert.deepEqual(janelaPeriodo(amostra, "todos"), {});
});

test("agregação: frequência, utilidade, sucesso, lacunas e nunca acessados", () => {
  const agg = agregar(amostra, catalogo);
  assert.equal(agg.total_registros, 3);
  assert.equal(agg.total_acessos, 4);
  assert.deepEqual(
    { r: agg.utilidade.reaproveitado, c: agg.utilidade.consultado,
      u: agg.utilidade.util, n: agg.utilidade.nao_util },
    { r: 2, c: 2, u: 3, n: 1 });
  assert.equal(agg.arquivos[0].caminho, "skills/a.md");
  assert.equal(agg.arquivos[0].acessos, 2);
  assert.equal(agg.arquivos[0].taxa_reaproveitamento, 0.5);
  assert.deepEqual(
    { f: agg.sucesso.fechada, p: agg.sucesso.parcial, x: agg.sucesso.falha,
      v: agg.sucesso.ci_verde, vm: agg.sucesso.ci_vermelho, na: agg.sucesso.ci_nao_aplicavel },
    { f: 1, p: 1, x: 1, v: 1, vm: 1, na: 1 });
  assert.equal(agg.sucesso.retrabalho_total, 3);
  assert.equal(agg.sucesso.retrabalho_medio, 1);
  assert.equal(agg.lacunas.length, 1);
  assert.equal(agg.lacunas[0].ocorrencias, 2);
  assert.deepEqual(agg.nunca_acessados, [{ caminho: "prompts/d.md", tipo: "prompt" }]);
  assert.deepEqual(agg.por_projeto.map((g) => [g.nome, g.registros]), [["projeto-aurora", 2], ["projeto-raiz", 1]]);
  assert.deepEqual(agg.por_papel.map((g) => [g.nome, g.registros]), [["produtor", 2], ["revisor", 1]]);
});

test("recorte vazio agrega zeros sem quebrar", () => {
  const agg = agregar([], catalogo);
  assert.equal(agg.total_registros, 0);
  assert.equal(agg.sucesso.retrabalho_medio, null);
  assert.equal(agg.nunca_acessados.length, catalogo.length);
});

test("retrabalho null é não observável, fora da média (não é zero)", () => {
  const semObs = [registro("9", "projeto-aurora", "produtor", "2026-12-16",
    [arquivo("skills/a.md", "skill", "consultado", "neutro")], [],
    { desfecho_tarefa: "em_andamento", ci: "desconhecido", retrabalho_revisao: null })];
  const agg = agregar(semObs, catalogo);
  assert.equal(agg.sucesso.em_andamento, 1);
  assert.equal(agg.sucesso.ci_desconhecido, 1);
  assert.equal(agg.sucesso.retrabalho_observados, 0);
  assert.equal(agg.sucesso.retrabalho_medio, null);
  assert.equal(agg.por_papel[0].em_andamento, 1);
  assert.equal(agg.utilidade.neutro, 1);
});

test("validador alinhado ao esquema: lacunas opcional, resto fechado", () => {
  const semLacunas = structuredClone(fixture);
  delete semLacunas.registros[0].lacunas;
  assert.deepEqual(validarContrato(semLacunas).registros[0].lacunas, []);
  const casos = [
    (d) => { d.registros[0].arquivos = []; },
    (d) => { d.registros[0].arquivos.push({ ...d.registros[0].arquivos[0] }); },
    (d) => { d.registros[0].data = "2026-02-30"; },
    (d) => { d.registros[0].projeto = "Projeto Inválido"; },
    (d) => { d.registros[0].tarefa = "sem-numero"; },
    (d) => { d.registros[0].pr = 0; },
    (d) => { d.registros[0].arquivos[0].caminho = "../fora.md"; },
    (d) => { d.registros[0].campo_extra = true; },
    (d) => { d.registros[0].origem = "retrospectivo"; d.registros[0].fonte = null; },
  ];
  for (const quebrar of casos) {
    const copia = structuredClone(fixture);
    quebrar(copia);
    assert.throws(() => validarContrato(copia));
  }
});

test("catálogo sem acesso respeita o filtro de tipo", () => {
  const filtrados = filtrarRegistros(amostra, { tipo: "skill" });
  const agg = agregar(filtrados, filtrarCatalogo(catalogo, "skill"));
  assert.deepEqual(agg.nunca_acessados, []);
  assert.equal(filtrarCatalogo(catalogo, "todos").length, catalogo.length);
});

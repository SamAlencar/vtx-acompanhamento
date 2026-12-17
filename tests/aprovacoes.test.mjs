import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import {
  filtrarFila, ordenarDecisoes, ordenarFila, projetosDaFila, resumir,
  urlGithubSegura, validarDados,
} from "../web/aprovacoes-logica.js";

const fixture = JSON.parse(
  readFileSync(new URL("../data/aprovacoes.synthetic.json", import.meta.url), "utf8"),
);
const copia = () => JSON.parse(JSON.stringify(fixture));

test("fixture sintética valida e resume a fila", () => {
  const dados = validarDados(copia());
  assert.deepEqual(resumir(dados), {
    aguardando: 3,
    aguardandoPr: 1,
    aguardandoA2: 2,
    decisoesRegistradas: 3,
    esperaMaximaDias: 2,
  });
  assert.deepEqual(projetosDaFila(dados),
    ["Projeto Aurora", "Projeto Horizonte", "Projeto Raiz"]);
});

test("fila ordena por prioridade e depois pelo mais antigo", () => {
  assert.deepEqual(ordenarFila(fixture.fila).map((i) => i.id),
    ["apr-demo-01", "apr-demo-02", "apr-demo-03"]);
  const embaralhada = [fixture.fila[2], fixture.fila[0], fixture.fila[1]];
  assert.deepEqual(ordenarFila(embaralhada).map((i) => i.id),
    ["apr-demo-01", "apr-demo-02", "apr-demo-03"]);
});

test("registro de decisões ordena do mais recente ao mais antigo", () => {
  assert.deepEqual(ordenarDecisoes(fixture.decisoes).map((d) => d.id),
    ["dec-demo-03", "dec-demo-02", "dec-demo-01"]);
});

test("filtros por tipo, projeto e busca", () => {
  assert.deepEqual(
    filtrarFila(fixture.fila, { tipo: "decisao_a2" }).map((i) => i.id),
    ["apr-demo-01", "apr-demo-03"]);
  assert.deepEqual(
    filtrarFila(fixture.fila, { projeto: "Projeto Horizonte" }).map((i) => i.id),
    ["apr-demo-02"]);
  assert.deepEqual(
    filtrarFila(fixture.fila, { busca: "hospedagem" }).map((i) => i.id),
    ["apr-demo-01"]);
  assert.deepEqual(filtrarFila(fixture.fila, { busca: "inexistente" }), []);
});

test("só link de PR/issue do GitHub é aceito para aprovar", () => {
  assert.equal(urlGithubSegura("https://github.com/exemplo-vtx/x/pull/1"), true);
  assert.equal(urlGithubSegura("https://github.com/exemplo-vtx/x/issues/2"), true);
  for (const url of [
    "http://github.com/exemplo-vtx/x/pull/1",
    "https://github.com.evil.example/exemplo-vtx/x/pull/1",
    "https://user:pass@github.com/exemplo-vtx/x/pull/1",
    "https://github.com/exemplo-vtx/x/pull/1?token=segredo",
    "https://github.com/exemplo-vtx/x/pull/1#fragmento",
    "javascript:alert(1)",
    "https://github.com/exemplo-vtx/x",
    "",
    null,
  ]) {
    assert.equal(urlGithubSegura(url), false, String(url));
  }
});

test("validação falha fechada", () => {
  const casos = [
    (d) => { d.meta.kind = "real"; },
    (d) => { d.meta.contract_version = 2; },
    (d) => { d.fila[0].estado = "aprovado"; },
    (d) => { d.fila[0].prioridade = "urgente"; },
    (d) => { d.fila[0].opcoes = ["única"]; },
    (d) => { d.fila[0].github_url = "https://example.com/aprovar"; },
    (d) => { d.fila[1].id = d.fila[0].id; },
    (d) => { d.decisoes[0].id = d.fila[0].id; },
    (d) => { d.decisoes[0].resultado = "talvez"; },
    (d) => { d.decisoes[0].justificativa = "  "; },
    (d) => { d.fila[0].criado_em = "ontem"; },
    (d) => { delete d.decisoes; },
  ];
  for (const mutar of casos) {
    const dados = copia();
    mutar(dados);
    assert.throws(() => validarDados(dados));
  }
});

test("fila vazia resume sem espera", () => {
  const dados = copia();
  dados.fila = [];
  assert.equal(resumir(validarDados(dados)).aguardando, 0);
  assert.equal(resumir(dados).esperaMaximaDias, 0);
});

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import { validarDados } from "../web/aprovacoes-logica.js";
import { pendentesDoProjeto } from "../web/cartao-decisao-logica.js";

const fonte = JSON.parse(
  readFileSync(new URL("../data/aprovacoes.synthetic.json", import.meta.url), "utf8"),
);
const fila = validarDados(fonte).fila;
const copia = () => JSON.parse(JSON.stringify(fila));

test("cartão recupera somente decisões aguardando do projeto escolhido", () => {
  assert.deepEqual(
    pendentesDoProjeto(fila, "Projeto Aurora").map((item) => item.id),
    ["apr-demo-01"],
  );
  assert.deepEqual(
    pendentesDoProjeto(fila, "Projeto Horizonte").map((item) => item.id),
    ["apr-demo-02"],
  );
});

test("bloco não é criado quando não há decisão pendente", () => {
  const semPendencias = copia().map((item) => ({ ...item, estado: "concluido" }));
  assert.deepEqual(pendentesDoProjeto(semPendencias, "Projeto Aurora"), []);
  assert.deepEqual(pendentesDoProjeto([], "Projeto Aurora"), []);
  assert.deepEqual(pendentesDoProjeto(fila, "Projeto sem decisões"), []);
});

test("ordem de prioridade existente é preservada no cartão", () => {
  const embaralhada = [...fila].reverse();
  assert.deepEqual(
    pendentesDoProjeto(embaralhada, "Projeto Aurora").map((item) => item.id),
    ["apr-demo-01"],
  );
});

test("entrada de fila inválida é recusada", () => {
  assert.throws(() => pendentesDoProjeto(null, "Projeto Aurora"));
});

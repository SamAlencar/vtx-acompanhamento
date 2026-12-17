// Testes da lógica pura de métricas/custos/alertas (VTX-093).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import {
  avaliarAlertas, custosPorProjeto, filtrarSemanas, projetos, resumir, validarDados,
} from "../web/metricas-operacionais-logica.js";

const fixture = JSON.parse(readFileSync(
  new URL("../data/metricas-operacionais.synthetic.json", import.meta.url), "utf8"));

function copia() {
  return JSON.parse(JSON.stringify(fixture));
}

test("fixture sintética válida cobre vazão, lead, retrabalho, CI, cota e planos", () => {
  const dados = validarDados(copia());
  assert.deepEqual(projetos(dados), ["demo-atendimento", "demo-plataforma"]);
  const resumo = resumir(dados);
  assert.equal(resumo.tarefasConcluidas, 36);
  assert.equal(resumo.vazaoMediaSemanal, 12);
  assert.equal(resumo.prsMesclados, 48);
  assert.equal(resumo.retrabalhoPercentual, 25);
  assert.equal(resumo.ciExecucoes, 246);
  assert.ok(Math.abs(resumo.ciSucessoPercentual - (226 / 246) * 100) < 1e-9);
  assert.equal(resumo.leadP85MaximoHoras, 80);
  assert.ok(Math.abs(resumo.custoTotalBrl - 2381.5) < 1e-9);
  assert.equal(resumo.cotaPercentual, 86.5);
  assert.equal(resumo.planosAtivos, 2);
  assert.equal(resumo.custoMensalPlanosBrl, 360);
  const plataforma = resumir(dados, "demo-plataforma");
  assert.equal(plataforma.tarefasConcluidas, 21);
  assert.equal(filtrarSemanas(dados, "demo-atendimento").length, 3);
  const custos = custosPorProjeto(dados);
  assert.equal(custos[0].projeto, "demo-atendimento");
  assert.equal(custos[0].custoMensalPlanosBrl, 240);
});

test("alertas derivam dos limiares e da renovação de plano ativo", () => {
  const dados = validarDados(copia());
  const categorias = avaliarAlertas(dados).map((a) => a.categoria);
  // CI 91,9% e retrabalho 25% não disparam no agregado; lead p85,
  // custo semanal, cota em atenção e plano renovando disparam.
  assert.deepEqual(categorias.sort(), ["cota_tokens", "custo", "lead_time", "plano"]);
  const atendimento = avaliarAlertas(dados, "demo-atendimento").map((a) => a.categoria);
  assert.ok(atendimento.includes("ci"));
  assert.ok(atendimento.includes("retrabalho"));
  assert.ok(!atendimento.includes("plano"));
});

test("cota crítica e plano vencido viram alerta crítico", () => {
  const dados = copia();
  dados.cota_tokens.usado_periodo = 1960000;
  dados.planos_ativos[0].renova_em = "2026-12-01";
  const alertas = avaliarAlertas(validarDados(dados));
  assert.equal(alertas[0].severidade, "critico");
  assert.deepEqual(
    alertas.filter((a) => a.severidade === "critico").map((a) => a.categoria).sort(),
    ["cota_tokens", "plano"]);
});

test("validação fail-closed recusa fonte adulterada", () => {
  const casos = [
    (d) => { d.meta.kind = "real"; },
    (d) => { d.meta.contract_version = 2; },
    (d) => { d.meta.notice = "sem aviso"; },
    (d) => { d.extra = true; },
    (d) => { d.semanas[0].segredo = "x"; },
    (d) => { d.semanas[0].projeto = "cliente-real"; },
    (d) => { d.semanas[0].tarefas_concluidas = true; },
    (d) => { d.semanas[0].custo_brl = -1; },
    (d) => { d.semanas[0].lead_time_p85_horas = 1; },
    (d) => { d.semanas[0].prs_com_retrabalho = 99; },
    (d) => { d.semanas[0].ci_sucessos = 99; },
    (d) => { d.semanas[1].semana_inicio = d.semanas[0].semana_inicio; },
    (d) => { d.semanas[0].semana_inicio = "2026-02-31"; },
    (d) => { d.semanas[0].semana_inicio = "2026-12-14"; },
    (d) => { d.planos_ativos[1].id = d.planos_ativos[0].id; },
    (d) => { d.planos_ativos[0].estado = "pausado"; },
    (d) => { d.cota_tokens.limite_periodo = 0; },
    (d) => { d.limiares.cota_tokens_critico_percentual = 10; },
    (d) => { d.periodo.fim = "2026-01-01"; },
    (d) => { d.semanas = []; },
  ];
  for (const adulterar of casos) {
    const dados = copia();
    adulterar(dados);
    assert.throws(() => validarDados(dados));
  }
});

test("projeto sem registros resume nulos sem inventar métrica", () => {
  const dados = validarDados(copia());
  const resumo = resumir(dados, "demo-inexistente");
  assert.equal(resumo.registros, 0);
  assert.equal(resumo.vazaoMediaSemanal, null);
  assert.equal(resumo.ciSucessoPercentual, null);
  assert.equal(resumo.retrabalhoPercentual, null);
});

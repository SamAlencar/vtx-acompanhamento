import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { validateConnections, filterConnections, summarizeConnections } from "../web/conexoes-logica.js";

const fixture = JSON.parse(await readFile(new URL("../data/conexoes.synthetic.json", import.meta.url), "utf8"));

test("fixture é sintética, usa IDs do catálogo e não contém credenciais", () => {
  assert.equal(validateConnections(fixture), true);
  assert.ok(fixture.projects.every(project => project.id.startsWith("demo-")));
  assert.ok(fixture.projects.flatMap(project => project.connections).every(connection =>
    !Object.keys(connection).some(key => /secret|token|password|credential|api[_-]?key|dsn/i.test(key))
  ));
});

test("filtros combinam projeto, ferramenta, ambiente e estado", () => {
  const rows = filterConnections(fixture, { project: "demo-portal", tool: "github-actions", environment: "dev", status: "planejada" });
  assert.equal(rows.length, 1);
  assert.equal(rows[0].project.id, "demo-portal");
  assert.equal(rows[0].tool.id, "github-actions");
  assert.equal(rows[0].environment, "dev");
  assert.equal(rows[0].status, "planejada");
});

test("filtro sem resultados e resumo respeitam o conjunto filtrado", () => {
  assert.deepEqual(summarizeConnections([]), { total: 0, planejada: 0, ativa: 0, desativada: 0 });
  assert.equal(filterConnections(fixture, { project: "inexistente" }).length, 0);
  const summary = summarizeConnections(filterConnections(fixture, { status: "planejada" }));
  assert.equal(summary.total, summary.planejada);
  assert.equal(summary.ativa, 0);
});

test("recusa ferramenta ausente, URL externa e status fora do contrato", () => {
  const missing = structuredClone(fixture);
  missing.projects[0].connections[0].tool_id = "nao-catalogada";
  assert.throws(() => validateConnections(missing), /Conexão inválida/);
  const external = structuredClone(fixture);
  external.catalog[0].url = "https://evil.example/credential.md";
  assert.throws(() => validateConnections(external), /Ferramenta de catálogo inválida/);
  const invalid = structuredClone(fixture);
  invalid.projects[0].connections[0].status = "saudavel";
  assert.throws(() => validateConnections(invalid), /Conexão inválida/);
});

test("rejeita campos extras, inclusive credenciais", () => {
  for (const field of ["token", "private_key", "segredo_ref", "unexpected"]) {
    const unsafe = structuredClone(fixture);
    unsafe.projects[0].connections[0][field] = "nao-real";
    assert.throws(() => validateConnections(unsafe), /Conexão inválida/);
  }
});

test("rejeita campos extras em qualquer nível e escopo fora do formato", () => {
  const mutations = [
    data => { data.token = "nao-real"; },
    data => { data.meta.secret = "nao-real"; },
    data => { data.catalog[0].api_key = "nao-real"; },
    data => { data.projects[0].token = "nao-real"; },
    data => { data.projects[0].connections[0].scopes = ["valor livre"]; },
    data => { data.projects[0].connections[0].scopes = ["contents:read", "contents:read"]; },
    data => { data.catalog = []; data.projects = []; }
  ];
  for (const mutate of mutations) {
    const unsafe = structuredClone(fixture);
    mutate(unsafe);
    assert.throws(() => validateConnections(unsafe));
  }
});

test("fonte privada declarativa é aceita sem exigir prefixo demo-", () => {
  const privada = structuredClone(fixture);
  privada.meta.kind = "private-project-connections";
  privada.projects[0].id = "projeto-declarado";
  assert.equal(validateConnections(privada), true);
  assert.equal(filterConnections(privada, { project: "projeto-declarado" }).length, 2);
});

test("fonte privada recusa id fora do padrão, kind desconhecido e segredo_ref", () => {
  const mutations = [
    data => { data.projects[0].id = "Projeto Inválido"; },
    data => { data.meta.kind = "public-project-connections"; },
    data => { data.projects[0].connections[0].segredo_ref = "env:NAO_REAL"; }
  ];
  for (const mutate of mutations) {
    const privada = structuredClone(fixture);
    privada.meta.kind = "private-project-connections";
    privada.projects[0].id = "projeto-declarado";
    mutate(privada);
    assert.throws(() => validateConnections(privada));
  }
});

test("recusa ids livres, texto sensível e carimbo fora do formato", () => {
  const mutations = [
    data => { data.catalog[0].id = "GitHub Actions!"; data.projects[0].connections[0].tool_id = "GitHub Actions!"; },
    data => { data.projects[0].connections[0].id = "repo principal"; },
    data => { data.projects[0].id = "demo- Projeto!"; },
    data => { data.catalog[0].name = "sen" + "ha: valor-sintetico"; },
    data => { data.projects[0].name = "contato@exemplo.invalid"; },
    data => { data.catalog[0].name = "nome\n\u202eoculto"; },
    data => { data.meta.generated_at = "ontem"; },
    data => { data.meta.notice = "x".repeat(100000); }
  ];
  for (const mutate of mutations) {
    const unsafe = structuredClone(fixture);
    mutate(unsafe);
    assert.throws(() => validateConnections(unsafe));
  }
});

test("recusa fonte acima dos tetos do gerador e escopo fora do contrato", () => {
  const mutations = [
    data => { for (let i = 0; i < 5000; i++) data.catalog.push({ id: "t" + i, name: "T" + i, url: data.catalog[0].url }); },
    data => { for (let i = 0; i < 5000; i++) data.projects[0].connections.push({ id: "c" + i, tool_id: "github-actions", type: "api", environment: "dev", status: "planejada", scopes: [] }); },
    data => { data.projects[0].connections[0].scopes = Array.from({ length: 5000 }, (_, i) => "r" + i + ":read"); },
    data => { data.projects[0].connections[0].scopes = ["contents"]; },
    data => { data.projects[0].connections[0].scopes = ["a".repeat(100) + ":" + "b".repeat(99)]; }
  ];
  for (const mutate of mutations) {
    const unsafe = structuredClone(fixture);
    mutate(unsafe);
    assert.throws(() => validateConnections(unsafe));
  }
});

test("fixture sintética não declara conexão ativa", () => {
  const unsafe = structuredClone(fixture);
  unsafe.projects[0].connections[0].status = "ativa";
  unsafe.projects[0].connections[0].environment = "producao";
  assert.throws(() => validateConnections(unsafe), /Conexão inválida/);
  const privada = structuredClone(unsafe);
  privada.meta.kind = "private-project-connections";
  privada.projects = [privada.projects[0]];
  privada.projects[0].id = "projeto-declarado";
  assert.equal(validateConnections(privada), true);
});

test("recusa formatação Unicode e credencial fragmentada em nomes", () => {
  const names = [
    "ghp_" + "A".repeat(12) + "\u2060" + "A".repeat(12),
    "senha\u200e=valor-sintetico-123",
    "Authorization: Token abcdefghijklmnop",
    "-----begin private key-----",
    "secretKey: valor-sintetico-123",
    "chave_api: valor-sintetico-123",
    "nome\u034foculto",
    "nome\u{e0100}oculto"
  ];
  for (const name of names) {
    const unsafe = structuredClone(fixture);
    unsafe.catalog[0].name = name;
    assert.throws(() => validateConnections(unsafe));
  }
});

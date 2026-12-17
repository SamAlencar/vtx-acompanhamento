import test from "node:test";
import assert from "node:assert/strict";
import { webcrypto } from "node:crypto";
import { verifyAccessJwt, validateDecisionRecord, calculateContextHash } from "../functions/api/decisoes.js";

const encoder = new TextEncoder();
const b64url = (bytes) => Buffer.from(bytes).toString("base64url");
const jsonPart = (value) => b64url(encoder.encode(JSON.stringify(value)));

async function keyPair() {
  return webcrypto.subtle.generateKey(
    { name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" },
    true,
    ["sign", "verify"],
  );
}

async function tokenFor(pair, claims = {}) {
  const jwk = await webcrypto.subtle.exportKey("jwk", pair.publicKey);
  jwk.kid = "test-key";
  const header = jsonPart({ alg: "RS256", typ: "JWT", kid: "test-key" });
  const payload = jsonPart({
    iss: "https://vtx.cloudflareaccess.com",
    aud: ["expected-audience"],
    exp: 1_900_000_000,
    email: "samuel.vtxsystems@gmail.com",
    ...claims,
  });
  const input = `${header}.${payload}`;
  const signature = await webcrypto.subtle.sign("RSASSA-PKCS1-v1_5", pair.privateKey, encoder.encode(input));
  return { token: `${input}.${b64url(signature)}`, jwk };
}

function jwksFetch(jwk) {
  return async (url) => {
    assert.equal(url, "https://vtx.cloudflareaccess.com/cdn-cgi/access/certs");
    return new Response(JSON.stringify({ keys: [jwk] }), { status: 200 });
  };
}

const env = { ACCESS_TEAM_DOMAIN: "vtx.cloudflareaccess.com", ACCESS_AUD: "expected-audience" };

test("aceita JWT RS256 assinado, audiência e e-mail autorizados", async () => {
  const pair = await keyPair();
  const { token, jwk } = await tokenFor(pair);
  const identity = await verifyAccessJwt(token, env, jwksFetch(jwk), 1_800_000_000);
  assert.equal(identity.email, "samuel.vtxsystems@gmail.com");
});

test("rejeita assinatura inválida", async () => {
  const trusted = await keyPair();
  const attacker = await keyPair();
  const { token } = await tokenFor(attacker);
  const trustedJwk = await webcrypto.subtle.exportKey("jwk", trusted.publicKey);
  trustedJwk.kid = "test-key";
  await assert.rejects(
    verifyAccessJwt(token, env, jwksFetch(trustedJwk), 1_800_000_000),
    /access_signature_invalid/,
  );
});

test("rejeita audiência incorreta", async () => {
  const pair = await keyPair();
  const { token, jwk } = await tokenFor(pair, { aud: ["other-audience"] });
  await assert.rejects(
    verifyAccessJwt(token, env, jwksFetch(jwk), 1_800_000_000),
    /access_audience_invalid/,
  );
});

test("rejeita e-mail não autorizado", async () => {
  const pair = await keyPair();
  const { token, jwk } = await tokenFor(pair, { email: "intruso@example.invalid" });
  await assert.rejects(
    verifyAccessJwt(token, env, jwksFetch(jwk), 1_800_000_000),
    /access_email_not_authorized/,
  );
});

test("rejeita registro inválido contra pedido estruturado", () => {
  const pedido = {
    versao: 1,
    id: "DEC-2026-001",
    tarefa_id: "VTX-305",
    opcoes: [{ id: "sim", rotulo: "Sim" }, { id: "nao", rotulo: "Não" }],
    pedido_em: "2026-12-17",
    valido_ate: "2026-12-20",
    status: "pendente",
    contexto_hash: "a".repeat(64),
  };
  const registro = {
    id: "DEC-2026-001",
    opcao_escolhida: "fora-do-pedido",
    decidido_em: "2026-12-18",
    contexto_hash: "b".repeat(64),
  };
  const errors = validateDecisionRecord(registro, pedido, "2026-12-18");
  assert.ok(errors.some((error) => error.includes("opcao_escolhida")));
  assert.ok(errors.some((error) => error.includes("contexto_hash")));
});

test("calcula hash canônico compatível com o contrato VTX-304", async () => {
  const pedido = {
    id: "DEC-2026-001",
    tarefa_id: "VTX-305",
    pergunta: "Pergunta sintética",
    opcoes: [{ id: "sim", rotulo: "Sim" }, { id: "nao", rotulo: "Não" }],
    recomendacao: "sim",
    limites: "Somente ensaio",
  };
  const hash = await calculateContextHash(pedido);
  assert.equal(hash, "c4aa0e29c15564ce99971d08bb37a43884587cdd4022d0521958818e44d978cf");
  assert.equal(hash, await calculateContextHash({ ...pedido, opcoes: [...pedido.opcoes] }));
});

test("aceita registro válido contra pedido íntegro e não expirado", async () => {
  const pedido = {
    versao: 1,
    id: "DEC-2026-002",
    tarefa_id: "VTX-305",
    pergunta: "Pergunta sintética",
    opcoes: [{ id: "sim", rotulo: "Sim" }, { id: "nao", rotulo: "Não" }],
    recomendacao: "sim",
    limites: "Somente ensaio",
    pedido_em: "2026-12-17",
    valido_ate: "2026-12-20",
    status: "pendente",
  };
  pedido.contexto_hash = await calculateContextHash(pedido);
  const registro = {
    id: pedido.id,
    opcao_escolhida: "sim",
    decidido_em: "2026-12-18",
    contexto_hash: pedido.contexto_hash,
  };
  assert.deepEqual(validateDecisionRecord(registro, pedido, "2026-12-18"), []);
});

import { submitDecision } from "../functions/api/decisoes.js";

async function pedidoValido() {
  const pedido = {
    versao: 1, id: "DEC-2026-002", tarefa_id: "VTX-305",
    pergunta: "Pergunta sintética",
    opcoes: [{ id: "sim", rotulo: "Sim" }, { id: "nao", rotulo: "Não" }],
    recomendacao: "sim", limites: "Somente ensaio",
    pedido_em: "2026-12-17", valido_ate: "2026-12-20", status: "pendente",
  };
  pedido.contexto_hash = await calculateContextHash(pedido);
  return pedido;
}

test("rejeita pedido expirado mesmo com decidido_em retroativo", async () => {
  const pedido = await pedidoValido();
  const registro = { id: pedido.id, opcao_escolhida: "sim", decidido_em: "2026-12-20", contexto_hash: pedido.contexto_hash };
  const errors = validateDecisionRecord(registro, pedido, "2026-12-25");
  assert.ok(errors.some((error) => error.includes("expirado na data atual")));
  assert.ok(errors.some((error) => error.includes("data atual do servidor")));
});

test("rejeita pedido já respondido e campo substitui neste endpoint", async () => {
  const pedido = await pedidoValido();
  const registro = { id: pedido.id, opcao_escolhida: "sim", decidido_em: "2026-12-18", contexto_hash: pedido.contexto_hash };
  assert.ok(validateDecisionRecord(registro, { ...pedido, status: "respondida" }, "2026-12-18")
    .some((error) => error.includes("já respondido")));
  assert.ok(validateDecisionRecord({ ...registro, substitui: pedido.id }, pedido, "2026-12-18")
    .some((error) => error.includes("substituição")));
});

test("rejeita domínio Access fora de cloudflareaccess.com sem buscar JWKS", async () => {
  const header = jsonPart({ alg: "RS256", typ: "JWT", kid: "test-key" });
  const payload = jsonPart({ iss: "https://evil.example.com", aud: ["expected-audience"], exp: 1_900_000_000, email: "samuel.vtxsystems@gmail.com" });
  await assert.rejects(
    verifyAccessJwt(`${header}.${payload}.assinatura`, { ACCESS_TEAM_DOMAIN: "evil.example.com", ACCESS_AUD: "expected-audience" },
      async () => { throw new Error("fetch não deveria ser chamado"); }, 1_800_000_000),
    /access_configuration_missing/,
  );
});

test("submitDecision abre PR com registro derivado do JWT e data de São Paulo", async () => {
  const pedido = await pedidoValido();
  const pair = await keyPair();
  const { token, jwk } = await tokenFor(pair, { exp: 1_900_000_000 });
  const calls = [];
  let recordYaml = "";
  const fetchImpl = async (url, options = {}) => {
    calls.push({ url, options });
    if (url === "https://vtx.cloudflareaccess.com/cdn-cgi/access/certs") {
      return new Response(JSON.stringify({ keys: [jwk] }), { status: 200 });
    }
    if (url.endsWith("/contents/backlog/decisoes/pedidos/DEC-2026-002.yaml?ref=main")) {
      const yaml = [
        "versao: 1", "id: DEC-2026-002", "tarefa_id: VTX-305",
        "pergunta: Pergunta sintética",
        "opcoes:", "  - id: sim", "    rotulo: Sim", "  - id: nao", "    rotulo: Não",
        "recomendacao: sim", "limites: Somente ensaio",
        "pedido_em: '2026-12-17'", "valido_ate: '2026-12-20'", "status: pendente",
        `contexto_hash: ${pedido.contexto_hash}`, "",
      ].join("\n");
      return new Response(JSON.stringify({ content: Buffer.from(yaml).toString("base64") }), { status: 200 });
    }
    if (url.endsWith("/contents/backlog/decisoes/registros/DEC-2026-002.yaml?ref=main")) {
      return new Response("{}", { status: 404 });
    }
    if (url.endsWith("/git/ref/heads/main")) return new Response(JSON.stringify({ object: { sha: "a".repeat(40) } }), { status: 200 });
    if (url.endsWith("/git/refs")) return new Response("{}", { status: 201 });
    if (url.endsWith("/contents/backlog/decisoes/registros/DEC-2026-002.yaml")) {
      recordYaml = Buffer.from(JSON.parse(options.body).content, "base64").toString("utf8");
      return new Response("{}", { status: 201 });
    }
    if (url.endsWith("/pulls")) return new Response(JSON.stringify({ html_url: "https://example.invalid/pr/1" }), { status: 201 });
    throw new Error(`URL inesperada: ${url}`);
  };
  const request = new Request("https://vtx-acompanhamento-interno.pages.dev/api/decisoes", {
    method: "POST",
    headers: { "content-type": "application/json", "cf-access-jwt-assertion": token },
    body: JSON.stringify({ id: pedido.id, opcao_escolhida: "sim", decidido_em: "2026-12-17", contexto_hash: pedido.contexto_hash }),
  });
  // 2026-12-18T02:30Z ainda é 2026-12-17 em America/Sao_Paulo.
  const response = await submitDecision({
    request,
    env: { ...env, GITHUB_TOKEN: "token-sintetico-de-teste" },
    fetchImpl,
    now: new Date("2026-12-18T02:30:00.000Z"),
  });
  assert.equal(response.status, 201);
  assert.match(recordYaml, /decidido_por: samuel\.vtxsystems@gmail\.com/);
  assert.match(recordYaml, /decidido_em: 2026-12-17/);
  assert.ok(calls.every((call) => call.options.cache === "no-store"));
});

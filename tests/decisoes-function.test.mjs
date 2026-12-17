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

import { parse as parseYaml, stringify as stringifyYaml } from "yaml";

const CORE_REPOSITORY = "SamAlencar/vtx-core";
const AUTHORIZED_EMAIL = "samuel.vtxsystems@gmail.com";
const API_ROOT = "https://api.github.com";
const MAX_BODY_BYTES = 16_384;
const ID_PATTERN = /^DEC-\d{4}-\d{3}$/;
const SECRET_PATTERN =
  /(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)/;

function decodeBase64Url(value) {
  const normalized = value.replace(/-/g, "+").replace(/_/g, "/");
  const padded = normalized + "=".repeat((4 - (normalized.length % 4)) % 4);
  return Uint8Array.from(atob(padded), (char) => char.charCodeAt(0));
}

function encodeBase64(value) {
  const bytes = new TextEncoder().encode(value);
  let binary = "";
  for (let offset = 0; offset < bytes.length; offset += 0x8000) {
    binary += String.fromCharCode(...bytes.subarray(offset, offset + 0x8000));
  }
  return btoa(binary);
}

function parseJwtPart(value) {
  return JSON.parse(new TextDecoder().decode(decodeBase64Url(value)));
}

function validIsoDate(value) {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const parsed = new Date(`${value}T00:00:00.000Z`);
  return Number.isFinite(parsed.getTime()) && parsed.toISOString().slice(0, 10) === value;
}

export async function verifyAccessJwt(token, env, fetchImpl = fetch, nowSeconds = Math.floor(Date.now() / 1000)) {
  if (typeof token !== "string" || token.length > 12_000) throw new Error("access_token_invalid");
  const parts = token.split(".");
  if (parts.length !== 3) throw new Error("access_token_invalid");

  const header = parseJwtPart(parts[0]);
  const claims = parseJwtPart(parts[1]);
  if (!header || typeof header !== "object" || Array.isArray(header) ||
      !claims || typeof claims !== "object" || Array.isArray(claims) ||
      header.alg !== "RS256" || typeof header.kid !== "string" || !header.kid) {
    throw new Error("access_signature_invalid");
  }

  const teamDomain = String(env.ACCESS_TEAM_DOMAIN || "").trim().toLowerCase()
    .replace(/^https:\/\//, "").replace(/\/$/, "");
  const audience = String(env.ACCESS_AUD || "").trim();
  if (!/^[a-z0-9-]+\.cloudflareaccess\.com$/.test(teamDomain) || !audience) {
    throw new Error("access_configuration_missing");
  }
  const issuer = `https://${teamDomain}`;
  if (claims.iss !== issuer) throw new Error("access_issuer_invalid");
  const audiences = Array.isArray(claims.aud) ? claims.aud : [claims.aud];
  if (!audiences.includes(audience)) throw new Error("access_audience_invalid");
  if (!Number.isInteger(claims.exp) || claims.exp <= nowSeconds) throw new Error("access_token_expired");
  if (claims.nbf !== undefined && (!Number.isInteger(claims.nbf) || claims.nbf > nowSeconds)) {
    throw new Error("access_token_not_yet_valid");
  }
  if (typeof claims.email !== "string" || claims.email.toLowerCase() !== AUTHORIZED_EMAIL) {
    throw new Error("access_email_not_authorized");
  }

  const response = await fetchImpl(`${issuer}/cdn-cgi/access/certs`, {
    headers: { Accept: "application/json" },
    redirect: "error",
    cache: "no-store",
  });
  if (!response.ok) throw new Error("access_jwks_unavailable");
  const jwks = await response.json();
  const jwk = Array.isArray(jwks.keys) ? jwks.keys.find((key) => key.kid === header.kid && key.kty === "RSA") : null;
  if (!jwk) throw new Error("access_signing_key_missing");

  const publicKey = await crypto.subtle.importKey(
    "jwk",
    jwk,
    { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" },
    false,
    ["verify"],
  );
  const signingInput = new TextEncoder().encode(`${parts[0]}.${parts[1]}`);
  const signatureValid = await crypto.subtle.verify(
    "RSASSA-PKCS1-v1_5",
    publicKey,
    decodeBase64Url(parts[2]),
    signingInput,
  );
  if (!signatureValid) throw new Error("access_signature_invalid");
  return { email: AUTHORIZED_EMAIL };
}

function pythonCompatibleJson(value) {
  if (Array.isArray(value)) return `[${value.map(pythonCompatibleJson).join(", ")}]`;
  if (value && typeof value === "object") {
    return `{${Object.keys(value).sort().map((key) => `${JSON.stringify(key)}: ${pythonCompatibleJson(value[key])}`).join(", ")}}`;
  }
  return JSON.stringify(value);
}

export async function calculateContextHash(pedido) {
  const context = Object.fromEntries(
    ["id", "tarefa_id", "pergunta", "opcoes", "recomendacao", "limites"].map((key) => [key, pedido?.[key]]),
  );
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(pythonCompatibleJson(context)));
  return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, "0")).join("");
}

export function validateDecisionRecord(input, pedido, today = saoPauloDate(new Date())) {
  const errors = [];
  if (!input || typeof input !== "object" || Array.isArray(input)) return ["registro deve ser um objeto"];
  const required = ["id", "opcao_escolhida", "decidido_em", "contexto_hash"];
  const optional = ["ressalva", "substitui"];
  const keys = Object.keys(input);
  if (required.some((key) => !Object.hasOwn(input, key)) || keys.some((key) => !required.includes(key) && !optional.includes(key))) {
    errors.push("campos obrigatórios/opcionais fora do contrato");
  }
  if (!ID_PATTERN.test(input.id || "")) errors.push("id inválido");
  if (!pedido || typeof pedido !== "object" || Array.isArray(pedido)) return [...errors, "pedido correspondente inexistente"];
  const pedidoKeys = ["versao", "id", "tarefa_id", "pergunta", "opcoes", "recomendacao", "limites", "pedido_em", "valido_ate", "status", "contexto_hash"].sort();
  if (Object.keys(pedido).sort().join(",") !== pedidoKeys.join(",")) errors.push("campos do pedido fora do contrato VTX-304");
  if (pedido.versao !== 1) errors.push("versao do pedido deve ser 1");
  if (pedido.id !== input.id || !ID_PATTERN.test(pedido.id || "")) errors.push("id diverge ou é inválido no pedido");
  if (typeof pedido.tarefa_id !== "string" || !/^VTX-\d{3}$/.test(pedido.tarefa_id)) errors.push("tarefa_id inválida no pedido");
  if (typeof pedido.pergunta !== "string" || !pedido.pergunta.trim()) errors.push("pergunta ausente no pedido");
  if (typeof pedido.limites !== "string" || !pedido.limites.trim()) errors.push("limites ausentes no pedido");
  if (pedido.status === "retirada") errors.push("pedido retirado não aceita decisão");
  else if (pedido.status === "respondida") errors.push("pedido já respondido não aceita novo registro por este endpoint");
  else if (pedido.status !== "pendente") errors.push("status do pedido inválido");
  const options = Array.isArray(pedido.opcoes) ? pedido.opcoes : [];
  const optionIds = options.map((option) => option?.id);
  if (options.length < 2 || options.length > 4 || options.some((option) =>
    !option || typeof option !== "object" || Object.keys(option).sort().join(",") !== "id,rotulo" ||
    typeof option.id !== "string" || !option.id.trim() || typeof option.rotulo !== "string" || !option.rotulo.trim()
  )) errors.push("opcoes inválidas no pedido");
  if (new Set(optionIds).size !== optionIds.length) errors.push("opções duplicadas no pedido");
  if (!optionIds.includes(pedido.recomendacao)) errors.push("recomendacao inválida no pedido");
  if (!validIsoDate(pedido.pedido_em) || !validIsoDate(pedido.valido_ate) || pedido.valido_ate < pedido.pedido_em) {
    errors.push("janela de validade inválida no pedido");
  }
  if (!optionIds.includes(input.opcao_escolhida)) errors.push("opcao_escolhida fora das opções oferecidas");
  if (!validIsoDate(input.decidido_em)) errors.push("decidido_em deve ser AAAA-MM-DD");
  else {
    if (validIsoDate(pedido.pedido_em) && input.decidido_em < pedido.pedido_em) errors.push("decisão anterior ao pedido");
    if (validIsoDate(pedido.valido_ate) && input.decidido_em > pedido.valido_ate) errors.push("decisão expirada");
    if (input.decidido_em > today) errors.push("decisão no futuro");
    if (input.decidido_em !== today) errors.push("decidido_em deve ser a data atual do servidor");
  }
  if (validIsoDate(pedido.pedido_em) && today < pedido.pedido_em) errors.push("pedido ainda não vigente");
  if (validIsoDate(pedido.valido_ate) && today > pedido.valido_ate) errors.push("pedido expirado na data atual do servidor");
  if (typeof input.contexto_hash !== "string" || input.contexto_hash !== pedido.contexto_hash || !/^[0-9a-f]{64}$/.test(input.contexto_hash)) {
    errors.push("contexto_hash diverge do pedido");
  }
  if (input.substitui !== undefined) errors.push("substituição de registro não é aceita por este endpoint");
  if (input.ressalva !== undefined && (typeof input.ressalva !== "string" || !input.ressalva.trim())) errors.push("ressalva vazia");
  if (SECRET_PATTERN.test(JSON.stringify(input))) errors.push("conteúdo com padrão de segredo recusado");
  if (SECRET_PATTERN.test(JSON.stringify(pedido))) errors.push("pedido com padrão de segredo recusado");
  return errors;
}

async function githubRequest(path, token, options = {}, fetchImpl = fetch) {
  const response = await fetchImpl(`${API_ROOT}${path}`, {
    ...options,
    headers: {
      Accept: "application/vnd.github+json",
      Authorization: `Bearer ${token}`,
      "X-GitHub-Api-Version": "2022-11-28",
      ...(options.headers || {}),
    },
    redirect: "error",
    cache: "no-store",
  });
  const payload = await response.json().catch(() => ({}));
  return { response, payload };
}

function saoPauloDate(now) {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Sao_Paulo", year: "numeric", month: "2-digit", day: "2-digit",
  }).format(now);
}

function jsonResponse(status, body) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" },
  });
}

export async function submitDecision({ request, env, fetchImpl = fetch, now = new Date() }) {
  if (request.method !== "POST") return jsonResponse(405, { error: "method_not_allowed" });
  const contentType = request.headers.get("content-type") || "";
  if (!contentType.toLowerCase().startsWith("application/json")) return jsonResponse(415, { error: "content_type_invalid" });
  const origin = request.headers.get("origin");
  if (origin && origin !== new URL(request.url).origin) return jsonResponse(403, { error: "origin_not_allowed" });

  const assertion = request.headers.get("cf-access-jwt-assertion");
  if (!assertion) return jsonResponse(401, { error: "access_assertion_missing" });
  let identity;
  try {
    identity = await verifyAccessJwt(assertion, env, fetchImpl, Math.floor(now.getTime() / 1000));
  } catch (error) {
    const status = error.message === "access_configuration_missing" ? 503 : 401;
    return jsonResponse(status, { error: status === 503 ? "server_configuration_missing" : "access_token_rejected" });
  }

  if (!env.GITHUB_TOKEN) return jsonResponse(503, { error: "server_configuration_missing" });
  const rawBody = await request.text();
  if (new TextEncoder().encode(rawBody).byteLength > MAX_BODY_BYTES) return jsonResponse(413, { error: "payload_too_large" });
  let body;
  try {
    body = JSON.parse(rawBody);
  } catch {
    return jsonResponse(400, { error: "json_invalid" });
  }

  const id = body?.id;
  if (typeof id !== "string" || !ID_PATTERN.test(id)) return jsonResponse(400, { error: "decision_id_invalid" });
  const apiToken = env.GITHUB_TOKEN;
  const requestPath = `/repos/${CORE_REPOSITORY}/contents/backlog/decisoes/pedidos/${id}.yaml?ref=main`;
  const pedidoResult = await githubRequest(requestPath, apiToken, {}, fetchImpl);
  if (!pedidoResult.response.ok) {
    return jsonResponse(pedidoResult.response.status === 404 ? 404 : 502, { error: pedidoResult.response.status === 404 ? "decision_request_not_found" : "source_unavailable" });
  }
  let pedido;
  try {
    const encoded = pedidoResult.payload.content.replace(/\n/g, "");
    const bytes = Uint8Array.from(atob(encoded), (char) => char.charCodeAt(0));
    pedido = parseYaml(new TextDecoder().decode(bytes));
  } catch {
    return jsonResponse(502, { error: "decision_request_invalid" });
  }

  const record = {
    versao: 1,
    id,
    opcao_escolhida: body.opcao_escolhida,
    decidido_por: identity.email,
    decidido_em: body.decidido_em,
    contexto_hash: body.contexto_hash,
    ...(body.substitui !== undefined ? { substitui: body.substitui } : {}),
    ...(body.ressalva !== undefined ? { ressalva: body.ressalva } : {}),
  };
  const validationErrors = validateDecisionRecord(body, pedido, saoPauloDate(now));
  if (validationErrors.length) return jsonResponse(422, { error: "decision_record_invalid", details: validationErrors });
  const canonicalContextHash = await calculateContextHash(pedido);
  if (canonicalContextHash !== pedido.contexto_hash) return jsonResponse(422, { error: "decision_request_context_invalid" });

  const existingPath = `/repos/${CORE_REPOSITORY}/contents/backlog/decisoes/registros/${id}.yaml?ref=main`;
  const existing = await githubRequest(existingPath, apiToken, {}, fetchImpl);
  if (existing.response.ok) return jsonResponse(409, { error: "decision_record_already_exists" });
  if (existing.response.status !== 404) return jsonResponse(502, { error: "target_unavailable" });

  const mainRef = await githubRequest(`/repos/${CORE_REPOSITORY}/git/ref/heads/main`, apiToken, {}, fetchImpl);
  if (!mainRef.response.ok || !mainRef.payload.object?.sha) return jsonResponse(502, { error: "target_unavailable" });
  const branch = `decisao-${id.toLowerCase()}`;
  const createdRef = await githubRequest(`/repos/${CORE_REPOSITORY}/git/refs`, apiToken, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ref: `refs/heads/${branch}`, sha: mainRef.payload.object.sha }),
  }, fetchImpl);
  if (!createdRef.response.ok) return jsonResponse(createdRef.response.status === 422 ? 409 : 502, { error: createdRef.response.status === 422 ? "decision_submission_already_started" : "branch_creation_failed" });

  const filePath = `/repos/${CORE_REPOSITORY}/contents/backlog/decisoes/registros/${id}.yaml`;
  const file = await githubRequest(filePath, apiToken, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message: `decisao(${id}): registrar escolha autenticada`,
      content: encodeBase64(stringifyYaml(record)),
      branch,
    }),
  }, fetchImpl);
  if (!file.response.ok) return jsonResponse(502, { error: "record_commit_failed" });

  const pull = await githubRequest(`/repos/${CORE_REPOSITORY}/pulls`, apiToken, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      title: `Decisão estruturada ${id}`,
      head: branch,
      base: "main",
      body: [
        `Registro estruturado ${id}, enviado pela função protegida da plataforma.`,
        "",
        "A identidade foi verificada pelo Cloudflare Access no servidor.",
        "Este PR não aprova nem executa a decisão: somente CI verde, revisão independente na HEAD exata e merge a tornam válida.",
      ].join("\n"),
    }),
  }, fetchImpl);
  if (!pull.response.ok) return jsonResponse(502, { error: "pull_request_creation_failed" });
  return jsonResponse(201, { status: "pull_request_opened", id, pull_request: pull.payload.html_url });
}

export async function onRequestPost(context) {
  return submitDecision(context);
}

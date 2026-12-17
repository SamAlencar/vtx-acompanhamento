const TYPES = new Set(["api", "mcp", "webhook", "oauth", "storage", "database"]);
const ENVIRONMENTS = new Set(["dev", "staging", "producao"]);
const STATUSES = new Set(["planejada", "ativa", "desativada"]);
const CATALOG_URL = /^https:\/\/github\.com\/SamAlencar\/vtx-core\/blob\/main\/knowledge\/ferramentas\/[a-z0-9-]+\/[a-z0-9-]+\.md$/;
const SCOPE = /^[a-z][a-z0-9_-]*:[a-z][a-z0-9_-]*$/;
const ROOT_FIELDS = new Set(["meta", "catalog", "projects"]);
const META_FIELDS = new Set(["kind", "contract_version", "generated_at", "notice"]);
const TOOL_FIELDS = new Set(["id", "name", "url"]);
const PROJECT_FIELDS = new Set(["id", "name", "connections"]);
const CONNECTION_FIELDS = new Set(["id", "tool_id", "type", "environment", "status", "scopes"]);
// Mesmos tetos do gerador (gerador/conexoes.py): a aba é a última
// porta antes da exibição e não aceita fonte maior que a gerável.
const MAX_CATALOG = 200;
const MAX_PROJECTS = 50;
const MAX_CONNECTIONS = 50;
const MAX_SCOPES = 100;
const MAX_SCOPE_LENGTH = 80;
const MAX_NAME_LENGTH = 120;
const MAX_NOTICE_LENGTH = 500;
const ID = /^[a-z0-9][a-z0-9-]{1,62}$/;
const GENERATED_AT = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/;
const CONTROL = /[\u0000-\u001f\u007f\u200b-\u200f\u202a-\u202e\u2060\ufeff]/;
const SENSITIVE = [
  /\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b/i,
  /\b(?:AKIA|ASIA)[0-9A-Z]{16}\b/i,
  /\b(?:Bearer|Basic|Token)\s+[A-Za-z0-9._~+/=-]{12,}/i,
  /\bAuthorization\s*:\s*Token\s+[A-Za-z0-9._~+/=-]{12,}/i,
  /-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----/i,
  /\b(?:secret|senha|password|passwd|token|credencial|chave(?:[_-]?(?:api|secreta|privada))?|(?:client|access|api|private|auth)[_-]?(?:secret|token|key))(?:[_-]?(?:key|value))?\s*[:=]\s*["']?[^\s"']{6,}/i,
  /\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b/,
  /\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{4,}\b/,
  /\b(?:senha|password|passwd|token|api[_-]?key|secret|segredo)\s*[:=]\s*\S+/i,
  /\b\d{3}\.\d{3}\.\d{3}-\d{2}\b/,
  /\b\d{2}\.\d{3}\.\d{3}\/\d{4}-\d{2}\b/,
  /\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b/i,
  /\(\d{2}\)\s*9?\d{4}-\d{4}\b/
];

function exactFields(value, fields) {
  return value && typeof value === "object" && !Array.isArray(value) &&
    Object.keys(value).length === fields.size &&
    Object.keys(value).every(key => fields.has(key));
}
function filled(value) {
  return typeof value === "string" && value.trim().length > 0;
}
function displayText(value, maxLength) {
  if (!filled(value) || value.trim().length > maxLength) return false;
  const normalized = value.normalize("NFKC");
  // Categoria Cf cobre controles de formatação/bidi além da lista
  // explícita; grapheme joiner e seletores também são recusados.
  if (/[\p{Cf}\u034f\ufe00-\ufe0f\u{e0100}-\u{e01ef}]/u.test(normalized)) return false;
  return !CONTROL.test(normalized) && !SENSITIVE.some(pattern => pattern.test(normalized));
}
const KINDS = new Set(["synthetic-project-connections", "private-project-connections"]);
const PROJECT_ID = ID;
const SYNTHETIC_PROJECT_ID = /^demo-[a-z0-9][a-z0-9-]{0,61}$/;

export function validateConnections(data) {
  if (!exactFields(data, ROOT_FIELDS) || !exactFields(data.meta, META_FIELDS) ||
      !KINDS.has(data.meta.kind) || data.meta.contract_version !== 1 ||
      typeof data.meta.generated_at !== "string" ||
      !GENERATED_AT.test(data.meta.generated_at) ||
      Number.isNaN(Date.parse(data.meta.generated_at)) ||
      !displayText(data.meta.notice, MAX_NOTICE_LENGTH)) {
    throw new Error("Fonte de conexões não identificada (sintética ou privada).");
  }
  const synthetic = data.meta.kind === "synthetic-project-connections";
  if (!Array.isArray(data.catalog) || !data.catalog.length ||
      data.catalog.length > MAX_CATALOG ||
      !Array.isArray(data.projects) || !data.projects.length ||
      data.projects.length > MAX_PROJECTS) {
    throw new Error("Catálogo ou projetos inválidos.");
  }
  const catalog = new Map();
  for (const tool of data.catalog) {
    if (!exactFields(tool, TOOL_FIELDS) || typeof tool.id !== "string" ||
        !ID.test(tool.id) || !displayText(tool.name, MAX_NAME_LENGTH) ||
        typeof tool.url !== "string" || !CATALOG_URL.test(tool.url) || catalog.has(tool.id)) {
      throw new Error("Ferramenta de catálogo inválida.");
    }
    catalog.set(tool.id, tool);
  }
  const projectIds = new Set();
  for (const project of data.projects) {
    if (!exactFields(project, PROJECT_FIELDS) || typeof project.id !== "string" ||
        (synthetic ? !SYNTHETIC_PROJECT_ID.test(project.id) : !PROJECT_ID.test(project.id)) ||
        !displayText(project.name, MAX_NAME_LENGTH) ||
        !Array.isArray(project.connections) ||
        project.connections.length > MAX_CONNECTIONS || projectIds.has(project.id)) {
      throw new Error("Projeto inválido na fonte de conexões.");
    }
    projectIds.add(project.id);
    const connectionIds = new Set();
    for (const connection of project.connections) {
      if (!exactFields(connection, CONNECTION_FIELDS) ||
          typeof connection.id !== "string" || !ID.test(connection.id) ||
          connectionIds.has(connection.id) || !catalog.has(connection.tool_id) ||
          !TYPES.has(connection.type) || !ENVIRONMENTS.has(connection.environment) ||
          !STATUSES.has(connection.status) ||
          // Fixture sintética não declara conexão ativa: a prévia
          // pública não pode exibir estado operacional fictício.
          (synthetic && connection.status === "ativa") ||
          !Array.isArray(connection.scopes) ||
          connection.scopes.length > MAX_SCOPES ||
          new Set(connection.scopes).size !== connection.scopes.length ||
          connection.scopes.some(scope => typeof scope !== "string" ||
            scope.length > MAX_SCOPE_LENGTH || !SCOPE.test(scope))) {
        throw new Error("Conexão inválida ou ferramenta ausente do catálogo (campos extras não são permitidos).");
      }
      connectionIds.add(connection.id);
    }
  }
  return true;
}

export function filterConnections(data, filters = {}) {
  const catalog = new Map(data.catalog.map(tool => [tool.id, tool]));
  return data.projects.flatMap(project => project.connections.map(connection => ({
    ...connection, project, tool: catalog.get(connection.tool_id)
  }))).filter(row =>
    (!filters.project || filters.project === "todos" || row.project.id === filters.project) &&
    (!filters.tool || filters.tool === "todos" || row.tool.id === filters.tool) &&
    (!filters.environment || filters.environment === "todos" || row.environment === filters.environment) &&
    (!filters.status || filters.status === "todos" || row.status === filters.status)
  );
}

export function summarizeConnections(rows) {
  return rows.reduce((summary, row) => {
    summary.total += 1;
    summary[row.status] += 1;
    return summary;
  }, { total: 0, planejada: 0, ativa: 0, desativada: 0 });
}

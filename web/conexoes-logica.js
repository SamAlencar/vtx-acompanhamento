const TYPES = new Set(["api", "mcp", "webhook", "oauth", "storage", "database"]);
const ENVIRONMENTS = new Set(["dev", "staging", "producao"]);
const STATUSES = new Set(["planejada", "ativa", "desativada"]);
const CATALOG_URL = /^https:\/\/github\.com\/SamAlencar\/vtx-core\/blob\/main\/knowledge\/ferramentas\/[a-z0-9-]+\/[a-z0-9-]+\.md$/;
const SCOPE = /^[a-z][a-z0-9_-]*(:[a-z][a-z0-9_-]*)?$/;
const ROOT_FIELDS = new Set(["meta", "catalog", "projects"]);
const META_FIELDS = new Set(["kind", "contract_version", "generated_at", "notice"]);
const TOOL_FIELDS = new Set(["id", "name", "url"]);
const PROJECT_FIELDS = new Set(["id", "name", "connections"]);
const CONNECTION_FIELDS = new Set(["id", "tool_id", "type", "environment", "status", "scopes"]);

function exactFields(value, fields) {
  return value && typeof value === "object" && !Array.isArray(value) &&
    Object.keys(value).length === fields.size &&
    Object.keys(value).every(key => fields.has(key));
}
function filled(value) {
  return typeof value === "string" && value.trim().length > 0;
}

const KINDS = new Set(["synthetic-project-connections", "private-project-connections"]);
const PROJECT_ID = /^[a-z0-9][a-z0-9-]{1,62}$/;

export function validateConnections(data) {
  if (!exactFields(data, ROOT_FIELDS) || !exactFields(data.meta, META_FIELDS) ||
      !KINDS.has(data.meta.kind) || data.meta.contract_version !== 1 ||
      !filled(data.meta.generated_at) || !filled(data.meta.notice)) {
    throw new Error("Fonte de conexões não identificada (sintética ou privada).");
  }
  const synthetic = data.meta.kind === "synthetic-project-connections";
  if (!Array.isArray(data.catalog) || !data.catalog.length ||
      !Array.isArray(data.projects) || !data.projects.length) {
    throw new Error("Catálogo ou projetos inválidos.");
  }
  const catalog = new Map();
  for (const tool of data.catalog) {
    if (!exactFields(tool, TOOL_FIELDS) || !filled(tool.id) || !filled(tool.name) ||
        typeof tool.url !== "string" || !CATALOG_URL.test(tool.url) || catalog.has(tool.id)) {
      throw new Error("Ferramenta de catálogo inválida.");
    }
    catalog.set(tool.id, tool);
  }
  const projectIds = new Set();
  for (const project of data.projects) {
    if (!exactFields(project, PROJECT_FIELDS) || !filled(project.id) ||
        (synthetic ? !project.id.startsWith("demo-") : !PROJECT_ID.test(project.id)) ||
        !filled(project.name) ||
        !Array.isArray(project.connections) || projectIds.has(project.id)) {
      throw new Error("Projeto inválido na fonte de conexões.");
    }
    projectIds.add(project.id);
    const connectionIds = new Set();
    for (const connection of project.connections) {
      if (!exactFields(connection, CONNECTION_FIELDS) || !filled(connection.id) ||
          connectionIds.has(connection.id) || !catalog.has(connection.tool_id) ||
          !TYPES.has(connection.type) || !ENVIRONMENTS.has(connection.environment) ||
          !STATUSES.has(connection.status) || !Array.isArray(connection.scopes) ||
          new Set(connection.scopes).size !== connection.scopes.length ||
          connection.scopes.some(scope => typeof scope !== "string" || !SCOPE.test(scope))) {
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

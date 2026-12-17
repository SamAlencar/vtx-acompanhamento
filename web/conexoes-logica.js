const TYPES = new Set(["api", "mcp", "webhook", "oauth", "storage", "database"]);
const ENVIRONMENTS = new Set(["dev", "staging", "producao"]);
const STATUSES = new Set(["planejada", "ativa", "desativada"]);
const CATALOG_URL = /^https:\/\/github\.com\/SamAlencar\/vtx-core\/blob\/main\/knowledge\/ferramentas\/[a-z0-9-]+\/[a-z0-9-]+\.md$/;

export function validateConnections(data) {
  if (data?.meta?.kind !== "synthetic-project-connections" || data.meta.contract_version !== 1) {
    throw new Error("Fonte não identificada como fixture sintética de conexões.");
  }
  if (!Array.isArray(data.catalog) || !Array.isArray(data.projects)) throw new Error("Catálogo ou projetos inválidos.");
  const catalog = new Map();
  for (const tool of data.catalog) {
    if (!tool || typeof tool.id !== "string" || !tool.id || typeof tool.name !== "string" ||
        !tool.name || typeof tool.url !== "string" || !CATALOG_URL.test(tool.url) || catalog.has(tool.id)) {
      throw new Error("Ferramenta de catálogo inválida.");
    }
    catalog.set(tool.id, tool);
  }
  const projectIds = new Set();
  for (const project of data.projects) {
    if (!project || typeof project.id !== "string" || !project.id.startsWith("demo-") ||
        typeof project.name !== "string" || !project.name || !Array.isArray(project.connections) ||
        projectIds.has(project.id)) throw new Error("Projeto sintético inválido.");
    projectIds.add(project.id);
    const connectionIds = new Set();
    for (const connection of project.connections) {
      if (!connection || typeof connection.id !== "string" || !connection.id ||
          connectionIds.has(connection.id) || !catalog.has(connection.tool_id) ||
          !TYPES.has(connection.type) || !ENVIRONMENTS.has(connection.environment) ||
          !STATUSES.has(connection.status) || !Array.isArray(connection.scopes) ||
          connection.scopes.some(scope => typeof scope !== "string" || !scope.trim())) {
        throw new Error("Conexão inválida ou ferramenta ausente do catálogo.");
      }
      // Segredos não fazem parte do contrato da interface: rejeitar, não apenas ocultar.
      if (Object.keys(connection).some(key => /secret|token|password|credential|api[_-]?key|dsn/i.test(key))) {
        throw new Error("Campo de credencial não permitido na fixture.");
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

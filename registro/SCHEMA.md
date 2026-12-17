# Contratos experimentais de registro — VTX-087

Estado: proposta técnica para experimento local; não é fonte operacional aprovada. A fixture executável está em data/preview.synthetic.json e é inteiramente fictícia. A fonte operacional de atividade e handoffs da VTX-091 está definida em docs/contrato-atividade-handoffs.md (eventos derivados dos diários do backlog; handoffs pelo schema do vtx-core); este documento continua sendo a proposta experimental dos demais registros.

## Regras comuns
- UTF-8; datas ISO 8601 com fuso explícito; IDs estáveis e únicos por coleção.
- Referências não contêm credenciais, tokens ou URLs privadas.
- A interface apenas lê. Alterações futuras ocorrem na fonte versionada por PR.
- Campo ausente permanece desconhecido; não inferir saúde, sucesso ou aprovação.
- Dados reais futuros exigem fixture separada, allowlist e revisão de privacidade.

## Evento
    id: evt-AAAA-NNN
    at: "2026-12-14T10:30:00-03:00"
    tipo: status_alterado
    projeto_id: projeto-exemplo
    ator: papel-agente
    resumo: "Resumo objetivo, sem dados pessoais ou segredos."
    fonte: { tipo: github_pr, url: "https://github.com/owner/repo/pull/1" }

Tipos iniciais: status_alterado, bloqueio_identificado, evidencia_adicionada, ci_concluido.

## Handoff
    id: handoff-AAAA-NNN
    at: "2026-12-14T10:45:00-03:00"
    projeto_id: projeto-exemplo
    de: papel-produto
    para: papel-qa
    estado: enviado
    resumo: "Objeto da transferência e resultado esperado."
    referencia: { tipo: github_pr, url: "https://github.com/owner/repo/pull/1" }

Estados: enviado, aceito, devolvido, cancelado. Handoff não equivale a aprovação ou merge.

## Decisão
    id: decisao-AAAA-NNN
    at: "2026-12-14T11:00:00-03:00"
    projeto_id: projeto-exemplo
    autor: papel-agente
    assunto: "Assunto curto"
    estado: aguardando
    resumo: "Contexto mínimo e alternativas."
    decisor: samuel

Estados: proposta, aguardando, aprovada, reprovada, substituida. A interface não aprova; estado aprovado exige evidência explícita na fonte original.

## Custo
    id: custo-AAAA-NNN
    periodo: "2026-12"
    categoria: modelo
    origem: fonte-de-medicao
    moeda: BRL
    valor: 0.00
    medido_em: "2026-12-14T11:00:00-03:00"
    evidencia: "caminho/versionado/relatorio.yaml"

Distinguir valor zero medido de dado ausente. Não registrar estimativa como consumo real. Valores da fixture são fictícios.

## Limites do protótipo
- Lê somente a fixture local sintética; não importa backlog, GitHub, APIs, conexões ou MCP.
- Não grava registros e não executa ações.
- Não contém login porque não tem dados internos; isso não libera o painel real.
- Preview local em 127.0.0.1; publicação externa não faz parte de VTX-087.
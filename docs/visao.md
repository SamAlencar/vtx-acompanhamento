# Visão (rascunho v2)

**Para** o Samuel, dono e aprovador da VTX, **que** precisa acompanhar vários projetos tocados por agentes de IA sem ler cada commit, **a plataforma de acompanhamento** é um ambiente privado **que** mostra onde está cada projeto, o que cada agente fez e passou adiante, quais ferramentas e conexões cada projeto usa e se estão saudáveis, e o que espera a aprovação dele.

**Premissa:** todo o desenvolvimento acontece no Cursor. A plataforma é visualização com poucas funções úteis (ver, filtrar, alertar, linkar), não é IDE e não edita nada.

## Etapas
1. **Semana 1:** painel privado em Markdown (portfólio, fases, conexões), gerado a partir do `vtx-core`.
2. **Logo depois:** interface web estática com login obrigatório sobre o mesmo JSON (provedor e custo aprovados pelo Samuel no ADR VTX-095).
3. **Só se justificado:** Supabase + auth para histórico e ações.

Conexões são declaradas por projeto em `vtx-core/projects/<p>/conexoes.yaml`, apenas com a referência dos segredos, nunca com o valor. Elas são verificadas em modo somente leitura.

Plano completo: `vtx-core/knowledge/projetos-internos/plataforma-acompanhamento.md` · Backlog: fase F11 do `vtx-core`.

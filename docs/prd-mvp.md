# PRD — MVP F11: Plataforma de acompanhamento da VTX

> **VTX-086 · Fase F11 · Versão 0.1 · 14/12/2026**
>
> **Estado:** proposta para aprovação explícita de Samuel sobre hipóteses, critérios e apetite. Este documento não registra aprovação nem autoriza exposição de dados reais, serviço pago ou produção.

## 1. Resumo

Construir a menor experiência que permita a Samuel acompanhar, em um único lugar, o andamento dos projetos e o fluxo de trabalho dos agentes da VTX, sem percorrer repositórios, commits e conversas para descobrir o que está acontecendo.

A plataforma é um painel de leitura: agrega e apresenta informação com origem rastreável, filtros e links para a fonte. Não substitui GitHub, Cursor, backlog YAML ou os processos de aprovação. Não executa ações nos repositórios nem edita dados.

**Resultado que o MVP deve provar:** Samuel consegue identificar o estado do portfólio, bloqueios e próxima ação em até cinco minutos por dia, com dados corretos e rastreáveis, sem introduzir custo recorrente ou ampliar a superfície de exposição.

## 2. Contexto, usuário e problema

### Usuário primário
- **Samuel — dono e aprovador da VTX:** precisa acompanhar vários projetos executados por agentes, identificar bloqueios e localizar rapidamente o item que depende de sua decisão.

### Produtores de informação
- Orquestrador e demais agentes: registram o trabalho nas fontes existentes (backlog, diários, registros e GitHub), não pela interface.
- Revisores: verificam evidências e links nas fontes originais.

### Problema
O estado está distribuído entre backlog, diários, PRs, issues, execuções de CI e documentos. A leitura manual de cada fonte consome tempo e aumenta o risco de perder bloqueios, dependências ou decisões pendentes.

### Premissas
1. Cursor continua sendo o ambiente de desenvolvimento; a plataforma não é IDE.
2. GitHub e arquivos versionados continuam sendo a fonte da verdade.
3. A plataforma é somente leitura. Aprovações, comentários, merges e mudanças continuam nos canais originais.
4. A primeira validação é interna, com Samuel como usuário primário; não pressupõe clientes ou usuários externos.

## 3. Objetivos e não objetivos

### Objetivos do MVP
- Exibir portfólio, fases, progresso, tarefas em andamento e bloqueios.
- Permitir navegar do resumo para a tarefa e sua fonte original.
- Evidenciar dependências e itens que aguardam decisão de Samuel.
- Exibir data/hora da última atualização e sinalizar dados indisponíveis ou desatualizados.
- Manter separação verificável entre dados internos e qualquer preview público.

### Fora do MVP
- IDE, edição de código, YAML ou backlog pela interface.
- Aprovar, rejeitar, comentar, criar ou mesclar PRs/issues pela plataforma.
- Backend próprio, banco operacional ou autenticação nova no preview público.
- MCP, servidores MCP, ferramentas MCP ou dependência de MCP.
- Execução de agentes, automações que escrevam nas fontes ou deploy de produto.
- Métricas de faturamento, cobrança, planos comerciais ou dados de clientes.
- Funcionalidades BIM/IFC, modelagem 3D ou IA de engenharia: pertencem ao produto plataforma-projetos e à trilha técnica F13, não ao escopo funcional do painel F11.

## 4. Escopo funcional

### Must — primeiro incremento
1. **Portfólio:** projetos conhecidos, fase, estado geral, progresso derivado e próxima tarefa disponível.
2. **Backlog e fases:** tarefas por estado, dependências declaradas, itens bloqueados/aguardando e links para arquivos ou issues de origem.
3. **Rastreabilidade:** cada dado derivado permite localizar sua fonte; inferências não são apresentadas como fatos.
4. **Atualização:** indicar quando os dados foram gerados/lidos; ausência de fonte ou falha de leitura aparece como desconhecido/erro, nunca como saudável.
5. **Segurança de publicação:** preview público usa exclusivamente dados sintéticos ou fixture sanitizada revisada. Nenhum JSON privado, diário privado, nota, responsável, segredo, URL privada ou dado pessoal pode ser incluído.

### Should — após o primeiro incremento e dependências
- Atividade de agentes e handoffs, quando existir formato de registro aprovado.
- Fila de aprovações com links para GitHub; sem ações dentro da plataforma.
- Ferramentas e conexões por projeto, após esquema e verificador somente leitura.
- Alertas derivados de regras explícitas, com origem e instante de verificação.

### Could — somente se o experimento justificar
- Filtros adicionais, visão compacta para celular e comparações de períodos.
- Métricas históricas calculáveis com fontes existentes, sem novo banco.

### Won't — nesta versão
- Edição, escrita em repositórios, provisionamento de tokens, criação de contas, integrações pagas ou publicação de dados reais em URL pública.

## 5. Hipóteses e cartões de teste

Os limiares abaixo são propostas para o primeiro experimento, não resultados observados.

### H1 — Visibilidade operacional
**Hipótese:** um resumo único de portfólio, bloqueios e próxima ação permite a Samuel entender o estado diário da VTX em até cinco minutos.

| Campo | Definição |
|---|---|
| Risco | Valor |
| Público | Samuel |
| Experimento | Usar o painel/relatório de leitura em cinco dias úteis consecutivos |
| Métrica | Tempo para identificar estado geral, principal bloqueio e próxima ação |
| Sucesso | Até 5 minutos em pelo menos 4 dos 5 dias, sem reconstruir manualmente o portfólio |
| Falha | Mais de 5 minutos em 2 ou mais dias, ou informação essencial ausente |
| Evidência | Registro diário de duração e bloqueios encontrados, sem dados pessoais |

### H2 — Confiança e rastreabilidade
**Hipótese:** os dados resumidos são fiéis às fontes para apoiar acompanhamento, sem transformar ausência de informação em falso estado saudável.

| Campo | Definição |
|---|---|
| Risco | Viabilidade/qualidade |
| Experimento | Conferir no mínimo 20 tarefas, distribuídas entre estados e fases existentes, contra backlog/diário de origem |
| Métrica | Concordância de status efetivo, fase, dependências e link de origem |
| Sucesso | 100% de concordância na amostra; 100% dos itens com fonte; falhas de leitura marcadas como desconhecidas |
| Falha | Qualquer divergência silenciosa, fonte ausente ou falso positivo de saúde |
| Evidência | Relatório de conferência com IDs e resultado, sem copiar notas privadas |

### H3 — Atualização compreensível
**Hipótese:** a indicação explícita de frescor evita que Samuel confunda uma fotografia antiga com estado atual.

| Campo | Definição |
|---|---|
| Risco | Valor/qualidade |
| Experimento | Comparar a hora de geração com alterações controladas no backlog e confirmar a indicação no painel |
| Métrica | Presença e exatidão do timestamp; comportamento quando a fonte falha |
| Sucesso | Timestamp visível em todas as telas; atualização detectável após nova geração; falha nunca apresentada como dado atual |
| Falha | Informação sem timestamp ou atualização silenciosamente atrasada |
| Evidência | Registro de execução e comparação antes/depois |

### H4 — Preview público gratuito e sem login
**Hipótese:** uma prévia estática e gratuita, com dados sintéticos/sanitizados, demonstra navegação e hierarquia visual sem expor o painel interno.

| Campo | Definição |
|---|---|
| Risco | Viabilidade/segurança |
| Experimento | Publicar somente uma prévia estática em camada gratuita, sem autenticação, usando fixture sintética revisada |
| Métrica | Custo adicional; presença de dados internos/segredos; navegação dos fluxos demonstrativos |
| Sucesso | Custo adicional R$ 0; nenhum login exigido para a prévia; zero dado interno, pessoal, segredo ou URL privada no artefato público |
| Falha | Qualquer custo, necessidade de cartão/upgrade, vazamento ou dependência de dado real |
| Evidência | Build/preview verificável, inspeção do artefato publicado e declaração dos limites do plano gratuito |
| Limite | Vale somente para a prévia pública com dados sintéticos. Não autoriza publicar o painel interno ou dados reais sem controle de acesso. |

## 6. Critérios de aceite do PRD e do experimento

### Aceite documental — VTX-086
- [x] Problema, usuário primário e resultado esperado definidos.
- [x] Escopo Must/Should/Could/Won't e limites de escrita definidos.
- [x] Hipóteses com risco, experimento, métrica, limiar e evidência definidos.
- [x] Decisões de Samuel registradas sem ampliar seu alcance.
- [ ] Samuel aprova explicitamente as hipóteses, critérios e apetite do experimento.
- [ ] Revisão independente confirma coerência com VTX-114, fluxo MVP/PoC e dependências F11.

### Critérios para declarar o experimento bem-sucedido
- H1 e H2 aprovadas; H3 sem falha silenciosa.
- H4 aprovada antes de qualquer preview público.
- Nenhum dado real ou privado usado na prévia pública.
- Nenhum custo, conta paga, cartão, token novo ou serviço adicional criado.
- Resultado, limitações e recomendação registrados para decisão de Samuel.

A aprovação do PRD não equivale à aprovação de publicação, deploy, exposição de dados reais ou contratação de serviço. Essas ações continuam sujeitas aos portões específicos do backlog.

## 7. Decisões e restrições registradas por Samuel em 14/12/2026

| Tema | Decisão para este MVP | Limite |
|---|---|---|
| Preview do site | Gratuito | Sem plano pago, cartão, domínio pago ou custo recorrente. Se o gratuito não atender, parar e pedir nova decisão. |
| Login | Dispensado apenas na prévia pública | A prévia não contém dados reais/internos. O painel interno com dados reais continua privado e bloqueado até existir controle de acesso aprovado. |
| MCP | Vazio | Nenhum servidor, ferramenta, configuração ou credencial MCP entra no MVP. |
| Backup | Espelho privado | Espelho privado é cópia de contingência, não fonte da verdade. Não declarar backup operacional sem execução e restauração independentes comprovadas conforme VTX-251. |
| Visibilidade do vtx-core | Público por enquanto | Não é autorização para adicionar conteúdo sensível. Manter sanitização, revisão de exposição e não alterar visibilidade sem nova decisão. |
| Base técnica | Reaproveitar a base técnica F13 quando aplicável | Reutilizar apenas capacidades efetivamente existentes e verificadas; não presumir concluídas tarefas F13 pendentes nem importar escopo BIM/IFC para F11. |

## 8. Dados, privacidade e segurança

- **Fonte da verdade:** SamAlencar/vtx-core; o repositório vtx-acompanhamento consome dados em modo somente leitura.
- O gerador usa allowlist explícita de campos para cada saída; não serializa objetos inteiros do backlog.
- Campos privados do backlog (por exemplo, notas, responsável, entregável, dependências e aprovação) não entram em artefato público.
- Não incluir nomes, e-mails, telefones, identificadores pessoais, conteúdo de conversas, segredos, tokens, URLs privadas ou dados de clientes.
- Preview público usa fixture sintética; revisão automatizada e manual do artefato é requisito de publicação.
- O repositório deste projeto permanece privado. A prévia pública, se aprovada após inspeção, é superfície separada e contém apenas conteúdo sintético.
- Nenhuma escrita no vtx-core, GitHub ou serviço externo a partir da interface.

## 9. Base técnica e arquitetura proposta

- Seguir a stack de referência VTX-023 e a base técnica F13 somente onde houver componentes comprovadamente reutilizáveis.
- Arquitetura inicial: geração estática de dados → artefato JSON sanitizado → painel estático de leitura.
- Não introduzir backend, banco de dados, autenticação nova, MCP ou dependência paga.
- JSON interno e fixture pública são artefatos distintos; nunca reutilizar JSON interno como fonte direta do preview.
- A prévia deve poder ser construída localmente e em CI; publicação externa é etapa separada e exige inspeção do artefato e aprovação aplicável.
- A plataforma não é fonte de estado: se a fonte estiver ausente ou divergente, mostrar desconhecido e linkar a origem.

## 10. Apetite e plano de validação propostos

- **Timebox de validação:** cinco dias úteis de uso, após o primeiro incremento de leitura estar disponível.
- **Custo autorizado para este recorte:** R$ 0. Não há autorização para plano pago, cartão, compra de domínio ou serviço novo.
- **Escopo variável:** se a implementação não couber no timebox, cortar funcionalidades Should/Could; não ampliar prazo ou custo sem nova aprovação.
- **Ordem:** validar portfólio/backlog e rastreabilidade primeiro; conexões, alertas e interface mais ampla só após suas dependências internas.
- **Saída:** relatório H1–H4 com evidências, falhas, custo observado (esperado R$ 0), débitos e recomendação continuar/pivotar/parar. Samuel decide a transição.

## 11. Dependências e sequência

- VTX-114 concluída: revisão do plano e premissa Cursor primeiro.
- VTX-087, VTX-088 e VTX-115: formatos de registro, aprovações e manifesto de conexões.
- VTX-089: geração do JSON privado sanitizado.
- VTX-116 e VTX-090: verificação somente leitura e painel inicial.
- VTX-117: conexões e alertas em Markdown.
- VTX-095/VTX-096: interface web e decisão de acesso. A exceção de não login deste PRD é restrita à prévia pública sintética; não substitui a proteção do painel real.
- VTX-091, VTX-092, VTX-118 e VTX-093: módulos web posteriores.
- VTX-094: uso real por uma semana e decisão final de Samuel.
- VTX-097: inclusão de projetos de clientes somente depois da decisão de continuar e sem dados pessoais.

As dependências do backlog permanecem válidas. Este PRD não as declara concluídas nem antecipa tarefas bloqueadas.

## 12. Riscos e respostas

| Risco | Resposta |
|---|---|
| Resumo divergente da fonte | Conferência automatizada, link de origem e estado desconhecido em falha |
| Vazamento no preview público | Fixture sintética separada, allowlist, varredura e inspeção do artefato |
| Preview gratuito exigir upgrade/cartão | Não prosseguir; buscar alternativa gratuita ou pedir nova decisão |
| Escopo crescer para plataforma completa | Manter leitura somente; cortar Should/Could |
| F13 ser tratada como concluída por inferência | Reutilizar apenas itens verificados; dependências pendentes continuam pendentes |
| Espelho ser confundido com backup restaurável | Exigir teste independente de restauração conforme VTX-251 |
| Ausência de login interpretada como liberação de dados internos | Sem dados reais no preview; painel real permanece privado e protegido |

## 13. Dúvidas abertas para aprovação

1. Samuel confirma os limiares H1–H4 e o timebox de cinco dias úteis?
2. Qual camada gratuita será usada para a prévia estática, após conferência de termos e limites, sem cartão ou upgrade?
3. Qual repositório/destino privado será o espelho de contingência do vtx-core e quando será comprovada a restauração?
4. Quais componentes concretos da F13 serão reutilizados no F11, após verificação de existência e maturidade?

## 14. Referências

- vtx-core/knowledge/projetos-internos/plataforma-acompanhamento.md — plano e módulos F11.
- vtx-core/knowledge/processos/fluxos/mvp-poc.md — etapas, cartões de hipótese e portões.
- vtx-core/knowledge/tecnologia/stack-de-referencia.md — stack e regra de custo zero.
- vtx-core/knowledge/operacao/backup-e-restauracao.md — limites do espelho e critérios de restauração.
- vtx-core/backlog/SCHEMA.md — classificação público/privado e fonte de verdade.
- vtx-core/backlog/projeto.yaml — dependências VTX-086 a VTX-097 e F13.

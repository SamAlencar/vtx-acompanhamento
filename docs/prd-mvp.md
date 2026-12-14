# PRD — MVP F11: Plataforma de acompanhamento da VTX

> **VTX-086 · Fase F11 · Versão 0.2 · 14/12/2026**
>
> **Estado:** hipóteses H1–H4, critérios e apetite aprovados por Samuel em 14/12/2026 (evidência no [comentário de decisão do PR #1](https://github.com/SamAlencar/vtx-acompanhamento/pull/1#issuecomment-7714928735)). A revisão independente deste PRD permanece pendente. A aprovação não autoriza deploy, publicação, produção, exposição de dados reais ou contratação.

## 1. Resumo

Construir a menor experiência que permita a Samuel acompanhar, em um único lugar, o andamento dos projetos, ferramentas/conexões e o fluxo de trabalho dos agentes da VTX, sem percorrer repositórios, commits e conversas para descobrir o que está acontecendo.

A plataforma é um painel de leitura: agrega e apresenta informação com origem rastreável, filtros e links para a fonte. Não substitui GitHub, Cursor, backlog YAML ou os processos de aprovação. Não executa ações nos repositórios nem edita dados.

**Resultado que o MVP deve provar:** Samuel consegue identificar o estado do portfólio, bloqueios, estado das conexões e próxima ação em até cinco minutos por dia, com dados corretos e rastreáveis, sem introduzir custo recorrente ou ampliar a superfície de exposição.

## 2. Contexto, usuário e problema

### Usuário primário
- **Samuel — dono e aprovador da VTX:** precisa acompanhar vários projetos executados por agentes, identificar bloqueios, entender ferramentas/conexões e localizar rapidamente o item que depende de sua decisão.

### Produtores de informação
- Orquestrador e demais agentes: registram o trabalho nas fontes existentes (backlog, diários, registros, manifestos e GitHub), não pela interface.
- Revisores: verificam evidências e links nas fontes originais.

### Problema
O estado está distribuído entre backlog, diários, PRs, issues, execuções de CI, documentos e informações de ferramentas/conexões. A leitura manual de cada fonte consome tempo e aumenta o risco de perder bloqueios, dependências, conexões degradadas ou decisões pendentes.

### Premissas
1. Cursor continua sendo o ambiente de desenvolvimento; a plataforma não é IDE.
2. GitHub e arquivos versionados continuam sendo a fonte da verdade.
3. A plataforma é somente leitura. Aprovações, comentários, merges e mudanças continuam nos canais originais.
4. A primeira validação é interna, com Samuel como usuário primário; não pressupõe clientes ou usuários externos.
5. O módulo de ferramentas/conexões pertence ao MVP conforme VTX-114; sua construção respeita as dependências VTX-115, VTX-116 e VTX-117, sem antecipá-las ou declará-las concluídas.

## 3. Objetivos e não objetivos

### Objetivos do MVP
- Exibir portfólio, fases, progresso, tarefas em andamento e bloqueios.
- Permitir navegar do resumo para a tarefa e sua fonte original.
- Evidenciar dependências e itens que aguardam decisão de Samuel.
- Exibir ferramentas e conexões declaradas por projeto, com referência ao catálogo e estado de verificação quando disponível.
- Exibir resumo diário de alertas explícitos (por exemplo, conexão quebrada/sem verificação ou tarefa parada), com origem e instante da verificação; ausência de verificação deve aparecer como desconhecida, nunca como saudável.
- Exibir data/hora da última atualização e sinalizar dados indisponíveis ou desatualizados.
- Manter separação verificável entre dados internos e qualquer preview público.

### Fora do MVP
- IDE, edição de código, YAML, manifestos ou backlog pela interface.
- Aprovar, rejeitar, comentar, criar ou mesclar PRs/issues pela plataforma.
- Backend próprio, banco operacional ou autenticação nova para a prévia pública.
- MCP, servidores MCP, ferramentas MCP ou dependência de MCP.
- Execução de agentes, automações que escrevam nas fontes ou deploy de produto.
- Métricas de faturamento, cobrança, planos comerciais ou dados de clientes.
- Funcionalidades BIM/IFC, modelagem 3D ou IA de engenharia: pertencem ao produto plataforma-projetos e à trilha técnica F13, não ao escopo funcional do painel F11.

## 4. Escopo funcional

### Must — MVP, respeitando a sequência e os portões das dependências
1. **Portfólio:** projetos conhecidos, fase, estado geral, progresso derivado e próxima tarefa disponível.
2. **Backlog e fases:** status efetivo, dependências declaradas, itens bloqueados/aguardando e links para arquivos ou issues de origem.
3. **Ferramentas e conexões por projeto:** leitura do manifesto `projects/<p>/conexoes.yaml` no `vtx-core`, identificação da ferramenta pelo catálogo, recurso/ambiente e apenas a referência do segredo (`segredo_ref`); nunca ler ou exibir o valor do segredo. O esquema e validador pertencem à VTX-115; verificações somente leitura à VTX-116; apresentação em Markdown e alertas à VTX-117. Este PRD inclui o módulo no MVP, mas não antecipa a execução nem o aceite dessas tarefas.
4. **Resumo diário de alertas:** exibir alertas derivados de regras explícitas para bloqueios, tarefas paradas e conexões quebradas/sem verificação, com fonte e timestamp; depende da informação disponível pelas tarefas próprias, inclusive VTX-116/117.
5. **Rastreabilidade:** cada dado derivado permite localizar sua fonte; inferências não são apresentadas como fatos.
6. **Atualização:** indicar quando os dados foram gerados/lidos; ausência de fonte ou falha de leitura aparece como desconhecido/erro, nunca como saudável.
7. **Segurança de publicação:** qualquer prévia pública usa exclusivamente fixture sintética revisada, em artefato separado. Nenhum JSON privado, diário privado, nota, responsável, segredo, URL privada ou dado pessoal pode ser incluído.

### Should — após o MVP e suas dependências
- Atividade detalhada de agentes e handoffs, além do resumo operacional, quando existir formato de registro aprovado.
- Fila de aprovações com links para GitHub; sem ações dentro da plataforma.
- Registro detalhado e histórico pesquisável de decisões.
- Métricas históricas e comparações de períodos que exijam cruzamentos ou armazenamento adicional.
- Filtros avançados e visão compacta para celular.

### Could — somente se o experimento justificar
- Personalização de cartões, filtros e visualizações.
- Métricas adicionais calculáveis com fontes existentes, sem novo banco.

### Won't — nesta versão
- Edição ou escrita em repositórios, provisionamento de tokens, criação de contas, integrações pagas ou publicação de dados reais em URL pública.
- Verificação ativa que exija novo segredo/token ou permissão além de leitura mínima sem aprovação específica de Samuel.

## 5. Hipóteses e cartões de teste

Os limiares abaixo foram aprovados por Samuel em 14/12/2026; são critérios do experimento, não resultados observados.

### H1 — Visibilidade operacional
**Hipótese:** um resumo único de portfólio, bloqueios, conexões e próxima ação permite a Samuel entender o estado diário da VTX em até cinco minutos.

| Campo | Definição |
|---|---|
| Risco | Valor |
| Público | Samuel |
| Experimento | Usar o painel/relatório de leitura em cinco dias úteis consecutivos |
| Métrica | Tempo para identificar estado geral, principal bloqueio, estado das conexões e próxima ação |
| Sucesso | Até 5 minutos em pelo menos 4 dos 5 dias, sem reconstruir manualmente o portfólio |
| Falha | Mais de 5 minutos em 2 ou mais dias, ou informação essencial ausente |
| Evidência | Registro diário de duração e bloqueios encontrados, sem dados pessoais |

### H2 — Confiança e rastreabilidade
**Hipótese:** os dados resumidos são fiéis às fontes para apoiar acompanhamento, sem transformar ausência de informação em falso estado saudável.

| Campo | Definição |
|---|---|
| Risco | Viabilidade/qualidade |
| Experimento | Conferir no mínimo 20 tarefas, distribuídas entre estados e fases existentes, contra backlog/diário de origem; conferir também manifestos e referências de conexões quando disponíveis |
| Métrica | Concordância de status efetivo, fase, dependências, referência da ferramenta/conexão e link de origem |
| Sucesso | 100% de concordância na amostra; 100% dos itens com fonte; falhas de leitura marcadas como desconhecidas |
| Falha | Qualquer divergência silenciosa, fonte ausente ou falso positivo de saúde |
| Evidência | Relatório de conferência com IDs e resultado, sem copiar notas privadas ou valores de segredos |

### H3 — Atualização compreensível
**Hipótese:** a indicação explícita de frescor evita que Samuel confunda uma fotografia antiga com estado atual.

| Campo | Definição |
|---|---|
| Risco | Valor/qualidade |
| Experimento | Comparar a hora de geração/verificação com alterações controladas nas fontes e confirmar a indicação no painel |
| Métrica | Presença e exatidão do timestamp; comportamento quando a fonte/verificador falha |
| Sucesso | Timestamp visível em todas as telas; atualização detectável após nova geração; falha nunca apresentada como dado atual |
| Falha | Informação sem timestamp ou atualização silenciosamente atrasada |
| Evidência | Registro de execução e comparação antes/depois |

### H4 — Prévia pública gratuita, estática e sintética (separada do painel interno)
**Hipótese:** uma prévia demonstrativa separada, estática e gratuita, com fixture sintética revisada e sem login, demonstra navegação e hierarquia visual sem expor nem servir de acesso ao painel interno.

| Campo | Definição |
|---|---|
| Risco | Viabilidade/segurança |
| Público | Visitante da prévia demonstrativa; não é usuário do painel interno |
| Experimento | Preparar artefato estático independente, em camada gratuita e sem login, usando exclusivamente fixture sintética revisada. Não conectar o artefato ao JSON privado, APIs internas, repositório privado ou painel autenticado |
| Métrica | Custo adicional; inspeção do artefato público; confirmação de separação técnica e de navegação demonstrativa |
| Sucesso | Custo adicional R$ 0; prévia pública sem login; zero dado interno, pessoal, segredo ou URL privada; nenhum caminho para o painel interno |
| Falha | Qualquer custo, exigência de cartão/upgrade, vazamento, dependência de dado real ou compartilhamento de fonte/artefato com o painel interno |
| Evidência | Build/artefato sintético verificável, inspeção de conteúdo e dependências, declaração dos limites do plano gratuito |
| Limite | H4 avalia somente a prévia demonstrativa independente. Não avalia nem libera login, acesso, deploy ou publicação do painel interno. A interface interna descrita em VTX-114 §§6–7 exige login obrigatório e permanece privada/protegida. |

## 6. Critérios de aceite do PRD e do experimento

### Aceite documental — VTX-086
- [x] Problema, usuário primário e resultado esperado definidos.
- [x] Escopo Must/Should/Could/Won't e limites de escrita definidos, incluindo ferramentas/conexões como módulo do MVP conforme VTX-114.
- [x] Hipóteses com risco, experimento, métrica, limiar e evidência definidos.
- [x] Decisões de Samuel registradas sem ampliar seu alcance.
- [x] Samuel aprovou explicitamente H1–H4, critérios e apetite em 14/12/2026 ([evidência no PR #1](https://github.com/SamAlencar/vtx-acompanhamento/pull/1#issuecomment-7714928735)).
- [ ] Revisão independente confirma coerência com VTX-114, fluxo MVP/PoC e dependências F11.

### Critérios para declarar o experimento bem-sucedido
- H1 e H2 aprovadas; H3 sem falha silenciosa.
- H4 só pode ser considerada após aprovação específica de qualquer publicação da prévia sintética; a aprovação do critério não é autorização de deploy/publicação.
- Nenhum dado real ou privado usado na prévia pública.
- Nenhum custo, conta paga, cartão, token novo ou serviço adicional criado.
- Resultado, limitações e recomendação registrados para decisão de Samuel.

A aprovação do PRD não equivale à aprovação de publicação, deploy, exposição de dados reais, autenticação do painel interno ou contratação de serviço. Essas ações continuam sujeitas aos portões específicos do backlog.

## 7. Decisões e restrições registradas por Samuel em 14/12/2026

| Tema | Decisão para este MVP | Limite |
|---|---|---|
| Hipóteses, critérios e apetite | H1–H4, limiares, custo adicional R$ 0 e timebox de cinco dias úteis aprovados | Aprovação registrada no comentário #7714928735; não autoriza deploy, publicação, produção ou dados reais |
| Preview demonstrativo | Pode ser avaliado como artefato estático sintético e gratuito | Sem plano pago, cartão, domínio pago ou custo recorrente; não confundir com painel interno |
| Login | Dispensado apenas para a prévia pública sintética e independente | Painel interno exige login obrigatório e permanece privado/protegido, conforme VTX-114 §§6–7 |
| MCP | Vazio | Nenhum servidor, ferramenta, configuração ou credencial MCP entra no MVP |
| Backup | Espelho privado | Espelho privado é cópia de contingência, não fonte da verdade. Não declarar backup operacional sem execução e restauração independentes comprovadas conforme VTX-251 |
| Visibilidade do vtx-core | Público por enquanto | Não é autorização para adicionar conteúdo sensível. Manter sanitização, revisão de exposição e não alterar visibilidade sem nova decisão |
| Base técnica | Reaproveitar a base técnica F13 quando aplicável | Reutilizar apenas capacidades efetivamente existentes e verificadas; não presumir concluídas tarefas F13 pendentes nem importar escopo BIM/IFC para F11 |

## 8. Dados, privacidade e segurança

- **Fonte da verdade:** SamAlencar/vtx-core; o repositório vtx-acompanhamento consome dados em modo somente leitura.
- O gerador usa allowlist explícita de campos para cada saída; não serializa objetos inteiros do backlog.
- Manifestos de conexões ficam no vtx-core. O manifesto contém somente referência de segredo (`segredo_ref`), nunca o valor; o gerador e a tela não devem resolver ou ler o segredo.
- Campos privados do backlog (por exemplo, notas, responsável, entregável e aprovação) não entram em artefato público.
- Não incluir nomes, e-mails, telefones, identificadores pessoais, conteúdo de conversas, segredos, tokens, URLs privadas ou dados de clientes.
- Prévia pública usa fixture sintética independente; revisão automatizada e manual do artefato é requisito antes de qualquer publicação autorizada.
- O repositório deste projeto permanece privado. A prévia pública, se autorizada em portão próprio, é superfície separada e contém apenas conteúdo sintético.
- A interface web interna exige login e controle de acesso. URL interna sem autenticação = bloqueio de release.
- Nenhuma escrita no vtx-core, GitHub ou serviço externo a partir da interface.

## 9. Base técnica e arquitetura proposta

- Seguir a stack de referência VTX-023 e a base técnica F13 somente onde houver componentes comprovadamente reutilizáveis.
- Arquitetura interna: fontes versionadas no vtx-core → geração de JSON privado → Markdown privado e, após os portões específicos, interface web interna autenticada.
- Manifestos de conexões ficam em `projects/<p>/conexoes.yaml` no vtx-core; contrato e validação na VTX-115; verificações somente leitura na VTX-116; resumo de conexões/alertas na VTX-117.
- Prévia pública, se houver autorização posterior, é artefato separado e independente: fixture sintética revisada → build estático sintético. Não reutiliza JSON privado, não consulta APIs internas e não compartilha fonte de dados com o painel interno.
- Não introduzir backend, banco de dados, autenticação nova para a prévia, MCP ou dependência paga.
- A prévia deve poder ser construída localmente e em CI; publicação externa é etapa separada e exige inspeção do artefato e aprovação aplicável.
- A plataforma não é fonte de estado: se a fonte estiver ausente ou divergente, mostrar desconhecido e linkar a origem.

## 10. Apetite e plano de validação aprovados

- **Timebox de validação:** cinco dias úteis de uso, após o primeiro incremento de leitura estar disponível.
- **Custo autorizado para este recorte:** R$ 0. Não há autorização para plano pago, cartão, compra de domínio ou serviço novo.
- **Escopo variável:** se a implementação não couber no timebox, cortar itens Should/Could; não ampliar prazo ou custo sem nova aprovação.
- **Ordem:** entregar os módulos Must conforme VTX-114, respeitando as dependências e portões de VTX-087, VTX-088, VTX-115, VTX-116 e VTX-117. Não marcar dependência como concluída por previsão ou por aprovação do PRD.
- **Saída:** relatório H1–H4 com evidências, falhas, custo observado (esperado R$ 0), débitos e recomendação continuar/pivotar/parar. Samuel decide a transição.

## 11. Dependências e sequência

- VTX-114 concluída: plano e premissa Cursor primeiro.
- VTX-087, VTX-088 e VTX-115: formatos de registro, aprovações e manifesto de conexões.
- VTX-089: geração do JSON privado sanitizado, após os pré-requisitos.
- VTX-116: verificador de conexões somente leitura, conforme manifesto e aprovações específicas para qualquer token novo.
- VTX-090 e VTX-117: painel/relatórios Markdown e apresentação de conexões/alertas, conforme dependências.
- VTX-095/VTX-096: ADR e interface web interna com login obrigatório; aprovação de hospedagem, acesso e eventual custo permanece em seus portões.
- VTX-091, VTX-092, VTX-118 e VTX-093: módulos web posteriores.
- VTX-094: uso real por uma semana e decisão final de Samuel.
- VTX-097: inclusão de projetos de clientes somente depois da decisão de continuar e sem dados pessoais.

As dependências do backlog permanecem válidas. Este PRD não as declara concluídas nem antecipa tarefas bloqueadas. A aprovação deste documento não libera VTX-087/088/115 nem substitui o aceite próprio de cada entrega.

## 12. Riscos e respostas

| Risco | Resposta |
|---|---|
| Resumo divergente da fonte | Conferência automatizada, link de origem e estado desconhecido em falha |
| Vazamento no preview público | Fixture sintética independente, allowlist, varredura e inspeção do artefato |
| Preview gratuito exigir upgrade/cartão | Não prosseguir; buscar alternativa gratuita ou pedir nova decisão |
| Escopo crescer para plataforma completa | Manter leitura somente; cortar Should/Could |
| Conexões omitidas do MVP por erro de classificação | Manter módulo no Must conforme VTX-114 e executar somente na sequência das tarefas/dependências próprias |
| F13 ser tratada como concluída por inferência | Reutilizar apenas itens verificados; dependências pendentes continuam pendentes |
| Espelho ser confundido com backup restaurável | Exigir teste independente de restauração conforme VTX-251 |
| Ausência de login na prévia ser interpretada como liberação do painel real | Artefatos, fontes e superfícies separados; painel interno exige login obrigatório |

## 13. Pendências operacionais (não reabrem a aprovação das hipóteses)

1. Qual camada gratuita será usada para a prévia sintética independente, após conferência de termos e limites, sem cartão ou upgrade? Nenhuma publicação está autorizada por esta escolha.
2. Qual repositório/destino privado será o espelho de contingência do vtx-core e quando será comprovada a restauração?
3. Quais componentes concretos da F13 serão reutilizados no F11, após verificação de existência e maturidade?
4. A interface interna permanece bloqueada para release até a autenticação obrigatória e os portões VTX-095/VTX-096 serem satisfeitos.

## 14. Referências

- vtx-core/knowledge/projetos-internos/plataforma-acompanhamento.md — módulos MVP, manifesto, arquitetura interna com login e sequência.
- vtx-core/knowledge/processos/fluxos/mvp-poc.md — etapas, cartões de hipótese e portões.
- vtx-core/knowledge/tecnologia/stack-de-referencia.md — stack e regra de custo zero.
- vtx-core/knowledge/operacao/backup-e-restauracao.md — limites do espelho e critérios de restauração.
- vtx-core/backlog/SCHEMA.md — classificação público/privado e fonte de verdade.
- vtx-core/backlog/projeto.yaml — dependências VTX-086 a VTX-097 e F13.

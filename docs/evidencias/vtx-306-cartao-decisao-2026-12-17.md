# VTX-306 — cartão de decisão por projeto (parcial nomeada)

Data: 2026-12-17  
Base do repositório `SamAlencar/vtx-acompanhamento`: `06e740ce0f66f203abe213e03a92ceb8bce7f46c`.

## Entrega técnica nesta rodada

- Prévia exploratória inserida no cartão do projeto.
- Um clique no link do item leva à issue/PR do GitHub, sem ação de escrita na plataforma.
- Só itens `aguardando` do mesmo projeto são exibidos.
- O bloco inteiro não é inserido quando o projeto não tem decisões pendentes.
- Fonte limitada à fixture `data/aprovacoes.synthetic.json`, validada pelo módulo existente da VTX-092.
- Aviso explícito de que o desenho final ainda não foi aprovado.

## Verificação automatizada

Os testes adicionados em `tests/cartao-decisao.test.mjs` cobrem isolamento por
projeto, estado pendente, ausência de bloco quando a fila está vazia ou sem
pendências, ordenação reutilizada e recusa de entrada inválida. O workflow
existente passa a executar sintaxe do módulo e o novo teste Node. Execução
autoritativa pendente do CI desta PR; o produtor não executou clone nem
declarou testes locais.

## Declaração de reuso e frequência

Leituras direcionadas nesta preparação: aceite VTX-306 no backlog mestre e
diário de 2026-12-17; contrato, fixture, lógica, renderizador, CSS, testes,
README e workflow existentes da VTX-092 e da tela de portfólio. Reuso direto
de `aprovacoes-logica.js` (validação, ordenação e regra de URL GitHub),
`data/aprovacoes.synthetic.json`, `web/app.js` (elementos via
`textContent`) e `tests/aprovacoes.test.mjs` (Node test runner). Nenhum
schema, fixture de decisão, validador ou dependência duplicado. Sem leitura
de fontes privadas operacionais ou dado real.

## Pendências nomeadas — não concluída

1. **Desenho final do cartão e do fluxo:** dono Samuel. A etapa 1 de triagem
   está respondida, mas falta a concepção final e sua aprovação explícita.
   Esta prévia não presume a aprovação nem fixa decisões de UX irreversíveis.
2. **Função de servidor e token dedicado:** VTX-305, dono da frente VTX-305.
   O cartão não chama nem simula a função; integração só após a entrega e
   revisão independente do contrato.
3. **Publicação protegida e Access:** VTX-096, dono Samuel. Nenhuma publicação
   ou alteração na Cloudflare foi realizada.
4. **Reconciliação do mestre/diário do vtx-core e ROADMAP:** pendente de
   sincronização após revisão independente e integração deste pacote. O
   ROADMAP não foi editado manualmente nem gerado fora do gerador oficial.

Sem A2, custo, publicação, segredo, dado real/pessoal ou mudança
administrativa. Produtor não revisa nem mescla o próprio PR.

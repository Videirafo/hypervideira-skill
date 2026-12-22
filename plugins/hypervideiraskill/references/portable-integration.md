# Contrato portátil de integração 3.6
O catálogo oficial é a distribuição neste repositório. Integre por referência à revisão aprovada; não crie cópias independentes por projeto. O seletor offline não chama ferramentas, rede ou modelos.

## Protocolo
1. O host recebe tarefa e classifica sensibilidade.
2. Executa o seletor local ou solicita uma habilidade explícita.
3. Valida versão, capacidade real e autorização; lê apenas os arquivos selecionados.
4. Executa ferramentas autorizadas separadamente e registra recibos.
5. Guarda decisões revisadas no armazenamento privado do projeto, sem sincronização pública de memória.

A saída JSON do seletor contém versão, decisão, sugestões, justificativa lexical e flags que explicitam ausência de execução. Adapters de agentes, MCP e bases de conhecimento podem consumir esse contrato; nenhuma conexão com serviços específicos está incluída ou homologada.

## Limites
Não inserir tokens, caminhos privados, dados de clientes ou configurações de proprietário no catálogo. A distribuição pública pode ser copiada; a autoria e licença devem acompanhar as cópias. Nenhum clone adicional é necessário para o fluxo de desenvolvimento no repositório oficial.

## Matriz de portabilidade 3.7
Execute `python tools/skill_selector.py --matrix` para listar perfis ou `python tools/skill_selector.py --skill knowledge-curation --agent codex` para uma sugestão com perfil. Os caminhos são sugestões de revisão, não configuração instalada. O comando não detecta automaticamente o host.

| Agente | Via candidata |
| --- | --- |
| ChatGPT | Plugin, seleção de skill |
| Codex | AGENTS.md revisado |
| Claude Code | CLAUDE.md revisado |
| GitHub Copilot | .github/copilot-instructions.md revisado |
| Cursor | .cursor/rules/hypervideira.mdc revisado |
| OpenCode | AGENTS.md revisado |
| Gemini CLI | GEMINI.md revisado |
| Hermes | referência manual ou adaptador autorizado |
| OpenClaw | referência manual ou adaptador autorizado |
| Pi | referência manual ou adaptador autorizado |

A matriz retorna REVIEW_ONLY, não runtime homologado. No toolkit, use o catálogo por agente e a evidência de auditoria correspondente à revisão. Em cada host, teste carregamento real, invocação, escopo, injeção, ausência de efeitos externos e resposta ao erro; não reutilize evidência de versões anteriores.

## Equipe funcional
Estratégia: product-strategy, research, offer-economics. Tecnologia: architecture, lean-engineering, security-privacy. Atendimento: customer-agent, knowledge-curation, lifecycle-messaging. Vendas: sales-crm, conversion-copy, lifecycle-messaging. Marketing: paid-media-audit, seo-geo, competitive-funnel. Criação: brand-content, multichannel-content, asset-rights-ledger. Análise: data-analytics, evidence-provenance. Operações: documentation-handoff, workflow-reliability, calendar-scheduling. Finanças, pessoas e compras: cobertura parcial; revisão especializada obrigatória. Não instale cópias; registre contexto por projeto em armazenamento privado aprovado.

## Equipe 3.8
22 fluxos originais com insumos, estágios, especialistas e critérios de aceitação em references/team-workflow.md. O toolkit fornece checkpoint local idempotente, fila e interseção de evidências para propostas de rota; o plugin não contém banco, credenciais ou executor remoto.

---
name: agent-evaluation
description: "Avalie agentes e ferramentas com fixtures, rubricas e regressões."
---
# agent-evaluation

## Procedimento
Defina tarefas representativas, negativos, orçamento e invariantes; registre versão, permissões e resultado observável. Separe avaliação offline de execução real, teste injeção e ações repetidas. Compare baseline e candidato.

## Entrega
Rubrica, casos, métricas e decisão por gate.

## Limites
Use somente fontes, ferramentas e ambientes autorizados. Não alegue execução, autorização ou evidências não verificadas. Sem mudanças externas ou de produção por padrão.

## Protocolo original 3.1 — execução e verificação
Caso negativo: Agente declara ação sem recibo. Critério: Falhar verificação de execução, mesmo com resposta plausível. Combine com agents-mcp + prompt-skill-engineering apenas quando necessário.

## Homologação 3.7
Separe quatro estados: candidato, prévia local validada, carregamento nativo verificado e execução real verificada. Vincule evidência à versão do pacote, revisão, host e habilidade. Uma mudança de conteúdo invalida evidência anterior. Teste rejeição de agente desconhecido, falta de permissão e perda de contexto; mantenha a rota bloqueada até a aprovação independente.

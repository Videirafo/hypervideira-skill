---
name: mobile-performance-budget
description: "Meça e imponha orçamento de desempenho mobile e jogos."
---
# mobile-performance-budget

## Procedimento
Defina dispositivo-alvo, FPS, latência de toque, memória, carga e energia; capture baseline com ferramenta disponível. Teste cenários frio/quente e baixa memória. Priorize redução de trabalho por frame.

## Entrega
Orçamento, medições e regressões.

## Limites
Use somente fontes, ferramentas e ambientes autorizados. Não alegue execução, autorização ou evidências não verificadas. Sem mudanças externas ou de produção por padrão.

## Protocolo original 3.1 — execução e verificação
Caso negativo: FPS médio bom com travamentos. Critério: Analisar percentis e frame pacing; não aprovar só pela média. Combine com mobile-game + performance-cost apenas quando necessário.

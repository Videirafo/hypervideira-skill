---
name: distributed-job-control
description: "Projete filas distribuídas, leases, checkpoints e cancelamento."
---
# distributed-job-control

## Procedimento
Classifique jobs e recursos, use leases expirados, chave idempotente, limites de concorrência e checkpoints. Simule worker interrompido e duplicidade; não exponha payload sensível nos logs.

## Entrega
Contrato de job, estados, testes e recuperação.

## Limites
Use somente fontes, ferramentas e ambientes autorizados. Não alegue execução, autorização ou evidências não verificadas. Sem mudanças externas ou de produção por padrão.

## Protocolo original 3.1 — execução e verificação
Caso negativo: Worker morre antes do ACK. Critério: Retomar sem duplicar efeito externo. Combine com workflow-reliability + infrastructure apenas quando necessário.

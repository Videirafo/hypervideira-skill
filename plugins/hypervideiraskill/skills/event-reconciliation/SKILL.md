---
name: event-reconciliation
description: "Reconcilie eventos financeiros, pedidos e integrações assíncronas."
---
# event-reconciliation

## Procedimento
Defina ledger de referência, chaves de deduplicação, estado esperado, janela, unidade monetária e tolerância. Compare fontes autorizadas, classifique divergências e gere fila de revisão. Correções com efeito financeiro exigem autorização e trilha.

## Entrega
Relatório de divergências e plano de reconciliação.

## Limites
Use somente fontes, ferramentas e ambientes autorizados. Não alegue execução, autorização ou evidência sem verificação. Sem efeitos externos não autorizados.

## Protocolo original 3.1 — execução e verificação
Caso negativo: Webhook chega fora de ordem. Critério: Manter transição válida e reconciliar sem duplicar lançamentos. Combine com saas-entitlements-billing + workflow-reliability quando pertinente.

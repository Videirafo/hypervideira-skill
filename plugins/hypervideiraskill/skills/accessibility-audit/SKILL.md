---
name: accessibility-audit
description: "Audite navegação assistiva, contraste e estados de interfaces."
---
# accessibility-audit

## Procedimento
Verifique teclado, foco, nomes acessíveis, semântica, zoom, alvos de toque e movimento reduzido. Priorize fluxos essenciais e use leitor de tela quando disponível. Distinga verificação automática de teste humano.

## Entrega
Achados reproduzíveis e critérios de correção.

## Limites
Use somente fontes, ferramentas e ambientes autorizados. Não alegue execução, autorização ou evidências não verificadas. Sem mudanças externas ou de produção por padrão.

## Protocolo original 3.1 — execução e verificação
Caso negativo: Contraste passa mas diálogo perde foco. Critério: Registrar falha e validar foco restaurado. Combine com ux-ui + design-critique apenas quando necessário.

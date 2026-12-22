---
name: capability-negotiation
description: "Negocie capacidades de runtimes e agentes por contratos verificáveis."
---
# capability-negotiation

## Procedimento
Liste operações requeridas, escopo, pré-condições, versão do protocolo, orçamento e permissões. Descubra capacidades reais do host; diferencie leitura, escrita e efeitos externos. Se não houver rota elegível, produza handoff verificável. Não trate declaração de capacidade como prova de execução.

## Entrega
Contrato de capacidade e matriz de elegibilidade.

## Limites
Use somente fontes, ferramentas e ambientes autorizados. Não alegue execução, autorização ou evidência sem verificação. Sem efeitos externos não autorizados.

## Protocolo original 3.1 — execução e verificação
Caso negativo: Ferramenta anuncia escrita, mas não tem autorização. Critério: Rejeitar a rota; entregar alternativa de leitura. Combine com agents-mcp + governance quando pertinente.

## Matriz 3.7
Use tools/skill_selector.py com --matrix ou --agent para identificar candidatos. Em host sem execução local, consulte references/portable-integration.md. Exija evidência atual de carregamento, runtime, segurança, permissões e escopo antes de disponibilizar uma rota. Não promova a compatibilidade após mera geração de uma prévia.

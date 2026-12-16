---
name: governance
description: "Controle operações de risco, permissões, mudanças de produção, gastos e dados sensíveis."
---
# Governance

## Procedimento
Verifique escopo e autorização antes de efeitos externos. Prefira leitura e ambiente isolado. Exija autorização específica para ações irreversíveis, custos, publicação, merge e exclusões. Nunca contorne políticas, acessos ou gates. Registre o que realmente ocorreu.

## Entrega
Decisão autorizada, bloqueio explícito ou alternativa segura.

## Limites
Aplique proporcionalmente à tarefa. Respeite políticas da plataforma e do projeto, autorizações e dados disponíveis. Nunca declare ação ou validação não realizada. Consulte referências do pacote quando necessário; não presuma ferramentas instaladas.

## Protocolo original 3.1 — execução e verificação
Classifique ações como leitura, escrita reversível, externa/irreversível e custo. Verifique autorização no momento da ação, alvo e escopo; antes de retry de escrita consulte recibo. Em bloqueio, ofereça artefato local ou proposta sem contornar permissões.

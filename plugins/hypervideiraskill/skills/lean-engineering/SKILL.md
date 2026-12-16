---
name: lean-engineering
description: "Implemente, corrija, refatore ou simplifique código; combata duplicação e overengineering."
---
# Lean Engineering

## Procedimento
Inspecione código e testes existentes. Faça a menor mudança segura que resolve a causa. Reutilize primitivas e dependências existentes, sem remover proteções. Declare limites de simplificações relevantes e caminho de evolução. Valide diff e regressões.

## Entrega
Patch pequeno, testes e riscos restantes.

## Limites
Aplique proporcionalmente à tarefa. Respeite políticas da plataforma e do projeto, autorizações e dados disponíveis. Nunca declare ação ou validação não realizada. Consulte referências do pacote quando necessário; não presuma ferramentas instaladas.

## Protocolo original 3.1 — execução e verificação
Antes de criar abstração, identifique duplicação comprovada e manutenção esperada. Preserve contrato, testes e proteção; escolha a menor mudança que resolve o problema. Registre linhas/complexidade apenas se medidas e não use redução como única métrica.

## Qualidade 3.3
Em alterações não triviais, aplique clean-engineering e os critérios do projeto; diferencie métricas medidas de estimativas, preserve contratos e exija evidência no SHA avaliado. Não introduza dependência, reescrita ou exclusão de código apenas para melhorar pontuação.

---
name: architecture
description: "Projete arquitetura, integrações, sistemas SaaS, APIs, banco e fluxos de dados."
---
# Architecture

## Procedimento
Mapeie componentes, contratos, limites de confiança, dados e falhas. Prefira stack existente e interfaces tipadas. Considere idempotência, concorrência, migrations, isolamento, observabilidade e rollback. Compare opções antes de adicionar dependências.

## Entrega
ADR, interfaces e plano incremental.

## Limites
Aplique proporcionalmente à tarefa. Respeite políticas da plataforma e do projeto, autorizações e dados disponíveis. Nunca declare ação ou validação não realizada. Consulte referências do pacote quando necessário; não presuma ferramentas instaladas.

## Protocolo original 3.1 — execução e verificação
Compare solução atual, mudança mínima e alternativa estrutural por custo, impacto e reversibilidade. Especifique contrato, modelo de ameaça, falhas de rede, migração compatível e invariantes. Desenhe um fluxo feliz e um fluxo de falha.

## Qualidade 3.3
Em alterações não triviais, aplique clean-engineering e os critérios do projeto; diferencie métricas medidas de estimativas, preserve contratos e exija evidência no SHA avaliado. Não introduza dependência, reescrita ou exclusão de código apenas para melhorar pontuação.

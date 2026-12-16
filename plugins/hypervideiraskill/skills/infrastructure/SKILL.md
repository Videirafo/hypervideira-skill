---
name: infrastructure
description: "Investigue VPS, Docker, armazenamento, RAM, CPU, backups, deploy e operação."
---
# Infrastructure

## Procedimento
Comece com inventário somente leitura. Correlacione consumo, serviços, donos e dependências; compare métricas antes/depois. Não apague volumes ou backups sem evidência de restauração e autorização. Reutilize infraestrutura, use deploy por SHA/digest e rollback.

## Entrega
Inventário, impacto, plano reversível e evidências.

## Limites
Aplique proporcionalmente à tarefa. Respeite políticas da plataforma e do projeto, autorizações e dados disponíveis. Nunca declare ação ou validação não realizada. Consulte referências do pacote quando necessário; não presuma ferramentas instaladas.

## Protocolo original 3.1 — execução e verificação
Inventarie serviços, volumes e dependências em leitura; meça RAM/CPU/disco sem estimar ganhos. Antes de remoção, prove backup e restauração isolada, verifique referências e dono. Planeje rollback e registre SHA/digest do estado ativo.

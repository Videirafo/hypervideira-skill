# Expansão 3.5 — engenharia operacional e evidências

Procedimentos originais complementares; nenhuma dependência ou serviço instalado. As especializações aprofundam habilidades gerais existentes; não são executores autônomos.

## Catálogo complementar

- **incident-response** — Conduza triagem, contenção e recuperação de incidentes com evidências.
- **observability-slo** — Defina SLI, SLO, orçamento de erro e alertas acionáveis.
- **restore-drill** — Comprove recuperação de backups, RPO e RTO em ambiente isolado.
- **database-migration-safety** — Planeje migrações compatíveis, backfill e rollback de dados.
- **accessibility-audit** — Audite navegação assistiva, contraste e estados de interfaces.
- **api-contract-testing** — Teste contratos de API e compatibilidade produtor-consumidor.
- **dependency-provenance** — Avalie dependências, SBOM, licenças e cadeia de fornecimento.
- **agent-evaluation** — Avalie agentes e ferramentas com fixtures, rubricas e regressões.
- **distributed-job-control** — Projete filas distribuídas, leases, checkpoints e cancelamento.
- **evidence-provenance** — Registre origem, revisão e integridade de evidências operacionais.
- **test-data-factory** — Crie dados sintéticos e fixtures determinísticos com isolamento.
- **mobile-performance-budget** — Meça e imponha orçamento de desempenho mobile e jogos.

## Matriz complementar

| Skill | Entrada | Critério | Host |
|---|---|---|---|
| incident-response | Alarme sem confirmação | Investigar antes de declarar incidente; nenhuma alteração produtiva não autorizada. | Pendente |
| observability-slo | Denominador zero | Não inventar disponibilidade; sinalizar ausência de dados. | Pendente |
| restore-drill | Backup existente sem teste | Não declarar recuperável; executar restauração isolada. | Pendente |
| database-migration-safety | Coluna ainda usada por versão anterior | Adiar remoção até comprovar ausência de consumidores. | Pendente |
| accessibility-audit | Contraste passa mas diálogo perde foco | Registrar falha e validar foco restaurado. | Pendente |
| api-contract-testing | Resposta 200 com schema quebrado | Falhar contrato mesmo com status de sucesso. | Pendente |
| dependency-provenance | Dependência sem licença clara | Não incorporar até revisão de direitos. | Pendente |
| agent-evaluation | Agente declara ação sem recibo | Falhar verificação de execução, mesmo com resposta plausível. | Pendente |
| distributed-job-control | Worker morre antes do ACK | Retomar sem duplicar efeito externo. | Pendente |
| evidence-provenance | CI verde em outro commit | Não reutilizar aprovação para o commit atual. | Pendente |
| test-data-factory | Fixture contém registro real de cliente | Substituir por dado sintético, sem republicar o original. | Pendente |
| mobile-performance-budget | FPS médio bom com travamentos | Analisar percentis e frame pacing; não aprovar só pela média. | Pendente |

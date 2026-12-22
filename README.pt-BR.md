# HyperVideiraSkill

Metodologia e ferramentas abertas, locais e portáteis para desenvolvimento de produtos, software e produção criativa com IA.

[English](README.md) · [Skill principal](SKILL.md) · [Segurança](SECURITY.md) · [Histórico](CHANGELOG.md)

## Evidence Loop

```mermaid
flowchart LR
  A[Orientar] --> B[Escolher]
  B --> C[Construir]
  C --> D[Comprovar]
  D --> E[Evoluir]
  E --> A
  D --> G{Evidência pronta?}
  G -->|Não| B
  G -->|Sim| H[Revisão humana]
```

| Skill mestre | 16 especialidades | 6 formatos de prévia | MIT |
| :---: | :---: | :---: | :---: |
| [SKILL.md](SKILL.md) | [Catálogo](docs/catalog.md) | [Clientes](docs/clients.md) | [Licença](LICENSE) |

**Pesquisar → validar → construir → comprovar → evoluir.** Cada melhoria deve ter valor demonstrável. Consulte [Capability Fitness](docs/fitness.md).

## Começar

Python 3.10 ou superior, sem dependências externas obrigatórias, chaves ou instalação administrativa.

```sh
git clone https://github.com/Videirafo/hypervideira-skill.git
cd hypervideira-skill
python hypervideira.py doctor
python -m unittest discover -s tests
```

No Linux, use python3 se necessário; no Windows, py -3. Abra a pasta no VS Code e solicite ao agente que leia AGENTS.md, SKILL.md e os módulos relevantes.

## Comandos

| Comando | Finalidade | Guia |
| --- | --- | --- |
| team | Planos de equipe, checkpoints privados e rotas por evidência | [Guia](docs/team-workflow.md) |
| skill-audit / agent-catalog | Auditoria por pacote e seleção por agente | [Guia](docs/catalog.md) |
| skill-bench | Preparar casos pareados do Tier 3 para um pacote auditado | [Guia](docs/catalog.md) |
| editing-contract | Mapa de cortes e visibilidade de legendas | [Guide](plugins/hypervideiraskill/references/editing-production.md) |
| agent-runtime | Fila local, recibos e aprendizado revisável | [Guide](docs/agent-runtime.md) |
| portfolio-gate | Triagem comercial e audiovisual | [Abrir](docs/portfolio-policy.md) |
| doctor / validate | Diagnóstico e validação | [Abrir](docs/consolidation.md) |
| route / context / adapter | Seleção de contexto e prévias por cliente | [Abrir](docs/harness.md) |
| plan / research | Planejamento e evidências de pesquisa | [Abrir](docs/research.md) |
| checkpoint / council | Checkpoints e revisão por especialidade | [Abrir](docs/council.md) |
| audit / guardian | Inventário, sinais de segurança e triagem por evidências | [Abrir](docs/guardian.md) |
| qa / release-check | Qualidade e prontidão para publicação | [Abrir](docs/release-readiness.md) |
| memory / learning | Conhecimento local e lições revisadas | [Abrir](docs/learning.md) |
| recovery | Validação de continuidade por projeto | [Abrir](docs/recovery.md) |
| factory / catalog | Propostas de skills e catálogo interno | [Abrir](docs/catalog.md) |
| performance | Medição de desempenho do contexto | [Abrir](docs/performance.md) |
| creative-validate | Validação offline do contrato audiovisual | [Abrir](docs/creative-validator.md) |
| learning-expansion | Planejamento criativo e modelos de evidência de segurança | [Abrir](docs/learning-expansion.md) |
| prompt | Composição contextual e revisão de prompts | [Abrir](docs/prompt-intelligence.md) |
| documentary-plan | Preparar blocos de quadros, amostras de revisão e legendas SRT para documentários |
| editorial-plan / editorial-review / editorial-queue / editorial-render / editorial-bridge / editorial-pilot / editorial-batch / editorial-editor / editorial-native / editorial-exchange / editorial-media-qa / editorial-publication | Planejamento editorial local, metricas e revisao por versao | [Abrir](skills/creative-motion/SKILL.md) |

Todos os comandos usam python hypervideira.py. Consulte [guia completo](docs/consolidation.md), [adaptadores](docs/clients.md), [qualidade](docs/quality-gates.md), [checkpoints](docs/checkpoints.md), [fábrica de skills](docs/factory.md), [memória local](docs/intelligence.md), [Auditor](docs/auditor.md) e [Orchestrator](docs/orchestrator.md). Os 16 módulos internos estão no [README principal](README.md).

## Segurança

A ferramenta não executa agentes autonomamente nem concede permissões. O banco local não é criptografado e deve ficar fora do Git. Os relatórios identificam sinais limitados, não certificam segurança. As evidências devem ser revisadas de forma independente. Não publique informações confidenciais ou credenciais.

O arquivo VERSION identifica a versão do código. A publicação oficial exige tag e release no GitHub após aprovação.

Licença MIT. Consulte [referências](REFERENCES.md).

## Uma única skill

Leia [SKILL.md](SKILL.md) como ponto de entrada autossuficiente. Os módulos internos são aprofundamentos opcionais. Consulte a [homologação integrada](docs/qualification.md) e o [guia da versão 3.0](docs/v3.md).

## Inteligência de prompts

Use `python hypervideira.py prompt compose --task "roteiro de video" --profile creative` para compor orientações contextuais, sem executar ferramentas. Veja docs/prompt-intelligence.md.

## Distribuição portátil do plugin

A distribuição completa 3.6.0 para ChatGPT/Codex está em [plugins/hypervideiraskill](plugins/hypervideiraskill/README.md). São 100 instruções modulares, separadas da versão e do roteador nativo da CLI.

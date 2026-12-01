# HyperVideiraSkill

Metodologia e ferramentas abertas, locais e portáteis para desenvolvimento de produtos, software e produção criativa com IA.

[English](README.md) · [Skill principal](SKILL.md) · [Segurança](SECURITY.md) · [Histórico](CHANGELOG.md)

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

| Comando | Finalidade |
| --- | --- |
| doctor / validate | Diagnóstico e validação |
| route / plan | Seleção de módulos e planejamento |
| audit | Inventário estrutural |
| guardian | Sinais de segurança |
| qa | Validação de relatórios de qualidade |
| memory | Registro local de conhecimento |
| release-check | Pré-requisitos de publicação |

Todos são executados por python hypervideira.py. Os 15 módulos e respectivos links estão no [README principal](README.md).

Consulte [guia de comandos](docs/consolidation.md), [controle de qualidade](docs/quality-gates.md), [Auditor](docs/auditor.md), [Guardian](docs/guardian.md), [Orchestrator](docs/orchestrator.md), [Intelligence](docs/intelligence.md) e [release](docs/release-readiness.md).

## Segurança

A ferramenta não executa agentes autonomamente nem concede permissões. O banco local não é criptografado e deve ficar fora do Git. Os relatórios identificam sinais limitados, não certificam segurança. As evidências devem ser revisadas de forma independente. Não publique informações confidenciais ou credenciais.

O arquivo VERSION identifica a versão do código. A publicação oficial exige tag e release no GitHub após aprovação.

Licença MIT. Consulte [referências](REFERENCES.md).

## Contexto adaptativo
Selecione instruções com limite de caracteres usando python hypervideira.py context --task "jogo mobile" --summary. Consulte [guia](docs/harness.md).

Gere prévias de instruções específicas por cliente com `python hypervideira.py adapter --list`. Consulte [compatibilidade](docs/clients.md). Nenhuma instalação automática é realizada.

Valide os checkpoints de cada etapa com o comando checkpoint. Consulte [guia](docs/checkpoints.md).
Pesquisa antes da implementação: consulte [Research First](docs/research.md).
Aprendizado local revisado: consulte [guia](docs/learning.md). Sem treinamento ou publicação automática.
Gere propostas de especialidades revisáveis com o comando factory: [Skill Factory](docs/factory.md).
Use o [SKILL.md](SKILL.md) mestre como uma única habilidade. Para continuidade explícita, consulte [Context Recovery](docs/recovery.md).
Revise evidências por especialidade com o [Evidence Council](docs/council.md).
Meça a montagem de contexto local com o [Performance Engine](docs/performance.md).
Encontre especialidades internas pelo [Capability Catalog](docs/catalog.md).
Consulte [homologacao integrada](docs/qualification.md) para cobertura de regressao entre comandos e limites.

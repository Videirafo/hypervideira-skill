---
name: cli-agent
description: "Transforme ferramentas de software em fluxos CLI auditáveis para agentes."
---
# cli-agent

## Procedimento
Descubra operações suportadas e formatos de entrada/saída; prefira comandos existentes; defina argumentos tipados, help, JSON, exit codes, dry-run, timeouts e idempotência; separe leitura e escrita; evite shell arbitrário.

## Entrega e gate
Teste com fixtures, erros e limites; instalação de terceiros somente após licença, revisão e consentimento; não contorne sandbox.

## Ferramentas e limites
Descubra ferramentas reais e permissões antes de executar. Referência não significa instalação. Não instale dependências, envie dados ou publique sem autorização pertinente; verifique licença, versão, requisitos e custos. Caso falte ferramenta ou dado, entregue a parte possível e sinalize o bloqueio.

## Referências
- https://github.com/HKUDS/CLI-Anything

## Protocolo original 3.1 — execução e verificação
Contrato de comando: argumentos permitidos, JSON de entrada e saída, stderr redigido e códigos 0/erro. Use subprocess sem shell quando permitido, limite tempo e saída; teste injeção, caminhos fora do escopo e reexecução de escrita.

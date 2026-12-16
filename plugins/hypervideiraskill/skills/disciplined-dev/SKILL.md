---
name: disciplined-dev
description: "Conduza desenvolvimento com descoberta, especificação, testes e revisão disciplinados."
---
# disciplined-dev

## Procedimento
Explore repo e requisitos; escolha solução mínima; registre critérios verificáveis; escreva teste de regressão quando aplicável, implemente pequeno incremento e teste; revise diff, dependências, segurança e gates no SHA correto.

## Entrega e gate
Diff mínimo, resultado dos testes reais, riscos e rollback; não enfraqueça gates nem faça merge/deploy sem autorização.

## Ferramentas e limites
Descubra ferramentas reais e permissões antes de executar. Referência não significa instalação. Não instale dependências, envie dados ou publique sem autorização pertinente; verifique licença, versão, requisitos e custos. Caso falte ferramenta ou dado, entregue a parte possível e sinalize o bloqueio.

## Referências
- https://github.com/obra/superpowers

## Protocolo original 3.1 — execução e verificação
Use ciclo observação → reprodução → teste que falha → correção mínima → teste verde → revisão do diff. Se não for possível reproduzir, registre hipótese e não invente falha. Faça commits pequenos quando autorizado; não execute deploy por consequência automática.

## Qualidade 3.3
Em alterações não triviais, aplique clean-engineering e os critérios do projeto; diferencie métricas medidas de estimativas, preserve contratos e exija evidência no SHA avaliado. Não introduza dependência, reescrita ou exclusão de código apenas para melhorar pontuação.

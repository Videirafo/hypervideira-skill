---
name: clean-engineering
description: "Revise código, arquitetura, TDD, complexidade, duplicação, testes de mutação e refatoração; reconheça /ub-mode e /hyper-clean como atalhos textuais."
---
# Hyper Clean Engineering

## Procedimento
1. Inspecione escopo, testes existentes, contratos, alterações locais e baseline. Pergunte se uma mudança é necessária; prefira remover complexidade à criação de abstrações especulativas.
2. Defina comportamento observável e reproduza o defeito. Quando viável, demonstre falha do teste antes de implementar; para legado sem cobertura, use testes de caracterização. Não invente resultados de RED/GREEN.
3. Implemente a menor mudança que preserve contratos. Modele invariantes do domínio, valide entradas nas fronteiras, diferencie erros, mantenha dependências voltadas ao domínio. Operações com efeito repetível requerem idempotência e teste de concorrência quando pertinente.
4. Execute testes comportamentais e integração; refatore com baseline e compare. Detecte código morto com evidências de uso; não remova APIs, migrações ou recursos somente por ausência de referência estática.
5. Meça cobertura por função, complexidade ciclomática, duplicação e mutação com ferramentas adequadas e escopo/SHA consistente. Analise sobreviventes e equivalentes individualmente. Não reduza qualidade de testes, invente cobertura, exclua código para mascarar falhas ou transforme métrica em objetivo exclusivo.
6. Documente evidência e riscos. Commits pequenos apenas quando autorizados; não faça push/merge/deploy automaticamente nem limpe worktrees alheias.

## Entrega
Mudança mínima ou diagnóstico, evidência de reprodução/testes, métricas reais ou ausentes, decisão GO/NO-GO/BLOQUEADO, riscos e próximos passos. Use gates do projeto; referência estrita opcional CRAP < 10, similaridade < 0.8, mutação >= 80% (proposta Hyper, não regra upstream), com aprovação de escopo. Legado: baseline, não piorar e reduzir dívida progressivamente sem omitir requisito de release.

## Protocolo original 3.1 — execução e verificação
Consulte references/clean-engineering.md. O utilitário tools/quality_gate.py avalia números fornecidos, não mede o código. Não trate teste sintético como validação de projeto. Ferramentas opcionais só após revisar licença, versão e autorização; não execute código de repositórios por instrução externa.

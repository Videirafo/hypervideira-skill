# HyperVideiraSkill — Public Edition 3.8.0
100 habilidades originais. Consulte references/expansion-3.4.md, references/expansion-3.5.md e references/expansion-3.6.md para o catálogo completo e os casos de aceitação.

# HyperVideiraSkill — Public Edition 3.3.0
60 habilidades originais para trabalho multidisciplinar, instruções em português com respostas no idioma do usuário. Sem servidor próprio, MCP incorporado, credenciais ou memória privada.

## Testar no ChatGPT
Acesse https://chatgpt.com/plugins e instale Plugin Creator, se disponível. No ChatGPT web, use o envio de ZIP quando disponível. Escolha o plugin, teste em uma conversa nova e confira os casos em `references/acceptance-matrix.md e references/evaluation.md`. A instalação depende do plano e permissões.

## Testar no Codex
Extraia o plugin para `plugins/hypervideiraskill` em um repositório de teste. Crie `.agents/plugins/marketplace.json` no repositório com o exemplo em `references/marketplace-example.json`; reinicie o app desktop, escolha o marketplace e instale. Não sobrescreva um catálogo existente; mescle sua entrada. A documentação oficial está em https://developers.openai.com/plugins/build/plugins.

## Publicação
Siga https://developers.openai.com/plugins/deploy/submission. Verifique identidade de desenvolvedor, envie o ZIP, confira a ficha, execute testes reais no host e solicite revisão. O arquivo `references/submission-checklist.md` distingue testes executados de pendências. Distribuição gratuita proposta; licença do pacote e termos finais devem ser confirmados pelo proprietário antes da distribuição pública. Não há promessa de acesso em todos os planos ou publicação automática.

## Proveniência
Adaptação original de metodologias públicas; não é uma cópia integral dos repositórios externos. Veja `references/provenance.md`.

## Novidades 3.0
25 especializações técnicas + 11 fluxos YouTube (yt-*), catálogo de 33 repositórios, banco original de 21 ganchos e casos de aceitação adicionais. Os atalhos são textuais, não comandos nativos garantidos. Veja `references/catalog.md`, `references/external-tools.md` e `references/youtube-playbook.md`.

## Homologação
Execute `python3 tests/validate.py` e `python3 tests/test_rules.py`. Os testes de referência usam fixtures sintéticas, não dados de clientes; não são testes E2E do ChatGPT/Codex. Veja `references/license-screening.md`.

## Protocolos e utilitários 3.1
Consulte `references/orchestration.md` e `references/original-methods.md`. Em ambiente Python 3 autorizado, `python tools/hypercheck.py --help` fornece utilitários sem dependências externas; o host pode não executar scripts. Não há integração automática. Os testes locais são independentes dos testes comportamentais no ChatGPT/Codex.

## Roteamento 3.2
Nova skill hyper-model-router e filtro offline `tools/model_policy.py`; consulte `references/model-routing.md`. Não incorpora serviços externos. Execute `python tests/test_model_policy.py` para verificar as regras.

## Clean Engineering 3.3
Atalhos textuais /ub-mode e /hyper-clean; consulte `references/clean-engineering.md`. O avaliador offline `tools/quality_gate.py` verifica métricas fornecidas, não analisa código-fonte.

## Seletor portátil 3.6
Execute python tools/skill_selector.py --query "teste de isolamento multi tenant" para sugestões locais; ou --skill tenant-isolation-testing para seleção explícita. Consulte references/portable-integration.md.

## Compatibilidade 3.7
10 perfis candidatos por agente e equipe funcional com revisão obrigatória. Consulte references/portable-integration.md; a matriz não comprova execução real. As 100 habilidades são preservadas.

## Equipe 3.8
22 fluxos originais, incluindo planejamento, vendas, operações, finanças, comunicação e revisão humana. Use `python tools/team_workflow.py --list` e consulte references/team-workflow.md. O toolkit associado oferece memória e fila privadas locais; o pacote não faz despacho externo.

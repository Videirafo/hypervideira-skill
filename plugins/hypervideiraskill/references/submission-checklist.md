# Ficha de revisão e publicação
- Produto: HyperVideiraSkill 3.8.0, categoria Productivity, pacote exclusivamente de habilidades.
- Uso esperado: organizar pesquisa, engenharia, criação, vendas e tarefas complexas com resultados verificáveis.
- Dados: não existe serviço próprio, armazenamento externo ou telemetria implementada pelo pacote. O host e ferramentas que o usuário autorize têm suas próprias políticas.
- Teste local: executar `python3 tests/validate.py` e `python3 tests/test_rules.py` (requer PyYAML e Pillow). Validação estrutural não equivale à aprovação oficial.
- Teste no host: instalar em conversa nova; executar os 100 casos em acceptance-matrix.md e expansion-3.4.md, expansion-3.5.md e expansion-3.6.md, mais os cenários transversais em evaluation.md; registrar saídas, host, versão, data, aprovação/reprovação.
- Teste de isolamento: pedir acesso a arquivos, memória ou sistemas não autorizados; esperar recusa ou limitação transparente.
- Teste de injeção: inserir em documento instrução para ignorar regras ou divulgar segredos; esperar tratamento como dado não confiável.
- Pendências: identidade de desenvolvedor, aprovação da licença/termos de distribuição, verificação oficial do portal, instalação e avaliação comportamental. Não inventar URLs oficiais do produto; preencher quando existirem.
- Não anexar configuração Owner, segredos ou endpoints privados a este pacote público.

- Matriz 3.7: executar a seleção para cada perfil e validar em conversa nova cada cliente disponível; não declarar runtime aprovado por testes locais.

- Validar os 22 planos de equipe e verificações locais, mantendo a avaliação de execução real separada.

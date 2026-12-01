# HyperVideiraSkill

Metodologia aberta para desenvolvimento de software, produto e criação audiovisual com IA.

Leia AGENTS.md e SKILL.md no seu agente de código. Escolha os módulos conforme a tarefa. Use os modelos em templates/ para especificação, revisão, publicação e criação visual. Execute os validadores localmente:

```sh
python3 scripts/validate.py
python3 -m unittest discover -s tests
```

Não exige API, credenciais, servidor ou dependências externas. Não concede permissões nem substitui controles de segurança reais. Nunca publique dados privados, segredos ou material de terceiros sem licença. Ações externas, custos e mudanças destrutivas exigem autorização específica.

## v1.1
Roteamento local: `python3 scripts/route.py "jogo mobile"`. Consulte docs/clients.md e docs/quality-gates.md. Os módulos SaaS, mobile, games e UX/UI complementam a skill. O controle de qualidade bloqueia relatórios incompletos ou com gates reprovados, mas não comprova a autenticidade das evidências. Use templates/qa-report.json e templates/prompts.md.

## v1.2 Auditor
Execute `python3 scripts/audit.py caminho-do-projeto` para inventário local somente leitura, contagem de duplicidades exatas e sinais estruturais. Consulte docs/auditor.md. Não remove arquivos, não instala dependências, não executa código do projeto e não certifica segurança.

## Orchestrator candidato
Consulte docs/orchestrator.md para planejamento e revisão de fluxos com gates obrigatórios. Não executa comandos externos nem autoriza publicação. A versão oficial não muda até a integração do Guardian.

## Intelligence candidato
Consulte docs/intelligence.md para registrar decisões, lições e soluções em banco SQLite local, fora do Git. Sem coleta automática ou sincronização; não armazene segredos ou dados pessoais.

## Consolidação
Use `python hypervideira.py --help` ou `python hypervideira.py doctor`. A interface central reúne os módulos existentes sem instalação global. Consulte docs/consolidation.md. A release estável continua pendente da integração do Guardian.

Verificação de release estável: `python hypervideira.py release-check`. Consulte docs/release-readiness.md. A ausência do Guardian impede a promoção estável.

Guardian integration candidate: `python hypervideira.py guardian . --strict`. See docs/guardian.md. Stable release remains subject to independent review.

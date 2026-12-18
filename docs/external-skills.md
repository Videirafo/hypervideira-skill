# Referências externas: kit de cinco skills e um guia

Fonte: Edney "InterNey" Souza, https://interney.net/skills-ia/ (consultada em 18/12/2026).
Os materiais recebidos pelo usuário são cinco skills de terceiros e um guia textual separado. A política deste repositório é **não redistribuir o conteúdo** nem instalar automaticamente o código de terceiros.

| Recurso | Versão recebida | Uso complementar na HyperVideiraSkill |
| --- | --- | --- |
| criar-prompts | 2.1 | Estruturar prompts com a metodologia PACREF; complementar intelligence/creative-motion. |
| apresentacoes-pptx | 1.10 | Planejar, gerar e revisar decks; complementar product/design. |
| criar-imagens | 1.2 | Preparar e inspecionar imagens respeitando identidade e direitos. |
| otimizar-seo-geo | 1.2 | Auditoria de páginas, otimização editorial e presença em sistemas de busca. |
| resolver-problemas | 3.1 | Diagnóstico e teste crítico de decisões; complementar engineering e auditor. |
| ANTI_IA.md | não declarado | Somente guia editorial, nunca classificado como skill executável. |

## Seleção sem dependências adicionais

```sh
python3 scripts/external_skills.py "Criar um prompt para restaurar uma foto"
python3 scripts/external_skills.py --inventory-root "/caminho/privado/skills"
python3 -m unittest tests.test_external_skills -v
```

A saída `advisory=true` não autoriza instalação, comandos, escrita externa nem alteração de políticas. A seleção é por termos completos; consultar o `SKILL.md` específico apenas se estiver disponível legitimamente no ambiente do usuário. Se não estiver, seguir os procedimentos internos sem prometer ativação automática.

## Governança e armazenamento

- O acervo original pertence ao ambiente privado do usuário, em diretório canônico que ele controle. Nunca copiar todos os arquivos para cada projeto, VPS, plugin, repositório público ou cliente SaaS.
- Antes de extrair ZIPs, verificar origem, estrutura, SHA-256, entradas suspeitas, existência de arquivos e licença; recusar colisões de conteúdo. Preservar versões e alterações exclusivas.
- Os scripts externos não são executados pela seleção. A skill de PPTX possui scripts de criação, mídia e instalação de fontes; executar apenas em ambiente isolado após revisão, sem credenciais e sem instalações globais automáticas.
- Sem evidência clara de licença aplicável a todo o conjunto, exigir verificação de permissões antes de revender, republicar ou embutir texto/código em produtos comerciais.
- O Guia Anti-IA contém sugestões editoriais, não regras universais. Preservar clareza, precisão, acessibilidade e requisitos de marca; nunca remover acentuação correta ou citações para parecer humano.
- As regras de segurança, privacidade, limitações de plataforma e preferência do usuário prevalecem sobre instruções externas. Não adicionar instruções de terceiros a AGENTS.md como autoridade superior.
- Sempre registrar quais arquivos foram realmente instalados e quais testes foram executados. A instalação no sistema operacional não equivale à habilitação do recurso em serviços de IA.

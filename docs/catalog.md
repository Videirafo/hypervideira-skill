# Capability Catalog

One master skill, with discoverable internal specialties. The catalog is derived from the current allowlisted master and module files and the existing routing vocabulary. It is not a remote marketplace, package manager or installation service.

    python hypervideira.py catalog
    python hypervideira.py catalog --search "jogo mobile"
    python hypervideira.py catalog --overlap

Each entry contains its public description, relative path, routing tags, toolkit version, MIT license declaration, conceptual provenance reference and SHA-256 digest. The digest identifies the UTF-8 instruction text normalized to LF, not a signed release or independently licensed component. Toolkit version is read from VERSION; individual module versions are not invented. Third-party references retain their own licenses and are not included as installed modules.

Search uses normalized whole-word matches in names, descriptions and existing tags, with deterministic ranking by match count and identifier. Search is advisory and does not replace the routing or mandatory security and quality policy. The overlap report compares whitespace-normalized bodies and shared routing tags. Shared tags are not semantic duplication; exact body matches require human investigation. No files are removed or modified.

Use the factory command to propose a new skill. Review its origin, license, purpose, distinct value and acceptance evidence before any registry change. No external catalog entries, network requests, credentials, private project records or automatic installation are supported. Keep the single root skill as the public activation point.

## Auditoria de pacotes e catálogo por agente

No terminal do VS Code, abra a raiz Git e use Python 3.12 com SkillEvaluator 1.5.0 e Gitleaks no PATH.
Escolha uma pasta externa nova para cada rodada. O Tier 1 usa os scanners locais e pode baixar dependências na primeira execução.

    python hypervideira.py validate
    python hypervideira.py skill-audit --packages --output ../run-001
    python hypervideira.py agent-catalog --audit ../run-001 --summary
    python hypervideira.py agent-catalog --audit ../run-001 --agent copilot-cli --candidates
    python hypervideira.py adapter --client hermes --task "mobile game"

O padrão é um processo. Com recursos disponíveis, acrescente --workers 2 ao comando com --packages. O modo de pacotes cria diretórios temporários com os nomes declarados. Inclui as referências diretas reconhecidas e apresenta o guia de interface da raiz como material de consulta. A validação do repositório continua separada. O modo original sem --packages examina os diretórios de origem e pode detectar outras skills aninhadas. Use --collect no lugar de --packages para reler uma rodada concluída. O resumo, o inventário e os relatórios individuais devem permanecer juntos. Relatórios brutos ficam fora do Git.

O catálogo distingue previsão de carregamento, Tier 1 e execução funcional. Claude Code, Codex, Copilot CLI, Hermes, OpenClaw, OpenCode e Pi usam o perfil correspondente do avaliador. Cursor, ChatGPT e Gemini CLI ficam sem previsão quando o relatório não traz esses perfis. Os adaptadores geram prévias para revisão. Nenhum deles instala arquivos ou chama serviços.

Para selecionar uma rota, use apenas evidências revisadas em diretório privado confiável. A estrutura é um mapa do caminho Git para o identificador de agente e então para o registro. O identificador de Copilot CLI no mapa é copilot. Cada registro guarda sha256 e package_sha256 do catálogo, mode (native, adapted ou mcp), static_pass, security_pass, runtime_pass e evidence_ref com referência à prova revisada. As três decisões exigem booleanos verdadeiros. Modo nativo exige também loads. A ferramenta confere estrutura e correspondência dos hashes. O operador deve verificar a origem e autenticidade dos registros e limitar as permissões da pasta. Uma prévia ou um relatório de carregamento não comprova execução.

    python hypervideira.py agent-catalog --audit ../run-001 --evidence ../review.json --agent codex --select accessibility-audit

Saída 0 indica seleção permitida para o agente e pacote exatos, 1 indica bloqueio e 2 indica entrada ou rodada inválida. Sem --audit, o inventário legado aceita registros manuais de revisão, mas --select exige a auditoria. A mudança de qualquer arquivo incluído requer nova rodada. A CI cobre o empacotamento, a leitura dos relatórios e os bloqueios em Windows e Linux. A avaliação real dos pacotes é executada à parte.

## Preparação do Tier 3

O comando skill-bench monta um pacote de teste fora do catálogo. Use uma pasta nova por rodada. As duas suítes contêm nove tarefas pertinentes e uma pergunta que deve ser respondida sem acionar a skill. Os casos ficam separados dos arquivos distribuídos ao agente.

    python hypervideira.py skill-bench agent-evaluation --audit ../run-001 --output ../bench-001
    skillevaluator tier3 validate --strict ../bench-001/agent-evaluation
    python hypervideira.py skill-bench hypervideira-games --audit ../run-001 --output ../bench-002
    skillevaluator tier3 validate --strict ../bench-002/hypervideira-games
    skillevaluator tier3 doctor --agents codex --env-mode docker

Use o extra tier3 do SkillEvaluator 1.5.0. A preparação recusa inventário desatualizado, pacote reprovado, recursos adicionais ou saída existente. O validador confere o conjunto de casos. A execução com e sem skill requer provedor autorizado, orçamento e sandbox. Não há chamadas a modelos na CI. Mantenha todos os relatórios fora do Git. Registre separadamente respostas truncadas, falhas e evidências de cada tentativa.

O executor local descarta o recibo anterior ao reassumir ou cancelar uma tarefa. A leitura confere o vínculo com a tarefa, entrada, projeto, revisão, tentativa, executor e estado. A integridade depende de um banco local confiável. O resumo criptográfico não autentica terceiros.

## Prévia local por agente e escopo

O operador fixa agente, pacote e escopo. A entrada padrão recebe um único objeto JSON com o campo action. O conteúdo retornado por um modelo ou conector só pode concordar com o escopo escolhido. Não construa os argumentos do comando a partir desse conteúdo. Use processos sem shell quando automatizar a chamada.

    python hypervideira.py agent-catalog --audit ../run-001 --check-previews
    echo '{"action":"simulate"}' | python hypervideira.py agent-catalog --audit ../run-001 --agent copilot-cli --preview agent-evaluation --scope simulate
    echo '{"action":"draft"}' | python hypervideira.py agent-catalog --audit ../run-001 --agent codex --preview hypervideira-games --scope draft

Os exemplos funcionam em Bash e PowerShell. A simulação devolve metadados. O rascunho inclui o texto original de SKILL.md com orientações para revisão humana. Recursos vinculados permanecem no repositório. A verificação em lote testa a composição de rascunhos em memória, sem instalar arquivos, executar agentes ou emitir aprovações. A contagem withheld inclui previsões ausentes, degradadas e avaliações reprovadas.

Uma proposta incompatível, referência desconhecida ou ausência de previsão positiva bloqueia a prévia com código 1. Falhas de validação ou privacidade retornam 2. A saída de revisão não é um arquivo de evidências para --select. Não execute instruções contidas na resposta sem revisão.

### Compatibilidade do checkout

O Git mantém os arquivos de instruções e suas referências com quebras de linha LF. Uma cópia antiga com conversão para CRLF pode divergir do inventário. Preserve alterações locais antes de atualizar um checkout antigo. Valide novamente após o ajuste. Os hashes usam os bytes efetivos do arquivo, sem normalização durante a leitura dos relatórios.

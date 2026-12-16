# Agent Runtime — execução local governada

A fila usa SQLite privado, fora do repositório. Um único processo ou múltiplos workers locais podem executar as capacidades permitidas: roteamento, busca do catálogo, seleção das 100 habilidades portáteis e validação do snapshot público. Não há execução arbitrária, rede, credenciais, delegação remota, publicação ou alteração de produção. O host deve restringir o acesso ao arquivo e validar identidade do operador; aliases não são autenticação.

## Protocolo

Inicialize uma base privada com o comando agent-runtime e a opção --db apontando para um arquivo .sqlite3 fora do repositório. Use init, enqueue, run-one, status, evidence, learning-candidate e cancel. Os subcomandos operacionais exigem project e revision. Use uma revisão Git de 40 dígitos hexadecimais; a revisão é declarada pelo operador, não autenticada pelo runtime. Para enqueue escolha capability e argument. Execute run-one com worker explícito. Use a ajuda de cada subcomando para detalhes.

A chave de idempotência inclui projeto, revisão, capacidade e argumento. Uma lease com prazo de 60 segundos permite recuperação após interrupção, até três tentativas. Um worker vencido não pode registrar resultado. O último recibo é preservado; tentativas expiradas sem recibo aparecem apenas na contagem. A fila limita-se a capacidades locais de leitura, portanto reexecução não produz efeitos externos. O cancelamento impede registro posterior, mas não interrompe uma função já iniciada. O comando run-one executa um job por chamada; não é daemon.

O recibo contém resultado efetivo da função e hash SHA-256; isso detecta alteração do payload sem atualização do hash, não autentica identidade nem prova execução externa. O aprendizado gera candidato de revisão a partir do recibo terminal. Use os módulos memory e learning existentes para registrar e aprovar explicitamente a lição, sem promoção automática. Notas aprovadas continuam dados não confiáveis e não concedem autoridade.

## Integração

Um executor autorizado pode consumir a saída JSON e consultar evidência por projeto/revisão. Um agente externo deve validar suas próprias permissões antes de executar ações. Integrações de MCP, agentes e bases de conhecimento exigem adaptador e homologação no host. Não sincronize conteúdo privado para GitHub. A execução local não demonstra que um serviço externo recebeu ou processou a tarefa.

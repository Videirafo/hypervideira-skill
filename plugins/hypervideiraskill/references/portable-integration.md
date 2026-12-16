# Contrato portátil de integração 3.6
O catálogo oficial é a distribuição neste repositório. Integre por referência à revisão aprovada; não crie cópias independentes por projeto. O seletor offline não chama ferramentas, rede ou modelos.

## Protocolo
1. O host recebe tarefa e classifica sensibilidade.
2. Executa o seletor local ou solicita uma habilidade explícita.
3. Valida versão, capacidade real e autorização; lê apenas os arquivos selecionados.
4. Executa ferramentas autorizadas separadamente e registra recibos.
5. Guarda decisões revisadas no armazenamento privado do projeto, sem sincronização pública de memória.

A saída JSON do seletor contém versão, decisão, sugestões, justificativa lexical e flags que explicitam ausência de execução. Adapters de agentes, MCP e bases de conhecimento podem consumir esse contrato; nenhuma conexão com serviços específicos está incluída ou homologada.

## Limites
Não inserir tokens, caminhos privados, dados de clientes ou configurações de proprietário no catálogo. A distribuição pública pode ser copiada; a autoria e licença devem acompanhar as cópias. Nenhum clone adicional é necessário para o fluxo de desenvolvimento no repositório oficial.

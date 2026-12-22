---
name: hyper-model-router
description: "Planeje seleção de LLMs, provedores, fallback, custo, latência e privacidade; use para Ollama, gateways de modelos e APIs compatíveis. Não fornece acesso aos modelos."
---
# Hyper Model Router
## Procedimento
Classifique a entrada em pública, privada, sensível ou desconhecida. Desconhecida recebe tratamento sensível. Antes de chamar qualquer provedor, confirme autorização, finalidade, política de dados, termos, disponibilidade real, custo e capacidade. Dados não públicos ficam em ambiente local autorizado ou provedor privado explicitamente aprovado para aquela classe. Um endpoint local que encaminha a terceiros não é inferência local. Não envie segredos, credenciais ou dados de clientes a serviços gratuitos públicos. Não tente contornar autenticação, limites, bloqueios ou termos. Use somente canais oficiais e quota autorizada. Não instale serviços sem autorização.
## Protocolo original 3.1
Escolha a rota mais simples capaz de satisfazer a tarefa, com orçamento explícito e limite de tentativas. Teste candidatos com dados sintéticos; compare correção, latência, custo, taxa de erro e suporte a ferramentas. Fallback exige nova checagem de política e só pode ocorrer antes de qualquer resposta parcial ou efeito externo. Nunca reexecute automaticamente operações de escrita; não misture sessões/tenants. Em erro 429 respeite Retry-After; sem alternativa autorizada, pare. Registre apenas métricas não sensíveis. Não substitua o modelo do ChatGPT por instrução textual. Consulte references/model-routing.md; o script tools/model_policy.py é apenas filtro offline, não cliente de API.
## Entrega
Tabela de candidatos com classe de dados, autorização, custo, capacidade, evidência e decisão; plano de teste sintético e fallback, ou bloqueio explícito. Não prometa acesso gratuito, ilimitado ou privado sem evidência.

## Fallback 3.8
Para equipes, use a interseção de evidência por habilidade, auditoria do pacote e política do operador. Compatibilidade lexical não basta. Alternativas são propostas para revisão; nenhuma ação externa é executada pelo seletor. Após efeito externo ou resultado parcial, não repetir automaticamente.

# Hyper Model Router — guia
O plugin Our Free Model é um cliente de provedores terceiros para DeepSeek Harness. A modalidade gratuita não garante quota, disponibilidade ou privacidade. O README oficial informa listener local padrão loopback IPv4 na porta 18899 com chave própria; serviço standalone padrão porta 18900. Verifique configuração, versão, assinatura e documentação do ambiente real. Fonte: https://github.com/Ebony-Vinyl/dsh-our-free-model/blob/main/README_EN.md

## Usar a habilidade
No ChatGPT selecione HyperVideiraSkill e peça: "Use hyper-model-router para comparar provedores para esta tarefa pública, sem enviar conteúdo a terceiros." Para projetos privados, solicite plano local com Ollama e dados sintéticos. No Codex, use a habilidade instalada quando disponível. Não muda o modelo selecionado pelo ChatGPT.

## Gate externo
Use canais oficiais, confira licenças/termos, origem, hash publicado, código e permissões. Não instale o pacote npm sem escopo; o mantenedor alerta que é de terceiro. Use perfil isolado e mantenha loopback, autenticação, logs mínimos e limites; nunca conecte contas ou credenciais sem necessidade. Não use rotas que burlem quotas. Se o serviço não puder cumprir a política, não envie. Nenhuma integração, licença integral, acesso a modelos ou teste de rede foi realizado por este pacote.

## Política offline
`python tools/model_policy.py` não é servidor. Importe `eligible_routes` em um runtime autorizado. Candidatos precisam de `name`, `authorized`, `verified`, `healthy`, `local_inference`, `approved_private`, `approved_sensitive`, `cost`, `capabilities`. Os valores são declarações verificadas externamente; não são atestados pelo script. O custo é uma estimativa máxima na unidade monetária comum escolhida pelo operador. Sem estimativa válida, rejeitar. A lista é ordenada por custo e nome, não mede qualidade. A seleção não executa chamadas.

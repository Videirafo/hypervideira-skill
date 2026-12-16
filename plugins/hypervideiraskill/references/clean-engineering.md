# Hyper Clean Engineering 3.3

Fluxo original inspirado em ub-mode, gstack e Superpowers. Não inclui executáveis externos.

## Medição
CRAP = C² × (1 − cobertura/100)³ + C; C é a complexidade ciclomática medida da função. Cobertura deve ser compatível com a definição do medidor, e não uma média do projeto aplicada a funções. Limite estrito proposto pelo ub-mode: CRAP < 10; similaridade de duplicação < 0.8. Similaridade é específica do detector; não confundir com porcentagem de linhas duplicadas. Hyper propõe mutação >= 80% como ponto inicial ajustável ao projeto, não exigência do ub-mode. Reporte sobreviventes, inválidos, equivalentes e timeouts separadamente; não os silencie. Exija casos críticos e testes negativos independentemente da pontuação.

## Avaliador local
`python tools/quality_gate.py metrics.json` lê JSON com campos `complexity`, `coverage_pct`, `similarity`, `killed`, `survived` e `sha`. Exemplo: {"complexity":3,"coverage_pct":80,"similarity":0.2,"killed":9,"survived":1,"sha":"<SHA medido>"}. O script retorna estado, métricas e razões; códigos de saída 0 PASS, 1 FAIL, 2 BLOCKED. Use `--expected-sha` com o SHA alvo real. Sem SHA esperado ou com diferença, o gate fica bloqueado. Dados devem vir de medição autorizada e escopo consistente; o script não autentica evidência nem executa testes de mutação. Informe mutantes equivalentes/timeout à parte; números devem representar apenas mutantes válidos concluídos; pendências de casos críticos bloqueiam aprovação final. Exemplo sintético nunca comprova CI real.

## Aplicação
Em sistemas legados, obtenha baseline antes de estabelecer gates; mantenha metas existentes, não reduza limites para aprovar PR. Mudanças críticas de autorização, dinheiro, concorrência e dados requerem testes de integração/negativos e rollback, mesmo se todas as métricas passarem. Nenhum merge, publicação ou instalação é consequência automática.

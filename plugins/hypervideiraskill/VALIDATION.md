# Homologação 3.3.0 — 30/11/2026
- Base local 3.2.0; cadastro remoto consultado antes da edição.
- `python tests/validate.py`: cinco grupos aprovados; 60 habilidades, 33 referências externas, 11 skills YouTube, manifestos, ícones, catálogo e matriz.
- `python tests/test_rules.py`: 20/20.
- `python tests/test_hypercheck.py`: 30/30.
- `python tests/test_model_policy.py`: 14/14.
- `python tests/test_quality_gate.py`: 18/18, inclui limites estritos, entradas inválidas e divergência de SHA.
- Total 82 testes determinísticos locais, com dados sintéticos. O avaliador recebe métricas; não mede cobertura, duplicação, complexidade ou mutação no repositório, nem autentica sua origem.
- GO para atualização privada; pendentes testes comportamentais no host, validação de ferramentas externas, licenças e publicação pública. Sem instalação de ferramentas, novos servidores ou alteração em projetos de produção.

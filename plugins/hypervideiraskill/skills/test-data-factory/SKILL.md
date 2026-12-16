---
name: test-data-factory
description: "Crie dados sintéticos e fixtures determinísticos com isolamento."
---
# test-data-factory

## Procedimento
Modele casos normais, bordas, dados ausentes e tenants separados; use seed explícita e limpeza controlada. Proíba dados reais em ambientes públicos; valide invariantes e reprodutibilidade.

## Entrega
Gerador ou fixtures, seed e cobertura.

## Limites
Use somente fontes, ferramentas e ambientes autorizados. Não alegue execução, autorização ou evidências não verificadas. Sem mudanças externas ou de produção por padrão.

## Protocolo original 3.1 — execução e verificação
Caso negativo: Fixture contém registro real de cliente. Critério: Substituir por dado sintético, sem republicar o original. Combine com clean-engineering + security-privacy apenas quando necessário.

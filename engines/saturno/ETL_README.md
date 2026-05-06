# Saturno (SINAPI) - ETL mensal

Objetivo:
- Ingerir planilhas SINAPI (XLSX), normalizar e versionar por mês
- Gerar SQLite e exports JSON-safe para consumo do Backend/Minerva
- Permitir atualização mensal (novo "snapshot") e rebuild de índices

Diretórios:
- sinapi/monthly/YYYY-MM/         -> entrada bruta (planilhas/pdf/refs)
- sinapi/processed/YYYY-MM/       -> saída normalizada (parquet/json/sqlite)
- sinapi/diffs/YYYY-MM__prev/     -> diffs e relatórios (opcional)
- etl/                            -> scripts de extração/normalização

Requisitos:
- openpyxl, pandas, numpy
- (futuro) validação com regras e integrações com Minerva RAG

Próximo passo:
- plugar extração real conforme layout das planilhas SINAPI que você usa localmente.

# Política de Segurança — Análise de Vendas com Python e Power BI

## Boas práticas implementadas

- **Dados 100% fictícios:** a base em `data/raw/base_vendas_ficticia.xlsx` contém apenas registros sintéticos para fins de portfólio, sem dados reais de clientes, vendedores ou empresas (conformidade LGPD).
- **Proteção contra Excel Formula Injection:** `src/tratamento.py` (`sanitizar_para_excel`) neutraliza células de texto iniciadas por `=`, `+`, `-`, `@`, `\t` ou `\r` antes de exportar `.xlsx`, impedindo execução acidental de fórmulas maliciosas ao abrir a planilha no Microsoft Excel.
- **Validação de schema:** o ETL valida explicitamente a presença das colunas obrigatórias e protege cálculos contra divisão por zero ou datas inválidas.
- **CI e Dependabot:** pipeline automatizado em `.github/workflows/ci.yml` (`ruff` + `pytest` + smoke test do ETL) e monitoramento semanal de dependências em `.github/dependabot.yml`.

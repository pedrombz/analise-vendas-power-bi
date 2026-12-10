"""Pipeline ETL modular para tratamento e validação da base comercial de vendas."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

PASTA_PROJETO = Path(__file__).resolve().parent.parent
ARQUIVO_ENTRADA_PADRAO = PASTA_PROJETO / "data" / "raw" / "base_vendas_ficticia.xlsx"
ARQUIVO_SAIDA_PADRAO = PASTA_PROJETO / "data" / "processed" / "base_vendas_tratada.xlsx"

COLUNAS_OBRIGATORIAS = ("data", "quantidade", "valor_total")
FATOR_CUSTO_SIMULADO = 0.68
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

MESES_PT = {
    1: "Janeiro",
    2: "Fevereiro",
    3: "Março",
    4: "Abril",
    5: "Maio",
    6: "Junho",
    7: "Julho",
    8: "Agosto",
    9: "Setembro",
    10: "Outubro",
    11: "Novembro",
    12: "Dezembro",
}

DIAS_SEMANA_PT = {
    "Monday": "Segunda-feira",
    "Tuesday": "Terça-feira",
    "Wednesday": "Quarta-feira",
    "Thursday": "Quinta-feira",
    "Friday": "Sexta-feira",
    "Saturday": "Sábado",
    "Sunday": "Domingo",
}


def classificar_venda(valor: float) -> str:
    """Classifica o valor total da venda em faixa comercial (Baixa, Média ou Alta)."""
    if valor < 500:
        return "Baixa"
    if valor < 2000:
        return "Média"
    return "Alta"


def sanitizar_para_excel(df: pd.DataFrame) -> pd.DataFrame:
    """Neutraliza células de texto que iniciam com prefixos de fórmula (proteção contra Formula Injection)."""
    copia = df.copy()
    for col in copia.select_dtypes(include=["object", "string"]).columns:
        copia[col] = copia[col].map(
            lambda v: f"'{v}"
            if isinstance(v, str) and v.startswith(_FORMULA_PREFIXES)
            else v
        )
    return copia


def validar_colunas_obrigatorias(df: pd.DataFrame) -> None:
    """Garante que o arquivo de entrada possui todas as colunas mínimas esperadas."""
    faltantes = [c for c in COLUNAS_OBRIGATORIAS if c not in df.columns]
    if faltantes:
        raise ValueError(f"Colunas obrigatórias ausentes na base de vendas: {', '.join(faltantes)}")


def tratar_vendas(df_bruto: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int | float]]:
    """Executa limpeza, enriquecimento temporal, cálculo de métricas comerciais e validação."""
    validar_colunas_obrigatorias(df_bruto)
    df = df_bruto.copy()

    registros_iniciais = len(df)
    df = df.drop_duplicates().copy()
    duplicados_removidos = registros_iniciais - len(df)

    df["data"] = pd.to_datetime(df["data"], errors="coerce")
    df["quantidade"] = pd.to_numeric(df["quantidade"], errors="coerce")
    df["valor_total"] = pd.to_numeric(df["valor_total"], errors="coerce")
    datas_invalidas = int(df["data"].isna().sum())

    df = df.dropna(subset=list(COLUNAS_OBRIGATORIAS)).copy()

    # Dimensões temporais
    df["ano"] = df["data"].dt.year
    df["mes"] = df["data"].dt.month
    df["nome_mes"] = df["mes"].map(MESES_PT)
    df["trimestre"] = df["data"].dt.quarter
    df["dia"] = df["data"].dt.day
    df["dia_semana"] = df["data"].dt.day_name().map(DIAS_SEMANA_PT)

    # Métricas comerciais (com proteção float64 contra divisão por zero)
    df["ticket_medio"] = df["valor_total"].div(df["quantidade"].replace(0, float("nan"))).round(2)
    df["custo_total"] = (df["valor_total"] * FATOR_CUSTO_SIMULADO).round(2)
    df["lucro"] = (df["valor_total"] - df["custo_total"]).round(2)
    df["margem_%"] = df["lucro"].div(df["valor_total"].replace(0, float("nan"))).mul(100).round(2)
    df["faixa_venda"] = df["valor_total"].apply(classificar_venda)

    resumo: dict[str, int | float] = {
        "registros_iniciais": registros_iniciais,
        "duplicados_removidos": duplicados_removidos,
        "datas_invalidas": datas_invalidas,
        "total_vendas": len(df),
        "receita_total": round(float(df["valor_total"].sum()), 2),
        "lucro_total": round(float(df["lucro"].sum()), 2),
        "ticket_medio_item": round(float(df["ticket_medio"].mean()), 2) if len(df) else 0.0,
    }
    return df, resumo


def executar_etl(
    caminho_entrada: Path = ARQUIVO_ENTRADA_PADRAO,
    caminho_saida: Path = ARQUIVO_SAIDA_PADRAO,
) -> dict[str, int | float]:
    """Lê a planilha bruta, aplica o pipeline de tratamento e exporta a base pronta para o Power BI."""
    entrada = Path(caminho_entrada)
    saida = Path(caminho_saida)

    if not entrada.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {entrada}")

    df_bruto = pd.read_excel(entrada)
    df_tratado, resumo = tratar_vendas(df_bruto)

    saida.parent.mkdir(parents=True, exist_ok=True)
    sanitizar_para_excel(df_tratado).to_excel(saida, index=False)

    print("=" * 60)
    print("ETL CONCLUÍDO COM SUCESSO")
    print("=" * 60)
    print(f"Registros iniciais:      {resumo['registros_iniciais']}")
    print(f"Duplicados removidos:    {resumo['duplicados_removidos']}")
    print(f"Datas inválidas:         {resumo['datas_invalidas']}")
    print(f"Total de vendas válidas: {resumo['total_vendas']}")
    print(f"Receita total:           R$ {resumo['receita_total']:,.2f}")
    print(f"Lucro total:             R$ {resumo['lucro_total']:,.2f}")
    print(f"Ticket médio por item:   R$ {resumo['ticket_medio_item']:,.2f}")
    print(f"Base exportada em:       {saida}")
    return resumo


def main() -> None:
    parser = argparse.ArgumentParser(description="ETL de tratamento da base comercial de vendas.")
    parser.add_argument("--entrada", type=Path, default=ARQUIVO_ENTRADA_PADRAO, help="Caminho da planilha Excel bruta.")
    parser.add_argument("--saida", type=Path, default=ARQUIVO_SAIDA_PADRAO, help="Caminho da planilha Excel tratada.")
    args = parser.parse_args()
    executar_etl(args.entrada, args.saida)


if __name__ == "__main__":
    main()

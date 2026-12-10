"""Testes automatizados para o pipeline ETL comercial (analise-vendas-power-bi)."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from tratamento import (  # noqa: E402
    classificar_venda,
    executar_etl,
    sanitizar_para_excel,
    tratar_vendas,
)


def test_classificar_venda_faixas() -> None:
    assert classificar_venda(100.0) == "Baixa"
    assert classificar_venda(500.0) == "Média"
    assert classificar_venda(1999.99) == "Média"
    assert classificar_venda(2000.0) == "Alta"


def test_tratar_vendas_limpeza_metricas_e_divisao_zero() -> None:
    df = pd.DataFrame(
        [
            {"data": "2026-01-15", "produto": "Notebook", "quantidade": 2, "valor_total": 4000.0},
            {"data": "2026-01-15", "produto": "Notebook", "quantidade": 2, "valor_total": 4000.0},  # duplicado
            {"data": "data_invalida", "produto": "Mouse", "quantidade": 1, "valor_total": 100.0},
            {"data": "2026-03-10", "produto": "Monitor", "quantidade": 0, "valor_total": 1000.0},
        ]
    )
    tratado, resumo = tratar_vendas(df)
    assert resumo["duplicados_removidos"] == 1
    assert resumo["datas_invalidas"] == 1
    assert len(tratado) == 2
    assert list(tratado["nome_mes"]) == ["Janeiro", "Março"]
    assert list(tratado["faixa_venda"]) == ["Alta", "Média"]
    assert tratado.iloc[0]["lucro"] == 1280.0
    assert tratado.iloc[0]["margem_%"] == 32.0
    assert pd.isna(tratado.iloc[1]["ticket_medio"])


def test_tratar_vendas_exige_colunas_obrigatorias() -> None:
    with pytest.raises(ValueError, match="Colunas obrigatórias ausentes"):
        tratar_vendas(pd.DataFrame([{"produto": "Teclado"}]))


def test_sanitizar_para_excel_bloqueia_formula_injection() -> None:
    df = pd.DataFrame(
        [
            {"cliente": "=CMD|' /C calc'!A0", "vendedor": "+1234", "valor_total": 500.0},
            {"cliente": "Maria Silva", "vendedor": "@evil", "valor_total": 900.0},
        ]
    )
    limpo = sanitizar_para_excel(df)
    assert limpo.iloc[0]["cliente"].startswith("'")
    assert limpo.iloc[0]["vendedor"].startswith("'")
    assert limpo.iloc[1]["vendedor"].startswith("'")
    assert limpo.iloc[1]["cliente"] == "Maria Silva"
    assert limpo.iloc[0]["valor_total"] == 500.0


def test_executar_etl_ponta_a_ponta(tmp_path: Path) -> None:
    entrada = tmp_path / "bruto.xlsx"
    saida = tmp_path / "saida" / "tratado.xlsx"
    pd.DataFrame(
        [{"data": "2026-05-20", "produto": "Cadeira", "quantidade": 2, "valor_total": 1200.0}]
    ).to_excel(entrada, index=False)

    resumo = executar_etl(entrada, saida)
    assert saida.exists()
    assert resumo["total_vendas"] == 1
    assert resumo["receita_total"] == 1200.0

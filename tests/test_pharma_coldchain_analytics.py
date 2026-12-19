"""Suíte de testes unitários e validação ANVISA RDC 430 PharmaCold."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline_pharma_coldchain_analytics import (
    CSV_OUTPUT_PATH,
    ColdChainPlanConfig,
    answer_business_questions,
    build_pharma_dataset,
    classify_otif_tier,
    classify_otif_tiers,
    classify_shelf_life_tier,
    classify_shelf_life_tiers,
    classify_thermal_tier,
    classify_thermal_tiers,
    compute_executive_kpis,
    export_visual_reports,
    load_or_generate_dataset,
    responder_pergunta_1,
    responder_pergunta_2,
    simulate_coldchain_plan,
)


def test_config_defaults_and_immutability() -> None:
    """Garante imutabilidade e CAPEX padrão do Plano Cadeia Fria 4.0."""
    cfg = ColdChainPlanConfig()
    assert cfg.capex_iot_rs == 420_000.0
    assert cfg.capex_fefo_rs == 260_000.0
    assert cfg.capex_torre_rs == 390_000.0
    with pytest.raises(AttributeError):
        cfg.capex_iot_rs = 100_000.0  # type: ignore[misc]


def test_scalar_and_vectorized_classifiers() -> None:
    """Verifica paridade total entre classificadores escalares e vetorizados."""
    confs = [89.0, 93.0, 97.9, 98.0, 99.5]
    vencs = [0.8, 1.5, 1.6, 3.5, 3.6, 5.5]
    otifs = [84.0, 90.0, 95.9, 96.0, 99.0]

    assert [classify_thermal_tier(v) for v in confs] == list(
        classify_thermal_tiers(np.array(confs))
    )
    assert [classify_shelf_life_tier(v) for v in vencs] == list(
        classify_shelf_life_tiers(np.array(vencs))
    )
    assert [classify_otif_tier(v) for v in otifs] == list(
        classify_otif_tiers(np.array(otifs))
    )


def test_build_pharma_dataset_vectorized_integrity() -> None:
    """Valida geração vetorizada determinística, schema e zero nulos."""
    df_a = build_pharma_dataset(num_routes=120, seed=42)
    df_b = build_pharma_dataset(num_routes=120, seed=42)

    assert df_a.shape == (120, 19)
    assert df_a.isna().sum().sum() == 0
    pd.testing.assert_frame_equal(df_a, df_b)
    assert set(df_a["possui_telemetria_iot_pcm"].unique()).issubset({0, 1})


def test_calibrated_csv_identities_and_totals() -> None:
    """Valida identidades contábeis e totais físicos do CSV calibrado."""
    assert CSV_OUTPUT_PATH.exists()
    df = load_or_generate_dataset(CSV_OUTPUT_PATH)

    assert df.shape == (500, 19)
    assert df.isna().sum().sum() == 0
    assert int(df["embarques_anuais"].sum()) == 130_174
    assert round(df["valor_carga_anual_rs"].sum() / 1e9, 2) == 17.83

    dreno_diff = (
        df["dreno_farmaceutico_total_anual_rs"]
        - (
            df["perda_excursao_termica_rs"]
            + df["perda_vencimento_fefo_rs"]
            + df["multa_ruptura_otif_rs"]
        )
    ).abs().max()
    assert dreno_diff == 0


def test_compute_executive_kpis_weighted_and_causal() -> None:
    """Valida KPIs ponderados por valor de carga e prova causal IoT+PCM."""
    df = load_or_generate_dataset(CSV_OUTPUT_PATH)
    kpis = compute_executive_kpis(df)

    assert kpis["conformidade_media_pct"] == 95.1
    assert kpis["taxa_vencimento_media_pct"] == 2.69
    assert kpis["otif_medio_pct"] == 92.2
    assert int(kpis["excursoes_totais_ano"]) == 6_221
    assert round(kpis["dreno_total_rs"] / 1e6, 2) == 721.00
    assert kpis["cobertura_iot_pct"] == 43.4
    assert kpis["conformidade_com_iot_pct"] == 98.5
    assert kpis["conformidade_sem_iot_pct"] == 92.3
    assert kpis["otif_com_iot_pct"] == 97.3
    assert kpis["otif_sem_iot_pct"] == 88.1


def test_simulate_coldchain_plan_vectorized() -> None:
    """Valida ROI, payback e conformidade ANVISA (>= 98%) do plano."""
    df = load_or_generate_dataset(CSV_OUTPUT_PATH)
    plan = simulate_coldchain_plan(df)

    assert int(plan["rotas_impactadas"]) == 349
    assert round(plan["economia_iot_pcm_rs"] / 1e6, 2) == 214.89
    assert round(plan["economia_fefo_rs"] / 1e6, 2) == 139.18
    assert round(plan["economia_torre_rs"] / 1e6, 2) == 137.93
    assert round(plan["economia_total_rs"] / 1e6, 2) == 492.00
    assert round(plan["investimento_ano1_rs"] / 1e6, 2) == 316.59
    assert round(plan["ganho_liquido_ano1_rs"] / 1e6, 2) == 175.41
    assert plan["payback_meses"] == 7.7
    assert plan["roi_ano1_x"] == 1.55
    assert plan["conformidade_projetada_pct"] == 98.3
    assert plan["vencimento_projetado_pct"] == 1.69
    assert plan["otif_projetado_pct"] == 96.3
    assert plan["excursoes_evitadas_ano"] >= 4200.0


def test_question_1_therapeutic_line_concentration() -> None:
    """Confirma concentração de dreno em Oncológicos e Vacinas (2°C–8°C)."""
    df = load_or_generate_dataset(CSV_OUTPUT_PATH)
    q1 = responder_pergunta_1(df)

    assert (
        q1.loc[0, "linha_terapeutica"]
        == "Oncológicos & Imunobiológicos (2°C–8°C)"
    )
    assert q1.loc[0, "dreno_mi"] == 246.54
    assert q1.loc[0, "conformidade_media_pct"] == 94.8
    assert (
        q1.loc[1, "linha_terapeutica"]
        == "Vacinas & Insulinas Termolábeis (2°C–8°C)"
    )
    assert q1.loc[1, "dreno_mi"] == 220.12
    assert q1.loc[1, "conformidade_media_pct"] == 95.1


def test_question_2_iot_pcm_causal_table() -> None:
    """Confirma efeito causal da Telemetria IoT 4G + PCM em RDC 430 e OTIF."""
    df = load_or_generate_dataset(CSV_OUTPUT_PATH)
    q2 = responder_pergunta_2(df)

    passivo = q2.loc[~q2["possui_iot_bool"]].iloc[0]
    iot = q2.loc[q2["possui_iot_bool"]].iloc[0]
    assert int(iot["rotas"]) == 217
    assert int(passivo["rotas"]) == 283
    assert iot["conformidade_media_pct"] == 98.5
    assert passivo["conformidade_media_pct"] == 92.3
    assert iot["otif_medio_pct"] == 97.3
    assert passivo["otif_medio_pct"] == 88.1


def test_answer_business_questions_structure() -> None:
    """Valida retorno consolidado das 3 perguntas executivas."""
    df = build_pharma_dataset(num_routes=80, seed=7)
    answers = answer_business_questions(df)

    assert set(answers.keys()) == {
        "pergunta_1_linhas_terapeuticas",
        "pergunta_2_prova_causal_iot",
        "pergunta_3_plano_cadeia_fria_40",
    }
    assert isinstance(answers["pergunta_1_linhas_terapeuticas"], pd.DataFrame)
    assert isinstance(answers["pergunta_2_prova_causal_iot"], pd.DataFrame)
    assert isinstance(answers["pergunta_3_plano_cadeia_fria_40"], dict)


def test_export_visual_reports_creates_artifacts(tmp_path: Path) -> None:
    """Valida exportação dos 2 gráficos PNG 300 DPI e do HTML Plotly Dark."""
    df = load_or_generate_dataset(CSV_OUTPUT_PATH)
    chart_1, chart_2, html_path = export_visual_reports(
        df, output_dir=tmp_path
    )

    for artifact in (chart_1, chart_2, html_path):
        assert artifact.exists()
        assert artifact.stat().st_size > 10_000

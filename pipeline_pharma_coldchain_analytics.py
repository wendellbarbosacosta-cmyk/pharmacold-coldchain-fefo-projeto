"""PharmaCold Analytics — Pipeline Executivo de Cadeia Fria & Validade FEFO.

Segmento: Indústria Farmacêutica, Cadeia Fria (2°C–8°C) e Distribuição.
Padrões: ANVISA RDC 430/2020, RDC 653/2022, OMS GDP, FEFO e OTIF Farma.

Execução:
    python pipeline_pharma_coldchain_analytics.py

Saídas visuais:
    - relatorios_pharma_coldchain/q1_dreno_por_linha_terapeutica.png (300 DPI)
    - relatorios_pharma_coldchain/q2_transito_vs_conformidade_iot.png (300 DPI)
    - relatorios_pharma_coldchain/q3_matriz_interativa_pharmacold.html (Plotly)
"""

from __future__ import annotations

import io
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import seaborn as sns

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
elif isinstance(getattr(sys.stdout, "buffer", None), io.BufferedWriter):
    sys.stdout = io.TextIOWrapper(
        sys.stdout.buffer, encoding="utf-8", errors="replace"
    )

OUTPUT_DIR: Path = Path("relatorios_pharma_coldchain")
CSV_OUTPUT_PATH: Path = Path("dataset_pharma_coldchain_fefo.csv")

# Regras de Negócio ANVISA RDC 430 / OMS GDP
ANVISA_THERMAL_TARGET_PCT: float = 98.0
THERMAL_CRITICAL_THRESHOLD_PCT: float = 93.0
FEFO_HEALTHY_MAX_PCT: float = 1.5
FEFO_CRITICAL_MIN_PCT: float = 3.5
OTIF_EXCELLENCE_MIN_PCT: float = 96.0
OTIF_CRITICAL_MAX_PCT: float = 90.0


@dataclass(frozen=True)
class CorridorProfile:
    """Parâmetros estruturais de um corredor farmacêutico brasileiro."""

    name: str
    weight: float
    iot_prob: float
    base_transit_h: float
    ambient_stress_c: float
    fefo_bias: float


@dataclass(frozen=True)
class CategoryProfile:
    """Parâmetros estruturais de uma linha terapêutica."""

    name: str
    weight: float
    avg_ticket_rs: float
    base_shipments: int
    thermal_sensitivity: float
    shelf_life_sensitivity: float
    is_cold_chain: bool


@dataclass(frozen=True)
class ColdChainPlanConfig:
    """Parâmetros imutáveis de CAPEX para o Plano Cadeia Fria 4.0."""

    capex_iot_rs: float = 420_000.0
    capex_fefo_rs: float = 260_000.0
    capex_torre_rs: float = 390_000.0


CORRIDORS: Tuple[CorridorProfile, ...] = (
    CorridorProfile(
        "Eixo Norte & Nordeste Litoral (BA/PE/PA)", 0.22, 0.22, 44.0, 34.5, 0.85
    ),
    CorridorProfile(
        "Polo Anápolis & Centro-Oeste (GO/DF)", 0.21, 0.29, 38.0, 32.5, 0.55
    ),
    CorridorProfile(
        "Corredor Rio–Minas (RJ/MG)", 0.20, 0.35, 31.0, 30.8, 0.35
    ),
    CorridorProfile(
        "Sul Farmacêutico (PR/SC/RS)", 0.17, 0.44, 25.0, 24.5, -0.25
    ),
    CorridorProfile(
        "Hub Biopharma Grande SP & Campinas (SP)", 0.20, 0.64, 17.0, 26.0, -0.65
    ),
)

CATEGORIES: Tuple[CategoryProfile, ...] = (
    CategoryProfile(
        "Oncológicos & Imunobiológicos (2°C–8°C)",
        0.24,
        215_000.0,
        210,
        1.38,
        1.15,
        True,
    ),
    CategoryProfile(
        "Vacinas & Insulinas Termolábeis (2°C–8°C)",
        0.23,
        148_000.0,
        260,
        1.28,
        1.10,
        True,
    ),
    CategoryProfile(
        "Hemoderivados & Alta Complexidade (2°C–8°C)",
        0.17,
        175_000.0,
        180,
        1.20,
        0.95,
        True,
    ),
    CategoryProfile(
        "Controlados & Estéreis Hospitalares (15°C–25°C)",
        0.19,
        96_000.0,
        280,
        0.68,
        1.30,
        False,
    ),
    CategoryProfile(
        "Genéricos & Referência Rx (15°C–30°C)",
        0.17,
        68_000.0,
        340,
        0.45,
        0.85,
        False,
    ),
)


def classify_thermal_tier(conformidade_pct: float) -> str:
    """Regra 1: Classifica conformidade térmica segundo meta ANVISA RDC 430."""
    if conformidade_pct >= ANVISA_THERMAL_TARGET_PCT:
        return "Conforme ANVISA (>= 98%)"
    if conformidade_pct >= THERMAL_CRITICAL_THRESHOLD_PCT:
        return "Atenção (93%–98%)"
    return "Crítico (< 93%)"


def classify_thermal_tiers(
    conformidades_pct: pd.Series | np.ndarray,
) -> np.ndarray:
    """Classificação vetorizada da conformidade térmica (RDC 430)."""
    vals = np.asarray(conformidades_pct, dtype=float)
    return np.select(
        [vals >= ANVISA_THERMAL_TARGET_PCT, vals >= THERMAL_CRITICAL_THRESHOLD_PCT],
        ["Conforme ANVISA (>= 98%)", "Atenção (93%–98%)"],
        default="Crítico (< 93%)",
    )


def classify_shelf_life_tier(vencimento_pct: float) -> str:
    """Regra 2: Classifica aderência ao giro FEFO e risco de vencimento."""
    if vencimento_pct <= FEFO_HEALTHY_MAX_PCT:
        return "FEFO Saudável (<= 1,5%)"
    if vencimento_pct <= FEFO_CRITICAL_MIN_PCT:
        return "Alerta Short-Life (1,5%–3,5%)"
    return "Perda Crítica (> 3,5%)"


def classify_shelf_life_tiers(
    vencimentos_pct: pd.Series | np.ndarray,
) -> np.ndarray:
    """Classificação vetorizada do risco de vencimento / giro FEFO."""
    vals = np.asarray(vencimentos_pct, dtype=float)
    return np.select(
        [vals <= FEFO_HEALTHY_MAX_PCT, vals <= FEFO_CRITICAL_MIN_PCT],
        ["FEFO Saudável (<= 1,5%)", "Alerta Short-Life (1,5%–3,5%)"],
        default="Perda Crítica (> 3,5%)",
    )


def classify_otif_tier(otif_pct: float) -> str:
    """Regra 3: Classifica nível de serviço hospitalar OTIF Farma."""
    if otif_pct >= OTIF_EXCELLENCE_MIN_PCT:
        return "Excelência (>= 96%)"
    if otif_pct >= OTIF_CRITICAL_MAX_PCT:
        return "Atenção (90%–96%)"
    return "Ruptura Crítica (< 90%)"


def classify_otif_tiers(otif_values: pd.Series | np.ndarray) -> np.ndarray:
    """Classificação vetorizada do nível de serviço OTIF Farma."""
    vals = np.asarray(otif_values, dtype=float)
    return np.select(
        [vals >= OTIF_EXCELLENCE_MIN_PCT, vals >= OTIF_CRITICAL_MAX_PCT],
        ["Excelência (>= 96%)", "Atenção (90%–96%)"],
        default="Ruptura Crítica (< 90%)",
    )


def build_pharma_dataset(
    num_routes: int = 500,
    seed: int = 42,
) -> pd.DataFrame:
    """Constrói base determinística vetorizada de rotas farmacêuticas."""
    rng = np.random.default_rng(seed)

    cor_names = np.array([c.name for c in CORRIDORS])
    cor_weights = np.array([c.weight for c in CORRIDORS])
    cor_iot = np.array([c.iot_prob for c in CORRIDORS])
    cor_transit = np.array([c.base_transit_h for c in CORRIDORS])
    cor_fefo = np.array([c.fefo_bias for c in CORRIDORS])

    cat_names = np.array([c.name for c in CATEGORIES])
    cat_weights = np.array([c.weight for c in CATEGORIES])
    cat_ticket = np.array([c.avg_ticket_rs for c in CATEGORIES])
    cat_ship = np.array([float(c.base_shipments) for c in CATEGORIES])
    cat_therm_s = np.array([c.thermal_sensitivity for c in CATEGORIES])
    cat_shelf_s = np.array([c.shelf_life_sensitivity for c in CATEGORIES])
    cat_cold = np.array([c.is_cold_chain for c in CATEGORIES], dtype=bool)

    cor_idx = rng.choice(len(CORRIDORS), size=num_routes, p=cor_weights)
    cat_idx = rng.choice(len(CATEGORIES), size=num_routes, p=cat_weights)
    is_cold = cat_cold[cat_idx]

    iot_prob = np.clip(
        cor_iot[cor_idx] + np.where(is_cold, 0.04, -0.05), 0.12, 0.86
    )
    has_iot_pcm = (rng.random(num_routes) < iot_prob).astype(int)
    iot_bool = has_iot_pcm.astype(bool)

    shipments = np.rint(
        cat_ship[cat_idx] * (0.72 + rng.random(num_routes) * 0.62)
    ).astype(int)
    ticket_var = 0.82 + rng.random(num_routes) * 0.38
    cargo_value_rs = np.rint(
        shipments * cat_ticket[cat_idx] * ticket_var
    ).astype(int)

    transit_hours = np.round(
        np.clip(
            cor_transit[cor_idx] * (0.68 + rng.random(num_routes) * 0.68)
            - np.where(iot_bool, 5.2, 0.0),
            8.0,
            66.0,
        ),
        1,
    )
    transit_stress = np.maximum(0.0, transit_hours - 20.0) * 0.14

    raw_conf_iot = (
        98.9
        - transit_stress * 0.25
        - np.where(is_cold, 0.35, 0.0)
        + (rng.random(num_routes) - 0.45) * 1.6
    )
    raw_conf_pass = (
        94.2
        - transit_stress * 0.95 * cat_therm_s[cat_idx]
        + (rng.random(num_routes) - 0.5) * 3.8
    )
    thermal_conf_pct = np.round(
        np.clip(np.where(iot_bool, raw_conf_iot, raw_conf_pass), 83.2, 99.8),
        1,
    )

    non_comp_rate = (100.0 - thermal_conf_pct) / 100.0
    excursions_year = np.maximum(
        0,
        np.rint(
            shipments * non_comp_rate * np.where(is_cold, 1.15, 0.75)
        ).astype(int),
    )

    cold_iot_peak = np.clip(
        5.8
        + (100.0 - thermal_conf_pct) * 0.55
        + (rng.random(num_routes) - 0.5) * 1.2,
        4.1,
        9.6,
    )
    cold_pass_peak = np.clip(
        8.2
        + (100.0 - thermal_conf_pct) * 0.72
        + (rng.random(num_routes) - 0.4) * 2.2,
        6.4,
        17.8,
    )
    amb_iot_peak = np.clip(
        21.5 + (rng.random(num_routes) - 0.5) * 2.4, 18.2, 25.4
    )
    amb_pass_peak = np.clip(
        24.8
        + (100.0 - thermal_conf_pct) * 0.45
        + (rng.random(num_routes) - 0.5) * 2.8,
        21.0,
        33.4,
    )
    peak_temp_c = np.round(
        np.where(
            is_cold,
            np.where(iot_bool, cold_iot_peak, cold_pass_peak),
            np.where(iot_bool, amb_iot_peak, amb_pass_peak),
        ),
        1,
    )

    raw_fefo = (
        np.where(iot_bool, 1.35, 2.95) * cat_shelf_s[cat_idx]
        + cor_fefo[cor_idx]
        + (rng.random(num_routes) - 0.45) * 1.95
    )
    fefo_expiry_pct = np.round(np.clip(raw_fefo, 0.45, 7.2), 2)

    raw_otif_iot = (
        97.4
        - np.maximum(0.0, transit_hours - 32.0) * 0.08
        + (rng.random(num_routes) - 0.5) * 2.2
    )
    raw_otif_pass = (
        91.6
        - np.maximum(0.0, transit_hours - 24.0) * 0.16
        - (100.0 - thermal_conf_pct) * 0.25
        + (rng.random(num_routes) - 0.5) * 3.6
    )
    otif_pct = np.round(
        np.clip(np.where(iot_bool, raw_otif_iot, raw_otif_pass), 79.5, 99.5),
        1,
    )

    avg_ticket = cargo_value_rs / shipments
    loss_factor = np.where(is_cold, 0.42, 0.18)
    loss_excursion_rs = np.rint(
        excursions_year * avg_ticket * loss_factor
    ).astype(int)
    loss_fefo_rs = np.rint(
        cargo_value_rs * (fefo_expiry_pct / 100.0) * 0.52
    ).astype(int)
    otif_gap = np.maximum(0.0, 98.0 - otif_pct) / 100.0
    fine_otif_rs = np.rint(
        cargo_value_rs * otif_gap * np.where(is_cold, 0.14, 0.08)
    ).astype(int)
    total_drain_rs = loss_excursion_rs + loss_fefo_rs + fine_otif_rs
    route_ids = np.array([f"PHM-{3001 + idx}" for idx in range(num_routes)])

    return pd.DataFrame(
        {
            "id_rota": route_ids,
            "corredor_farma": cor_names[cor_idx],
            "linha_terapeutica": cat_names[cat_idx],
            "embarques_anuais": shipments,
            "valor_carga_anual_rs": cargo_value_rs,
            "tempo_transito_horas": transit_hours,
            "conformidade_termica_pct": thermal_conf_pct,
            "tier_termico": classify_thermal_tiers(thermal_conf_pct),
            "excursoes_termicas_ano": excursions_year,
            "taxa_vencimento_fefo_pct": fefo_expiry_pct,
            "tier_validade_fefo": classify_shelf_life_tiers(fefo_expiry_pct),
            "otif_farma_pct": otif_pct,
            "tier_otif_farma": classify_otif_tiers(otif_pct),
            "temperatura_pico_c": peak_temp_c,
            "possui_telemetria_iot_pcm": has_iot_pcm,
            "perda_excursao_termica_rs": loss_excursion_rs,
            "perda_vencimento_fefo_rs": loss_fefo_rs,
            "multa_ruptura_otif_rs": fine_otif_rs,
            "dreno_farmaceutico_total_anual_rs": total_drain_rs,
        }
    )


def load_or_generate_dataset(
    csv_path: Path = CSV_OUTPUT_PATH,
) -> pd.DataFrame:
    """Carrega o CSV calibrado sem sobrescrevê-lo ou gera base vetorizada."""
    if csv_path.exists():
        df = pd.read_csv(csv_path)
    else:
        df = build_pharma_dataset()

    df["possui_telemetria_iot_pcm"] = df["possui_telemetria_iot_pcm"].astype(
        int
    )
    df["tier_termico"] = classify_thermal_tiers(df["conformidade_termica_pct"])
    df["tier_validade_fefo"] = classify_shelf_life_tiers(
        df["taxa_vencimento_fefo_pct"]
    )
    df["tier_otif_farma"] = classify_otif_tiers(df["otif_farma_pct"])
    return df


def compute_executive_kpis(df: pd.DataFrame) -> Dict[str, float]:
    """Calcula KPIs ponderados por valor de carga e provas causais ANVISA."""
    weights = df["valor_carga_anual_rs"].to_numpy(dtype=float)
    total_cargo = float(weights.sum())

    iot_mask = df["possui_telemetria_iot_pcm"].astype(bool)
    iot_df = df.loc[iot_mask]
    passive_df = df.loc[~iot_mask]
    iot_w = iot_df["valor_carga_anual_rs"].to_numpy(dtype=float)
    pass_w = passive_df["valor_carga_anual_rs"].to_numpy(dtype=float)

    return {
        "total_rotas": float(len(df)),
        "total_embarques": float(df["embarques_anuais"].sum()),
        "valor_carga_total_rs": total_cargo,
        "conformidade_media_pct": round(
            float(np.average(df["conformidade_termica_pct"], weights=weights)),
            1,
        ),
        "taxa_vencimento_media_pct": round(
            float(np.average(df["taxa_vencimento_fefo_pct"], weights=weights)),
            2,
        ),
        "otif_medio_pct": round(
            float(np.average(df["otif_farma_pct"], weights=weights)), 1
        ),
        "excursoes_totais_ano": float(df["excursoes_termicas_ano"].sum()),
        "dreno_total_rs": float(df["dreno_farmaceutico_total_anual_rs"].sum()),
        "cobertura_iot_pct": round(float(iot_mask.mean() * 100.0), 1),
        "conformidade_com_iot_pct": round(
            float(np.average(iot_df["conformidade_termica_pct"], weights=iot_w)),
            1,
        ),
        "conformidade_sem_iot_pct": round(
            float(
                np.average(
                    passive_df["conformidade_termica_pct"], weights=pass_w
                )
            ),
            1,
        ),
        "otif_com_iot_pct": round(
            float(np.average(iot_df["otif_farma_pct"], weights=iot_w)), 1
        ),
        "otif_sem_iot_pct": round(
            float(np.average(passive_df["otif_farma_pct"], weights=pass_w)), 1
        ),
    }


def simulate_coldchain_plan(
    df: pd.DataFrame,
    capex_iot_rs: float = 420_000.0,
    capex_fefo_rs: float = 260_000.0,
    capex_torre_rs: float = 390_000.0,
    config: Optional[ColdChainPlanConfig] = None,
) -> Dict[str, float]:
    """Simula de forma vetorizada o Plano Cadeia Fria 4.0 (3 alavancas)."""
    c_iot = config.capex_iot_rs if config is not None else capex_iot_rs
    c_fefo = config.capex_fefo_rs if config is not None else capex_fefo_rs
    c_torre = config.capex_torre_rs if config is not None else capex_torre_rs

    conf_orig = df["conformidade_termica_pct"].to_numpy(dtype=float)
    venc_orig = df["taxa_vencimento_fefo_pct"].to_numpy(dtype=float)
    otif_orig = df["otif_farma_pct"].to_numpy(dtype=float)
    transit_h = df["tempo_transito_horas"].to_numpy(dtype=float)
    exc_orig = df["excursoes_termicas_ano"].to_numpy(dtype=float)
    perda_exc = df["perda_excursao_termica_rs"].to_numpy(dtype=float)
    perda_fefo = df["perda_vencimento_fefo_rs"].to_numpy(dtype=float)
    multa_otif = df["multa_ruptura_otif_rs"].to_numpy(dtype=float)
    weights = df["valor_carga_anual_rs"].to_numpy(dtype=float)
    iot_bool = df["possui_telemetria_iot_pcm"].astype(bool).to_numpy()

    conf_proj = conf_orig.copy()
    venc_proj = venc_orig.copy()
    otif_proj = otif_orig.copy()
    exc_rem = exc_orig.copy()

    # Alavanca 1: Telemetria IoT 4G em Tempo Real + Embalagens PCM
    e1 = (~iot_bool) & ((conf_proj < 97.5) | (transit_h > 28.0))
    gain_conf_1 = np.minimum(7.8, np.maximum(1.8, (99.1 - conf_proj) * 0.68))
    conf_proj = np.where(e1, np.minimum(99.5, conf_proj + gain_conf_1), conf_proj)
    otif_proj = np.where(e1, np.minimum(99.0, otif_proj + 2.4), otif_proj)
    cut_exc_1 = np.where(e1, np.floor(exc_rem * 0.66 + 0.5), 0.0)
    exc_rem = np.maximum(0.0, exc_rem - cut_exc_1)
    sav_iot = float(np.where(e1, perda_exc * 0.64 + multa_otif * 0.22, 0.0).sum())

    # Alavanca 2: Motor FEFO Preditivo (WMS) + Liquidação Short-Life
    e2 = venc_orig > 2.0
    cut_venc = np.minimum(2.9, np.maximum(0.7, (venc_proj - 1.0) * 0.62))
    venc_proj = np.where(e2, np.maximum(0.65, venc_proj - cut_venc), venc_proj)
    otif_proj = np.where(e2, np.minimum(99.2, otif_proj + 1.1), otif_proj)
    sav_fefo = float(
        np.where(e2, perda_fefo * 0.58 + multa_otif * 0.14, 0.0).sum()
    )

    # Alavanca 3: Torre de Controle Fria 24/7 + Cross-Docking Refrigerado
    e3 = (otif_orig < 93.0) | (conf_orig < 94.0)
    gain_conf_3 = np.minimum(3.5, np.maximum(0.9, (99.3 - conf_proj) * 0.45))
    conf_proj = np.where(e3, np.minimum(99.6, conf_proj + gain_conf_3), conf_proj)
    otif_gain_3 = np.minimum(5.5, (98.5 - otif_proj) * 0.55)
    otif_proj = np.where(
        e3, np.minimum(99.3, otif_proj + otif_gain_3), otif_proj
    )
    cut_exc_3 = np.where(e3, np.floor(exc_rem * 0.35 + 0.5), 0.0)
    sav_torre = float(
        np.where(
            e3,
            perda_exc * 0.20 + multa_otif * 0.48 + perda_fefo * 0.12,
            0.0,
        ).sum()
    )

    capex_total = float(
        e1.sum() * c_iot + e2.sum() * c_fefo + e3.sum() * c_torre
    )
    total_sav = sav_iot + sav_fefo + sav_torre
    net_gain = total_sav - capex_total
    impacted_routes = int((e1 | e2 | e3).sum())
    excursions_avoided = int((cut_exc_1 + cut_exc_3).sum())

    return {
        "conformidade_projetada_pct": round(
            float(np.average(conf_proj, weights=weights)), 1
        ),
        "vencimento_projetado_pct": round(
            float(np.average(venc_proj, weights=weights)), 2
        ),
        "otif_projetado_pct": round(
            float(np.average(otif_proj, weights=weights)), 1
        ),
        "excursoes_evitadas_ano": float(excursions_avoided),
        "economia_iot_pcm_rs": round(sav_iot, 2),
        "economia_fefo_rs": round(sav_fefo, 2),
        "economia_torre_rs": round(sav_torre, 2),
        "economia_total_rs": round(total_sav, 2),
        "investimento_ano1_rs": round(capex_total, 2),
        "ganho_liquido_ano1_rs": round(net_gain, 2),
        "payback_meses": (
            round((capex_total / total_sav) * 12.0, 1)
            if total_sav > 0
            else 0.0
        ),
        "roi_ano1_x": (
            round(total_sav / capex_total, 2) if capex_total > 0 else 0.0
        ),
        "rotas_impactadas": float(impacted_routes),
    }


def responder_pergunta_1(df: pd.DataFrame) -> pd.DataFrame:
    """Pergunta 1: Dreno financeiro e conformidade por linha terapêutica."""
    work = df.copy()
    w = work["valor_carga_anual_rs"].astype(float)
    work["w_conf"] = work["conformidade_termica_pct"] * w
    by_line = work.groupby("linha_terapeutica", as_index=False).agg(
        rotas=("id_rota", "count"),
        valor_carga_rs=("valor_carga_anual_rs", "sum"),
        dreno_rs=("dreno_farmaceutico_total_anual_rs", "sum"),
        w_conf=("w_conf", "sum"),
    )
    by_line["dreno_mi"] = (by_line["dreno_rs"] / 1_000_000.0).round(2)
    by_line["conformidade_media_pct"] = (
        by_line["w_conf"] / by_line["valor_carga_rs"]
    ).round(1)
    return (
        by_line[
            [
                "linha_terapeutica",
                "rotas",
                "conformidade_media_pct",
                "dreno_mi",
            ]
        ]
        .sort_values("dreno_mi", ascending=False)
        .reset_index(drop=True)
    )


def responder_pergunta_2(df: pd.DataFrame) -> pd.DataFrame:
    """Pergunta 2: Prova causal IoT 4G + PCM em conformidade e OTIF."""
    work = df.copy()
    work["possui_iot_bool"] = work["possui_telemetria_iot_pcm"].astype(bool)
    w = work["valor_carga_anual_rs"].astype(float)
    work["w_conf"] = work["conformidade_termica_pct"] * w
    work["w_otif"] = work["otif_farma_pct"] * w
    resumo = work.groupby("possui_iot_bool", as_index=False).agg(
        rotas=("id_rota", "count"),
        valor_carga_rs=("valor_carga_anual_rs", "sum"),
        w_conf=("w_conf", "sum"),
        w_otif=("w_otif", "sum"),
        perda_exc_media=("perda_excursao_termica_rs", "mean"),
    )
    resumo["conformidade_media_pct"] = (
        resumo["w_conf"] / resumo["valor_carga_rs"]
    ).round(1)
    resumo["otif_medio_pct"] = (
        resumo["w_otif"] / resumo["valor_carga_rs"]
    ).round(1)
    resumo["perda_excursao_media_k"] = (
        resumo["perda_exc_media"] / 1_000.0
    ).round(1)
    return (
        resumo[
            [
                "possui_iot_bool",
                "rotas",
                "conformidade_media_pct",
                "otif_medio_pct",
                "perda_excursao_media_k",
            ]
        ]
        .sort_values("possui_iot_bool")
        .reset_index(drop=True)
    )


def responder_pergunta_3(
    df: pd.DataFrame,
    config: Optional[ColdChainPlanConfig] = None,
) -> Dict[str, float]:
    """Pergunta 3: ROI, payback e conformidade do Plano Cadeia Fria 4.0."""
    return simulate_coldchain_plan(df, config=config)


def answer_business_questions(
    df: pd.DataFrame,
    config: Optional[ColdChainPlanConfig] = None,
) -> Dict[str, Any]:
    """Consolida as respostas analíticas para Diretoria e Garantia."""
    return {
        "pergunta_1_linhas_terapeuticas": responder_pergunta_1(df),
        "pergunta_2_prova_causal_iot": responder_pergunta_2(df),
        "pergunta_3_plano_cadeia_fria_40": responder_pergunta_3(
            df, config=config
        ),
    }


def export_visual_reports(
    df: pd.DataFrame,
    output_dir: Path = OUTPUT_DIR,
) -> Tuple[Path, Path, Path]:
    """Exporta 2 gráficos Seaborn (300 DPI) e 1 matriz Plotly Dark HTML."""
    output_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")

    # Gráfico 1: Dreno Farmacêutico e Conformidade por Linha Terapêutica
    by_line = responder_pergunta_1(df)
    fig1, ax1 = plt.subplots(figsize=(12.0, 5.6))
    sns.barplot(
        data=by_line,
        y="linha_terapeutica",
        x="dreno_mi",
        hue="linha_terapeutica",
        palette=["#0D9488", "#14B8A6", "#0284C7", "#D97706", "#64748B"],
        legend=False,
        ax=ax1,
    )
    ax1.set_xlim(0, float(by_line["dreno_mi"].max()) * 1.42)
    for idx, row in by_line.iterrows():
        ax1.text(
            float(row["dreno_mi"]) + 4.0,
            idx,
            f"R$ {row['dreno_mi']:.1f}M  ({row['conformidade_media_pct']:.1f}% conf.)",
            va="center",
            fontsize=9.5,
            fontweight="bold",
            color="#1e293b",
        )
    ax1.set_title(
        "Q1: Dreno Farmacêutico Anual por Linha Terapêutica (R$ Milhões)",
        fontsize=12.5,
        fontweight="bold",
        pad=14,
    )
    ax1.set_xlabel("Dreno Anual Evitável (R$ Milhões)", fontsize=11)
    ax1.set_ylabel("")
    plt.tight_layout()
    chart_1 = output_dir / "q1_dreno_por_linha_terapeutica.png"
    fig1.savefig(chart_1, dpi=300)
    plt.close(fig1)

    # Gráfico 2: Tempo de Trânsito vs Conformidade Térmica ANVISA
    plot_df = df.copy()
    plot_df["monitoramento"] = np.where(
        plot_df["possui_telemetria_iot_pcm"].astype(bool),
        "IoT 4G + Embalagem PCM",
        "Datalogger Passivo + Gelox",
    )
    fig2, ax2 = plt.subplots(figsize=(10.5, 5.6))
    sns.scatterplot(
        data=plot_df,
        x="tempo_transito_horas",
        y="conformidade_termica_pct",
        hue="monitoramento",
        hue_order=["Datalogger Passivo + Gelox", "IoT 4G + Embalagem PCM"],
        palette={
            "IoT 4G + Embalagem PCM": "#0D9488",
            "Datalogger Passivo + Gelox": "#E11D48",
        },
        alpha=0.75,
        s=65,
        ax=ax2,
    )
    ax2.axhline(
        ANVISA_THERMAL_TARGET_PCT,
        color="#059669",
        linestyle="--",
        linewidth=1.6,
        label="Meta ANVISA RDC 430 (98,0%)",
    )
    ax2.axvline(
        36.0,
        color="#D97706",
        linestyle="--",
        linewidth=1.4,
        label="Estresse Térmico (> 36h)",
    )
    ax2.set_title(
        "Q2: Tempo de Trânsito (h) × Conformidade Térmica ANVISA",
        fontsize=12.5,
        fontweight="bold",
        pad=14,
    )
    ax2.set_xlabel("Tempo Médio em Trânsito (horas)", fontsize=11)
    ax2.set_ylabel("Conformidade Térmica (%)", fontsize=11)
    ax2.legend(loc="lower left")
    plt.tight_layout()
    chart_2 = output_dir / "q2_transito_vs_conformidade_iot.png"
    fig2.savefig(chart_2, dpi=300)
    plt.close(fig2)

    # Gráfico 3: Matriz Interativa Plotly Dark
    fig_html = px.scatter(
        plot_df,
        x="tempo_transito_horas",
        y="conformidade_termica_pct",
        size="dreno_farmaceutico_total_anual_rs",
        color="monitoramento",
        hover_name="id_rota",
        hover_data=[
            "corredor_farma",
            "linha_terapeutica",
            "taxa_vencimento_fefo_pct",
            "otif_farma_pct",
        ],
        title=(
            "PharmaCold Analytics — Matriz Interativa de Risco Térmico & "
            "FEFO (ANVISA RDC 430)"
        ),
        labels={
            "tempo_transito_horas": "Tempo em Trânsito (h)",
            "conformidade_termica_pct": "Conformidade Térmica (%)",
        },
        color_discrete_map={
            "IoT 4G + Embalagem PCM": "#0D9488",
            "Datalogger Passivo + Gelox": "#E11D48",
        },
        template="plotly_dark",
    )
    fig_html.add_hline(
        y=ANVISA_THERMAL_TARGET_PCT,
        line_dash="dash",
        line_color="#10B981",
        annotation_text="Meta ANVISA (98,0%)",
    )
    fig_html.add_vline(
        x=36.0,
        line_dash="dot",
        line_color="#F59E0B",
        annotation_text="Estresse Térmico (36h)",
    )
    html_path = output_dir / "q3_matriz_interativa_pharmacold.html"
    fig_html.write_html(str(html_path), include_plotlyjs="cdn")
    return chart_1, chart_2, html_path


def main() -> None:
    """Executa o pipeline PharmaCold sem sobrescrever a base calibrada."""
    df = load_or_generate_dataset()
    kpis = compute_executive_kpis(df)
    plan = simulate_coldchain_plan(df)
    export_visual_reports(df, OUTPUT_DIR)

    print("=" * 78)
    print(
        "PHARMACOLD ANALYTICS — CADEIA FRIA (2°C–8°C) & FEFO (ANVISA RDC 430)"
    )
    print("=" * 78)
    print(
        f"Rotas Auditadas:         {int(kpis['total_rotas'])} "
        f"({int(kpis['total_embarques']):,} embarques/ano)"
    )
    print(
        f"Valor de Carga Anual:    R$ {kpis['valor_carga_total_rs'] / 1e9:.2f} Bi"
    )
    print(
        f"Conformidade Térmica:    {kpis['conformidade_media_pct']:.1f}% "
        "(Meta ANVISA >= 98,0%)"
    )
    print(
        f"Vencimento FEFO Médio:   {kpis['taxa_vencimento_media_pct']:.2f}% | "
        f"OTIF Farma: {kpis['otif_medio_pct']:.1f}%"
    )
    print(
        f"Dreno Evitável Anual:    R$ {kpis['dreno_total_rs'] / 1e6:.2f} Mi/ano"
    )
    print(
        f"Prova Causal IoT + PCM:  {kpis['conformidade_com_iot_pct']:.1f}% "
        f"vs {kpis['conformidade_sem_iot_pct']:.1f}% (Passivo)"
    )
    print("-" * 78)
    print(
        f"Plano Cadeia Fria 4.0 -> Conformidade: "
        f"{plan['conformidade_projetada_pct']:.1f}% | "
        f"Economia: R$ {plan['economia_total_rs'] / 1e6:.2f} Mi/ano | "
        f"Payback: {plan['payback_meses']:.1f}m | ROI: {plan['roi_ano1_x']:.2f}x"
    )
    print(f"Relatórios visuais salvos em: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()

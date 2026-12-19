# ❄️ PharmaCold Analytics — Indústria Farmacêutica, Cadeia Fria (2°C–8°C) & Validade FEFO (ANVISA RDC 430)

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Vectorized-150458?style=for-the-badge&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-1.26%2B-013243?style=for-the-badge&logo=numpy&logoColor=white)
![Seaborn](https://img.shields.io/badge/Seaborn-300%20DPI%20Charts-4C72B0?style=for-the-badge)
![Plotly](https://img.shields.io/badge/Plotly-Interactive%20Cold%20Chain%20Map-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)
![Pytest](https://img.shields.io/badge/Pytest-10%2F10%20Passed-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
[![CI Pipeline](https://github.com/wendellbarbosacosta-cmyk/pharmacold-coldchain-fefo-projeto/actions/workflows/ci.yml/badge.svg)](https://github.com/wendellbarbosacosta-cmyk/pharmacold-coldchain-fefo-projeto/actions/workflows/ci.yml)
![ANVISA](https://img.shields.io/badge/ANVISA-RDC%20430%2F2020%20%7C%20OMS%20GDP-0D9488?style=for-the-badge)
![PEP 8](https://img.shields.io/badge/Code%20Style-PEP%208-10B981?style=for-the-badge)

> **Projeto Executivo de Data Analytics em Supply Chain Farmacêutico & Garantia da Qualidade (Cold Chain).** Auditoria de **500 rotas farmacêuticas** (130.174 embarques/ano e R$ 17,83 bilhões/ano em valor de carga) nos 5 principais corredores brasileiros, diagnosticando conformidade térmica de **95,1%** (abaixo da régua ANVISA RDC 430 de **>= 98,0%**), dreno evitável de **R$ 721,00M/ano** e **Plano Cadeia Fria 4.0** com retorno em **7,7 meses** e **ROI de 1,55x** no Ano 1.

---

## 📌 1. Contexto do Problema de Negócio

Operadores logísticos farmacêuticos e laboratórios de alta complexidade operam sob a **ANVISA RDC 430/2020 (e RDC 653/2022)** e o padrão internacional **OMS GDP (Good Distribution Practices)**. Qualquer excursão de temperatura fora da janela controlada (**2°C a 8°C** para termolábeis ou **15°C a 25°C** para estéreis) exige quarentena imediata e descarte sanitário (PGRSS).

Na operação auditada, três falhas estruturais drenam **R$ 721,00 milhões/ano** diretamente do EBITDA:
1. **Excursões Térmicas em Trânsito (R$ 344,60M/ano · 47,8% do dreno):** 6.221 excursões térmicas anuais causadas por dependência de dataloggers passivos USB e caixas EPS com gelox comum em rotas longas (> 36h).
2. **Descarte por Vencimento / Quebra de FEFO (R$ 249,44M/ano · 34,6%):** taxa média de vencimento de 2,69%, com 139 rotas em **Perda Crítica (> 3,5%)** por ausência de giro *First-Expired, First-Out* e estoques bloqueados com validade residual < 90 dias.
3. **Multas e Ruptura de Abastecimento Hospitalar (R$ 126,96M/ano · 17,6%):** nível de serviço **OTIF Farma em 92,2%** (215 rotas abaixo de 90%), penalizando contratos com redes hospitalares e clínicas oncológicas.

---

## 🎯 2. Regras de Negócio & KPIs Principais Analisados

| Indicador Executivo | Baseline Atual | Meta ANVISA / Mercado | Classificação & Regra de Negócio |
| :--- | :---: | :---: | :--- |
| **Conformidade Térmica RDC 430** | **95,1%** | **>= 98,0%** | Conforme (>= 98%) · Atenção (93%–98%) · Crítico (< 93%, **152 rotas**) |
| **Dreno Farmacêutico Evitável / Ano** | **R$ 721,00M** | Redução >= 65% | Excursões (R$ 344,60M) + FEFO (R$ 249,44M) + OTIF (R$ 126,96M) |
| **Taxa de Vencimento (Giro FEFO)** | **2,69%** | **<= 1,50%** | Saudável (<= 1,5%) · Short-Life (1,5%–3,5%) · Crítico (> 3,5%, **139 rotas**) |
| **Nível de Serviço OTIF Farma** | **92,2%** | **>= 96,0%** | Excelência (>= 96%) · Atenção (90%–96%) · Ruptura (< 90%, **215 rotas**) |
| **Excursões Térmicas / Ano** | **6.221** | Queda >= 65% | Trânsito > 36h gera **18,7** excursões/rota vs **6,7** em <= 20h (**2,8x**) |
| **Cobertura Telemetria IoT 4G + PCM** | **43,4%** | >= 85% das rotas frias | **217/500 rotas** digitalizadas entregam **98,5%** conf. vs **92,3%** passivo |

---

## 📊 3. Storytelling Executivo & Principais Insights Visuais (Q1–Q3)

### 🔍 Q1 — Onde está concentrado o dreno evitável de R$ 721,00M/ano entre linhas terapêuticas e corredores?
- **Cadeia Fria 2°C–8°C domina 82,9% do dreno (R$ 597,87M/ano):** Oncológicos & Imunobiológicos (R$ 246,54M | 94,8% conf.) e Vacinas & Insulinas Termolábeis (R$ 220,12M | 95,1% conf.) somam sozinhas **64,7% (R$ 466,66M)** das perdas totais.
- **Disparidade Geográfica:** O Eixo Norte & Nordeste Litoral (R$ 195,91M | 92,9% conf. | 3,83% venc. | 89,0% OTIF) e o Corredor Rio–Minas (R$ 174,33M | 94,8% conf.) concentram mais da metade das perdas, em contraste com o benchmark Hub Biopharma Grande SP & Campinas (97,0% conf. | 1,53% venc. | 95,0% OTIF | 65,5% IoT+PCM).

### 🔍 Q2 — Qual o impacto comprovado da Telemetria IoT 4G + PCM, do trânsito > 36h e da quebra de FEFO (> 3,5%)?
- **Prova Causal IoT 4G + Embalagens PCM:** As 217 rotas com monitoramento ativo em tempo real operam em **98,5% de conformidade térmica** (já dentro da meta ANVISA!) e **97,3% de OTIF**, contra **92,3%** e **88,1%** nas 283 rotas com datalogger passivo (**+6,2 p.p. em conformidade**, **+9,2 p.p. em OTIF** e perda por excursão **4,6x menor**: R$ 228,8 mil vs R$ 1,04M/rota).
- **Estresse Térmico (> 36h):** Rotas com trânsito acima de 36 horas sofrem **2,8x mais excursões térmicas** (18,7 vs 6,7 excursões/ano).
- **Quebra de FEFO (> 3,5%):** As 139 rotas em perda crítica desperdiçam **4,8x mais capital** em medicamentos vencidos (R$ 809,3 mil/rota vs R$ 170,1 mil/rota nas saudáveis).

### 🔍 Q3 — Qual combinação de investimentos atinge a Meta ANVISA (>= 98%) com maior retorno já no Ano 1?
O **Plano Cadeia Fria 4.0 (Completo)** atua sobre **349 rotas elegíveis** integrando três frentes:
1. **Telemetria IoT 4G em Tempo Real + Embalagens Qualificadas PCM:** +R$ 214,89M/ano
2. **Motor FEFO Preditivo (WMS) + Liquidação Short-Life (< 90 dias):** +R$ 139,18M/ano
3. **Torre de Controle Fria 24/7 + Cross-Docking Refrigerado (2°C–8°C):** +R$ 137,93M/ano

- **Resultado Consolidado (Ano 1):** Conformidade sobe de **95,1% → 98,3%** (**Meta ANVISA >= 98% atingida**), vencimento FEFO cai para **1,69%**, OTIF sobe para **96,3%**, evitando **4.219 excursões térmicas/ano**. Economia bruta de **R$ 492,00M/ano** sobre CAPEX de **R$ 316,59M** → **Ganho Líquido de +R$ 175,41M no Ano 1**, **Payback em 7,7 meses** e **ROI de 1,55x**.

---

## 📊 4. Relatórios Visuais Gerados pelo Pipeline

### Dreno Farmacêutico Anual & Conformidade por Linha Terapêutica
![Dreno por Linha Terapêutica](./relatorios_pharma_coldchain/q1_dreno_por_linha_terapeutica.png)

### Tempo de Trânsito (h) × Conformidade Térmica ANVISA RDC 430
![Trânsito vs Conformidade IoT](./relatorios_pharma_coldchain/q2_transito_vs_conformidade_iot.png)

> 📊 **Matriz Interativa de Risco Térmico & FEFO:** Abra [`q3_matriz_interativa_pharmacold.html`](./relatorios_pharma_coldchain/q3_matriz_interativa_pharmacold.html) no navegador para explorar o gráfico Plotly Dark (*Tempo em Trânsito × Conformidade Térmica × Dreno R$*).

---

## 🛠️ 5. Como Executar o Pipeline Python (PEP 8)

```bash
# 1. Clonar o repositório dedicado
git clone https://github.com/wendellbarbosacosta-cmyk/pharmacold-coldchain-fefo-projeto.git
cd pharmacold-coldchain-fefo-projeto

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Executar a suíte completa de testes unitários (10 testes ANVISA RDC 430)
pytest -v

# 4. Executar o pipeline analítico (gráficos 300 DPI + matriz HTML Plotly)
python pipeline_pharma_coldchain_analytics.py
```

---

## 🚀 6. Próximos Passos (Fase 2 do Projeto)

1. **Predição de Excursão Térmica em Tempo Real (Streaming IoT + XGBoost):** Ingerir sensores 4G/BLE via Kafka/MQTT combinados com previsão meteorológica por trecho para disparar alertas de intervenção preventiva 4 horas antes do rompimento de 8,0°C.
2. **Alocação Dinâmica FEFO Multi-CD (Programação Linear / OR-Tools):** Redistribuir automaticamente lotes com validade entre 90 e 150 dias para hospitais de alto giro, zerando descartes classe I (PGRSS).
3. **Integração SNCM / Rastreabilidade Serializada ANVISA:** Ligar cada caixa qualificada PCM ao código DataMatrix 2D do lote para auditoria regulatória instantânea e liberação automática de quarentena via curvas de estabilidade (MKT — Mean Kinetic Temperature).
4. **Otimização de Roteirização Refrigerada & ESG:** Substituição gradual de embalagens descartáveis EPS por sistemas reutilizáveis PCM com logística reversa, reduzindo custos por embarque e emissões de CO2e em relatórios ESG farmacêuticos.

---

## Autor

**Wendell Barbosa Costa**  
Data Analyst  
GitHub: [@wendellbarbosacosta-cmyk](https://github.com/wendellbarbosacosta-cmyk)

---

## Auditoria e Certificação Técnica (19/12/2026)

- **Vetorização Integral (NumPy / Pandas):** Substituição completa do gerador LCG/loop em `build_pharma_dataset` e do loop `itertuples` em `simulate_coldchain_plan` por operações vetorizadas (`np.select`, `np.where`, `np.clip`, `np.rint`), com configuração imutável via `@dataclass(frozen=True)` (`ColdChainPlanConfig`).
- **Preservação da Base & Proteção Booleana:** Adição de `load_or_generate_dataset` para carregar `dataset_pharma_coldchain_fefo.csv` sem sobrescrita destrutiva e conversão explícita `.astype(bool)` para `possui_telemetria_iot_pcm`.
- **Qualidade, Visual & CI/CD:** Adição de backend headless `matplotlib.use("Agg")`, proteção UTF-8 em `stdout`, gráficos Seaborn 300 DPI com rótulos ponderados, **10 testes unitários** aprovados em **Pytest** e workflow automatizado no **GitHub Actions**.

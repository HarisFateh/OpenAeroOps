# OpenAeroOps

Open-source AI, predictive analytics and mathematical optimization for aviation operational intelligence and disruption management.

![OpenAeroOps research framework: aviation and weather inputs, integrated dataset, planned prediction and optimization](assets/research_framework.svg)

## Research objectives

OpenAeroOps investigates airport operational reliability through statistical learning, machine learning, simulation and optimization. The initial case study is Helsinki Airport (EFHK), with European airport data providing comparative context.

## Research status — 7 December 2026

Initial acquisition and file-level readability and date validation completed on CSC Roihu. The integrated Helsinki airport-day dataset has now been constructed successfully. Predictive model evaluation remains pending.

| Measure | Observed value |
|---|---:|
| EUROCONTROL annual data files | 35 |
| Helsinki METAR annual data files | 7 |
| Source-table records across all files | 3,851,783 |
| Helsinki METAR observation rows | 121,449 |
| Helsinki traffic and departure-delay calendar days | 2,496 |
| Invalid Helsinki timestamps | 0 |

Aviation traffic and departure delay coverage: January 2020 through October 2026. Slot adherence extends through 15 November 2026; weather extends through 6 December 2026. Initial validation ran on CSC Roihu (Slurm job 3743547). Counts are table rows, not unique flights; detailed missingness and key uniqueness checks remain necessary.

![Confirmed data coverage and Helsinki pilot findings](results/figures/data_evidence.svg)

### Integrated Helsinki dataset

The integration run (CSC Roihu Slurm job 3743904) produced **2,496 daily observations and 18 columns**, from 2020-01-01 to 2026-10-31 inclusive.

| Quality measure | Result |
|---|---:|
| Valid daily departure-delay targets | 2,496 / 2,496 |
| Days with weather observations | 2,496 / 2,496 |
| Missing temperature, wind-speed or visibility aggregates | 0 |
| Missing reported daily maximum gust | 2,036 days (81.57%) |

Gust missingness is preserved. Complete daily aggregates do not imply that every original METAR observation is complete.

- [Integration quality report (transcribed from the Roihu output)](results/helsinki_daily_quality.json)
- [Exploratory analysis script](scripts/analyze_helsinki.py) — annual weighted delay, delay time series, monthly heatmap and observed weather associations. Execution and publication of these figures are pending.

### 2025 Helsinki pilot

| Measure | Value |
|---|---:|
| Covered departures | 77,666 |
| Total reported pre-departure delay (minutes) | 841,612.82 |
| Weighted mean delay per covered departure (minutes) | 10.84 |
| METAR observation rows | 17,512 |

Results are transcribed from the actual research terminal output. They describe airport-level operations, not individual airlines. No trained-model performance or causal effects are claimed.

## Data sources

- [EUROCONTROL data catalogue](https://ansperformance.eu/csv/)
- [IEM Finnish airport METAR archive](https://mesonet.agron.iastate.edu/request/download.phtml?network=FI__ASOS)

## Methodology and roadmap

1. Audit data quality and airport-day key uniqueness.
2. Integrate airport traffic, reported delay and UTC daily weather features.
3. Produce descriptive statistics and scientific visualizations.
4. Benchmark historical mean, persistence, regularized regression and gradient boosting using chronological splits (2020–2024 training, 2025 validation, available 2026 testing).
5. Evaluate uncertainty and disruption-risk calibration.
6. Investigate simulated optimization-based recovery decisions.

The delay target is total reported pre-departure delay divided by covered departures. Missing delays are not zero. Day-ahead forecasts must exclude realized same-day weather and traffic, and account for reporting latency.

## License and scope

MIT software license. Upstream data is subject to its own terms; raw datasets are not redistributed. Independent research, not a safety-certified or operational airline product.

## Reproduce the research

- [Data provenance](docs/data_sources.md)
- [Experimental methodology](docs/methodology.md)
- [Dated research log](docs/research_log.md)
- [Acquisition and pilot results](results/acquisition_summary.csv)
- [42-file validation report](results/validation_reported_2026-12-07.csv)

From the repository root, using Python 3.12:

```bash
pip install -r requirements.txt
export AERO_ROOT=/path/to/research/workspace
python scripts/download_data.py
python scripts/validate_data.py
python scripts/build_helsinki.py
python scripts/analyze_helsinki.py
```

On CSC Roihu use the existing Python data module and a CPU compute allocation for full processing. Skip acquisition if the source files are already present. The integration script writes `data/processed/helsinki_daily.parquet` and `results/helsinki_daily_quality.json` under the research workspace. The integration script has been executed successfully on the actual Roihu dataset; the expanded validator and new exploratory analysis script have not yet been run there. The architecture figure describes planned analytics and optimization, not completed features. The reported validation CSV was transcribed from the earlier successful Roihu run.

## Forecast benchmark v1

The [training script](scripts/train_forecast.py) is implemented; execution on the real Helsinki data is pending. It compares historical baselines, Ridge, Random Forest, histogram gradient boosting, XGBoost and LightGBM across calendar-only, lagged-weather and assumed 30-day operational-archive availability scenarios. A shared warm-up exclusion ensures comparable evaluation dates. Training uses 2020–2024, selection uses 2025 validation MAE, and models are refitted through 2025 before evaluation on the available 2026 test period.

The prediction cutoff is midnight UTC on the target day. Historical weather is lagged by at least two days; archived operational variables are lagged by at least 30 days. Actual archive reporting latency is unknown, so this is a retrospective benchmark rather than a verified operational forecast. Test metrics must not drive further tuning of this benchmark.

```bash
python scripts/train_forecast.py
```

Metrics, validation winners and figures are saved to `$AERO_ROOT/results/forecast_v1/`; selected models are saved locally under `$AERO_ROOT/models/forecast_v1/`. The existing small daily dataset is appropriate for CPU models; larger multi-airport and flight-level experiments are planned before GPU-intensive training.

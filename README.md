# AVIOGNOST

**Aviation Intelligence, Simulation & Optimization Research**

AVIOGNOST is an evolving research platform for understanding, forecasting and improving aviation operations. It combines flight-level data engineering, trajectory learning, spatiotemporal network modelling, operational simulation and constrained decision optimization.

> **Project transition:** AVIOGNOST is the new working identity for the research codebase previously presented as OpenAeroOps. Existing code, experiments, results and commit history are retained. The name is a working project identity, not a claim of trademark or domain clearance.

![AVIOGNOST aviation intelligence research framework](assets/research_framework.svg)

## Research vision

Move from airport-day descriptive analytics towards a reproducible, flight-level aviation intelligence system:

1. **Aviation data foundation** — acquire, validate and link flight, trajectory, weather, airport, route and airspace data.
2. **Predictive intelligence** — estimate arrival-time deviation, trajectory evolution, congestion and disruption risk using transparent baselines and carefully validated machine learning.
3. **Network intelligence** — represent airports, flights, aircraft, sectors, routes and weather as a time-dependent aviation network.
4. **Operational digital twin** — replay historical operations and test clearly specified capacity, weather, airspace and aircraft-rotation scenarios.
5. **Decision optimization** — evaluate feasible recovery and resource-allocation policies against operational constraints and measurable outcomes.

The first geographic focus remains Finland and Helsinki, with European multi-airport data used for broader validation where source coverage permits.

## Research principles

- **Data before model scale:** inspect a representative sample, schema, coverage, licence and storage footprint before large acquisition or GPU training.
- **No leakage:** every prediction task must declare its decision time and use only information genuinely available by that cutoff.
- **Strong baselines first:** compare neural models with historical, statistical and gradient-boosting baselines on identical eligible examples.
- **Chronological evaluation:** preserve untouched future test periods; use airport or region holdouts to test transfer.
- **Evidence over claims:** report missingness, exclusions, uncertainty, negative results, seeds, versions and provenance.
- **Simulation is not deployment:** distinguish retrospective replay, simulated policy performance and operationally validated outcomes.
- **Respect source terms:** raw third-party data and restricted derivatives remain private; publish code and only permitted aggregates.

## Current research baseline

The repository already contains Helsinki airport-day forecasting, European multi-airport neural benchmarks, Finnish weather-event modelling, passenger-demand forecasting, a monitoring-allocation prototype and a local research dashboard. Their measured results and limitations are documented below and in the research log.

**Next strategic priority:** obtain and inspect a representative sample from the [EUROCONTROL Aviation Data Repository for Research (ADRR)](https://www.eurocontrol.int/dashboard/aviation-data-research). ADRR access requires OneSky Online registration, a subscription request and acceptance of its research terms. No ADRR data acquisition or flight-level model is claimed as completed in this repository yet.

## Start here

- [Research strategy and staged roadmap](docs/strategy.md)
- [System architecture](docs/architecture.md)
- [ADRR data acquisition runbook](docs/data_acquisition_runbook.md)
- [CSC Roihu and Allas compute/storage plan](docs/compute_and_storage.md)
- [Data sources and provenance](docs/data_sources.md)
- [Experimental methodology](docs/methodology.md)
- [Dated research log](docs/research_log.md)

## Research environment

The active compute project remains **CSC project 2023075**. Existing OpenAeroOps directories and environments are not deleted or moved by this documentation transition. New flight-level data work will use a separate AVIOGNOST workspace under the same project, subject to current project quota and allocation checks. Raw and inactive data belong in approved private storage such as Allas; Roihu scratch is working space, not a backup.

## Scope and status

AVIOGNOST is an independent research and decision-support project. It is not a certified air traffic management system, flight-safety product or operational airline tool. No causal, safety or economic benefit is claimed without appropriate evidence.

---

## Verified research baseline (latest detailed results: 7 December 2026)

Initial acquisition and file-level readability and date validation completed on CSC Roihu. The integrated Helsinki airport-day dataset has now been constructed successfully. Initial exploratory analysis and chronological CPU forecasting benchmark completed.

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
- [Exploratory analysis script](scripts/analyze_helsinki.py) — annual weighted delay, delay time series, monthly heatmap and observed weather associations. Executed on Roihu; the annual figure and summary below are transcribed from the reported output.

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

On CSC Roihu use the existing Python data module and a CPU compute allocation for full processing. Skip acquisition if the source files are already present. The integration script writes `data/processed/helsinki_daily.parquet` and `results/helsinki_daily_quality.json` under the research workspace. The integration script has been executed successfully on the actual Roihu dataset; the exploratory analysis and CPU forecasting scripts have also run successfully; the expanded validator remains pending. The architecture figure describes planned analytics and optimization, not completed features. The reported validation CSV was transcribed from the earlier successful Roihu run.

## Forecast benchmark v1

The [training script](scripts/train_forecast.py) was executed successfully on CSC Roihu (job 3744085). It compares historical baselines, Ridge, Random Forest, histogram gradient boosting, XGBoost and LightGBM across calendar-only, lagged-weather and assumed 30-day operational-archive availability scenarios. A shared warm-up exclusion ensures comparable evaluation dates. Training uses 2020–2024, selection uses 2025 validation MAE, and models are refitted through 2025 before evaluation on the available 2026 test period.

The prediction cutoff is midnight UTC on the target day. Historical weather is lagged by at least two days; archived operational variables are lagged by at least 30 days. Actual archive reporting latency is unknown, so this is a retrospective benchmark rather than a verified operational forecast. Test metrics must not drive further tuning of this benchmark.

```bash
python scripts/train_forecast.py
```

Metrics, validation winners and figures are saved to `$AERO_ROOT/results/forecast_v1/`; selected models are saved locally under `$AERO_ROOT/models/forecast_v1/`. The existing small daily dataset is appropriate for CPU models; larger multi-airport and flight-level experiments are planned before GPU-intensive training.

### Measured results

![Annual weighted departure delay](results/figures/annual_delay_reported.svg)

Across 2,496 days, 431,153 covered departures generated 4,813,621.61 reported delay minutes (weighted mean 11.16 minutes). The daily median was 9.46 minutes and the 90th percentile 17.44 minutes. Weather Spearman correlations were weak (absolute coefficients at most 0.132 among the four reported variables); these are descriptive associations, not causal estimates.

![Chronological forecast benchmark](results/figures/forecast_benchmark.svg)

| Model selected on validation | Test MAE (min) | Test RMSE (min) |
|---|---:|---:|
| Historical mean | 3.9980 | 5.7303 |
| Calendar XGBoost | 3.4659 | 4.8763 |
| Calendar + lagged weather Random Forest | 3.3313 | 4.5855 |
| Delayed archive XGBoost | 3.4753 | 4.6705 |

The weather model reduced MAE by approximately 16.7% relative to the selected historical-mean baseline. The archive Random Forest scored 3.1731 on the test set but was not selected on validation. Do not select or tune on the test period. Reporting latency is not verified; these are retrospective benchmarks.

- [Annual summary](results/helsinki_annual_reported.csv)
- [EDA summary](results/helsinki_eda_summary.json)
- [Validation-selected models](results/forecast_v1/validation_winners_reported.csv)
- [All test metrics](results/forecast_v1/test_metrics_reported.csv)

The tables and figures are reconstructed from the printed experiment summaries; original machine-generated artifacts remain on Roihu.

## European multi-airport GPU benchmark

The [preparation script](scripts/prepare_multi_airport.py) audits 776,115 source departure-delay rows and creates exact-date lagged features. The [GPU script](scripts/train_multi_airport_gpu.py) trains airport-embedding neural networks against an airport-specific historical mean baseline. Calendar-only and delayed-archive models are evaluated separately, on common eligible rows. Archive availability at 60 days is assumed, not verified. Weather is not yet incorporated into the European model. Validation selects the stopping epoch; test results are descriptive and must not be used for tuning. This is a new benchmark with different feature availability and coverage; direct comparisons to the Helsinki CPU experiment require matched dates and protocols.

On Roihu CPU:
```bash
python scripts/prepare_multi_airport.py
```
On Roihu GPU, using the CSC python-pytorch module and a Slurm GPU allocation:
```bash
python scripts/train_multi_airport_gpu.py
```
The initial training run completed on NVIDIA GH200 (Roihu job 3744451, PyTorch 2.13.0+cu130). Training outputs and checkpoints remain in the project workspace. Use private project Allas storage for research snapshots; public redistribution requires checking upstream terms.

### First GPU training results

![Multi-airport validation learning curves](results/figures/gpu_learning_curves.svg)

The preparation run retained 206,355 examples across 95 airports (147,578 training, 33,296 validation, 25,481 test). Of 776,115 source rows, only 219,298 passed initial validity checks; this substantial exclusion requires a dedicated audit before generalizing the findings.

| Neural network | Validation MAE | Test MAE | Test RMSE | Helsinki test MAE |
|---|---:|---:|---:|---:|
| Calendar + airport embeddings | 5.2026 | 5.6928 | 16.6206 | 3.8768 |
| Calendar + delayed operational archive | 5.3674 | 5.9607 | 16.5851 | 3.8134 |

All metrics are in minutes. The calendar model has lower pooled validation MAE; delayed archive features did not improve pooled test MAE. These GPU models do not use weather. The Helsinki-specific CPU benchmark achieved a lower Helsinki test MAE, but training protocols and features differ. The full local summary subsequently confirmed the airport-mean baseline test MAE of 6.666769 minutes; calendar and delayed-archive neural networks reduced this by 14.61% and 10.59%, respectively. High pooled RMSE motivates a tail-error and per-airport analysis. Operational archive latency remains an assumption.

- [GPU metrics](results/multi_airport_gpu_v1/metrics_reported.csv)
- [Learning curve data](results/multi_airport_gpu_v1/learning_curves_reported.csv)
- [Run provenance](results/multi_airport_gpu_v1/run_reported.json)

An initial Allas snapshot was confirmed by the researcher. Later experiment artifacts still need a fresh backup.

## Finland flight-network expansion

Acquisition completed for all 57 monthly OPDI flight lists (January 2022–September 2026): 72,267,151 source rows and 739,028 Finland-connected rows before deduplication and coverage validation. Fourteen Finavia traffic-statistics workbooks were also acquired, including historical airport statistics for 1998–2025. Regional METAR acquisition completed: 140 files, 2,421,171 observation rows, all 20 selected stations.

| Year | Finland-connected source rows |
|---|---:|
| 2022 | 139,520 |
| 2023 | 149,190 |
| 2024 | 163,588 |
| 2025 | 162,501 |
| 2026 (Jan–Sep) | 124,229 |

See the [reported monthly acquisition counts](results/finland/opdi_monthly_coverage_reported.csv), [flight-network integration script](scripts/build_finland_network.py) and [Finavia workbook inspection script](scripts/inspect_finavia.py). Initial network integration completed (Roihu job 3744905). OPDI observation records are not official complete traffic counts or scheduled delay labels. First/last detection span is not actual gate-to-gate duration. Airport coverage, duplicate keys and missing observations require validation.

### Finnish network coverage and data quality

Initial route integration retained 496,363 two-endpoint flight-day records, including 45,389 domestic records and 2,335 distinct directional origin–destination pairs. The 242,665 excluded rows had invalid endpoint keys or scope. Some airports have very low or zero observed movements, which cannot be treated as true traffic counts. The 34,680 airport-day grid contains 22,409 days with zero observed movements under the two-endpoint rule.

All 20 selected Finnish airport weather stations have observations, but some station-years have gaps. See the [weather acquisition summary](results/finland/metar_acquisition_reported.json), [network audit](results/finland_network_v1/audit_reported.json), and [airport counts](results/finland_network_v1/airport_summary_reported.csv).

Next: [retain valid individual endpoints and reconcile with official Finavia statistics](scripts/reconcile_finland_traffic.py), and [aggregate national METAR data](scripts/build_finland_weather.py). Both scripts completed successfully (Roihu jobs 3745043 and 3745044). Regional delay labels remain unavailable; official monthly movements and OPDI observed movements must not be interpreted as delays. No regional forecasting performance is claimed.

### National data quality and next experiments

![OPDI coverage comparison](results/figures/finland_coverage_comparison.svg)

Endpoint-preserving integration retained all 739,028 Finland-connected rows and yielded observations at 19 selected airports. Comparison against 162 official airport-months reveals major regional coverage gaps: Helsinki's observed/all-movement ratio is 93.5%, but several regional airports have zero observed movements in matched 2026 months despite nonzero Finavia counts. Sources: OPDI and Finavia Corp. These ratios are not detection probabilities. The official workbook parser extracted 4,812 records. Daily METAR aggregation produced 50,640 airport-days with reports on 50,490 (99.70%).

- [Official traffic comparison](results/finland_network_v2/comparison_reported.csv)
- [Weather aggregation quality](results/finland_weather_v1/quality_reported.json)
- [GPU weather-event benchmark](scripts/train_finland_weather_gpu.py): GRU and Transformer compared with airport-month climatology and lag-2 persistence, using only historical weather through day t-2. The event is a research proxy (observed visibility below 1 km or maximum wind at least 15 m/s), not an operational threshold or delay label.
- [Official monthly passenger acquisition](scripts/download_statfin_passengers.py) and [forecast benchmark](scripts/train_finland_passengers.py): Statistics Finland table 12ib, chronological evaluation with seasonal-naive baseline and validation-based selection. Monthly reporting latency and revisions are assumed, not independently verified.

New benchmark scripts are implemented but execution is pending. Regional flight-delay labels remain unavailable.

### Finnish weather-event GPU results

![GRU and Transformer validation learning curves](results/figures/finland_weather_learning.svg)

Roihu GH200 job 3745148 trained on 36,094 eligible airport-days, validated on 7,291 and evaluated on 6,800. The GRU was selected on 2025 validation Brier score (0.110475). On 2026 data it achieved Brier 0.106106, average precision 0.236752 and ROC-AUC 0.680841 versus climatology 0.108426, 0.202072 and 0.644488, respectively. Relative Brier improvement is about 2.14%; statistical significance has not been established. The Transformer achieved Brier 0.106289. These are meteorological proxy outcomes, not flight-disruption forecasts.

- [Reported weather metrics](results/finland_weather_gpu_v1/metrics_reported.csv)
- [Training curves](results/finland_weather_gpu_v1/learning_curves_reported.csv)
- [Spatiotemporal graph benchmark](scripts/train_finland_weather_graph_gpu.py) (new, unexecuted): training-only weather-correlation adjacency, matched isolated-GRU ablation and climatology. Same cohort as v1; reused 2026 evaluation is exploratory, not a fresh independent test.
- [Monitoring allocation prototype](scripts/optimize_weather_monitoring.py) (new, unexecuted): fixed hypothetical five-airport daily monitoring budget, binary optimization of predicted hazard coverage. Retrospective observation eligibility is used for evaluation; not a flight recovery or deployable staffing model.

Official monthly passenger acquisition and forecasting completed.

### Graph learning, passenger demand and monitoring allocation

| Weather model | 2026 Brier | Average precision | ROC-AUC |
|---|---:|---:|---:|
| Climatology | 0.108426 | 0.202072 | 0.644488 |
| Isolated GRU | 0.106286 | 0.234812 | 0.681047 |
| Graph GRU | 0.105792 | 0.245687 | 0.683638 |

Graph GRU was selected on 2025 validation (Brier 0.110400, epoch 13); the matched isolated model selected epoch 21. Graph Brier improvement over climatology is 2.43%, and over isolated GRU 0.46%. This is single-seed exploratory comparison on reused 2026 data, not a new held-out evaluation or evidence of operational safety.

Statistics Finland table 12ib returned 1,880 monthly observations (20 airports, 94 months, 2019-01 through 2026-10, no missing passenger counts). Seasonal naive was selected on validation, with test pooled WAPE 6.67% and airport-macro WAPE 110.68%. Random Forest test pooled WAPE was 11.95%, macro WAPE 33.80%; it was not selected on validation. Jobs 3745152 and 3745226 reported identical metrics.

The five-slot monitoring optimization (job 3745221) captured 295 of 870 observed events for climatology and 294 for Graph GRU across 1,700 slots each. The model's improved probabilistic score did not translate into improved capture under the chosen budget. No operational or economic benefit is claimed.

- [Graph metrics](results/finland_weather_graph_v1/metrics_reported.csv)
- [Passenger metrics](results/finland_passengers_v1/metrics_reported.csv)
- [Monitoring metrics](results/finland_monitoring_v1/metrics_reported.csv)
- [European baseline](results/multi_airport_gpu_v1/baseline_reported.csv)

### Interactive local research dashboard

Run `python3 scripts/build_dashboard.py` with `AERO_ROOT` set and all completed experiment outputs present. The script generates a standalone HTML dashboard in `$AERO_ROOT/results/dashboard/index.html`. It includes delay benchmarks, passenger metrics, weather-model comparison, airport coverage and a retrospective date/model/budget monitoring replay. The browser uses sorting to solve the uniform-cost allocation; ties may differ from the MILP solver. No network service, live data or model inference is involved. Keep the generated HTML private pending source redistribution review. The dashboard implementation has not yet been tested on the actual Roihu artifacts. Cloud deployment remains pending.

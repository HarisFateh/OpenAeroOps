# Research log

## 2026-12-07 — Initial data acquisition

- CSC Roihu workspace and Python data environment established.
- Three 2025 pilot aviation files acquired and inspected. Airport traffic and all-cause departure delay tables had no duplicate airport-date keys in the initial check. Arrival ATFM was readable using Latin-1 fallback after UTF-8 and CP1252 decoding errors.
- Helsinki had 365 departure-delay reporting days in the 2025 pilot and a weighted mean of 10.84 minutes per covered departure.
- All 35 expected EUROCONTROL annual files downloaded for 2020–2026, with no reported failures.
- Seven EFHK weather files acquired, containing 121,449 observation rows before quality filtering.

## 2026-12-07 — Historical readability and date validation

Slurm job 3743547 completed initial checks of all 42 files: 3,851,783 total source rows and no invalid Helsinki timestamps. Traffic and all-cause departure-delay archives cover 2,496 Helsinki days through 2026-10-31. The 2026 weather and slot-adherence archives extend beyond the common aviation window.

Evidence: terminal output from research runs, transcribed in results/acquisition_summary.csv and results/validation_reported_2026-12-07.csv. The original machine-generated report remains on Roihu. This is not yet a full duplicate, missingness or reporting-quality audit. No integrated dataset or machine learning experiment has yet been evaluated.

## 2026-12-07 — Integrated Helsinki dataset

Slurm job 3743904 successfully created the airport-day Parquet dataset from 2020-01-01 through 2026-10-31: 2,496 rows and 18 columns. All dates had valid delay targets and weather observations. The daily reported maximum gust field was missing on 2,036 days; it was retained as missing. All other integrated fields had zero missing values. See results/helsinki_daily_quality.json (transcribed from the printed run summary).

Published the research framework and descriptive acquisition figure. Added an exploratory analysis script to generate historical delay and observed-weather figures; it has not yet been executed on Roihu. Predictive models and operational optimization remain planned.

## 2026-12-07 — EDA and CPU forecasting

EDA jobs 3743992 and 3744055 completed, with 431,153 covered departures and 11.1645 weighted delay minutes. CPU forecast job 3744085 completed. Validation-selected calendar and lagged-weather Random Forest achieved test MAE 3.3313 minutes on 304 days versus 3.9980 for the selected historical mean baseline. All reported test metrics are archived; no retrospective test-set model selection. Published summary figures reconstructed from printed output. European GPU preparation and neural training scripts added; actual GPU execution and private Allas backup are pending.

## 2026-12-07 — European neural forecasting

Preparation job 3744230 produced 206,355 examples across 95 airports. Initial validity filtering retained 219,298 of 776,115 source rows; reasons for exclusions remain to be audited. GH200 job 3744451 completed both neural models, selecting calendar epoch 22 and delayed archive epoch 14 by pooled validation MAE. Pooled test MAE was 5.6928 and 5.9607 minutes, respectively. Helsinki test MAE was 3.8768 and 3.8134 minutes. Metrics and learning curves were transcribed from the run output. Baseline scores must be retrieved from the full summary; no improvement over the European baseline is claimed. Allas access was reported working after earlier authentication errors; completed snapshot upload has not been verified.

## 2026-12-07 — Finland flight-network data acquisition

OPDI pilot job 3744783 succeeded. Full acquisition retained 739,028 Finland-connected source rows from 72,267,151 European rows across 57 monthly files (2022-01 to 2026-09). Finavia acquisition obtained 14 official Excel workbooks. Monthly counts were transcribed from researcher stdout. The network integration and Finavia schema inspection scripts are published but untested on the actual inputs. METAR acquisition continues. Scheduled flight delay labels for regional airports remain unavailable.

## 2026-12-07 — Finnish national data reconciliation and weather-event GPU benchmark

Reconciliation job 3745043 retained 739,028 endpoint records, extracted 4,812 official Finavia statistics and matched 162 airport-months. OPDI coverage remains inadequate at several regional airports. Weather aggregation job 3745044 produced 50,640 airport-days with reports on 50,490. GPU job 3745148 trained GRU and Transformer; validation-selected GRU achieved test Brier 0.106106 versus climatology 0.108426. Results and figures are transcribed from researcher stdout. A weather correlation graph ablation and illustrative monitoring-allocation optimization are implemented but not yet run. The existing 2026 evaluation period will be reused only for exploratory model comparison. Passenger experiment results remain pending.

## 2026-12-07 — Graph, demand and decision-support benchmarks

Graph job 3745213 selected Graph GRU on validation; test Brier 0.105792 and AP 0.245687 on 6,800 airport-days. Isolated GRU test Brier 0.106286. Reused 2026 period and single-seed design limit inference. Official passenger acquisition returned 1,880 observations; jobs 3745152 and 3745226 reproduced the same metrics, with seasonal naive selected on validation. Monitoring job 3745221 captured 295 events for climatology versus 294 for Graph GRU at equal budget. European baseline summary confirmed pooled test MAE 6.666769. An earlier Allas snapshot was confirmed. New local dashboard builder and template committed; actual artifact execution pending. Only research metrics, not terminal authentication logs, are archived.


## 2026-12-15 — AVIOGNOST strategy transition

The research programme is being repositioned from airport-day forecasting and separate exploratory benchmarks towards a flight-level aviation intelligence platform. AVIOGNOST is the new working identity for the existing OpenAeroOps codebase; historical commits, datasets and results are retained. Formal trademark/domain clearance remains outstanding.

The next priority is a small, authorised EUROCONTROL ADRR sample. Full acquisition, flight-level schema, trajectory models, digital-twin implementation and new GPU training are not yet completed. The strategy requires source-term review, sample validation, storage estimation and CPU baselines before scaling to GPU workloads. New documentation defines the staged research roadmap, architecture, acquisition runbook and CSC storage/compute plan.

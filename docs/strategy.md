# AVIOGNOST research strategy

**Status:** approved research direction; implementation is staged and evidence-gated.  
**Working identity:** AVIOGNOST (formal trademark/domain clearance remains outstanding).  
**Codebase continuity:** this repository retains the former OpenAeroOps history and existing experiments.

## 1. North-star objective

Develop a reproducible aviation intelligence research platform that connects flight-level observations, trajectories, weather and airspace context to forecasting, historical replay, simulation and constrained operational decision support.

The goal is not to maximize dataset size or neural-network complexity. The goal is to produce measurable improvements over strong baselines, with credible uncertainty estimates and a clear account of data availability.

## 2. Research workstreams

### A. Flight-level data foundation

Acquire a representative sample of EUROCONTROL ADRR after access approval. Inspect the official metadata and terms before designing ingestion. Determine which flight identifiers, timestamps, aircraft attributes, planned/actual trajectory points, route and airspace records are available in the authorised extract.

Link only where stable identifiers and documented temporal/geographic rules support the join. Keep unmatched records and join-quality metrics visible.

### B. Trajectory and arrival intelligence

Candidate research tasks, subject to actual sample fields:

- Predict deviation from a clearly defined filed or scheduled reference time.
- Predict future trajectory segments or route-level features.
- Estimate uncertainty intervals (for example P10, P50 and P90).
- Identify unusual trajectory or route deviations.
- Estimate airport and sector traffic pressure.

Do not call filed-arrival deviation “airline schedule delay” unless the reference is an airline schedule. Define each target precisely.

### C. Spatiotemporal aviation network

Represent the system as a heterogeneous, time-dependent graph. Candidate node types are flights, airports, aircraft, route segments, airspace sectors and weather cells. Candidate edges include origin/destination, consecutive aircraft rotations, sector traversal, route connectivity and spatial/temporal weather exposure.

Begin with interpretable graph features and a simple graph baseline. A heterogeneous temporal graph neural network or graph Transformer is a research candidate, not a predetermined winner.

### D. Operational digital twin

Build a discrete-event historical replay from verified flight events. Add weather, capacity and airspace scenarios only when the necessary inputs and assumptions are documented.

A simulation must be checked against historical aggregates and event timelines before it is used to compare policies. Separate observed facts, modelled states and hypothetical interventions in every output.

### E. Decision optimization

Start with bounded, explainable problems such as airport/sector monitoring allocation or scenario-specific capacity allocation. Progress to aircraft-rotation and recovery optimization only when aircraft linkage, turn-time constraints and relevant operational outcomes are sufficiently complete.

Every optimization experiment must state its objective, decision variables, constraints, feasibility checks, baseline policy and operational metrics. A lower predicted risk score alone is not evidence of operational benefit.

## 3. Staged roadmap and exit gates

| Stage | Work | Exit gate |
|---|---|---|
| 0. Governance | Terms, metadata, source manifest, storage plan | Approved use and reproducible sample |
| 1. Sample audit | Schema, row counts, date range, key uniqueness, missingness | Data-quality report and realistic storage estimate |
| 2. Flight data lake | Immutable raw, normalized tables, provenance | Reproducible ingestion and validation |
| 3. Baselines | Historical/statistical/GBM models | Chronological benchmark on common eligible rows |
| 4. Representation learning | Trajectory encoder and masked/next-step tasks | Improvement over simple trajectory baselines on held-out time |
| 5. Network learning | Temporal graph model and ablations | Added value over non-graph model on matched splits |
| 6. Digital twin | Historical replay and scenario engine | Replay fidelity against observed aggregates/events |
| 7. Optimization | Feasible policies and counterfactual evaluation | Better objective without violating constraints |
| 8. Publication | Reproducibility, permitted outputs, manuscript | Auditable evidence and source-compliant release |

Do not skip an exit gate because GPU capacity is available.

## 4. Model development sequence

1. Build a target and feature availability specification.
2. Create a small, auditable sample dataset.
3. Establish simple baselines (historical, seasonal, linear and tree-based where appropriate).
4. Build trajectory features and a trajectory-only model.
5. Add weather and airspace features in controlled ablations.
6. Add graph structure and compare against a matched non-graph model.
7. Pretrain larger encoders only after the data pipeline and baseline are stable.
8. Calibrate uncertainty and evaluate across airports, seasons and traffic regimes.
9. Repeat key experiments with multiple seeds and retain full provenance.

Use GH200 GPU time for workloads that benefit from parallel tensor computation. Data cleaning, joins, schema checks, geospatial indexing, many simulations and optimization may be more efficient on CPU.

## 5. Evaluation and anti-leakage rules

- Split by time; never randomly mix future records into training.
- Hold out airports or regions where the research question concerns transfer.
- Define prediction cutoffs before feature engineering.
- Use only features available at the prediction cutoff; distinguish actual weather from archived forecasts and retrospective reanalysis.
- Report MAE, RMSE, tail errors and quantile loss for continuous targets; use Brier score, precision-recall and calibration for risk probabilities.
- Compare models on the same eligible examples and report the excluded population.
- Do not use the already reported 2026 test results from earlier experiments for tuning new versions of those same benchmarks.
- Report per-airport and pooled results; large airports must not hide weak regional performance.
- Report uncertainty and multiple seeds for high-capacity models.

## 6. Research novelty

Potential contribution areas to investigate are trajectory-informed network forecasting, uncertainty-aware cross-airport transfer, operationally constrained simulation and prediction-to-optimization evaluation. These are hypotheses for a literature review, not novelty claims. Complete a focused review and define a precise research question before describing any method as new.

## 7. Data governance

ADRR and other third-party sources must be used under their current terms. Keep raw source files and restricted derived data private. Record source, version, acquisition date, terms, checksum, schema and transformation history. Do not publish raw records or substantial derived datasets unless the source terms explicitly permit it.

## 8. Immediate next action

Request ADRR access through OneSky Online, download the official metadata guide and a small sample after approval, then follow [the data acquisition runbook](data_acquisition_runbook.md). Do not start a full archive download or GPU pretraining until the sample audit is complete.

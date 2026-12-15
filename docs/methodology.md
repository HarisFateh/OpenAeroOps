# Research methodology

## 1. Unit of analysis and target definitions

The existing benchmark uses airport ICAO code and UTC calendar date. Future flight-level work will use the source-defined flight identifier and trajectory-point timestamp, subject to ADRR metadata and sample validation.

Every target must be explicit. Examples include:
- deviation from a filed arrival estimate;
- deviation from an airline-published schedule (only if an authoritative schedule label is available);
- future trajectory position or route segment;
- airport/sector traffic pressure;
- weather-event proxy.

Do not use the terms delay, disruption or schedule adherence interchangeably.

## 2. Data quality and integration

- Preserve source files and source row identifiers.
- Normalize timestamps to UTC while retaining original timezone/offset fields where available.
- Audit duplicate keys, missing identifiers, impossible coordinates, altitude/flight-level ranges and non-monotonic trajectory timestamps.
- Record planned and actual trajectory sources separately.
- Measure join coverage for airport, aircraft, route, sector and weather links.
- Preserve missing values; never silently convert missing delay or traffic to zero.
- Record all exclusions and report retained/excluded counts.

## 3. Prediction-time availability

For every feature, document when it becomes available to a real decision-maker. A feature observed after the prediction cutoff is not eligible for that prediction, even if it is present in a retrospective archive.

Distinguish:
- observed weather from archived forecast weather;
- filed trajectory from actual trajectory;
- estimated timestamps from directly observed timestamps;
- airport-level records from individual airline/flight records.

## 4. Experimental design

Use chronological splits based on the coverage of the new source. Preserve a final future test period. Add airport/region holdouts when testing generalization. Do not randomly split individual trajectory points from the same flight across train and test.

The earlier Helsinki benchmark used 2020–2024 training, 2025 validation and available 2026 testing. Its reported test set must not be used to tune that benchmark further. New ADRR experiments require their own documented splits and a genuinely held-out evaluation window.

## 5. Baselines and model comparisons

Begin with historical/seasonal baselines, linear or regularized regression and gradient-boosted trees where suitable. Add trajectory encoders and graph models only after the baseline and feature pipeline are stable.

Compare all models on common eligible examples. Use ablations to isolate the contribution of weather, aircraft, trajectory, airspace and graph information. Report pooled and per-airport results.

## 6. Metrics

For continuous timing/trajectory targets: MAE, RMSE, median and tail absolute error, and quantile pinball loss for probabilistic forecasts.

For risk/event targets: Brier score, average precision, ROC-AUC where appropriate, calibration/reliability and threshold-specific precision/recall. Report event prevalence and class coverage.

For simulation/optimization: feasibility rate, objective value, delay minutes, capacity/throughput, cancellations or other outcomes only where labels and assumptions support them. Report runtime and solver gaps.

## 7. Uncertainty and robustness

Repeat important experiments with multiple seeds. Evaluate performance by airport, season, traffic regime, weather regime and data-quality cohort. Include prediction intervals or calibrated probabilities. Report when a model's pooled gain hides poor regional performance.

## 8. Reproducibility

Store code revision, environment/module versions, dataset snapshot, source manifest, transformation version, split dates, target definition, feature availability, seed, Slurm job ID, model checkpoint and metrics. Keep logs free of credentials.

## 9. Existing results and limitations

The repository documents:
- Helsinki daily forecasting with a reported weather-feature test MAE of 3.3313 minutes versus 3.9980 for its selected historical-mean baseline;
- European airport-embedding neural models on a different cohort and feature protocol;
- Finnish weather-event GRU and graph-GRU exploratory benchmarks;
- monthly passenger forecasting;
- a retrospective monitoring-allocation experiment that did not demonstrate improved event capture for the graph model.

These are distinct tasks and cohorts; their metrics must not be compared as if they were one common benchmark. Existing 2026 test periods were reused in some exploratory experiments, so they are not fresh independent test evidence. Refer to the README and research log for exact protocols and caveats.

## 10. Scope

All work is research and retrospective decision support unless independently validated for operational use. No safety certification, causal impact or economic benefit is claimed by model accuracy alone.

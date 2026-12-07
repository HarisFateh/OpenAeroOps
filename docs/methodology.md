# Research methodology

## Unit of analysis
Airport ICAO code and UTC calendar date. Verify key uniqueness before joining. Retain reporting denominators and missing values. Audit ATFM version and missing rows before interpreting cause-specific delays.

## Weather processing
Parse observation timestamps as UTC. Audit duplicates and coverage; convert Fahrenheit to Celsius, knots to metres per second and statute miles to kilometres. Aggregate temperature, visibility and wind with counts of valid observations. Snow and freezing-precipitation indicators are a planned extension requiring verified weather-code parsing.

## Planned experiments
- Retrospective association analysis: daily observed weather and traffic versus daily delay; associations are not causal estimates.
- Day-ahead forecasting: define an explicit cutoff and use only features available at that cutoff. Avoid realized same-day weather and traffic. Consider reporting latency and archived weather forecasts.
- Chronological split: train on 2020–2024, validate on 2025 and test on available 2026 data. Evaluate sensitivity to excluding pandemic-era training data.
- Baselines: training historical mean, persistence, rolling historical mean.
- Candidate models: regularized regression and gradient boosting. Report MAE, RMSE and comparison with baseline on identical eligible rows. Define elevated-risk thresholds using training data and evaluate calibration, precision, recall and PR-AUC.
- Later: simulated disruption-recovery optimization; disclose assumptions and operational constraints.

## Reproducibility
Store code, source URLs, dates, dependency versions, data quality summaries, seeds and evaluation metrics. Report unavailable inputs and failed runs. No predictive results are available yet.

# AVIOGNOST system architecture

## 1. Architecture overview

    Authorised source systems
      |-- EUROCONTROL ADRR
      |-- Finavia / official airport statistics
      |-- FMI observations and archived forecasts
      |-- Copernicus reanalysis
      |-- Existing OPDI / METAR research datasets
              |
              v
    Ingestion + immutable source manifest
              |
              v
    RAW / BRONZE (private, source-faithful)
              |
              v
    Validation + normalization + entity resolution
              |
              v
    SILVER (typed, deduplicated, documented tables)
              |
              v
    GOLD / FEATURE LAYER
      |-- flight and trajectory features
      |-- airport / sector / weather features
      |-- aircraft rotation links (only when supported)
              |
              +-------------------------+
              |                         |
              v                         v
    Predictive models             Historical replay
      |-- baselines                 + discrete-event simulation
      |-- trajectory encoder                |
      |-- temporal graph model              v
      |-- uncertainty                Scenario engine
              |                         |
              +------------+------------+
                           v
                 Decision optimization
                           |
                           v
              Evaluation, dashboard, reports

## 2. Storage layers

| Layer | Contents | Rules |
|---|---|---|
| Incoming | Downloaded sample archives | Quarantine until terms and integrity are checked |
| Raw / bronze | Original source files | Immutable; private; checksums and source metadata |
| Silver | Normalized flight, trajectory, weather and airspace tables | Typed columns, UTC convention, quality flags |
| Gold | Task-specific features and labels | Versioned feature definitions and prediction cutoffs |
| Models | Checkpoints and model cards | Version, seed, data snapshot and split manifest |
| Results | Metrics, plots, predictions and simulation outputs | Reproducible and linked to experiment configuration |

Use Parquet for large analytical tables where the source format and schema permit. Avoid millions of tiny files; partition by source and sensible time ranges. Keep source-native archives unchanged.

## 3. Core logical entities

- flight: source flight key, origin, destination, aircraft attributes, source timestamps and quality flags.
- trajectory_point: flight key, timestamp, latitude, longitude, altitude/flight level, source type (planned/actual) and quality flags.
- airport: ICAO/IATA identifiers, coordinates and source provenance.
- airspace_segment: sector/FIR identifier, geometry/version and valid time.
- weather_observation: station/grid key, valid time, variables, units and source.
- flight_sector: flight-to-sector traversal and time interval, if supported by source data.
- aircraft_rotation: consecutive flights linked by aircraft registration and defensible time ordering; mark incomplete coverage.
- feature_snapshot: prediction cutoff, feature values, source availability and target definition.

These are logical designs. Final fields and keys must follow the ADRR metadata and actual sample, not assumptions in this document.

## 4. Data contracts

Every ingested dataset must record:
- provider and product name;
- download/access date and coverage;
- source version or AIRAC cycle where applicable;
- applicable licence and terms reference;
- archive filename, byte size and SHA-256;
- schema version and row counts;
- timestamp timezone and units;
- key uniqueness, missingness and duplicate checks;
- transformation code version and output location.

Every model experiment must record the dataset snapshot, split dates, prediction cutoff, features, target, baseline, metrics, seed, software environment and Slurm job ID.

## 5. Prediction services (research stage)

Initial tasks are offline batch experiments, not production APIs:
- arrival-time deviation and uncertainty;
- trajectory segment prediction;
- airport/sector traffic pressure;
- weather exposure and hazard proxies.

Only expose a task after its target, label quality and information availability are documented.

## 6. Digital twin and optimizer

The simulator should separate observed events from simulated state transitions. Candidate event types include flight departure, sector entry/exit, arrival, capacity change and weather scenario change. The optimizer consumes simulator states and explicit constraints; it does not silently rewrite observed history.

The first implementation should replay a bounded airport/network/time window and compare observed event counts and timing before adding interventions.

## 7. Compute topology

- Roihu /scratch/project_2023075: active data and temporary experiment outputs.
- Roihu /projappl/project_2023075: code, environments and small persistent project assets.
- Allas: private backup and inactive/raw archive storage.
- GH200: trajectory and graph training after sample validation.
- CPU allocations: ingestion, joins, feature engineering, simulation and many optimization tasks.

See [compute and storage plan](compute_and_storage.md).

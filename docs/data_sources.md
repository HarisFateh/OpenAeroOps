# Data sources and provenance

This document distinguishes data already acquired from candidate sources that still require access, schema inspection or terms review.

## 1. Acquired research sources

### EUROCONTROL public CSV catalogue

- Catalogue: https://ansperformance.eu/csv/
- Existing acquisition: 35 annual files across airport traffic, pre-departure delays, ATFM and slot-adherence groups, covering 2020–2026.
- Existing Helsinki airport-day integration and exploratory benchmarks are documented in the README and research log.
- Preserve reporting denominators. Missing delay values are not zero.

### IEM METAR archive

- Finnish airport network: https://mesonet.agron.iastate.edu/request/download.phtml?network=FI__ASOS
- Existing Helsinki acquisition: seven annual files and 121,449 observation rows before filtering.
- Existing Finnish regional acquisition: 140 files, 2,421,171 observation rows across 20 selected stations.
- Normalize Fahrenheit, knots and statute miles only with explicit unit conversion and provenance. Missing weather codes are not necessarily clear conditions.

### OPDI flight lists

- Existing acquisition: 57 monthly files (January 2022–September 2026), 72,267,151 source rows and 739,028 Finland-connected rows before deduplication and coverage validation.
- OPDI observed movements are not official complete traffic counts or scheduled delay labels. First/last detection span is not actual gate-to-gate duration.
- Regional coverage gaps are material; do not treat zero observed movements as zero true traffic.

### Finavia official statistics

- Existing acquisition: 14 official workbooks and 4,812 extracted records, matched to 162 airport-months in the documented reconciliation.
- These official statistics are used for coverage reconciliation and passenger/traffic context, not as flight-level delay labels.

### Statistics Finland

- Existing monthly passenger data: 1,880 observations across 20 airports and 94 months (2019-01 to 2026-10).
- The passenger forecast is a separate demand task, not a delay model.

## 2. Priority candidate source: EUROCONTROL ADRR

- Product: https://www.eurocontrol.int/dashboard/aviation-data-research
- Metadata and sample: https://www.eurocontrol.int/publication/aviation-data-research-structure-and-sample
- Published metadata guide date observed: 14 October 2026.
- Described contents include detailed flight information, planned and actual trajectories, airspace structure and route-network information.
- Access workflow: OneSky Online registration, subscription request under Manage, approval, then acceptance of the current Terms of Use.
- Status in this repository: **not yet acquired**. First obtain a small authorised sample and inspect the actual schema before full-scale acquisition.

## 3. Other candidate sources

### Finnish Meteorological Institute (FMI)

Potential source for Finnish observations and archived/numerical weather forecasts. Verify the exact product, temporal coverage, spatial resolution, API terms and historical forecast availability before integrating. Reanalysis and observed weather must not be represented as forecasts that were available at the historical decision time.

### Copernicus ERA5

Potential source for consistent historical atmospheric context. ERA5 is reanalysis, not a substitute for archived operational forecasts. Document grid resolution, temporal aggregation and variable availability.

### Fintraffic / aeronautical information

Potential source for NOTAM, airspace and aeronautical context. Verify product access, historical archive availability and terms before use. Do not infer historical restrictions from current notices.

### OpenSky Network

Potential supplementary observed-state source. Access conditions and permitted uses must be checked for the specific research and any future commercial use. Do not assume unrestricted historical or commercial access.

## 4. Source manifest

For each acquired source, record:
- provider and product;
- access/download date;
- source version, dataset release or AIRAC cycle;
- selected dates and geography;
- terms/licence and permitted uses;
- archive name, byte size and SHA-256;
- file formats and schema version;
- timestamp timezone and measurement units;
- row counts, key coverage, duplicates and missingness;
- transformations and output checksums.

## 5. Redistribution policy

The MIT software licence does not apply to third-party datasets. Keep raw and restricted derived data private. Publish only code, documentation and aggregates/derived outputs that the relevant source terms permit. Review terms again before any public dataset release, commercial use or model distribution.

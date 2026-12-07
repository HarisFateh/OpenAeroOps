# Data sources and provenance

Acquisition date: 2026-12-07. The final year is partial.

- EUROCONTROL catalogue: https://ansperformance.eu/csv/
- IEM METAR archive: https://mesonet.agron.iastate.edu/request/download.phtml?network=FI__ASOS
- IEM API: https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py

Five annual EUROCONTROL groups: airport_traffic, all_pre_departure_delays, apt_dly (compressed CSV), atc_pre_departure_delays, atfm_slot_adherence. Years: 2020–2026. All 35 files were acquired and read. Arrival ATFM files required Latin-1 fallback after decoding failures; display names may require correction. Join on ICAO codes. Retain the reporting denominator DLY_ALL_PRE_2 / FLT_DEP_IFR_2 (positive covered departures); do not substitute Network Manager traffic counts or treat missing delays as zero.

METAR station EFHK, UTC timestamps, request report types 3 and 4. Seven annual files. Temperature in Fahrenheit, wind in knots, visibility in statute miles. Observation counts precede deduplication. Missing weather codes are not necessarily clear conditions.

The initial Finnish case is Helsinki only. Airport-level records do not identify individual Finnair flights. Do not redistribute raw or substantial derived datasets before reviewing upstream terms. MIT applies to software, not third-party data.

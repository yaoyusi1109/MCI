# TODO

## Find which ambulance is assigned to each station

**Why.** The simulation does not use real station assignments yet:
- The citywide scenario puts one medic unit at each of its 4 stations. This is an assumption: `make_citywide_scenario.py` says "which stations house medic units is not verified".
- Every other scenario has a single ambulance (A001 at S001).
- BCFD's fleet size is uncertain. Sources give 24–36 medic units across 37 fire stations, rated LOW confidence in `ems_resources.csv`.

**Goal.** A table of BCFD fire stations, each with the transport units based there. Each unit should be marked as follows:
- ALS medic unit or BLS ambulance
- staffed 24/7 or only at peak hours (9 AM–9 PM)
- the source that confirms it

### Steps

- [ ] List all BCFD fire stations with their address and coordinates.
- [ ] For each station, find the medic units and BLS ambulances based there, with unit numbers.
- [ ] Mark each unit ALS/BLS and 24/7/peak. Note how recent each source is: ALS units were downgraded to BLS in 2025.
- [ ] Mark every row "verified" (with its source) or "unverified". Do the same as the existing reference files.
- [ ] Save the table as a new file in `dynamic_mci/data/reference/baltimore_mci_resources/` and describe it in that folder's `README.md`.
- [ ] Replace the assumed `EXTRA_AMBULANCES` in `make_citywide_scenario.py` with the real assignments, then rebuild `camden_yards_citywide`. That regenerates `stations.csv`, `ambulances.csv`, `response_units.csv` and the crews.
- [ ] Decide whether the other scenarios should also get more than one ambulance. Only `camden_yards_citywide` currently has more than one, so it is the only scenario that tests multi-ambulance dispatch.

### Files involved

- `dynamic_mci/data/reference/baltimore_mci_resources/ems_resources.csv`: fleet totals only, no per-station data
- `dynamic_mci/data/reference/baltimore_mci_resources/make_citywide_scenario.py`: `EXTRA_AMBULANCES` (assumed)
- `dynamic_mci/data/scenarios/*/stations.csv`, `ambulances.csv`, `response_units.csv`

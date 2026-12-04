# TODO

## 1. Real ambulance placement

Ambulances sit at the 12 City career stations nearest the pickup point (`apply_real_baltimore_data.py`). This is an assumption: `stations_baltimore.csv` has station locations but not which units are based where.

- [x] Station list with coordinates (`stations_baltimore.csv`, 99 stations)
- [ ] Find the units at each BCFD station (battalion pages on baltimorecity.gov). For each unit, record ALS/BLS, 24/7 or peak hours, and the source
- [ ] Add the units to the reference data, then place ambulances by them in `apply_real_baltimore_data.py`
- [ ] Check Fire Station 26 (6 S Gay St): not in `stations_baltimore.csv`. Its engine F004 is at Station 24 for now

## 2. Dynamic hospital beds

Beds are unlimited for now: every scenario sets `available_beds` to a placeholder of 999, so the capacity check never binds.

- [ ] Define how free beds change during the MCI (initial intake, release over time, diversion)
- [ ] Replace `BED_PLACEHOLDER` in `apply_real_baltimore_data.py` with that model
- [ ] Describe bed capacity in `MODELS_SUMMARY.md`

## Owners

- **Alina:** expand the current model to multiple ambulances
- **Andzani:** make the numbers more realistic, with literature to back them
- **Yusi:** research the uncertainty part and decide whether it's worth adding

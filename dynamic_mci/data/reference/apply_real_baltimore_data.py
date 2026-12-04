"""Put the real Baltimore hospitals and fire/EMS stations into every Camden Yards scenario.

Inputs (this folder):
- hospitals_baltimore.csv: 14 acute-care hospitals with trauma level and coordinates
- stations_baltimore.csv: 99 Baltimore City / County fire and EMS stations with coordinates

For each data/scenarios/camden_yards* folder this rewrites:
- hospitals.csv: all 14 hospitals. available_beds = BED_PLACEHOLDER, i.e. no bed limit for now;
  a dynamic bed model will replace it. Saved ambulance entrances are kept.
- hospital_compatibility.csv: RED -> trauma centres (PARC, I, II); YELLOW -> every hospital;
  GREEN -> hospitals that are not trauma centres; BLACK -> none. This is the routing rule in
  baltimore_mci_resources/README.md, a modelling choice rather than a MIEMSS rule.
- stations.csv, ambulances.csv: one ambulance at each of the N_AMBULANCES Baltimore City career
  stations nearest the scenario's pickup point. ASSUMPTION: which stations really house medic
  units is not known yet (see TODO.md). A001 always stays at S001 (BCFD Engine 2, 800 Light St),
  listed first, because the dashboard treats the first station as A001's origin.
- response_units.csv, ems_personnel.csv (dynamic scenarios only): the same ambulances, each with
  two ALS crew members who are not command-eligible, so incident command stays with fire.
  Existing fire units keep their crews and move to the matching real station.

Patients, incidents, road conditions and config.json are not touched. Re-running is safe.

Run from dynamic_mci/:  .venv/bin/python data/reference/apply_real_baltimore_data.py
"""

import csv
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCENARIOS = HERE.parent / "scenarios"

N_AMBULANCES = 12        # low end of BCFD's 12-20 units committable to one MCI (ems_resources.csv)
BED_PLACEHOLDER = 999    # "no bed limit": far above any scenario's patient count
TRAUMA_CENTRES = {"PARC", "I", "II"}
HOME_STATION = "S001"    # A001's station
SAME_PLACE_M = 200       # an old station this close to a reference station is the same station


def read(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        return list(r.fieldnames or []), list(r)


def write(path, fields, rows):
    # CRLF line endings, as the dashboard's scenario editor writes them.
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)


def metres(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(float(lat1)), math.radians(float(lat2))
    dp, dl = p2 - p1, math.radians(float(lon2) - float(lon1))
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(a))


def nearest(rows, lat, lon):
    return min(rows, key=lambda r: metres(lat, lon, r["latitude"], r["longitude"]))


def build_hospitals(scn, ref_hospitals):
    _, old = read(scn / "hospitals.csv")
    fields = ["hospital_id", "name", "trauma_level", "available_beds", "latitude", "longitude",
              "ambulance_entrance_lat", "ambulance_entrance_lon"]
    rows = []
    for h in ref_hospitals:
        entrance = ("", "")
        for o in old:  # keep an ambulance entrance saved for the same campus
            if (o.get("ambulance_entrance_lat") and o.get("ambulance_entrance_lon")
                    and metres(o["latitude"], o["longitude"], h["latitude"], h["longitude"]) < 300):
                entrance = (o["ambulance_entrance_lat"], o["ambulance_entrance_lon"])
        rows.append({"hospital_id": h["hospital_id"], "name": h["name"], "trauma_level": h["trauma_level"],
                     "available_beds": BED_PLACEHOLDER, "latitude": h["latitude"], "longitude": h["longitude"],
                     "ambulance_entrance_lat": entrance[0], "ambulance_entrance_lon": entrance[1]})
    write(scn / "hospitals.csv", fields, rows)

    compat = []
    for triage in ("RED", "YELLOW", "GREEN", "BLACK"):
        for h in ref_hospitals:
            trauma = h["trauma_level"].upper() in TRAUMA_CENTRES
            ok = {"RED": trauma, "YELLOW": True, "GREEN": not trauma, "BLACK": False}[triage]
            compat.append({"triage": triage, "hospital_id": h["hospital_id"], "compatible": int(ok)})
    write(scn / "hospital_compatibility.csv", ["triage", "hospital_id", "compatible"], compat)


def build_fleet(scn, ref_stations):
    _, incidents = read(scn / "incidents.csv")
    inc = incidents[0]
    lat, lon = inc.get("pickup_latitude") or inc["latitude"], inc.get("pickup_longitude") or inc["longitude"]

    city = [s for s in ref_stations if s["jurisdiction"] == "Baltimore City" and s["staffing"] == "Career"]
    by_dist = sorted(city, key=lambda s: metres(lat, lon, s["latitude"], s["longitude"]))
    home = next(s for s in ref_stations if s["station_id"] == HOME_STATION)
    chosen = [home] + [s for s in by_dist if s is not home][:N_AMBULANCES - 1]

    # Old station IDs -> reference stations (fire units and the saved A001 vehicle exit refer to them).
    _, old_stations = read(scn / "stations.csv")
    remap, exits = {}, {}
    for o in old_stations:
        s = nearest(ref_stations, o["latitude"], o["longitude"])
        gap = metres(o["latitude"], o["longitude"], s["latitude"], s["longitude"])
        if gap > SAME_PLACE_M:  # not in the reference list: use the nearest City career station
            s = nearest(city, o["latitude"], o["longitude"])
            gap = metres(o["latitude"], o["longitude"], s["latitude"], s["longitude"])
            print(f"  WARNING {scn.name}: {o['station_id']} ({o['station_name']}) is not in "
                  f"stations_baltimore.csv; its units move to {s['station_id']} ({s['station_name']}), {gap:.0f} m away")
        remap[o["station_id"]] = s["station_id"]
        ex_lat, ex_lon = o.get("vehicle_exit_lat"), o.get("vehicle_exit_lon")
        if ex_lat and ex_lon and metres(ex_lat, ex_lon, o["latitude"], o["longitude"]) > 30:
            exits[s["station_id"]] = (ex_lat, ex_lon)  # a vehicle exit someone moved on the map

    amb_station = {f"A{k + 1:03d}": s["station_id"] for k, s in enumerate(chosen)}

    _, old_amb = read(scn / "ambulances.csv")
    a001 = next((r for r in old_amb if r["ambulance_id"] == "A001"), {})
    ambulances = [{"ambulance_id": a, "station_id": sid,
                   "status": a001.get("status", "AVAILABLE_AT_MCI") if a == "A001" else "AT_STATION",
                   "available_min": a001.get("available_min", "0") if a == "A001" else "0",
                   "capacity_patients": "1"} for a, sid in amb_station.items()]
    write(scn / "ambulances.csv", ["ambulance_id", "station_id", "status", "available_min", "capacity_patients"],
          ambulances)

    fire_stations = []
    if (scn / "response_units.csv").exists():
        fields, units = read(scn / "response_units.csv")
        old_a001 = next((u for u in units if u["unit_id"] == "A001"), None)
        fire = [dict(u, station_id=remap[u["station_id"]]) for u in units if u["unit_type"].upper() != "AMBULANCE"]
        fire_stations = [u["station_id"] for u in fire]
        amb_units = [{"unit_id": a, "unit_type": "AMBULANCE", "station_id": sid,
                      "dispatch_min": (old_a001 or {}).get("dispatch_min", "0") if a == "A001" else "0",
                      "status": "AT_STATION"} for a, sid in amb_station.items()]
        write(scn / "response_units.csv", fields, amb_units[:1] + fire + amb_units[1:])

        fields, people = read(scn / "ems_personnel.csv")
        kept = [p for p in people if p["unit_id"] == "A001" or not p["unit_id"].startswith("A")]
        if sum(p["unit_id"] == "A001" for p in kept) != 2:
            raise ValueError(f"{scn.name}: A001 needs exactly two crew members")
        n = max(int(p["personnel_id"][3:]) for p in kept if p["personnel_id"].startswith("EMS"))
        for a in list(amb_station)[1:]:
            for _ in (1, 2):
                n += 1
                kept.append({"personnel_id": f"EMS{n:03d}", "unit_id": a, "qualification": "ALS",
                             "triage_capable": "TRUE", "stabilization_capable": "TRUE", "command_eligible": "FALSE"})
        write(scn / "ems_personnel.csv", fields, kept)

    station_ids = list(amb_station.values()) + [s for s in fire_stations if s not in amb_station.values()]
    ref_by_id = {s["station_id"]: s for s in ref_stations}
    stations = []
    for sid in dict.fromkeys(station_ids):
        s = ref_by_id[sid]
        ex = exits.get(sid, (s["latitude"], s["longitude"]))
        stations.append({"station_id": sid, "station_name": s["station_name"], "street_address": s["street_address"],
                         "city": s["city"], "jurisdiction": s["jurisdiction"], "latitude": s["latitude"],
                         "longitude": s["longitude"], "vehicle_exit_lat": ex[0], "vehicle_exit_lon": ex[1]})
    write(scn / "stations.csv", ["station_id", "station_name", "street_address", "city", "jurisdiction",
                                 "latitude", "longitude", "vehicle_exit_lat", "vehicle_exit_lon"], stations)
    return chosen, exits


def main():
    _, ref_hospitals = read(HERE / "hospitals_baltimore.csv")
    _, ref_stations = read(HERE / "stations_baltimore.csv")
    for scn in sorted(SCENARIOS.glob("camden_yards*")):
        _, patients = read(scn / "patients.csv")
        if len(patients) >= BED_PLACEHOLDER:
            raise ValueError(f"{scn.name}: {len(patients)} patients would reach the bed placeholder")
        build_hospitals(scn, ref_hospitals)
        chosen, exits = build_fleet(scn, ref_stations)
        print(f"{scn.name}: {len(ref_hospitals)} hospitals, {len(chosen)} ambulances at "
              + " ".join(s["station_id"] for s in chosen)
              + (f"; kept moved vehicle exit at {', '.join(exits)}" if exits else ""))


if __name__ == "__main__":
    main()

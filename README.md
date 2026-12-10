# MCI

Operations research readings and resources for mass casualty incidents, emergency evacuation, ambulance dispatch, and healthcare resource allocation.

This repository also contains our model: a simulation that dispatches ambulances after a mass casualty incident at Oriole Park at Camden Yards, Baltimore, and solves a small Gurobi optimization for each trip. You can [run the model](#run-the-model) from the command line or [run the dashboard](#run-the-dashboard) in a browser.

## Set up

You need:

- **Git**
- **Python 3.12 or 3.13**
- **A Gurobi license** for the full 300-patient scenario. The 70-patient example works without one.
- **Docker Desktop**, only if you want to block roads in the dashboard. Everything else can use saved driving routes.

**1. Clone the `clean` branch**, which has the final code (about 80 MB to download, 1.4 GB on disk after step 2). Don't use GitHub's ZIP download, because the model records the Git version of each run.

```bash
git clone --depth 1 -b clean https://github.com/yaoyusi1109/MCI.git
cd MCI/dynamic_mci
```

**2. Install the Python packages.**

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**3. Add a Gurobi license** (skip this for the 70-patient example). Students and faculty can get a [free academic license](https://www.gurobi.com/academia/academic-program-and-licenses/). Save the `gurobi.lic` file in your home folder.

Run all the commands below from the `dynamic_mci` folder, with the environment from step 2 active.

## Run the model

**Small example:** 70 patients and 12 ambulances. It takes about 10 seconds and needs no license.

```bash
python -m experiments.run_final_report_matrix --run fc_frac100_N12_req00_P70_normal --results-root outputs/my_runs
```

You should see:

```text
[1/1] fc_frac100_N12_req00_P70_normal: DONE PASS delivered=48 expectant=22 unserved=0
```

**Report baseline:** 300 patients and 49 ambulances. It takes under a minute and needs a Gurobi license.

```bash
python -m experiments.run_final_report_matrix --run frac029_N49_req00_P300_normal --results-root outputs/my_runs
```

You should see:

```text
[1/1] frac029_N49_req00_P300_normal: DONE PASS delivered=133 expectant=97 unserved=70
```

`PASS` means the run passed its audit checks. "Expectant" is a triage category in the simulation and does not mean a death.

Results are saved under `outputs/my_runs/runs/`, in a folder named after the run. Start with `MCI_ED_Experiment_Analysis.xlsx` and `patient_results.csv`.

**Other experiments:** list all 84 runs from the report with `--list`, then pass any name to `--run`. Use `--run all` for every run, which takes about 20 minutes and roughly 20 GB of disk space.

```bash
python -m experiments.run_final_report_matrix --list
```

How to read a run name such as `frac029_N49_req00_P300_normal`:

| Part | Meaning |
| :-- | :-- |
| `frac029` | 29% of emergency department spaces are available |
| `N49` | 49 ambulances |
| `req00` | Private ambulances are requested at minute 0 |
| `P300` | 300 patients |
| `normal` or `fair` | Nearest suitable hospital, or rotating between hospitals |

## Run the dashboard

**1. Choose where driving routes come from.**

- **Saved routes (no Docker):** replace the contents of `config/model_defaults.json` with the text below. You won't be able to block roads.

  ```json
  {
      "optimization_mode": "SEQUENTIAL_DISPATCH",
      "gurobi_mip_gap": 0.0,
      "gurobi_mip_gap_abs": 0.0,
      "gurobi_reporting_enabled": true,
      "hospital_assignment_policy": "NORMAL",
      "patient_count": null,
      "ambulance_count": null,
      "green_hold_enabled": true,
      "routing_mode": "REPLAY",
      "route_replay_file": "data/route_cache/camden_yards_valhalla_routes.json"
  }
  ```

- **Live routes (Docker):** start the Valhalla routing server. The first start downloads the Maryland road map (about 210 MB) and builds it, so wait until <http://localhost:8002/status> loads.

  ```bash
  docker compose up -d
  ```

**2. Start the dashboard**, then open <http://localhost:8000>. You need an internet connection for the map.

```bash
python -m uvicorn app:app --port 8000
```

**3. Run a simulation.**

1. The dashboard opens on the 300-patient baseline. If you don't have a Gurobi license, open the **Scenario** tab and choose the **FAIR contrast** scenario (70 patients).
2. On the **Simulation** tab, click **Run Simulation**. It takes up to about 30 seconds.
3. Click **Play** to watch the ambulances on the map. Drag the slider to move through time.
4. Open **CCP board** or **Hospital board** to see patients and beds, or the **Charts** tab for graphs. **Download Full Results** saves an Excel file.

Saving changes on the **Scenario** tab overwrites the files in `data/scenarios`. To undo them, run `git checkout data/scenarios`.

Press `Ctrl+C` to stop the dashboard. If you used Docker, also run `docker compose down`.

## Troubleshooting

| Message | What to do |
| :-- | :-- |
| `Model too large for size-limited license` | Add a Gurobi license, or run the 70-patient scenario. |
| `Version number is 14.0, license is for version 13.0` | Install the version your license covers, such as `pip install "gurobipy==13.*"`. |
| `Max retries exceeded` on port 8002 | The routing server isn't running. Start Docker, or switch to saved routes. |
| `Route replay cannot answer requests while road closures are active` | Remove the road blocks, or switch to live routes. |
| `address already in use` | Start the dashboard on another port, such as `--port 8001`. |

## Readings

The [`reference/`](reference/) folder contains 13 unique full-text articles, source links, and download records. See the [reference index](reference/README.md) for the numbered reading list and file details.

---
title: "Optimizing Patient Routing in Disaster Scenarios for MCI Frameworks"
subtitle: "Final Report · EN.560.450/EN.560.650 Civil & Systems Engineering/Operations Research · Kimia Ghobadi"
author: "Yusi Yao, Brianna Monti, Xuzhe Zhi, Andzani Mthenjane"
date: "December 10, 2026"
papersize: letter
geometry: margin=1in
mainfont: "Times New Roman"
sansfont: "Helvetica Neue"
monofont: "Menlo"
fontsize: 11pt
colorlinks: true
urlcolor: "blue!60!black"
linkcolor: "blue!60!black"
header-includes: |
  ```{=latex}
  \usepackage{float}
  \usepackage{caption}
  \usepackage{tikz}
  \usetikzlibrary{arrows.meta,positioning,calc}
  \definecolor{serA}{HTML}{257DE0}
  \definecolor{serB}{HTML}{F47230}
  \definecolor{serC}{HTML}{00B894}
  \definecolor{refc}{HTML}{666666}
  \definecolor{gridc}{HTML}{E6E6E6}
  \definecolor{axisc}{HTML}{666666}
  \definecolor{inkc}{HTML}{191919}
  \definecolor{boxline}{HTML}{7A8794}
  \definecolor{boxosm}{HTML}{EEF1F5}
  \definecolor{boxval}{HTML}{E3ECF7}
  \definecolor{boxgur}{HTML}{E7F2EA}
  \definecolor{boxsim}{HTML}{F8EFE3}
  \captionsetup{font=small,labelfont=bf,justification=justified,skip=4pt}
  \DeclareCaptionLabelFormat{continued}{#1~#2 (continued)}
  \AtBeginDocument{\urlstyle{same}\expandafter\def\expandafter\UrlBreaks\expandafter{\UrlBreaks \do\a\do\b\do\c\do\d\do\e\do\f\do\g\do\h\do\i\do\j\do\k\do\l\do\m\do\n\do\o\do\p\do\q\do\r\do\s\do\t\do\u\do\v\do\w\do\x\do\y\do\z\do\A\do\B\do\C\do\D\do\E\do\F\do\G\do\H\do\I\do\J\do\K\do\L\do\M\do\N\do\O\do\P\do\Q\do\R\do\S\do\T\do\U\do\V\do\W\do\X\do\Y\do\Z\do\0\do\1\do\2\do\3\do\4\do\5\do\6\do\7\do\8\do\9}}
  \setlength{\parindent}{0pt}
  \setlength{\parskip}{3pt}
  \setlength{\emergencystretch}{1.8em}
  \setlength{\LTpre}{8pt}
  \setlength{\LTpost}{3pt}
  \AtBeginDocument{\setlength{\abovedisplayskip}{4pt}\setlength{\belowdisplayskip}{4pt}\setlength{\abovedisplayshortskip}{2pt}\setlength{\belowdisplayshortskip}{2pt}}
  \raggedbottom
  \widowpenalty=9000
  \clubpenalty=9000
  \newcommand{\roomfor}[1]{\par\penalty-100\begingroup\dimen0=#1\relax\dimen2=\pagegoal\advance\dimen2 by -\pagetotal\ifdim\dimen0>\dimen2\ifdim\dimen2>0pt\vfil\fi\break\fi\endgroup}
  \makeatletter
  \renewcommand\section{\roomfor{7\baselineskip}\@startsection{section}{1}{\z@}{-1.6ex \@plus -.4ex}{0.6ex}{\normalfont\large\bfseries}}
  \renewcommand\subsection{\roomfor{8\baselineskip}\@startsection{subsection}{2}{\z@}{-1.2ex \@plus -.3ex}{0.4ex}{\normalfont\normalsize\bfseries}}
  \renewcommand\subsubsection{\roomfor{6\baselineskip}\@startsection{subsubsection}{3}{\z@}{-1.0ex \@plus -.2ex}{0.3ex}{\normalfont\normalsize\bfseries\itshape}}
  \renewcommand\@maketitle{\vspace*{-3.2em}\begin{center}{\LARGE\bfseries\@title\par}\vspace{0.5em}{\normalsize\@author\par}\vspace{0.2em}{\normalsize\@date\par}\end{center}\vspace{-0.4em}}
  \makeatother
  ```
---

# Summary

We built a simulation–optimization framework that dispatches ambulances after a mass casualty incident (MCI) at Oriole Park at Camden Yards, Baltimore. A discrete-time simulation carries out triage, deterioration, crew work and ambulance trips. Each time an ambulance is free, a small lexicographic Gurobi model chooses one patient, one hospital and one type of emergency department (ED) treatment space. We ran 84 experiments on a synthetic 300-patient cohort with up to 49 ambulances, 3 fire/EMS units and 110 personnel. **Hospital ED capacity, not the ambulance fleet, limits the response.** With 29% of published ED treatment spaces available and 12 or more ambulances, every run delivers exactly the 133 patients that the usable spaces allow. All RED patients are delivered (mean 31.7 minutes after the blast with 49 ambulances), and ambulances are busy only 18% of the time. The patients left waiting are GREEN patients blocked by a lack of non-monitored space, while 101 monitored spaces at non-trauma hospitals stay empty.

# Scope

We built a dynamic mixed-integer optimization model, embedded in a simulation, that decides which ambulance carries which casualty to which hospital after a blast at Oriole Park at Camden Yards in Baltimore. It is a decision-support and training tool for a virtual Emergency Medical Resource Center (EMRC) in which Maryland EMS planners and trainers can test resource decisions without staging a full-scale exercise. Casualties are tagged with START triage (RED/immediate, YELLOW/delayed, GREEN/minor, BLACK/expectant). On-scene crews triage and reassess them, and they deteriorate while they wait. A limited fleet makes repeated trips from the casualty collection point (CCP) to hospitals whose trauma designation and ED treatment spaces differ. The model is solved again every time an ambulance becomes free, using the patients, crews, hospital spaces and routes as they are at that moment. Our midterm formulation followed the mixed-integer model of Repoussis et al. (2016), which dispatches ambulances and assigns hospitals in START priority order under hospital capacity. The final model keeps that priority structure but solves one dispatch at a time as the incident evolves, the direction taken by online and dynamic dispatch work (Shiri, Akbari and Salman, 2024; Chang et al., 2026).

The report answers four questions over a 24-hour (1,440-minute) horizon:

1. How many patients can a given set of ambulances, crews and hospital spaces deliver, and how quickly?
2. Which resource binds?
3. How do outcomes differ between a hospital rotation policy (FAIR) and sending each patient to the nearest suitable hospital (NORMAL)?
4. How much do these answers depend on the modelling assumptions?

# Literature

## [Repoussis et al. (2016)](https://openaccess.city.ac.uk/id/eprint/19862/)

Our model is an extension of Repoussis et al. (2016). The other sources supply the pieces Repoussis leaves out.

This source provides the structural basis of our model. Repoussis et al. formulate the response to a mass casualty incident as a mixed-integer program that determines ambulance dispatching, patient-to-hospital assignment and the order of treatment at each hospital. The problem is treated as a flexible job shop where patients are jobs, ambulances and hospitals are the machines, and the return trips of ambulances act as sequence-dependent setup times. The model follows START triage in a priority order, considers hospital trauma level and capacity, and minimises the makespan which is defined as the maximum of the completion time of treatment of all patients. The authors show that exact solution becomes difficult as patients are added and propose a MIP-based construction heuristic with local search where they examine ambulance and hospital-bed bottlenecks. Our adaptation differs from theirs in that we are creating a dynamic rather than static model with patient deterioration. We re-solve at each time slice with trips already under way fixed and new casualties added which is the direction taken by Shiri, Akbari and Salman, 2024.

## [Shiri, Akbari & Salman (2024)](https://eprints.whiterose.ac.uk/id/eprint/216001/)

This source studies ambulance routing after a disaster when key information is uncertain and is learned gradually while ambulances are already en route. The uncertain quantities are travel times, victims’ triage levels, treatment times and changes in victims’ conditions. The authors evaluate online algorithms by their competitive ratio against an offline solution with full information, develop several heuristics that run in very low computation time, and show that on a worst-case instance no deterministic or randomized online algorithm achieves a finite competitive ratio. For our project it supports the step from a static to a dynamic model: re-planning as information arrives, with fast heuristics as a fallback when the exact model is too slow, and a treatment of changing victim condition that informs our deterioration thresholds. We take the idea that information arrives over time and build it into an optimization model that is resolved at each time slice, using their treatment of changing victim condition to set the deadlines at which yellow patients become red and red patients are lost.

## [Salmeron & Apte (2010)](https://faculty.nps.edu/jsalmero/docs/2010_POM.pdf)

This source develops a two-stage stochastic optimization model for the problem of positioning relief assets before a natural disaster. First-stage decisions allocate a budget to expand resources while second-stage decisions cover the logistics of rescuing critical patients, delivering resources and transporting people. The objective is to minimise expected casualties, and uncertainty about the event’s location and severity is represented by scenarios with probabilities. Their model treats critical patients alike, so it does not route patients during an event, but it gives us a template for scenario-based uncertainty and probability-weighted objectives.

## [Chang, Chen, Yu and Chang (2026)](https://www.sciencedirect.com/science/article/pii/S0305054826001772)

This source studies the sudden influx of casualties after an earthquake, when ambulances and hospital beds are overwhelmed and conditions change continuously. They formulate a Markov decision process that makes real-time decisions on ambulance dispatch, ambulance redeployment and hospital selection from the current state of the system, with the aim of maximising the expected survival rate. This is the closest recent work to our dynamic setting. We adapt its view of the incident as a system whose state evolves and is re-assessed over time, and its comparison against a current-practice rule, which our nearest-hospital baseline mirrors. We differ in method and setting: instead of learning a policy by simulation, we solve an explicit mixed-integer program at each time slice, so that every recommendation can be traced to a constraint and we model a single-site blast rather than an earthquake across several zones.

## [Shekar (2020)](https://www.hmpgloballearningnetwork.com/site/emsworld/article/1223842/ambulance-allocation-whats-right-balance)

According to a 2020 EMS study, Shekhar (2020) analysed 70 departments from the Firehouse National Run Survey and found an average of 21,057 constituents per ambulance. For consensus on what qualifies as an ambulance for this project’s case, this benchmark was used to estimate the fleet. The 2020 Decennial Census gives populations of 585,708 for Baltimore City and 854,535 for Baltimore County, a combined 1,440,243 (U.S. Census Bureau, 2020). Dividing each by the benchmark gives about 28 ambulances for the city, 41 for the county and 68 in total. As a second estimate, the Baltimore City Fire Department (BCFD) lists 17 medic units and 11 ambulances, 28 transport units in total, and a February 2026 report cites 29. At 29 units, the city’s ratio is about 20,200 residents per unit, close to Shekhar’s national average. Applying that ratio to the county gives about 42 units, for a combined fleet of about 71. The two independent methods therefore agree to within three units, and the model will use an estimated fleet of 68 to 71 ambulances, with 71 as the base case. No published source states how many of these units are staffed and free to respond at a given hour, so the in-service share is treated as a model parameter rather than a fixed value. The model tests shares from 60% to 100% of the fleet, about 41 to 71 units, where the 60% lower bound is a modelling assumption by Claude Sonnet 5.5 and not a published figure. A Maryland Public Information Act request to BCFD and the county fire department for staffing and call-load data would replace this range with a measured value.

# Data

The casualty cohort and some resources are synthetic; the road network, hospitals, trauma designations and ED treatment spaces come from public sources. An interview with Matt Levy (professor of emergency medicine, deputy director of EMS and special operations at Johns Hopkins, and Howard County and regional medical director for Greater Baltimore) and William Forrester Taber (senior tactical fellow at Johns Hopkins focusing on special operations and pre-hospital medicine for Maryland and federal operations) helped us root our project in realism and provided useful insights used throughout the project.

**Road network and travel times.** Road geometry comes from [OpenStreetMap](https://www.openstreetmap.org/), and driving times to each hospital’s ambulance entrance are computed by the open-source [Valhalla](https://github.com/valhalla/valhalla) routing engine on the Maryland extract. From the CCP (418 W Lee St) the 14 hospitals are 4.2 to 30.8 minutes away (Table 1). Routes from each unit’s station to the CCP are computed the same way. The experiments replay the routes Valhalla returned in earlier runs. The road network is the same and no roads are closed, so the routes are identical, and the 84 runs do not need a live routing server.

**Hospitals and ED treatment spaces.** The scenario uses 14 Baltimore-area acute care hospitals, located from public GIS layers ([Maryland iMAP](https://imap.maryland.gov/)). Adult trauma designations follow MIEMSS ([Maryland TraumaNet](https://www.maryland-traumanet.com/resources/trauma-centers/)). Capacity comes from Table 13 of the Maryland Health Care Commission’s [FY2025 hospital chartbook](https://mhcc.maryland.gov/sites/default/files/reports/con_chartbook_md_gen_hosp_fy25.pdf#page=25), an inventory of ED treatment spaces as of June 1, 2024. The 14 hospitals report 635 *monitored* and 225 *non-monitored* spaces. Maryland sets total licensed acute care bed capacity at 140% of a hospital’s average daily census (Maryland Department of Health, n.d.). A hospital that follows this rule runs at about 71% occupancy on an average day, leaving about 29% of licensed beds free. We assume that a fraction $f$ of each pool is available for the MCI, rounded down separately for each hospital and space type. The baseline value $f=0.29$, carried over from our earlier licensed-bed capacity model, gives 176 monitored and 58 non-monitored spaces (234 in total). These are estimates of allocatable simulation capacity, not measured real-time availability; staffing and occupancy are not modelled. Experiment E1 varies $f$ from 0.15 to 0.60.

**Designation rule.** RED and YELLOW patients need a monitored space at a Level I or II trauma center or the dedicated trauma service: Shock Trauma (H001), Johns Hopkins (H002), Sinai (H003) or Bayview (H006). GREEN patients need a non-monitored general-ED space, at any of the 14 hospitals; at H001 they go to the co-located UMMC general ED. GREEN patients never use monitored space, and BLACK patients are not transported. This is a conservative, trauma-focused research assumption, not a universal START rule. As a result, only 75 of the 176 monitored spaces can be used, and **at most $75+58=133$ patients can be delivered at $f=0.29$.** For H001 we use the published UMMC inventory (72 monitored, 17 non-monitored) as one physical limit shared by Shock Trauma and the UMMC general ED. This is provisional: the overlap with Shock Trauma’s own resuscitation bays is unresolved, so we add no capacity for them.

```{=latex}
\begingroup\small
```

Table: Hospital designation, driving distance, and triage eligibility. Published and available ED treatment spaces at $f=0.29$ are listed in the continued table.

| ID | Hospital | Designation | Drive (min) | Receives |
| :-------- | :------------------------------------ | :---------------------- | ---------------: | :-------------- |
| H001 | Shock Trauma / UMMC | PARC | 4.2 | All |
| H010 | UMMC Midtown | General ED | 7.6 | GREEN |
| H004 | Mercy Medical Center | General ED | 7.8 | GREEN |
| H009 | Ascension Saint Agnes | General ED | 11.5 | GREEN |
| H002 | Johns Hopkins Hospital | Level I | 12.1 | All |
| H005 | MedStar Harbor | General ED | 12.5 | GREEN |
| H007 | MedStar Union Memorial | General ED | 17.2 | GREEN |
| H006 | Johns Hopkins Bayview | Level II | 17.7 | All |
| H003 | Sinai Hospital | Level II | 19.2 | All |
| H013 | Northwest Hospital | General ED | 25.5 | GREEN |
| H012 | MedStar Franklin Square | General ED | 26.4 | GREEN |
| H011 | Greater Baltimore Med. Center | General ED | 28.6 | GREEN |
| H008 | MedStar Good Samaritan | General ED | 29.7 | GREEN |
| H014 | UM St. Joseph | General ED | 30.8 | GREEN |

```{=latex}
\endgroup
```

```{=latex}
\begingroup\small\addtocounter{table}{-1}\captionsetup{labelformat=continued}
```

Table: Published and available ED treatment spaces at $f=0.29$ (M monitored, N non-monitored).

| ID | Hospital | Published M / N | Available M / N |
| :-------- | :----------------------------------------- | ------------------------: | -----------------------: |
| H001 | Shock Trauma / UMMC | 72 / 17 | 20 / 4 |
| H010 | UMMC Midtown | 21 / 7 | 6 / 2 |
| H004 | Mercy Medical Center | 33 / 17 | 9 / 4 |
| H009 | Ascension Saint Agnes | 53 / 15 | 15 / 4 |
| H002 | Johns Hopkins Hospital | 55 / 34 | 15 / 9 |
| H005 | MedStar Harbor | 22 / 8 | 6 / 2 |
| H007 | MedStar Union Memorial | 33 / 23 | 9 / 6 |
| H006 | Johns Hopkins Bayview | 40 / 16 | 11 / 4 |
| H003 | Sinai Hospital | 101 / 29 | 29 / 8 |
| H013 | Northwest Hospital | 38 / 15 | 11 / 4 |
| H012 | MedStar Franklin Square | 75 / 11 | 21 / 3 |
| H011 | Greater Baltimore Med. Center | 30 / 24 | 8 / 6 |
| H008 | MedStar Good Samaritan | 31 / 2 | 8 / 0 |
| H014 | UM St. Joseph | 31 / 7 | 8 / 2 |
|  | **Total** | **635 / 225** | **176 / 58** |

```{=latex}
\endgroup
```

```{=latex}
\roomfor{7\baselineskip}
```

**Response resources.** The baseline has 49 ambulances, 3 fire/EMS units and 110 personnel (64 ALS, 46 BLS):

- 2 event-standby ALS ambulances at the CCP from minute 0;
- 12 Baltimore City Fire Department medic units, sent from their stations at minute 0;
- 28 private ambulances staged two per hospital (10-minute mobilization);
- 7 private ambulances at three provider depots (15-minute mobilization);
- 3 fire/EMS units (12 personnel) that support triage, stabilization and incident command.

Hospitals do not always own the ambulances that carry 911 patients. Rather, resources belong to the responding jurisdictions: the Baltimore City Fire Department in the city, the Baltimore County Fire Department together with its volunteer companies in the county, and private ambulance companies.

Personnel information was inaccessible particularly because published headcounts include administrative staff who would not respond to an incident. Because of this, it has been hardcoded as 2 personnel per ambulance as advised.

Each unit reaches the CCP at its request time plus its mobilization delay plus one Valhalla drive from its station. Municipal station locations come from Maryland iMAP. The event-standby and private units, their staging locations and the one-ALS/one-BLS crew of each added ambulance are explicit synthetic assumptions, not a verified roster.

**Casualties and deterioration.** We generated a synthetic cohort of 300 patients with a pseudo random overall triage mix of 1% BLACK, 7% RED, 25% YELLOW and 67% GREEN. This ratio was built on a base split of casualties from bombing data then rescaling, so everything sums to 100%. The base split is a planning judgment estimated with Claude Sonnet 5.5 checked against incident data from Frykberg and Tepas, Terrorist bombings (Annals of Surgery, 1988); Frykberg, Terrorist bombings in Madrid (Critical Care, 2004); Madrid 2004 bombings hospital series (World Journal of Surgery); Arnold, Mass-casualty terrorist bombings, Part I (PubMed); and The Initial Response to the Boston Marathon Bombing (2017). It is not a published triage table, because no source gives a triage split for a stadium blast. It is ordered so that every prefix keeps that mix. The main scenario uses the first 300 (3 BLACK, 21 RED, 75 YELLOW, 201 GREEN), all at the CCP at minute 0. The case series of Branas, Sing and Perron (2000) on Maryland MCIs gives context for the incident scale. Each non-BLACK patient has three hidden stage intervals, drawn once from uniform distributions and saved: GREEN to YELLOW 180–1,440 min, YELLOW to RED 90–180 min, RED to BLACK 30–60 min. After initial triage a waiting patient accumulates exposure toward the next stage. Stabilization by a provider halves the rate, and loading and transport stop it. All runs reuse the same saved draws. BLACK/expectant is a modelled disposition, not death: the model has no death process.

**Operating context.** The regulatory setting comes from [COMAR 10.16.05.06](https://regs.maryland.gov/us/md/exec/comar/10.16.05.06) and the [MIEMSS EMRC](https://www.miemss.org/home/departments/emrc), Maryland’s statewide system linking ambulances, dispatch centers, emergency departments and trauma centers. It defines the decision channels the tool is meant to support. We treat the COMAR minimum as the resources already on site at time zero: for an event fewer than 5,000 people, a minimum of two first responders who are:

(a) Licensed or certified in Maryland in accordance with Education Article, §13-516, Annotated Code of Maryland;

(b) Trained in CPR and the use of automatic defibrillators; and

(c) Functioning under an emergency medical services operational program as defined in COMAR 30.02.01.01B;

```{=latex}
\roomfor{10\baselineskip}
```

The one advanced life support ambulance counts toward transport capacity, and city and county units respond on top of it. With 300 patients, one on-site ambulance and the seven minimum on-site providers can treat a small part of the patient set. It is also stated that organizers must have either an agreement with the local EMS operational program or a contract with a Maryland-licensed commercial ambulance service, approved as part of the event’s EMS plan with local EMS and hospital notification. It is for this case we add another event standby ALS ambulance bringing the total to 2.

# Methods

The solution has two optimization layers and a simulation that connects them (Figure 1):

- **[Routing (Valhalla)](https://github.com/yaoyusi1109/MCI/blob/9ceb4f1210cae07e05b91ca5301822345ea353f2/dynamic_mci/simulation/engine.py):** computes driving times on the Maryland OpenStreetMap road network.
- **[Assignment (Gurobi)](https://github.com/yaoyusi1109/MCI/blob/9ceb4f1210cae07e05b91ca5301822345ea353f2/dynamic_mci/simulation/gurobi_dispatch.py):** at every dispatch decision, a small lexicographic mixed-integer program chooses, for one free ambulance, the patient, hospital and ED space type.
- **[Simulation](https://github.com/yaoyusi1109/MCI/blob/9ceb4f1210cae07e05b91ca5301822345ea353f2/dynamic_mci/simulation/integrated_scheduler.py):** a shared clock that carries out triage, reassessment, deterioration, crew tasks and ambulance trips, and keeps the hospital space ledger. The assignment model is solved again for the next free ambulance.

```{=latex}
\begin{figure}[H]
\centering
\begin{tikzpicture}[
  box/.style={draw=boxline, rounded corners=3pt, line width=0.6pt, minimum height=2.05cm,
              text width=2.45cm, align=center, font=\footnotesize, inner sep=3pt},
  arr/.style={-{Stealth[length=5pt]}, line width=0.8pt, draw=inkc}]
\node[box, fill=boxosm] (osm) {\textbf{OpenStreetMap}\\[4pt] Maryland road network};
\node[box, fill=boxval, right=0.42cm of osm] (val) {\textbf{Valhalla}\\[4pt] routing engine};
\node[box, fill=boxval, right=0.42cm of val] (tt) {\textbf{Travel times}\\[4pt] $d_h$: CCP to hospital $h$;\\ station to CCP};
\node[box, fill=boxgur, right=0.42cm of tt] (gur) {\textbf{Gurobi}\\[4pt] one dispatch for one free ambulance: $x_{phs}$, $(p,h,s)\in F_t$};
\node[box, fill=boxsim, right=0.42cm of gur] (sim) {\textbf{Simulation}\\[4pt] triage, deterioration, crews; load, drive, turnover, return; space ledger};
\draw[arr] (osm) -- (val);
\draw[arr] (val) -- (tt);
\draw[arr] (tt) -- (gur);
\draw[arr] (gur) -- (sim);
\draw[arr] (sim.north) to[out=140,in=40] node[above, font=\footnotesize, text=inkc]{next free ambulance, or next 0.75-min step} (gur.north);
\draw[arr] ($(gur.south)+(0,-0.75)$) node[below, font=\footnotesize, text=inkc]{$P_t$, $k_p$, $w_p$, $c_{hs}$, $U_t$, $h^{\text{last}}_t$ from the simulation state} -- (gur.south);
\end{tikzpicture}
\caption{Solution pipeline. Valhalla turns the OpenStreetMap road network into travel times; Gurobi chooses one patient, hospital and space type for each free ambulance; the simulation carries out the decision and triggers the next solve.}
\end{figure}
```

## Simulation

- **Clock.** The simulation advances in 0.75-minute steps over 1,440 minutes. At each step it first processes finished tasks, arrivals and returns, then gives every free ambulance one solve, in ambulance-ID order.
- **Command.** An event-standby clinician establishes incident command at minute 0. Command passes to the first eligible fire officer when one arrives (minute 4.5 in the baseline). Ambulances are dispatched only while a commander is in place, and the commander does not treat or transport.
- **Triage and information.** Triage-capable providers perform START initial triage at 45 seconds per patient; in the baseline all 300 patients are triaged by minute 26.25. Waiting patients are reassessed every 15 minutes, when EMS personnel are available. The simulation keeps three states: the *true* state (simulator only), the *EMS-observed* state (updated at triage and reassessment), and the *optimizer-known* state. The optimizer-known state equals the observed state, or lags it under the DELAYED observation setting. The optimizer never sees hidden states or stage intervals.
- **Personnel.** Each of the 110 providers does one task at a time: command, triage, reassessment, stabilization, or loading and transport. An ambulance can load only when both crew members are on scene and free. Free providers stabilize waiting patients.
- **Ambulance cycle.** Loading (5 min), drive $d_{h}$, hospital turnover (60 min), drive back, free at the CCP.
- **Hospital spaces.** A space of the required type is reserved when a dispatch is committed and occupied when the patient arrives. Spaces are never released: there is no discharge, treatment duration or secondary transfer. Each pool always satisfies initial = available + reserved + admitted.
- **Validation.** An independent audit checks every run (59 checks): personnel overlaps and activity before arrival, command chronology, complete crews, capacity conservation and compatibility, solver status and gaps, and route exports.

A browser dashboard replays each run on a map of Baltimore (ambulance movements, CCP and hospital boards, capacity charts), so trainers can step through a run. They can also place road blocks before starting one.

## Assignment Model (Gurobi)

Each solve concerns one free ambulance $a$ at one decision time $t$. Both are fixed before the solve, so neither indexes the model. After each solve the simulation reserves the chosen space and marks the patient as loading, so the next free ambulance in the same step sees one patient and one space fewer.

```{=latex}
\roomfor{7\baselineskip}
```

### Sets and Parameters

```{=latex}
\begingroup
```

Table: Sets and parameters of one dispatch solve.

| Symbol | Code | Meaning |
| :--------------- | :--------------------------- | :------------------------------------------------------- |
| $t$ | `decision_time_min` | Current decision time (minutes since the blast) |
| $H$ | `hospitals.csv` | Hospitals (14) |
| $S=\{\mathrm{M},\mathrm{N}\}$ | `SPACES` | ED space types: monitored, non-monitored |
| $p\in P_{t}$ | `candidates` | Patients whose initial triage is done, waiting at the CCP (not loading or being reassessed), with optimizer-known triage RED, YELLOW or GREEN |
| $k_{p}$ | `optimizer_known` | Triage of $p$ known to the optimizer |
| $\pi(k)$ | `PRIORITY` | Priority score: 3 (RED), 2 (YELLOW), 1 (GREEN) |
| $\sigma(k)$ | `REQUIRED_SPACE` | Space type a triage level needs: M for RED and YELLOW, N for GREEN |
| $r_{p}$ | `assessed` | Time the initial triage of $p$ was completed |
| $w_{p}$ |  | Waiting time, $w_p=\max(0,\,t-r_p)$ |
| $d_{h}$ | `travel_minutes[h]` | Valhalla drive time from the CCP to hospital $h$; undefined if no route exists |
| $c_{hs}$ | `for_optimizer()` | Free spaces of type $s$ at $h$ in the live ledger: initial − reserved − occupied |
| $K_{h}$ | `designation_allowed` | Triage levels hospital $h$ receives (designation rule) |
| $U_{t}$ | `known_untriaged` | Patients already at the scene whose initial triage is not complete |
| $h_t^{\mathrm{last}}$ | `last_hospital` | Physical hospital of the most recent committed dispatch by any ambulance (FAIR only) |
| $o_{ph}$ | `list index` | Position of $(p,h)$ in a fixed order: patients in file order, then hospitals in file order |

```{=latex}
\endgroup
```

```{=latex}
\roomfor{7\baselineskip}
```

### Decision Variables

```{=latex}
\begingroup
```

Table: Decision variable.

| Variable | Type | Meaning |
| :-------------- | :------------ | :----------------------------------------------------------------------- |
| $x_{phs}$ | Binary | 1 if ambulance $a$ takes patient $p$ to hospital $h$, into a space of type $s$, at time $t$ |

```{=latex}
\endgroup
```

This is the model’s only variable. There is no ambulance or time index and no makespan variable.

```{=latex}
\roomfor{11\baselineskip}
```

### Objective

Lexicographic (Gurobi multi-objective with zero absolute and relative tolerances), with priorities (1) > (2) > (3) > (4):
$$
\text{(1)}\ \max \sum_{p,h,s} \pi(k_p)\,x_{phs} \qquad \text{(2)}\ \max \sum_{p,h,s} w_p\,x_{phs} \qquad \text{(3)}\ \min \sum_{p,h,s} d_h\,x_{phs} \qquad \text{(4)}\ \min \sum_{p,h,s} o_{ph}\,x_{phs}
$$

Objective (1) takes the highest-triage patient. (2) breaks ties by the longest wait since initial triage, which makes service first come, first served within a triage level. (3) sends the patient to the nearest hospital with a free space of the right type. (4) makes exact ties reproducible.

### Constraints

Let $q_{ps}$, $g_{ph}$, $\rho_{h}$, $e_{p}$ and $f_{ph}$ be 0/1 parameters: $q_{ps}=1$ if $s=\sigma(k_{p})$; $g_{ph}=1$ if $k_{p}\in K_{h}$; $\rho_{h}=1$ if $d_{h}$ is defined; $e_{p}=0$ if the GREEN hold is on, $k_{p}=\mathrm{GREEN}$ and $U_{t}>0$ (else 1); $f_{ph}=0$ if the policy is FAIR, $h=h_t^{\mathrm{last}}$ and $p$ has another hospital that satisfies C2–C6 (else 1).

**C1. Exactly one dispatch.** The free ambulance is assigned one patient, one hospital and one ED space type.
$$
\sum_{p\in P_t}\sum_{h\in H}\sum_{s\in S} x_{phs} = 1
$$

**C2. Space capacity, per type.** Monitored and non-monitored pools are never added together.
$$
\sum_{p\in P_t} x_{phs} \le c_{hs} \qquad \forall\, h\in H,\ s\in S
$$

**C3–C5. Space type, designation and reachability.** A patient takes only the space type their triage needs, at a hospital that receives their triage level and has a route from the CCP.
$$
x_{phs} \le q_{ps}, \qquad x_{phs} \le g_{ph}, \qquad x_{phs} \le \rho_h \qquad \forall\, p, h, s
$$

**C6. GREEN hold.** No GREEN patient leaves while any patient at the scene is untriaged; RED and YELLOW are unaffected.
$$
x_{phs} \le e_p \qquad \forall\, p, h, s
$$

**C7. FAIR rotation** (optional; NORMAL is the default). Two consecutive dispatches, fleet-wide, may not go to the same physical hospital, unless that hospital is the patient’s only feasible one. $h_t^{\mathrm{last}}$ is updated when a dispatch is committed, not on arrival.
$$
x_{phs} \le f_{ph} \qquad \forall\, p, h, s
$$

**Variable domains.** $x_{phs}\in\{0,1\}$.

The code creates $x_{phs}$ only for the feasible assignments $F_t=\{(p,h,s):c_{hs}\ge1,\;q_{ps}=g_{ph}=\rho_h=e_p=f_{ph}=1\}$. It states C1 and C2 explicitly (`exactly_one_dispatch`, `capacity_<h>_<s>`), so C3–C7 hold by construction. If $F_{t}$ is empty, C1 cannot hold. In that case no model is built: the ambulance waits, and the simulation logs a `NO_DISPATCH` event with the blocking reason (designation, space type or route).

### Solution Method and Properties

- **A priority rule written as a MILP.** Each feasible assignment in $F_{t}$ specifies a patient, a hospital and an ED space type. The model ranks these assignments by $(-\pi,-w,d,o)$ and selects the first one. The highest-triage, longest-waiting patient goes to the nearest hospital with a free space of the right type.
- **Sequential versus joint.** All ambulances leave from the CCP, so $d_{h}$ depends only on the hospital. Under NORMAL with this designation rule, RED and YELLOW draw on the same monitored pools and only GREEN uses non-monitored ones. Solving free ambulances one at a time therefore gives the same dispatches as a joint solve with the same priorities, up to exact ties. This can fail when two triage levels with different eligible hospitals compete for the last spaces of a pool, or under FAIR, whose rotation is defined over a sequence of dispatches. In an earlier replay under our licensed-bed model, all 85 multi-ambulance steps gave the same result jointly and sequentially.
- **Scope of optimality.** With zero relative and absolute MIP gaps and an OPTIMAL status, each dispatch MILP is optimal for its four objectives, subject to numerical tolerances. This does not establish optimality for the whole incident, for future ambulance scheduling or for clinical outcomes. Apart from the GREEN hold, the model has no look-ahead.

### Changes Since the Midterm

1. The batch model ($x_{pkh}$, $z_{p}$, makespan $C$) became one dispatch per free ambulance ($x_{phs}$). Makespan is now reported as an outcome, not optimized.
2. Triage priority now comes first (the midterm listed makespan first). Waiting time (2), travel time (3) and a deterministic tie-break (4) were added.
3. One bed pool per hospital became two ED treatment-space pools with a designation rule (C2–C4).
4. The GREEN hold (C6) and the optional FAIR rotation (C7) were added.
5. $r_{p}$ is now the actual completion time of initial triage in the shared personnel schedule.

The [midterm batch model](https://github.com/yaoyusi1109/MCI/blob/9ceb4f1210cae07e05b91ca5301822345ea353f2/dynamic_mci/optimization/optimizer/mci_ambulance_gurobi.py) remains in the code but is not used for the results below.

```{=latex}
\roomfor{14\baselineskip}
```

# Analysis

## Experimental Design

The baseline is the 300-patient cohort with all 49 ambulances, $f=0.29$, private units requested at minute 0, the GREEN hold on, NORMAL observation and the saved deterioration draws. Each [experiment](https://github.com/yaoyusi1109/MCI/blob/9ceb4f1210cae07e05b91ca5301822345ea353f2/dynamic_mci/experiments/run_final_report_matrix.py) changes one or two of these (Table 4). Every setting was run twice, under NORMAL and under FAIR, on the same patients, resources and draws: 84 runs in total. Each setting is a single run on one set of draws, so differences of a few patients or minutes are within run-to-run noise and are not reported as effects. Fleet sizes $N$ take the first $N$ ambulances in a fixed order: the 2 event-standby units, then the 12 municipal units, the 28 hospital-staged units and the 7 depot units. Every run uses its own copy of the scenario and precalculated Valhalla routes, and every run is published with its configuration, scenario snapshot and audit in the [results archive](https://github.com/yaoyusi1109/MCI/tree/9ceb4f1210cae07e05b91ca5301822345ea353f2/dynamic_mci/results/final_report_experiments).

```{=latex}
\roomfor{7\baselineskip}
```

```{=latex}
\begingroup\small
```

Table: Experiments. Every setting was run under both NORMAL and FAIR.

| ID | Question | Varied | Values | Runs |
| :---------- | :------------------------- | :------------------------- | :---------------------------- | -------: |
| E1 | How many patients can the hospitals absorb? | ED availability fraction $f$ | 0.15, 0.29, 0.45, 0.60 | 8 |
| E1c | Does the location of beds matter? | Total spaces ÷ transport need (297), and their split across hospitals | 0.75, 1.0, 1.5 × {uniform, 3 random lognormal splits} | 24 |
| E2 | Do more ambulances help? | Fleet size $N$, at $f=0.29$ and $0.60$ | 2, 6, 12, 24, 49 | 16 |
| E2 timing | Does requesting private units later matter? | Request time of hospital-staged and depot units | 0, 15, 30 min, at $f=0.29$ and $0.60$ | 8 |
| E4 | Are results robust to settings and scale? | GREEN hold off; DELAYED observation; cohort of 100 or 1,000 | one change each | 8 |
| E5 | How much does deterioration speed drive results? | All saved stage intervals × scale | ×0.5, ×2, at three $(f,N)$ points | 12 |
| E6 | When do FAIR and NORMAL differ? | FAIR-contrast cohort (25 RED + 45 YELLOW), $f=1.0$ | $N$ = 6, 12, 24, plus a control at $f=0.29$ | 8 |

```{=latex}
\endgroup
```

## Baseline Run

The two event-standby ambulances take the first RED patients at minute 0.75. Command passes to a fire officer at minute 4.5, and initial triage of all 300 patients ends at minute 26.25, which releases the GREEN hold. Monitored space at the four trauma services fills in order of distance: Shock Trauma at 18.75 min, Johns Hopkins at 41.25, Bayview at 78.0 and Sinai at 120.75. The first GREEN patient leaves at minute 126, and the last non-monitored space is taken at minute 228. The last delivery is at minute 264.75, and nothing moves for the remaining 19 hours.

At 1,440 minutes, 133 patients are delivered: all 21 RED (mean 31.7 min after the blast, maximum 47.3), 54 of 75 YELLOW (mean 88.9 min) and 58 GREEN. 97 are expectant: the 3 initial BLACK patients, plus 21 initially YELLOW and 73 initially GREEN patients who deteriorated while waiting. 70 remain unserved, all initially GREEN. The incident is not cleared, so 264.75 minutes is the last delivery, not a makespan. Ambulances spend 18% of their time on scene on transport cycles. Personnel spend 69% of their time stabilizing waiting patients and 6% reassessing them. The run needed 133 solves and 0.83 s of solver time.

```{=latex}
\roomfor{18\baselineskip}
```

## Hospital Capacity and Fleet Size (E1, E2)

Figure 2 plots E1 and E2.

```{=latex}
\begin{figure}[H]
\centering
\begin{tikzpicture}[
  tick/.style={font=\scriptsize, text=axisc, inner sep=1pt},
  ptitle/.style={font=\footnotesize, text=inkc, inner sep=0pt},
  dlabel/.style={font=\scriptsize, text=inkc, inner sep=1pt}]
\path[use as bounding box] (-0.95,-1.13) rectangle (14.95,4.60);
\begin{scope}[xshift=0cm]
\draw[gridc, line width=0.4pt] (0,0.000) -- (4.0,0.000);
\node[tick, anchor=east] at (-0.08,0.000) {0};
\draw[gridc, line width=0.4pt] (0,1.333) -- (4.0,1.333);
\node[tick, anchor=east] at (-0.08,1.333) {100};
\draw[gridc, line width=0.4pt] (0,2.667) -- (4.0,2.667);
\node[tick, anchor=east] at (-0.08,2.667) {200};
\draw[gridc, line width=0.4pt] (0,4.000) -- (4.0,4.000);
\node[tick, anchor=east] at (-0.08,4.000) {300};
\draw[axisc, line width=0.5pt] (0,0) -- (4.0,0);
\draw[axisc, line width=0.5pt] (0.364,0) -- (0.364,-0.06);
\node[tick, anchor=north] at (0.364,-0.08) {0.15};
\draw[axisc, line width=0.5pt] (1.382,0) -- (1.382,-0.06);
\node[tick, anchor=north] at (1.382,-0.08) {0.29};
\draw[axisc, line width=0.5pt] (2.545,0) -- (2.545,-0.06);
\node[tick, anchor=north] at (2.545,-0.08) {0.45};
\draw[axisc, line width=0.5pt] (3.636,0) -- (3.636,-0.06);
\node[tick, anchor=north] at (3.636,-0.08) {0.60};
\node[ptitle, anchor=south west] at (0,4.120) {(a) Availability $f$, 49 ambulances};
\draw[refc, line width=0.8pt, dash pattern=on 3pt off 2pt] (0.364,0.907) -- (1.382,1.773) -- (2.545,2.840) -- (3.636,3.867);
\draw[serA, line width=1.1pt, line join=round] (0.364,0.907) -- (1.382,1.773) -- (2.545,2.840) -- (3.636,3.720);
\fill[serA, draw=white, line width=0.4pt] (0.364,0.907) circle (1.9pt);
\fill[serA, draw=white, line width=0.4pt] (1.382,1.773) circle (1.9pt);
\fill[serA, draw=white, line width=0.4pt] (2.545,2.840) circle (1.9pt);
\fill[serA, draw=white, line width=0.4pt] (3.636,3.720) circle (1.9pt);
\draw[serB, line width=1.1pt, line join=round] (0.364,2.040) -- (1.382,1.293) -- (2.545,0.533) -- (3.636,0.040);
\fill[serB, draw=white, line width=0.4pt] (0.364,2.040) ++(-1.8pt,-1.8pt) rectangle ++(3.6pt,3.6pt);
\fill[serB, draw=white, line width=0.4pt] (1.382,1.293) ++(-1.8pt,-1.8pt) rectangle ++(3.6pt,3.6pt);
\fill[serB, draw=white, line width=0.4pt] (2.545,0.533) ++(-1.8pt,-1.8pt) rectangle ++(3.6pt,3.6pt);
\fill[serB, draw=white, line width=0.4pt] (3.636,0.040) ++(-1.8pt,-1.8pt) rectangle ++(3.6pt,3.6pt);
\draw[serC, line width=1.1pt, line join=round] (0.364,1.053) -- (1.382,0.933) -- (2.545,0.627) -- (3.636,0.240);
\fill[serC, draw=white, line width=0.4pt] (0.364,1.053) ++(0,2.3pt) -- ++(-2.1pt,-3.6pt) -- ++(4.2pt,0) -- cycle;
\fill[serC, draw=white, line width=0.4pt] (1.382,0.933) ++(0,2.3pt) -- ++(-2.1pt,-3.6pt) -- ++(4.2pt,0) -- cycle;
\fill[serC, draw=white, line width=0.4pt] (2.545,0.627) ++(0,2.3pt) -- ++(-2.1pt,-3.6pt) -- ++(4.2pt,0) -- cycle;
\fill[serC, draw=white, line width=0.4pt] (3.636,0.240) ++(0,2.3pt) -- ++(-2.1pt,-3.6pt) -- ++(4.2pt,0) -- cycle;
\end{scope}
\begin{scope}[xshift=4.95cm]
\draw[gridc, line width=0.4pt] (0,0.000) -- (4.0,0.000);
\draw[gridc, line width=0.4pt] (0,1.333) -- (4.0,1.333);
\draw[gridc, line width=0.4pt] (0,2.667) -- (4.0,2.667);
\draw[gridc, line width=0.4pt] (0,4.000) -- (4.0,4.000);
\draw[axisc, line width=0.5pt] (0,0) -- (4.0,0);
\draw[axisc, line width=0.5pt] (0.298,0) -- (0.298,-0.06);
\node[tick, anchor=north] at (0.298,-0.08) {2};
\draw[axisc, line width=0.5pt] (1.480,0) -- (1.480,-0.06);
\node[tick, anchor=north] at (1.480,-0.08) {6};
\draw[axisc, line width=0.5pt] (2.226,0) -- (2.226,-0.06);
\node[tick, anchor=north] at (2.226,-0.08) {12};
\draw[axisc, line width=0.5pt] (2.971,0) -- (2.971,-0.06);
\node[tick, anchor=north] at (2.971,-0.08) {24};
\draw[axisc, line width=0.5pt] (3.739,0) -- (3.739,-0.06);
\node[tick, anchor=north] at (3.739,-0.08) {49};
\node[ptitle, anchor=south west] at (0,4.120) {(b) Ambulances, $f = 0.29$};
\draw[refc, line width=0.8pt, dash pattern=on 3pt off 2pt] (0.298,1.773) -- (1.480,1.773) -- (2.226,1.773) -- (2.971,1.773) -- (3.739,1.773);
\draw[serA, line width=1.1pt, line join=round] (0.298,0.173) -- (1.480,0.813) -- (2.226,1.773) -- (2.971,1.773) -- (3.739,1.773);
\fill[serA, draw=white, line width=0.4pt] (0.298,0.173) circle (1.9pt);
\fill[serA, draw=white, line width=0.4pt] (1.480,0.813) circle (1.9pt);
\fill[serA, draw=white, line width=0.4pt] (2.226,1.773) circle (1.9pt);
\fill[serA, draw=white, line width=0.4pt] (2.971,1.773) circle (1.9pt);
\fill[serA, draw=white, line width=0.4pt] (3.739,1.773) circle (1.9pt);
\node[dlabel, anchor=west] at (3.859,1.903) {Delivered};
\draw[serB, line width=1.1pt, line join=round] (0.298,3.387) -- (1.480,2.747) -- (2.226,2.120) -- (2.971,1.587) -- (3.739,1.293);
\fill[serB, draw=white, line width=0.4pt] (0.298,3.387) ++(-1.8pt,-1.8pt) rectangle ++(3.6pt,3.6pt);
\fill[serB, draw=white, line width=0.4pt] (1.480,2.747) ++(-1.8pt,-1.8pt) rectangle ++(3.6pt,3.6pt);
\fill[serB, draw=white, line width=0.4pt] (2.226,2.120) ++(-1.8pt,-1.8pt) rectangle ++(3.6pt,3.6pt);
\fill[serB, draw=white, line width=0.4pt] (2.971,1.587) ++(-1.8pt,-1.8pt) rectangle ++(3.6pt,3.6pt);
\fill[serB, draw=white, line width=0.4pt] (3.739,1.293) ++(-1.8pt,-1.8pt) rectangle ++(3.6pt,3.6pt);
\node[dlabel, anchor=west] at (3.859,1.293) {Expectant};
\draw[serC, line width=1.1pt, line join=round] (0.298,0.440) -- (1.480,0.440) -- (2.226,0.107) -- (2.971,0.640) -- (3.739,0.933);
\fill[serC, draw=white, line width=0.4pt] (0.298,0.440) ++(0,2.3pt) -- ++(-2.1pt,-3.6pt) -- ++(4.2pt,0) -- cycle;
\fill[serC, draw=white, line width=0.4pt] (1.480,0.440) ++(0,2.3pt) -- ++(-2.1pt,-3.6pt) -- ++(4.2pt,0) -- cycle;
\fill[serC, draw=white, line width=0.4pt] (2.226,0.107) ++(0,2.3pt) -- ++(-2.1pt,-3.6pt) -- ++(4.2pt,0) -- cycle;
\fill[serC, draw=white, line width=0.4pt] (2.971,0.640) ++(0,2.3pt) -- ++(-2.1pt,-3.6pt) -- ++(4.2pt,0) -- cycle;
\fill[serC, draw=white, line width=0.4pt] (3.739,0.933) ++(0,2.3pt) -- ++(-2.1pt,-3.6pt) -- ++(4.2pt,0) -- cycle;
\node[dlabel, anchor=west] at (3.859,0.893) {Unserved};
\end{scope}
\begin{scope}[xshift=10.4cm]
\draw[gridc, line width=0.4pt] (0,0.000) -- (4.0,0.000);
\draw[gridc, line width=0.4pt] (0,1.333) -- (4.0,1.333);
\draw[gridc, line width=0.4pt] (0,2.667) -- (4.0,2.667);
\draw[gridc, line width=0.4pt] (0,4.000) -- (4.0,4.000);
\draw[axisc, line width=0.5pt] (0,0) -- (4.0,0);
\draw[axisc, line width=0.5pt] (0.298,0) -- (0.298,-0.06);
\node[tick, anchor=north] at (0.298,-0.08) {2};
\draw[axisc, line width=0.5pt] (1.480,0) -- (1.480,-0.06);
\node[tick, anchor=north] at (1.480,-0.08) {6};
\draw[axisc, line width=0.5pt] (2.226,0) -- (2.226,-0.06);
\node[tick, anchor=north] at (2.226,-0.08) {12};
\draw[axisc, line width=0.5pt] (2.971,0) -- (2.971,-0.06);
\node[tick, anchor=north] at (2.971,-0.08) {24};
\draw[axisc, line width=0.5pt] (3.739,0) -- (3.739,-0.06);
\node[tick, anchor=north] at (3.739,-0.08) {49};
\node[ptitle, anchor=south west] at (0,4.120) {(c) Ambulances, $f = 0.60$};
\draw[refc, line width=0.8pt, dash pattern=on 3pt off 2pt] (0.298,3.867) -- (1.480,3.867) -- (2.226,3.867) -- (2.971,3.867) -- (3.739,3.867);
\draw[serA, line width=1.1pt, line join=round] (0.298,0.173) -- (1.480,0.920) -- (2.226,2.067) -- (2.971,3.267) -- (3.739,3.720);
\fill[serA, draw=white, line width=0.4pt] (0.298,0.173) circle (1.9pt);
\fill[serA, draw=white, line width=0.4pt] (1.480,0.920) circle (1.9pt);
\fill[serA, draw=white, line width=0.4pt] (2.226,2.067) circle (1.9pt);
\fill[serA, draw=white, line width=0.4pt] (2.971,3.267) circle (1.9pt);
\fill[serA, draw=white, line width=0.4pt] (3.739,3.720) circle (1.9pt);
\draw[serB, line width=1.1pt, line join=round] (0.298,3.387) -- (1.480,2.653) -- (2.226,1.507) -- (2.971,0.733) -- (3.739,0.040);
\fill[serB, draw=white, line width=0.4pt] (0.298,3.387) ++(-1.8pt,-1.8pt) rectangle ++(3.6pt,3.6pt);
\fill[serB, draw=white, line width=0.4pt] (1.480,2.653) ++(-1.8pt,-1.8pt) rectangle ++(3.6pt,3.6pt);
\fill[serB, draw=white, line width=0.4pt] (2.226,1.507) ++(-1.8pt,-1.8pt) rectangle ++(3.6pt,3.6pt);
\fill[serB, draw=white, line width=0.4pt] (2.971,0.733) ++(-1.8pt,-1.8pt) rectangle ++(3.6pt,3.6pt);
\fill[serB, draw=white, line width=0.4pt] (3.739,0.040) ++(-1.8pt,-1.8pt) rectangle ++(3.6pt,3.6pt);
\draw[serC, line width=1.1pt, line join=round] (0.298,0.440) -- (1.480,0.427) -- (2.226,0.427) -- (2.971,0.000) -- (3.739,0.240);
\fill[serC, draw=white, line width=0.4pt] (0.298,0.440) ++(0,2.3pt) -- ++(-2.1pt,-3.6pt) -- ++(4.2pt,0) -- cycle;
\fill[serC, draw=white, line width=0.4pt] (1.480,0.427) ++(0,2.3pt) -- ++(-2.1pt,-3.6pt) -- ++(4.2pt,0) -- cycle;
\fill[serC, draw=white, line width=0.4pt] (2.226,0.427) ++(0,2.3pt) -- ++(-2.1pt,-3.6pt) -- ++(4.2pt,0) -- cycle;
\fill[serC, draw=white, line width=0.4pt] (2.971,0.000) ++(0,2.3pt) -- ++(-2.1pt,-3.6pt) -- ++(4.2pt,0) -- cycle;
\fill[serC, draw=white, line width=0.4pt] (3.739,0.240) ++(0,2.3pt) -- ++(-2.1pt,-3.6pt) -- ++(4.2pt,0) -- cycle;
\end{scope}
\node[tick, rotate=90, anchor=south] at (-0.62,2.000) {Patients at 1,440 min (of 300)};
\draw[serA, line width=1.1pt] (0.000,-0.820) -- (0.450,-0.820);
\fill[serA, draw=white, line width=0.4pt] (0.225,-0.820) circle (1.9pt);
\node[dlabel, anchor=west] at (0.500,-0.820) {Delivered};
\draw[serB, line width=1.1pt] (2.012,-0.820) -- (2.462,-0.820);
\fill[serB, draw=white, line width=0.4pt] (2.237,-0.820) ++(-1.8pt,-1.8pt) rectangle ++(3.6pt,3.6pt);
\node[dlabel, anchor=west] at (2.512,-0.820) {Expectant (BLACK, not death)};
\draw[serC, line width=1.1pt] (6.266,-0.820) -- (6.716,-0.820);
\fill[serC, draw=white, line width=0.4pt] (6.491,-0.820) ++(0,2.3pt) -- ++(-2.1pt,-3.6pt) -- ++(4.2pt,0) -- cycle;
\node[dlabel, anchor=west] at (6.766,-0.820) {Unserved: still waiting at 1,440 min};
\draw[refc, line width=0.8pt, dash pattern=on 3pt off 2pt] (11.464,-0.820) -- (11.914,-0.820);
\node[dlabel, anchor=west] at (11.964,-0.820) {Usable ED spaces};
\end{tikzpicture}
\caption{Delivered, expectant and unserved patients at 1,440 minutes (NORMAL). (a) ED availability fraction $f$ with 49 ambulances; (b, c) fleet size $N$ at $f = 0.29$ and $f = 0.60$, log-spaced. The dashed line is the number of usable ED spaces: monitored spaces at the four RED/YELLOW hospitals plus all non-monitored spaces.}
\end{figure}
```

**Deliveries equal usable capacity.** With 49 ambulances, deliveries equal the usable spaces exactly at $f$ = 0.15, 0.29 and 0.45 (68, 133 and 213 patients), and reach 279 of 290 at 0.60. Expectant patients fall from 153 to 3. No run with 49 ambulances clears the incident. Every patient still waiting at 1,440 minutes in a 300-patient run was initially GREEN. Non-monitored space, the only space GREEN patients may use, runs out completely, while 101 (at $f$ = 0.29) to 226 (at 0.60) monitored spaces stay unused. All 101 at 0.29, and 215 of the 226 at 0.60, are at hospitals that RED and YELLOW patients may not use.

**More ambulances move patients from expectant to unserved once beds bind.** At $f=0.29$, 12, 24 and 49 ambulances all deliver exactly 133 patients. Faster transport means fewer patients deteriorate (expectant 159, 119, 97), but the patients this saves wait for spaces that do not exist (unserved 8, 48, 70). Ambulance utilization falls from 74% to 37% to 18%. At $f=0.60$, ambulances matter up to 24 (155, 245, 279 delivered for $N$ = 12, 24, 49). The only cleared run at baseline deterioration speed is $f=0.60$ with 24 ambulances (245 delivered, 55 expectant, none unserved, last delivery at 1,044 min). It clears because more patients became expectant, not because care was better.

**With 2 or 6 ambulances, crew time is the bottleneck.** Only 12–13 ($N$ = 2) and 60–69 ($N$ = 6) patients are delivered. Ambulance crews also reassess and stabilize waiting patients, and both members must be free before loading. With $N$ = 2 the four crew members are almost always occupied: no patient is delivered between minute 14 and minute 803.

**Requesting private units later delays urgent care (E2 timing).** Requesting hospital-staged and depot units 15 or 30 minutes late leaves deliveries unchanged. At $f=0.29$, mean RED delivery rises from 31.7 to 44.4 and 55.2 minutes, and expectant patients from 97 to 100 and 102. At $f=0.60$, RED delivery rises from 28.2 to 40.8 and 51.6 minutes.

## Robustness

**Severe understaffing and shared personnel.** When medical personnel are severely limited, triage and transportation compete for the same resources. With 12 or fewer ambulances, completing initial triage takes 82–86 minutes, compared with 26–27 minutes with 24 or more ambulances. However, the current model allows urgent patients to be transported before initial triage is complete, with the first RED patient assigned at 0.75 minutes in every configuration. In the all-GREEN experiment, withholding transportation until triage is complete accelerates triage completion without reducing total deliveries.

**GREEN patient hold.** The GREEN hold prevents ambulances from being occupied by less urgent patients before critical patients are identified. To evaluate its potential cost and benefit, we construct an edge case with 190 GREEN patients and 10 RED patients identified last. With 12 ambulances, enabling the hold increases total deliveries from 192 to 200 and RED deliveries from 2 to 10, while reducing mean RED delivery time from 91.1 to 21.0 minutes. The trade-off is an additional 62.7 minutes in mean GREEN delivery time. These results suggest that the hold protects late-identified urgent patients at a relatively limited cost to overall throughput, although this benefit depends on ambulance availability and the assumed deterioration rates of GREEN patients.

**Delayed observation.** We simulate information delays by withholding triage updates from the dispatcher for 120 or 240 minutes. A 120-minute delay has no observed effect, while a 240-minute delay changes total deliveries and expectant dispositions by at most one patient. However, with 12 ambulances, mean assignment waiting time among patients classified as RED increases by approximately 60 minutes. The limited impact on throughput is largely because YELLOW patients who deteriorate to RED remain relatively high-priority and require the same monitored spaces. Overall, aggregate outcomes are relatively robust to information delays under the tested settings, although patient prioritization may be affected.

## Where the Beds Are (E1c)

E1c sets total available ED spaces to 0.75, 1.0 and 1.5 times the 297 patients who need transport. It splits them across hospitals either uniformly (one fraction everywhere) or by one of three random splits, with each hospital’s share proportional to a lognormal(0, 1) weight and capped at its published spaces. Table 6 shows that **where the beds are matters more than how many there are.**

```{=latex}
\roomfor{7\baselineskip}
```

```{=latex}
\begingroup\setcounter{table}{5}
```

Table: E1c deliveries (NORMAL) by total-space level and split, with usable spaces in parentheses. Usable = monitored spaces at the four RED/YELLOW hospitals plus all non-monitored spaces.

| Total spaces ÷ need | Uniform | Random 1 | Random 2 | Random 3 |
| :-- | --: | --: | --: | --: |
| 0.75 (223 spaces) | 126 (126) | 115 (115) | 168 (168) | 139 (139) |
| 1.0 (296–297 spaces) | 169 (169) | 152 (152) | 201 (201) | 194 (194) |
| 1.5 (444–446 spaces) | 254 (254) | 246 (246) | 269 (269) | 269 (301) |

```{=latex}
\endgroup
```

With the same total, deliveries range from 115 to 168, 152 to 201, and 246 to 269. In 11 of 12 settings they equal the usable capacity exactly: unevenness itself neither helps nor hurts, but whether spaces land in usable pools does. Even when total spaces equal total need, only 152–201 are usable, because 74% of published ED spaces are monitored and most monitored spaces are at hospitals RED and YELLOW patients may not use. The 201 GREEN patients need non-monitored space, but even at 1.5× only 110–118 such spaces exist, so 28–39 patients stay unserved and no run clears. Patients follow the beds: concentrated capacity concentrates load (load CV up to 2.74) and raises outbound travel per delivered patient from 15.0 to 18.7 minutes at 0.75×.

## NORMAL versus FAIR (All Experiments, E6)

**Across the 38 paired settings outside E6, FAIR made no measurable difference to patient totals.** It changes deliveries by −3 to +2 and expectant patients by −2 to +2. Mean RED delivery is later under FAIR in 36 of 38 pairs, by up to 12.2 minutes, and 0.8 minutes earlier in the other two. Total outbound travel is identical in 29 pairs. We did not expect FAIR to improve outcomes, since it can send a patient past the nearest suitable hospital; the surprise is that totals were no worse. This may be because of this specific scenario: once all compatible spaces fill, both policies fill the same spaces, and FAIR changes only which patient goes where and when.

**E6 shows when the policies differ: plenty of beds, few ambulances.** The FAIR-contrast scenario uses the first 25 RED and 45 YELLOW patients of the 1,000-patient cohort, with their saved draws, and all published ED spaces ($f=1.0$). The nearest trauma service, Shock Trauma (4.2 min), then has 72 monitored spaces, enough for all 70 patients. NORMAL sends every patient there, while FAIR must alternate, so half the trips go to Johns Hopkins (12.1 min; Table 7).

```{=latex}
\roomfor{7\baselineskip}
```

```{=latex}
\begingroup\small
```

Table: E6 FAIR-contrast scenario: patient outcomes for 70 urgent patients. NORMAL / FAIR.

| $f$ | $N$ | Delivered | Expectant | Outbound travel (amb-min) | Last delivery (min) |
| -------: | -------: | ----------------: | ----------------: | ------------------------: | ------------------------: |
| 1.0 | 6 | 24 / 22 | 46 / 48 | 102 / 180 | 239.2 / 278.2 |
| 1.0 | 12 | 48 / 43 | 22 / 27 | 203 / 347 | 244.5 / 273.8 |
| 1.0 | 24 | 69 / 68 | 1 / 2 | 292 / 556 | 182.2 / 210.8 |
| 0.29 | 12 | 43 / 43 | 27 / 27 | 408 / 411 | 269.2 / 285.0 |

```{=latex}
\endgroup
```

```{=latex}
\roomfor{7\baselineskip}
```

```{=latex}
\begingroup\small\addtocounter{table}{-1}\captionsetup{labelformat=continued}
```

Table: Deliveries by destination hospital (NORMAL / FAIR).

| $f$ | $N$ | Deliveries by hospital |
| ---------: | ---------: | :------------------------------------------------------------------------------- |
| 1.0 | 6 | H001 24 / H001 11, H002 11 |
| 1.0 | 12 | H001 48 / H001 22, H002 21 |
| 1.0 | 24 | H001 69 / H001 34, H002 34 |
| 0.29 | 12 | spread over 3 / 4 hospitals |

```{=latex}
\endgroup
```

With 12 ambulances, FAIR delivers 5 fewer patients, adds 144 ambulance-minutes of outbound travel and finishes 29 minutes later, in exchange for a 22/21 load split instead of 48/0. In the control at $f=0.29$, Shock Trauma has only 20 monitored spaces, NORMAL is already forced to spread patients, and both policies give the same totals. FAIR’s effect appears only when the nearest hospital has spare beds, and in this model it is a cost.

## Computation and Validation

The 84 runs solved 13,074 dispatch MILPs. All were OPTIMAL with zero relative and absolute MIP gaps, using Gurobi 14.0.0. The models have at most 8,566 binary variables and 29 constraints. Total solver time was 83.9 s (6.4 ms per solve on average, at most 0.40 s), and a full run takes 1.5–37 s of wall-clock time (about 15 s for 300 patients and 37 s for 1,000). All 84 runs pass all 59 audit checks, and all 149 route exports succeed in every run; routes are replayed, not freshly calculated. Computation is not a limitation at this scale.

```{=latex}
\roomfor{12\baselineskip}
```

# Conclusions and Future Work

## Conclusions

1. **Hospital ED capacity and the designation rule bound the response, not the ambulance fleet.** At $f=0.29$, every run with 12 or more ambulances delivers exactly the 133 usable spaces. With 49 ambulances the fleet is idle 82% of the time.
2. **The binding mismatch is non-monitored space for GREEN patients.** Meanwhile 101–226 monitored spaces at non-trauma hospitals stay empty. Letting GREEN patients overflow into those spaces, or relaxing the designation rule, would add capacity exactly where patients are blocked.
3. **Requesting private units immediately matters for urgent patients.** A 15- or 30-minute delay adds about 13 or 24 minutes to mean RED delivery.
4. **FAIR rotation made no measurable difference to patient totals.** We expected it to do worse, because it can send patients past the nearest suitable hospital. The result may be specific to this scenario, where limited ED space leads both policies to fill the same spaces. E6 is the exception: with spare beds at the nearest trauma center, FAIR adds travel and delivers up to 5 fewer patients, so NORMAL remains the default.
5. **The split between expectant and unserved depends on the deterioration assumption.** Results should report “not delivered” with that split and the assumption stated, and “Cleared” and the last delivery time should always be read with those counts.

**Relation to the midterm plan.** We completed the dynamic, resource-escalation (E2, E2 timing) and robustness analyses (E4, E5) and added the capacity analyses (E1, E1c). The dispatch model turned out to be equivalent to a triage–wait–nearest priority rule, so the planned comparison with simple response policies became the NORMAL versus FAIR comparison. We did not apply the model to a documented incident in another city, test road or bridge closures, or implement rolling-horizon re-optimization.

**Limitations.** The cohort is synthetic and present at minute 0, and each setting is a single run on one set of draws. Spaces are never released (no discharge, treatment time or secondary transfer). The availability fraction, the H001 representation, the private resources and the deterioration intervals are modelling assumptions, and the model has no death or survival process. Dispatch is myopic: one ambulance at a time, with no look-ahead beyond the GREEN hold. Crews must finish reassessment and stabilization tasks before they can transport, which dominates small fleets. The experiments replay recorded routes and include no road closures.

## Future work

### Dispatch and hospital capacity

- **GREEN overflow and the designation rule.** GREEN patients wait for non-monitored space while 101–226 monitored spaces at non-trauma hospitals stay empty. We do not know how much of the shortfall comes from these rules rather than from a real lack of space.
- **Bed turnover and secondary transfers.** Spaces are never released, so the baseline delivers no one after minute 264.75. Over 24 hours, some beds would open and some patients would move between hospitals.
- **Joint or look-ahead dispatch.** Each solve covers one ambulance and looks no further ahead than the GREEN hold. Online and dynamic dispatch work treats decisions as linked over time (Shiri, Akbari and Salman, 2024; Chang et al., 2026; Mills, Argon and Ziya, 2018), and we do not know where the myopic rule loses.

### Patient triage, field treatment and uncertainty

- **Triage procedures, demographics and injury types.** Every patient takes 45 seconds to triage, and patients at the same level differ only in their deterioration intervals. In practice, age and injury type also affect how patients worsen and what care they need.
- **Field treatment and patient outcome.** Stabilization halves deterioration for every patient, whatever the injury. Personnel spend 69% of their time on it in the baseline, so the results lean on an assumption we have not tested.
- **Split across triage levels.** The triage mix is a planning judgment, because no source gives a split for a stadium blast. In a real incident it becomes known only as patients are triaged.
- **Uncertainty.** Each setting is a single run on one set of draws, so differences of a few patients cannot be separated from noise. Casualty mix, road closures and hospital availability (Salmerón and Apte, 2010), and loading, turnover and triage times (Wilson et al., 2016), are uncertain in a real incident but fixed in each run.

### Transport and incident scale

- **Aircraft and weather.** Patients travel only by road ambulance, and weather never changes a trip. Both affect how quickly a patient can reach a hospital.
- **Road and bridge closures, route preferences and traffic.** The experiments replay recorded routes with no closures, so they do not show how the results hold up on a disrupted road network.
- **Patient movement, ambulance capacity and error.** All patients start at the CCP, each ambulance carries one patient, and every task goes as planned. A real scene is less orderly, so our delivery times may be optimistic.
- **Multiple MCIs or split CCPs.** All patients leave from one site. Several sites would compete for the same ambulances and hospital spaces, and the nearest hospital would differ by site.
- **Scale.** The largest cohort was 1,000 patients, with 49 ambulances and 14 hospitals. We do not know whether the findings hold for a larger incident or region.

### Regional response and training

- **When to call for more resources.** Resources are fixed at the start of each run, but an incident commander must decide during the incident whether to ask neighbouring counties, another region or FEMA for help. E2 timing shows that requesting private units late delays urgent care.
- **Career and volunteer stations.** Career units are staffed around the clock, while volunteer units are slower and less certain to respond. Treating them alike would overstate how quickly help arrives.
- **BCFD’s MCI policy (MOP 807-1).** The policy sets response levels, extra resources such as helicopters, buses and commercial ambulances, and provider-to-patient treatment ratios. Our response rules are simplified and do not reflect these details.
- **A playable training tool.** Trainers can step through a run but do not make its decisions. In a regional exercise, EMS personnel assess patients, EMRC monitors beds and routing, and incident command calls for assistance, so the training value lies in practising those roles together.

# References

Interview with Matt Levy, professor of emergency medicine, deputy director of EMS and special operations at Johns Hopkins, and Howard County and regional medical director for Greater Baltimore, and with William Forrester Taber, senior tactical fellow at Johns Hopkins focusing on special operations and pre-hospital medicine for Maryland and federal operations. (November 5, 2026)

Arnold, J.L., Tsai, M.-C., Halpern, P., Smithline, H., Stok, E. and Ersoy, G. (2003). ‘Mass-casualty, terrorist bombings: epidemiological outcomes, resource utilization, and time course of emergency needs (Part I)’, *Prehospital and Disaster Medicine*, 18(3), pp. 220–234. doi:10.1017/S1049023X00001096. Available at: <https://cambridge.org/core/journals/prehospital-and-disaster-medicine/article/masscasualty-terrorist-bombings-epidemiological-outcomes-resource-utilization-and-time-course-of-emergency-needs-part-i/2A3CF115B41599F56BB0EF98C13C7EE4>

Baltimore City Fire Department (2010). *Manual of procedure 807-1: Emergency medical services operations, mass casualty incidents (MCI)*. Baltimore, MD: Baltimore City Fire Department. [Reproduced as Survival Factors Attachment 5 in National Transportation Safety Board docket HWY17MH007.]

Baltimore City Fire Department (n.d.). *Our stations*. Available at: <https://www.baltimorecity.gov/fire/our-work/fire-stations>

Baltimore County Fire Department (n.d.b). *Stations*. Available at: <https://www.baltimorecountymd.gov/departments/fire/stations>

Chang, K.-H., Chen, T.-L., Yu, L.-H. and Chang, T.-Y. (2026). ‘Simulation-based dynamic optimization for ambulance dispatch and casualty distribution in mass casualty incidents’, *Computers & Operations Research*, 107559. doi:10.1016/j.cor.2026.107559.

Frykberg, E.R. (2004). ‘Terrorist bombings in Madrid’, *Critical Care*, 9(1), pp. 20–22. doi:10.1186/cc2997. Available at: <https://pmc.ncbi.nlm.nih.gov/articles/PMC1065102>

Frykberg, E.R. and Tepas, J.J. (1988). ‘Terrorist bombings: lessons learned from Belfast to Beirut’, *Annals of Surgery*, 208(5), pp. 569–576. doi:10.1097/00000658-198811000-00005. Available at: <https://pmc.ncbi.nlm.nih.gov/articles/PMC1493790>

Gates, J.D. et al. (2014). ‘The initial response to the Boston Marathon bombing: lessons learned to prepare for the next disaster’, *Annals of Surgery*, 260(6), pp. 960–966. doi:10.1097/SLA.0000000000000914. Available at: <https://pmc.ncbi.nlm.nih.gov/articles/PMC5531449>

Maryland Department of Health (n.d.b). *COMAR 10.16.05.06: Emergency medical services*. Code of Maryland Regulations. Available at: <https://regs.maryland.gov/us/md/exec/comar/10.16.05.06>

Maryland Department of Health (n.d.). *COMAR 10.07.01.06-1: Licensed bed capacity*. Code of Maryland Regulations. Available at: <https://regs.maryland.gov/us/md/exec/comar/10.07.01.06-1>

MarylandFirefighters.com (n.d.). *Baltimore City Fire Department stations*. Available at: <https://www.marylandfirefighters.com/bmore.htm>

Maryland iMAP (n.d.). *Maryland Hospitals - Hospitals* [Dataset]. Available at: <https://data.imap.maryland.gov/datasets/cc9954d3db7c4da18322f533a8c25ea3_0/explore>

MIEMSS (n.d.). *Specialty referral centers*. Maryland Institute for Emergency Medical Services Systems. Available at: <https://www.miemss.org/home/hospitals/specialty-referral-centers>

Pennington, M.L., Cardenas, M., Nesbitt, K., Coe, E., Kimbrel, N.A., Zimering, R.T. and Gulliver, S.B. (2022). ‘Career versus volunteer firefighters: differences in perceived availability and barriers to behavioral health care’, *Psychological Services*, 19(3), pp. 502–507. doi:10.1037/ser0000559. Available at: <https://pmc.ncbi.nlm.nih.gov/articles/PMC9195594/>

OpenStreetMap contributors. *OpenStreetMap*. Dataset. OpenStreetMap Foundation. <https://www.openstreetmap.org/>

Repoussis, P.P., Paraskevopoulos, D.C., Vazacopoulos, A. and Hupert, N. (2016). ‘Optimizing emergency preparedness and resource utilization in mass-casualty incidents’, *European Journal of Operational Research*, 255, pp. 531–544. doi:10.1016/j.ejor.2016.05.047.

Salmerón, J. and Apte, A. (2010). ‘Stochastic optimization for natural disaster asset prepositioning’, *Production and Operations Management*, 19(5), pp. 561–574. doi:10.3401/poms.1080.01119.

Shekhar, A.C. (2020). ‘Ambulance allocation: what’s the right balance?’, *EMS World*, 7 February. Available at: <https://www.hmpgloballearningnetwork.com/site/emsworld/article/1223842/ambulance-allocation-whats-right-balance>

Shiri, D., Akbari, V. and Salman, F.S. (2024). ‘Online algorithms for ambulance routing in disaster response with time-varying victim conditions’, *OR Spectrum*, 46, pp. 785–819. doi:10.1007/s00291-024-00744-4.

Turégano-Fuentes, F. et al. (2008). ‘Injury patterns from major urban terrorist bombings in trains: the Madrid experience’, *World Journal of Surgery*, 32(6), pp. 1168–1175. doi:10.1007/s00268-008-9557-1. Available at: <https://link.springer.com/doi/10.1007/s00268-008-9557-1>

U.S. Census Bureau (2020a). *Baltimore County, Maryland: total population, table P1, 2020 Decennial Census*. Available at: <https://data.census.gov/profile/Baltimore_County,_Maryland?g=050XX00US24005>

U.S. Census Bureau (2020b). *Baltimore city, Baltimore city, Maryland: total population, table P1, 2020 Decennial Census*. Available at: <https://data.census.gov/profile/Baltimore_city,_Baltimore_city,_Maryland?g=060XX00US2451004000>

Valhalla Contributors. [2026]. *Valhalla*. Version [3.8.3]. GitHub. <https://github.com/valhalla/valhalla>

# AI use disclosures

Claude, an AI assistant made by Anthropic (model: Claude Sonnet 5.5, accessed through claude.ai, November to December 2026), was used to support this project. It helped to:

- draft literature review references in Harvard style;
- draft the explanation of how the triage-category ratios were chosen;
- merge multiple drafts of the final report;
- Run diagnostics of Gurobi code;

Claude was not used to generate the optimisation model results. Some inputs are labelled assumptions in the text. The authors take responsibility for the content of this report.

ChatGPT, an AI assistant developed by OpenAI (accessed through chatgpt.com, October to December 2026), and OpenAI Codex were used to support this project. They helped to:

- Identify relevant academic literature, government datasets and emergency medical services protocols;
- Develop, review and refine the mathematical formulation, objective functions and constraints;
- Assist with Python and Gurobi code development, debugging and implementation;
- Develop synthetic patient deterioration and emergency resource availability assumptions;
- Support the integration of Valhalla routing, hospital capacity data and emergency response resources;
- Diagnose and correct simulation logic, including personnel scheduling, incident command transfer and hospital assignment compatibility;
- Assist with experimental validation, reproducibility, GitHub version control and technical documentation;

Numerical optimization and simulation results were generated through execution of the Python simulation framework and Gurobi Optimizer, rather than directly generated by a large language model. AI-assisted code development, execution and validation contributed to producing these results. Synthetic inputs and modeling assumptions are identified in the report where applicable. The authors take responsibility for the mathematical formulation, implementation, interpretation of results and final content of this report.

Expanded resource and shared personnel scheduler acceptance checkpoint

Approved acceptance run: integrated_20261208_021552_c86e5838
This publication preserves that original unique run ID. It is not a new run.

Contents include resolved_config.json, inventory_selection.json, the selected
scenario_snapshot, expanded_validation.json, personnel_validation.json, native
Gurobi model/solution/mapping/decision exports, external route history/current
products and MCI_Dynamic_Results.xlsx. publication_manifest.json lists original
and published SHA-256 checksums. Raw solver logs and console logs are excluded.
Workbook creator/lastModifiedBy metadata is removed; cell values are preserved.
Credentials, email addresses, home-directory paths and SSN patterns were screened.
Patient/personnel identifiers are synthetic simulation IDs, not real identities.

The isolated snapshot contains the first 50 existing patient records, all 49
ambulances, three fire/EMS units and 110 personnel, NORMAL, GREEN hold enabled,
and a 180-minute cutoff. Active Dynamic retains all 300 original patient rows
and their saved deterioration draws. No patient generation occurred.

Outcome: 49 delivered, one expectant, none awaiting/in transport; completed
incident; observed delivery makespan 77.25 minutes. Expectant is not mortality.
Command starts with MedStar at zero and transfers to fire at 4.5 minutes.
Urgent assignment begins at 0.75; actual triage and GREEN release are at 8.25.
Independent personnel audit: zero overlaps and zero pre-arrival tasks.
All 149 external route records succeeded (148 Valhalla and one exact-zero route).
Capacity conservation, complete crews, ambulance returns and report checks pass.
48 unit/acceptance tests pass with no expected failures.

The run_manifest.json records the pre-checkpoint parent commit and an uncommitted
working tree, because the accepted run preceded this checkpoint commit. Every
simulation module's recorded execution hash was checked against the checkpoint
working files and matches exactly. The sequential and existing batch Gurobi
formulations and engine have no changes in this checkpoint.
Zero-gap optimal termination applies to each individual dispatch MILP, not global
incident optimality. No full 300-patient or sensitivity experiment was run here.

The snapshot retains the reviewed draft's pending-approval metadata strings;
resource_expansion_provenance.json records actual approval and installation.
Added staffing is an approved synthetic assumption; approximate staging sites
retain their provenance/confidence. Estimated allocatable hospital capacity is
1,371, floor(0.29 * mean of FY2026 and iMAP licensed beds), not measured real-time
ED/trauma availability. Both original capacity source fields remain in the CSVs.

Reproduction instructions and backup details: ../../config/EXPANSION_VALIDATION.txt
Run reproduction only with new explicit authorization; this publication approval
does not authorize another simulation or optimization formulation changes.

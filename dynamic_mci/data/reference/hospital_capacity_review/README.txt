MHCC source verification and approved treatment-space implementation review

The original FY2025 MHCC Chartbook is archived unmodified in sources with its
SHA-256 recorded in source_verification.json. Table 13 is dated June 1, 2024,
on PDF pages 24-25 / printed pages 19-20. The rendered table images were visually
checked. mhcc_table13_ed_capacity.csv maps the 14 existing hospital IDs explicitly
to source rows, with monitored + non-monitored = total verified per hospital.
Published totals: 635 monitored +225 non-monitored =860 treatment spaces.
The separate 47 non-treatment spaces are excluded. Staffing, occupancy and MCI
availability are not established, nor are detailed equipment standards for the
monitored label. Counts include facility-specific treatment configurations; they
are not evidence of fully interchangeable beds for every adult casualty.

Current complete policy review artifacts:
outputs/hospital_capacity_review/ed_policy_20261208_032721_1a84ad97
contains the all-hospital comparison workbook/CSV, separately floored pool counts
for all seven requested fractions, static max-flow analysis for both patient mixes,
MIEMSS designation audit and candidate hospital rows marked NOT INSTALLED.
The original licensed fields, trauma labels and coordinates are retained.

H001 is unresolved. The primary table labels UMMC with 72 monitored +17
non-monitored spaces. A separate UMMC educational PDF, explicitly updated
July 24, 2020, describes 13 Shock Trauma resuscitation bays. Neither source proves
whether those bays are included in the MHCC 89, or establishes contemporary TRU
capacity. They are not added. The provider document contains public staff contact
details and is retained only as unmodified source evidence, not a screened result.

Proposed representation for approval: separate receiving-service IDs H001_ED and
H001_TRU linked to parent hospital H001, inheriting verified physical-site routing
and coordinate data. GREEN may use only the general-ED non-monitored pool;
dedicated trauma admits RED/YELLOW in monitored spaces. Parent hospital identity
governs FAIR across services. No ambulance, personnel or station is created.
Allocation/nesting must be resolved from authoritative evidence before installing
the service capacities; the software currently rejects unresolved source rows.
The static audit excludes H001 for a verified 13-hospital view, and separately
shows a clearly conditional general-ED GREEN-only case. It never adds TRU bays.

Hopkins scope: Table 13 lists 89 spaces. Table 14 identifies Main ED 89 and a
separate Pediatric ED 35. Only the requested Table 13 count is used; 35 is not
added. UMMC Midtown has its own 28-space row and is not merged with downtown.

The current MIEMSS adult designation list confirms PARC for Shock Trauma alone,
Level I for Johns Hopkins and Level II for Sinai and Bayview. The remaining ten
inventory sites are not listed as designated adult trauma centers. A hand/burn
or pediatric specialty does not establish adult Level II receiving capability.
The MIEMSS HTML source is archived. Existing labels are not automatically changed.
In particular, the PARC label must not be inherited by a separate UMMC general ED.

At 29%, all 14 published rows yield a candidate 176 monitored +58 non-monitored
spaces after separate flooring, total234. This includes unresolved H001 and is
not an approved installed capacity. The verified 13-hospital audit yields 55
trauma-eligible monitored and54 GREEN-compatible non-monitored beds: a static
bound of109 assignments for either requested 297-patient mix. The conditional
H001 general-ED-only case adds4 GREEN spaces, giving113, with no TRU addition.
Only the100% requested fraction is statically feasible in the verified13 view;
that does not imply actual staffing, availability, successful delivery or throughput.

Reproduce source extraction: python -m experiments.prepare_ed_capacity_review
(PyMuPDF 2.2 was installed only in outputs/research_tools for this source task).
Reproduce comparison/static audit: python -m experiments.prepare_ed_policy_review
(creates a unique review directory; never runs or installs a scenario).
initial_extraction_verification.json retains metadata from before the complete
policy arrived; source_verification.json reflects the complete policy and pending
H001 service scope. Raw original gold CSVs and scenario files remain unchanged.

The preceding review describes the historical pre-approval state. Original
extraction metadata is retained as dated evidence, not the installed status.

SUBSEQUENT APPROVAL AND INSTALLED EXPERIMENT POLICY
The user approved the provisional H001 representation explicitly: MHCC UMMC
72 monitored/17 non-monitored spaces form the single combined physical inventory.
No 13-bay addition is made. H001_TRU (known RED/YELLOW) and H001_ED (known GREEN)
are receiving destinations, not extra hospital capacity records. Both use H001's
one two-pool ledger and existing physical route. The unresolved source overlap
remains a limitation; this approval does not verify its exact operational scope.

All 14 rows are installed in active Dynamic with NORMAL policy. At 29%, separate
flooring yields 176 monitored/58 non-monitored, total234. Approved trauma-eligible
monitored capacity is75, and GREEN-compatible non-monitored capacity58; the
remaining101 monitored spaces are incompatible with the trauma-focused policy.
The revised static bound for either frozen reference mix is133 assignments.
Run the current comparison with:
python -m experiments.prepare_ed_policy_review --approved-h001
The older review outputs remain unchanged and describe their historical scopes.

The user resolved the experiment choice to FAIR only, with a unique run published
under results/expanded_300_fair_ed_capacity after validation. Global NORMAL/null
inventory defaults remain. Publication and a normal push only to the personal
origin/brianna-dynamic-mci branch are explicitly authorized after validation.

Raw original downloaded PDFs/HTML and contact-bearing evidence remain local,
unmodified and ignored by Git. Safe source counts, original URLs/SHA-256, and the
two MHCC table-page renderings are published. Do not mistake raw public staff
contacts for simulation personnel; no source contact details are included in
the experimental artifacts. Source CSVs hospitals_baltimore/stations_baltimore
remain unchanged. Legacy experiment reproduction requires the complete original
snapshot, including its legacy compatibility matrix, not a method-only toggle.

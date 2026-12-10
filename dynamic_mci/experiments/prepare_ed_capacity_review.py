"""Extract source-only ED inventory; never install capacity or compatibility changes.

Requires PyMuPDF, installed for this review under outputs/research_tools. Original
PDFs are read-only. Repeated identical extraction is allowed; differing output
requires a new destination instead of overwriting previous evidence.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys

BASE=Path(__file__).resolve().parents[1]
REVIEW=BASE/'data/reference/hospital_capacity_review'
MHCC='https://mhcc.maryland.gov/sites/default/files/reports/con_chartbook_md_gen_hosp_fy25.pdf'
TRU='https://www.umms.org/ummc/-/media/files/ummc/health-services/neurosurgery/medical-student-courses_ummc-neurosurgery.pdf?upd=20200724162158'
CROSSWALK=(
 ('H001','University of MD Medical Center',25),
 ('H002','Johns Hopkins Hospital',25),
 ('H003','Sinai Hospital of Baltimore',25),
 ('H004','Mercy Medical Center',25),
 ('H005','MedStar Harbor Hospital',25),
 ('H006','Johns Hopkins Bayview Medical Center',24),
 ('H007','MedStar Union Memorial Hospital',25),
 ('H008','MedStar Good Samaritan Hospital',25),
 ('H009','Ascension Saint Agnes Hospital',24),
 ('H010','University of MD Medical Center Midtown Campus',25),
 ('H011','Greater Baltimore Medical Center',25),
 ('H012','MedStar Franklin Square Medical Center',25),
 ('H013','Northwest Hospital Center',25),
 ('H014','University of MD St. Joseph Medical Center',25))


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def extract_counts(text,name):
    pattern=re.compile(re.escape(name)+r'\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s*$')
    matches=[pattern.search(' '.join(line.split())) for line in text.splitlines()]
    matches=[tuple(map(int,m.groups())) for m in matches if m]
    if len(matches)!=1:raise ValueError(f'Expected one exact source row: {name}')
    total,monitored,nonmonitored,nontreatment=matches[0]
    if total!=monitored+nonmonitored:raise ValueError(f'Published row does not reconcile: {name}')
    return total,monitored,nonmonitored,nontreatment


def write_preserving(path,data):
    if path.exists():
        if path.read_bytes()!=data:raise FileExistsError(f'Preserve existing evidence; choose a new output: {path.name}')
    else:path.write_bytes(data)


def prepare(output=REVIEW):
    try:import pymupdf
    except ImportError:
        sys.path.insert(0,str(BASE/'outputs/research_tools'))
        import pymupdf
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    source=REVIEW/'sources/mhcc_fy2025_hospital_chartbook.pdf'
    trauma_source=REVIEW/'sources/ummc_neurosurgery_student_courses.pdf'
    scenario=BASE/'data/scenarios/camden_yards_dynamic'
    protected=[p for p in scenario.iterdir() if p.is_file()]+[BASE/'data/reference'/n for n in ('hospitals_baltimore.csv','stations_baltimore.csv')]
    before={p:sha(p) for p in protected}
    with (scenario/'hospitals.csv').open(encoding='utf-8-sig',newline='') as f:
        hospitals={r['hospital_id']:r for r in csv.DictReader(f)}
    if set(hospitals)!={r[0] for r in CROSSWALK}:raise ValueError('Hospital inventory changed; review crosswalk')
    doc=pymupdf.open(source)
    pages={p:doc[p-1].get_text(sort=True) for p in (24,25)}
    for p,text in pages.items():
        if 'Table 13:' not in text or 'June 1, 2024' not in text:raise ValueError('Source title/reference date changed')
        write_preserving(output/f'table13_pdf_page_{p}.txt',text.encode('utf-8'))
    trauma=pymupdf.open(trauma_source)
    tru_text=' '.join(trauma[1].get_text().split())
    if 'TRU has 13 trauma bays' not in tru_text or 'Updated 7/24/2020' not in tru_text:raise ValueError('TRU source/date changed')
    table14=doc[26].get_text(sort=True)
    if 'Main ED' not in table14 or 'Pediatric ED' not in table14:raise ValueError('Verify Hopkins campus/ED scope manually')
    rows=[]
    for hid,name,page in CROSSWALK:
        h=hospitals[hid];total,mon,non,nontreatment=extract_counts(pages[page],name)
        issues='Published facility aggregate; staffed/unoccupied spaces, age mix and specialty-room interchangeability are not established.'
        if hid=='H001':issues+=' Existing H001 combines UMMC and Shock Trauma; Table 13 labels only UMMC. TRU nesting within the 89 ED spaces is unresolved; do not add 13.'
        if hid=='H002':issues+=' Table 14 labels the corresponding 89 as Main ED and separately lists Pediatric ED 35. Table 13 reports one 89-space Hopkins row; no pediatric addition is made.'
        if hid=='H010':issues+=' Separate Midtown Campus row; not merged with UMMC downtown/H001.'
        rows.append({'hospital_id':hid,'scenario_hospital_name':h['name'],'mhcc_hospital_name':name,
            'trauma_level':h['trauma_level'],'licensed_beds_fy2026':h['licensed_beds_fy2026'],
            'imap_license_capacity':h['imap_license_capacity'],'current_available_beds':h['available_beds'],
            'ed_treatment_spaces':total,'ed_monitored_spaces':mon,'ed_non_monitored_spaces':non,
            'ed_non_treatment_spaces_excluded':nontreatment,
            'ed_capacity_source':MHCC+f'#page={page}','ed_capacity_table':'Table 13',
            'ed_capacity_pdf_page':page,'ed_capacity_printed_page':page-5,
            'ed_capacity_reference_date':'2024-06-01',
            'ed_capacity_definition':'Published monitored plus non-monitored ED treatment spaces; separate non-treatment column excluded. No staffing, occupancy or MCI availability inference.',
            'trauma_treatment_spaces':13 if hid=='H001' else '',
            'trauma_capacity_source':TRU if hid=='H001' else '',
            'trauma_capacity_reference_date':'2020-07-24' if hid=='H001' else '',
            'trauma_capacity_status':'HISTORICAL_TRU_BAYS_OVERLAP_UNKNOWN_NOT_ADDED' if hid=='H001' else 'NOT_SEPARATELY_VERIFIED_NOT_ZERO',
            'capacity_provenance':'SOURCE_DERIVED_COUNTS_ONLY_NOT_INSTALLED', 'scope_and_limitations':issues})
    stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\r\n')
    writer.writeheader();writer.writerows(rows)
    write_preserving(output/'mhcc_table13_ed_capacity.csv',stream.getvalue().encode('utf-8'))
    manifest={'status':'SOURCE_VERIFIED_NOT_INSTALLED_H001_SCOPE_UNRESOLVED','checkpoint':'dcb7479',
        'preserved_run_id':'integrated_20261208_023023_ab90e7ce','table':'13','chartbook_label':'FY2025',
        'table_reference_date':'2024-06-01','pdf_pages':[24,25],'printed_pages':[19,20],
        'source_files':{'mhcc_fy2025_hospital_chartbook.pdf':{'url':MHCC,'sha256':sha(source)},
            'ummc_neurosurgery_student_courses.pdf':{'url':TRU,'sha256':sha(trauma_source),'document_updated':'2020-07-24','finding':'13 TRU trauma bays; not added to MHCC ED counts.','raw_document_contains_public_staff_contact_information':True}},
        'totals':{k:sum(r[k] for r in rows) for k in ('ed_treatment_spaces','ed_monitored_spaces','ed_non_monitored_spaces','ed_non_treatment_spaces_excluded')},
        'clinical_definition_limit':'Table 13 does not specify detailed monitored-space equipment/staffing standards. No assignment of patient acuity to pool has been inferred.',
        'pending_scope':'Complete treatment-space policy is approved. H001 ED/TRU source nesting and receiving-service representation still require verification/approval before installation.',
        'trauma_non_addition_reason':'Provider describes a separate TRU, but its 2020 count does not establish non-overlap with MHCC UMMC 2024 reporting. Unknown is not zero.',
        'original_gold_and_scenario_sha256':{p.relative_to(BASE).as_posix():v for p,v in before.items()},
        'all_original_inputs_unchanged':all(sha(p)==v for p,v in before.items()),
        'extraction_code_sha256':sha(Path(__file__)),'pdf_reader_version':pymupdf.__version__}
    write_preserving(output/'source_verification.json',(json.dumps(manifest,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({'status':manifest['status'],'hospitals':len(rows),'totals':manifest['totals'],'original_inputs_unchanged':manifest['all_original_inputs_unchanged']},indent=2))
    return rows,manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=REVIEW)
    prepare(parser.parse_args().output)

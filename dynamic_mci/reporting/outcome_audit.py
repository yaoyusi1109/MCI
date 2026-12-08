"""Reconcile modeled BLACK states with dispositions without inferring mortality."""
import argparse
from collections import Counter
import json
from pathlib import Path


def summarize(result):
    patients = result['patients']
    initial_black = {p['id'] for p in patients if p['initial'] == 'BLACK'}
    deteriorated = {e['patient_id'] for e in result['events']
                    if e['event'] == 'PATIENT_STATE_CHANGED' and e['to_triage'] == 'BLACK'}
    categories = Counter()
    for p in patients:
        origin = 'initially_BLACK' if p['id'] in initial_black else (
            'deteriorated_to_BLACK' if p['id'] in deteriorated else 'no_BLACK_transition')
        categories[(origin, p['disposition'], p['true'], p['observed'])] += 1
    return {
        'patients_total': len(patients), 'initially_black': len(initial_black),
        'patients_deteriorating_to_black': len(deteriorated),
        'final_dispositions': dict(Counter(p['disposition'] for p in patients)),
        'delivered_with_final_true_black': sum(p['disposition'] == 'DELIVERED' and p['true'] == 'BLACK' for p in patients),
        'delivered_with_final_observed_black': sum(p['disposition'] == 'DELIVERED' and p['observed'] == 'BLACK' for p in patients),
        'state_disposition_breakdown': [dict(zip(
            ['origin', 'disposition', 'final_true_triage', 'final_observed_triage', 'patients'], [*key, count]))
            for key, count in sorted(categories.items())],
        'interpretation': [
            'BLACK state, expectant disposition and delivered disposition are separate modeled attributes.',
            'The existing simulator can deliver a patient whose true or observed state is BLACK; this report does not change commitment or observation behavior.',
            'Final observed triage is not necessarily the optimizer-known triage at assignment.',
            'Neither BLACK nor expectant establishes death; delivery does not establish survival.',
            'This audit only reports outcomes; it does not change the simulation or optimizer.'],
    }


def write_audit(directory):
    from openpyxl import Workbook
    directory = Path(directory)
    json_path, excel_path = directory / 'outcome_audit.json', directory / 'MCI_Outcome_Audit.xlsx'
    if json_path.exists() or excel_path.exists():
        raise FileExistsError('Outcome audit already exists')
    result = json.loads((directory / 'integrated_results.json').read_text())
    audit = summarize(result)
    assert sum(r['patients'] for r in audit['state_disposition_breakdown']) == audit['patients_total']
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Outcome Definitions'
    sheet.append(['Measure', 'Value'])
    for key in ['patients_total','initially_black','patients_deteriorating_to_black',
                'delivered_with_final_true_black','delivered_with_final_observed_black']:
        sheet.append([key, audit[key]])
    for key, value in audit['final_dispositions'].items():
        sheet.append([key, value])
    for line in audit['interpretation']:
        sheet.append(['Interpretation', line])
    sheet = workbook.create_sheet('State and Disposition')
    sheet.append(list(audit['state_disposition_breakdown'][0]))
    for row in audit['state_disposition_breakdown']:
        sheet.append(list(row.values()))
    for sheet in workbook:
        sheet.freeze_panes = 'A2'
        for col in sheet.columns:
            sheet.column_dimensions[col[0].column_letter].width = min(90, max(18, max(len(str(c.value or '')) for c in col)))
    workbook.save(excel_path)
    json_path.write_text(json.dumps(audit, indent=2) + '\n', encoding='utf-8')
    return audit


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    print(json.dumps(write_audit(parser.parse_args().directory), indent=2))

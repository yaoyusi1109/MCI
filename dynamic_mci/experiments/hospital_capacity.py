"""Explicit data preparation only; estimates never change a running bed ledger."""
from decimal import Decimal, ROUND_FLOOR
import json
from simulation.treatment_spaces import LEGACY,ED,H001_PROVISIONAL,SHARED_ED_TRAUMA,estimate,fraction,whole


def calculate(hospitals,config,source_rows=None):
    method=config['capacity_method'];overrides=config.get('hospital_availability_fractions',{})
    representation=config.get('h001_capacity_representation')
    if representation not in (None,'',H001_PROVISIONAL):raise ValueError('Unsupported H001 capacity representation')
    ids={h['hospital_id'] for h in hospitals}
    if set(overrides)-ids:raise ValueError('Unknown hospital availability override')
    sources={r['hospital_id']:r for r in source_rows or []}
    if len(sources)!=len(source_rows or []):raise ValueError('Duplicate ED source hospital')
    if sources and set(sources)!=ids:raise ValueError('ED source must match all hospital IDs explicitly')
    rows=[];issues=[]
    for original in hospitals:
        h=dict(original);hid=h['hospital_id']
        rate=overrides.get(hid,config.get('mci_availability_fraction',.29));fraction(rate)
        provenance={'method':method,'availability_fraction':str(rate),
            'availability_interpretation':'Experimental initial availability assumption; not measured ED occupancy or real-time availability.'}
        if method==LEGACY:
            a=whole(h.get('licensed_beds_fy2026'),'licensed_beds_fy2026')
            b=whole(h.get('imap_license_capacity'),'imap_license_capacity')
            h['available_beds']=str(int(((Decimal(a)+Decimal(b))/2*fraction(rate)).to_integral_value(rounding=ROUND_FLOOR)))
            provenance['formula']='floor(mean(FY2026 licensed, iMAP licensed) * fraction)'
        elif method==ED:
            source=sources.get(hid,h)
            for key in ('ed_monitored_spaces','ed_non_monitored_spaces','ed_capacity_source','ed_capacity_reference_date','ed_capacity_definition'):
                if source.get(key) in (None,''):raise ValueError(f'Missing ED source {key} for {hid}')
                h[key]=source[key]
            sm=whole(h['ed_monitored_spaces'],'ed_monitored_spaces');sn=whole(h['ed_non_monitored_spaces'],'ed_non_monitored_spaces')
            total=source.get('ed_total_treatment_spaces',source.get('ed_treatment_spaces'))
            if whole(total,'ed_total_treatment_spaces')!=sm+sn:raise ValueError('ED source totals disagree')
            h['ed_total_treatment_spaces']=str(sm+sn)
            h['available_monitored_beds']=str(estimate(sm,rate))
            h['available_non_monitored_beds']=str(estimate(sn,rate))
            h['available_beds']=str(int(h['available_monitored_beds'])+int(h['available_non_monitored_beds']))
            h['receiving_service_type']=source.get('receiving_service_type',h.get('receiving_service_type','UNRESOLVED' if h['trauma_level']=='PARC' else 'GENERAL_ED'))
            h['capacity_scope_status']=source.get('capacity_scope_status',h.get('capacity_scope_status','UNRESOLVED' if h['trauma_level']=='PARC' else 'VERIFIED'))
            if hid=='H001' and representation==H001_PROVISIONAL:
                if (sm,sn)!=(72,17) or h['ed_capacity_reference_date']!='2024-06-01' or h['trauma_level']!='PARC':
                    raise ValueError('Provisional H001 approval requires the preserved PARC label and MHCC 72/17 inventory dated 2024-06-01')
                h['receiving_service_type']=SHARED_ED_TRAUMA
                h['capacity_scope_status']='PROVISIONAL_APPROVED'
                h['parent_hospital_id']='H001'
                h['h001_capacity_representation']=H001_PROVISIONAL
                provenance.update(h001_representation=H001_PROVISIONAL,
                    unresolved_source_scope='The MHCC UMMC inventory may overlap dedicated Shock Trauma spaces; use its 72 monitored and 17 non-monitored spaces as the combined physical limit provisionally.',
                    historical_tru_bays_added=False,
                    receiving_destinations={'H001_TRU':'Known RED/YELLOW in monitored space','H001_ED':'Known GREEN in non-monitored space'},
                    capacity_accounting='One H001 ledger with two space pools; receiving destinations have no additional independent capacity.')
            provisional=hid=='H001' and representation==H001_PROVISIONAL
            if not provisional and (h['capacity_scope_status']!='VERIFIED' or h['receiving_service_type'] not in ('GENERAL_ED','DEDICATED_TRAUMA')):
                issues.append(f'{hid}: receiving-service scope/nesting requires source verification and representation approval')
            provenance.update(formula='floor(monitored * fraction) + floor(non_monitored * fraction); no minimum-one adjustment',
                source=h['ed_capacity_source'],reference_date=h['ed_capacity_reference_date'],
                shared_capacity='Reporting total only; exactly two non-reusable capacity pools.',
                scope_status=h['capacity_scope_status'])
        else:raise ValueError('Unknown capacity method')
        h['mci_availability_fraction']=str(rate);h['capacity_method']=method
        h['capacity_provenance']=json.dumps(provenance,sort_keys=True)
        rows.append(h)
    return rows,issues

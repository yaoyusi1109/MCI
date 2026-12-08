"""Approved space eligibility and non-reusable receiving capacity; legacy inputs remain flat."""
from decimal import Decimal, InvalidOperation, ROUND_FLOOR
import math

MONITORED='MONITORED'
NON_MONITORED='NON_MONITORED'
SPACES=(MONITORED,NON_MONITORED)
LEGACY='LICENSED_INPATIENT_ESTIMATE'
ED='ED_TREATMENT_SPACE_ESTIMATE'
H001_PROVISIONAL='PROVISIONAL_COMBINED_MHCC'
SHARED_ED_TRAUMA='SHARED_ED_TRAUMA'
REQUIRED_SPACE={'RED':MONITORED,'YELLOW':MONITORED,'GREEN':NON_MONITORED}
ED_FIELDS=('ed_monitored_spaces','ed_non_monitored_spaces','ed_total_treatment_spaces',
    'available_monitored_beds','available_non_monitored_beds','ed_capacity_source',
    'ed_capacity_reference_date','ed_capacity_definition','capacity_method','capacity_provenance',
    'mci_availability_fraction','receiving_service_type','capacity_scope_status','parent_hospital_id',
    'h001_capacity_representation')


def whole(value,label):
    try:n=Decimal(str(value))
    except (InvalidOperation,ValueError):raise ValueError(f'Missing/invalid {label}') from None
    if not n.is_finite() or n<0 or n!=n.to_integral_value():raise ValueError(f'Invalid nonnegative count: {label}')
    return int(n)


def fraction(value):
    try:n=Decimal(str(value))
    except (InvalidOperation,ValueError):raise ValueError('Invalid availability fraction') from None
    if not n.is_finite() or not 0<=n<=1:raise ValueError('Availability fraction must be between zero and one')
    return n


def estimate(count,value):
    return int((Decimal(whole(count,'source spaces'))*fraction(value)).to_integral_value(rounding=ROUND_FLOOR))


def designation_allowed(triage,hospital):
    level=str(hospital['trauma_level']).upper()
    service=hospital.get('receiving_service_type')
    if level not in ('PARC','I','II','III','NONE'):raise ValueError('Unrecognized trauma designation')
    if service not in ('GENERAL_ED','DEDICATED_TRAUMA',SHARED_ED_TRAUMA):raise ValueError('Explicit receiving service type required')
    if service==SHARED_ED_TRAUMA and (hospital.get('hospital_id')!='H001' or level!='PARC'):
        raise ValueError('Shared provisional ED/trauma representation is approved only for H001')
    if triage in ('RED','YELLOW'):return level in ('I','II') or (level=='PARC' and service in ('DEDICATED_TRAUMA',SHARED_ED_TRAUMA))
    if triage=='GREEN':return service in ('GENERAL_ED',SHARED_ED_TRAUMA)
    return False


def receiving_destination(hospital,triage):
    """Reporting destination only; this never introduces another capacity key.

    H001 retains one physical-hospital ledger. Known RED/YELLOW are received by
    its dedicated trauma service; known GREEN are received by its general ED.
    Both destinations consume the appropriate type from the same H001 inventory.
    """
    if not designation_allowed(triage,hospital):raise ValueError('Incompatible receiving destination')
    if hospital.get('receiving_service_type')==SHARED_ED_TRAUMA:
        return 'H001_ED' if triage=='GREEN' else 'H001_TRU'
    return hospital['hospital_id']


def compatibility_rows(hospitals):
    return [{'triage':t,'hospital_id':h['hospital_id'],'compatible':int(designation_allowed(t,h))}
            for t in ('RED','YELLOW','GREEN','BLACK') for h in hospitals]


def capacity_inputs(hospitals,config):
    method=config.get('capacity_method',LEGACY)
    if method==LEGACY:
        if any(h.get('capacity_method')==ED for h in hospitals):raise ValueError('ED rows require explicit ED runtime configuration')
        return None
    if method!=ED:raise ValueError('Unsupported capacity method')
    ids=[h['hospital_id'] for h in hospitals]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate hospital capacity key')
    shared=[h for h in hospitals if h.get('receiving_service_type')==SHARED_ED_TRAUMA]
    if shared:
        matching=[h for h in hospitals if (h.get('parent_hospital_id') or h['hospital_id'])=='H001']
        if len(shared)!=1 or len(matching)!=1 or matching[0]['hospital_id']!='H001':
            raise ValueError('H001 receiving destinations must share one physical capacity row; do not duplicate capacity')
    result={}
    for h in hospitals:
        provisional=h.get('receiving_service_type')==SHARED_ED_TRAUMA
        scope_ok=h.get('capacity_scope_status')==('PROVISIONAL_APPROVED' if provisional else 'VERIFIED')
        if h.get('capacity_method')!=ED or not scope_ok:
            raise ValueError(f"Receiving capacity scope requires approval/verification: {h['hospital_id']}")
        if not all(h.get(k) for k in ('ed_capacity_source','ed_capacity_reference_date','ed_capacity_definition','capacity_provenance')):
            raise ValueError('ED capacity requires source, reference date, definition and provenance')
        mon=whole(h.get('available_monitored_beds'),'available_monitored_beds')
        non=whole(h.get('available_non_monitored_beds'),'available_non_monitored_beds')
        if mon+non!=whole(h.get('available_beds'),'derived available_beds'):raise ValueError('ED total is derived, not an independent capacity pool')
        sm=whole(h.get('ed_monitored_spaces'),'ed_monitored_spaces');sn=whole(h.get('ed_non_monitored_spaces'),'ed_non_monitored_spaces')
        if sm+sn!=whole(h.get('ed_total_treatment_spaces'),'ed_total_treatment_spaces'):raise ValueError('Source space totals do not reconcile')
        if provisional:
            if (config.get('h001_capacity_representation')!=H001_PROVISIONAL
                    or h.get('h001_capacity_representation')!=H001_PROVISIONAL):
                raise ValueError('H001 provisional combined capacity requires explicit approved configuration')
            if (sm,sn)!=(72,17) or h.get('ed_capacity_reference_date')!='2024-06-01':
                raise ValueError('H001 provisional approval is limited to the published 72/17 inventory dated 2024-06-01')
        if mon>sm or non>sn:raise ValueError('Estimated availability exceeds published spaces')
        rate=config.get('hospital_availability_fractions',{}).get(h['hospital_id'],config.get('mci_availability_fraction',.29))
        if h.get('mci_availability_fraction') not in (None,'') and fraction(h['mci_availability_fraction'])!=fraction(rate):
            raise ValueError('Reprepare capacity inputs after changing the availability fraction')
        if mon!=estimate(sm,rate) or non!=estimate(sn,rate):raise ValueError('Available capacity does not match separately floored source pools')
        if h.get('receiving_service_type')=='DEDICATED_TRAUMA' and non:
            raise ValueError('Dedicated trauma receiving service cannot expose a general-ED non-monitored pool')
        designation_allowed('BLACK',h)
        result[h['hospital_id']]={MONITORED:mon,NON_MONITORED:non}
    return result


def typed(capacity):
    types={isinstance(v,dict) for v in capacity.values()}
    if len(types)>1:raise ValueError('Do not mix flat and treatment-space capacities')
    return types=={True}


def route_available(travel,h):
    value=travel.get(h)
    return isinstance(value,(int,float)) and math.isfinite(value) and value>=0


def feasible_assignments(patients,capacity,compatible,travel):
    """Only optimizer-known triage is read. Result is (patient,hospital,space)."""
    is_typed=typed(capacity)
    for value in capacity.values():
        for n in ([value.get(s,0) for s in SPACES] if is_typed else [value]):whole(n,'available capacity')
    choices=[];blocked=[]
    for p in patients:
        triage=p['observed'];space=REQUIRED_SPACE.get(triage)
        if space is None:continue
        hospitals=[h for h in capacity if (triage,h) in compatible]
        options=[]
        for h in hospitals:
            n=capacity[h].get(space,0) if is_typed else capacity[h]
            if whole(n,'available capacity')>0 and route_available(travel,h):options.append((p,h,space if is_typed else None))
        choices.extend(options)
        if not options:
            reasons=[]
            if not hospitals:reasons.append('HOSPITAL_DESIGNATION')
            else:
                with_beds=[h for h in hospitals if (capacity[h].get(space,0) if is_typed else capacity[h])>0]
                if not with_beds:reasons.append((space+'_CAPACITY') if is_typed else 'HOSPITAL_CAPACITY')
                if not any(route_available(travel,h) for h in (with_beds or hospitals)):reasons.append('ROUTE_AVAILABILITY')
            blocked.append({'patient_id':p['id'],'optimizer_known_triage':triage,'required_space_type':space if is_typed else None,'reasons':reasons})
    return choices,blocked


class TreatmentSpaceBedLedger:
    """Available = initial - reserved - cumulative admitted, independently per pool."""
    def __init__(self,capacity):
        self.initial={h:{s:whole(v[s],s) for s in SPACES} for h,v in capacity.items()}
        self.reservations={};self.occupied={};self.timeline=[];self.space_timeline=[];self.saturation={}
        for h in self.initial:self._record(0,h,'INITIAL',None,None)

    def counts(self,h,s=None):
        spaces=SPACES if s is None else (s,)
        initial=sum(self.initial[h][space] for space in spaces)
        reserved=sum(k==h and space in spaces for k,space in self.reservations.values())
        occupied=sum(k==h and space in spaces for k,space in self.occupied.values())
        return {'initial':initial,'available':initial-reserved-occupied,'reserved':reserved,'occupied':occupied}

    def available(self,h,s=None):return self.counts(h,s)['available']

    def for_optimizer(self):return {h:{s:self.available(h,s) for s in SPACES} for h in self.initial}

    def snapshot(self):return {h:self.counts(h) for h in sorted(self.initial)}

    def snapshot_by_space(self):
        return [{'hospital_id':h,'space_type':s,**self.counts(h,s),'admitted':self.counts(h,s)['occupied'],'saturation_time_min':self.saturation.get((h,s))}
                for h in sorted(self.initial) for s in SPACES]

    def _record(self,t,h,event,pid,s):
        self.timeline.append({'time_min':round(t,4),'hospital_id':h,'event':event,'patient_id':pid,**self.counts(h)})
        for space in SPACES if s is None else (s,):
            row={'time_min':round(t,4),'hospital_id':h,'space_type':space,'event':event,'patient_id':pid,**self.counts(h,space)}
            row['admitted']=row['occupied']
            self.space_timeline.append(row)
            if row['available']==0:self.saturation.setdefault((h,space),round(t,4))

    def reserve(self,pid,h,t,space_type=None):
        if space_type not in SPACES:raise ValueError('Selected treatment-space type required')
        if pid in self.reservations or pid in self.occupied:raise ValueError('Patient already has a bed')
        if self.available(h,space_type)<1:raise ValueError('Selected treatment-space pool exhausted')
        self.reservations[pid]=(h,space_type);self._record(t,h,'BED_RESERVED',pid,space_type)

    def occupy(self,pid,h,t,space_type=None):
        pair=self.reservations.get(pid)
        if pair is None or pair[0]!=h or (space_type is not None and pair[1]!=space_type):raise ValueError('No matching typed reservation')
        del self.reservations[pid];self.occupied[pid]=pair;self._record(t,h,'BED_OCCUPIED',pid,pair[1])

    def validate(self):
        issues=[]
        if set(self.reservations)&set(self.occupied):issues.append('Patient both reserved and admitted')
        for row in self.space_timeline:
            if min(row[k] for k in ('available','reserved','occupied'))<0 or sum(row[k] for k in ('available','reserved','occupied'))!=row['initial']:
                issues.append('Treatment-space capacity conservation violation')
        return issues

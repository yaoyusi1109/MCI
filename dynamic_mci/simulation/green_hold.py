"""Operational eligibility gate using communicated triage and released census only."""
from simulation.treatment_spaces import feasible_assignments


def evaluate_green_hold(patients, known_untriaged, capacity, compatible, travel, enabled=True):
    """Patients have the same minimal schema supplied to the sequential optimizer.

    No true states, future assessment times or deterioration parameters are read.
    An urgent patient without a feasible hospital does not authorize a GREEN
    fallback while initial triage is incomplete. Feasible urgent transports proceed.
    """
    green=[p for p in patients if p['observed']=='GREEN']
    urgent=[p for p in patients if p['observed'] in ('RED','YELLOW')]
    feasible_ids={p['id'] for p,_,_ in feasible_assignments(urgent,capacity,compatible,travel)[0]}
    feasible_urgent=[p for p in urgent if p['id'] in feasible_ids]
    # Hold GREEN eligibility, not urgent ambulance departures. Keeping the gate
    # active while urgent patients move avoids a transient GREEN release event.
    active=bool(enabled and known_untriaged>0 and green)
    if not enabled:reason='POLICY_DISABLED'
    elif known_untriaged==0:reason='INITIAL_TRIAGE_COMPLETE'
    elif not green:reason='NO_GREEN_PATIENTS_WAITING'
    elif feasible_urgent:reason='GREEN_DEFERRED_URGENT_TRANSPORT_ALLOWED'
    elif urgent:reason='URGENT_WAITING_WITH_NO_FEASIBLE_HOSPITAL'
    else:reason='ONLY_GREEN_WAITING_WITH_UNTRIAGED_PATIENTS'
    eligible=[p for p in patients if not active or p['observed']!='GREEN']
    return eligible,{'active':active,'reason':reason,'known_untriaged_count':known_untriaged,
                     'green_waiting_count':len(green),'urgent_waiting_count':len(urgent),
                     'urgent_feasible_patient_count':len(feasible_urgent)}

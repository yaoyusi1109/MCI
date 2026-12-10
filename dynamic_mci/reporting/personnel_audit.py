"""Independent interval audit; does not alter simulation schedules or reports."""
from collections import Counter,defaultdict

EPS=1e-7


def audit_personnel(result,unit_arrivals):
    by_person=defaultdict(list)
    before_arrival=[]
    for index,row in enumerate(result.get('staff_timeline',[])):
        if row['role']=='AVAILABLE' or row['end_min']<=row['start_min']+EPS:
            continue
        by_person[row['personnel_id']].append((index,row))
        arrival=unit_arrivals.get(row['unit_id'])
        if arrival is None or row['start_min']<arrival-1e-4:
            before_arrival.append({'interval_index':index,**row,'unit_arrival_min':arrival})
    overlaps=[]
    for person,rows in sorted(by_person.items()):
        rows.sort(key=lambda item:(item[1]['start_min'],item[1]['end_min'],item[0]))
        for position,(first_index,first) in enumerate(rows):
            for second_index,second in rows[position+1:]:
                if second['start_min']>=first['end_min']-EPS:
                    break
                start=max(first['start_min'],second['start_min'])
                end=min(first['end_min'],second['end_min'])
                if end>start+EPS:
                    overlaps.append({'personnel_id':person,'start_min':start,'end_min':end,
                                     'overlap_min':round(end-start,6),'first_interval_index':first_index,
                                     'second_interval_index':second_index,'first':first,'second':second})
    return {'status':'FAIL' if overlaps or before_arrival else 'PASS',
            'overlapping_task_pairs':len(overlaps),
            'personnel_with_overlaps':len({row['personnel_id'] for row in overlaps}),
            'overlap_role_pairs':{'+'.join(key):value for key,value in Counter(
                tuple(sorted((row['first']['role'],row['second']['role']))) for row in overlaps).items()},
            'tasks_before_arrival':before_arrival,'overlaps':overlaps,
            'semantics':'Half-open task intervals [start,end); AVAILABLE is not a task. Counts are overlapping pairs, not unique minutes or unique patient counts.'}

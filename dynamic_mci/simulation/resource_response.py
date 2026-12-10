"""Initial release/arrival semantics shared by preview and integrated execution."""
import math


def yes(value):return str(value).strip().upper() in ('TRUE','YES','1')


def initial_response(unit,station,pickup,config,get_route,get_station_location):
    category=unit.get('resource_category','')
    uid=unit['unit_id']
    request_value=unit.get('request_min')
    if request_value is None or request_value=='':request_value=unit.get('dispatch_min') or 0
    request=float(config.get('resource_request_times_min',{}).get(category,request_value))
    delay=float(config.get('resource_mobilization_delays_min',{}).get(category,
        unit.get('mobilization_delay_min') or 0))
    request=float(config.get('resource_request_overrides_min',{}).get(uid,request))
    delay=float(config.get('mobilization_delay_overrides_min',{}).get(uid,delay))
    if any(not math.isfinite(n) or n<0 for n in (request,delay)):
        raise ValueError('Resource request and mobilization must be finite and nonnegative')
    release=request+delay
    prepositioned=yes(unit.get('prepositioned',False))
    if prepositioned:
        origin=get_station_location(station)
        if release!=0 or any(abs(float(a)-float(b))>1e-8 for a,b in zip(origin,pickup)):
            raise ValueError('Prepositioned units must be at the CCP and available at minute zero')
        route={'travel_minutes':0.0,'distance_miles':0.0,'coordinates':[list(pickup),list(pickup)],
               'vertex_minutes':[0.0,0.0],'routing_provider':'PREPOSITIONED_ZERO_TRAVEL'}
    else:
        route=get_route(get_station_location(station),pickup,explain=True)
    travel=float(route['travel_minutes'])
    if not math.isfinite(travel) or travel<0:raise ValueError('Invalid initial travel time')
    return {'unit_id':uid,'station_id':unit['station_id'],'unit_type':unit['unit_type'],
        'provider':unit.get('provider',''),'resource_category':category,
        'prepositioned':prepositioned,'request_min':request,'mobilization_delay_min':delay,
        'dispatch_min':release,'travel_minutes':travel,'arrival_min':release+travel,'route':route}

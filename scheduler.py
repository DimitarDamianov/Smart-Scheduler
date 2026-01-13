# scheduler.py
from datetime import datetime, timedelta

def has_conflict(existing, new):
    return not (new['end'] <= existing['start'] or new['start'] >= existing['end'])

def find_next_slot(events, duration_minutes):
    events = sorted(events, key=lambda e: e['start'])
    now = datetime.now()
    check = now
    dur = timedelta(minutes=duration_minutes)
    for ev in events:
        if check + dur <= ev['start']:
            return check
        if check < ev['end']:
            check = ev['end']
    return check

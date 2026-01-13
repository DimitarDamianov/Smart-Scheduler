import re
from datetime import datetime, timedelta
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from calendar_utils import get_calendar_service
from dateparser import parse as dp_parse
import pytz

LOCAL_TIMEZONE = 'Europe/Bucharest'

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

class NLRequest(BaseModel):
    text: str
    duration: int | None = None  # optional duration

# Helper to get all future events
def get_future_events():
    svc = get_calendar_service()
    now_iso = datetime.utcnow().isoformat() + 'Z'
    end_date = (datetime.utcnow() + timedelta(days=30)).isoformat() + 'Z'
    return svc.events().list(
        calendarId='primary',
        timeMin=now_iso,
        timeMax=end_date,
        singleEvents=True,
        orderBy='startTime'
    ).execute().get('items', [])

# Helper to check for overlaps
def find_overlaps(start, end, exclude_event_id=None):
    overlaps = []
    for e in get_future_events():
        if exclude_event_id and e.get('id') == exclude_event_id:
            continue
        s = e['start']['dateTime'] if 'dateTime' in e['start'] else e['start']['date']
        t = e['end']['dateTime'] if 'dateTime' in e['end'] else e['end']['date']
        s_dt = datetime.fromisoformat(s.replace('Z', '+00:00')).replace(tzinfo=None)
        t_dt = datetime.fromisoformat(t.replace('Z', '+00:00')).replace(tzinfo=None)
        if not (end <= s_dt or start >= t_dt):
            overlaps.append(e)
    return overlaps

@app.post("/nlp_schedule")
async def nlp_schedule(req: NLRequest):
    text = req.text
    duration = req.duration
    m = re.search(r'\bfor\s+(\d+)\s*(hour|minute)s?\b', text, flags=re.IGNORECASE)
    if m:
        val  = int(m.group(1))
        unit = m.group(2).lower()
        duration = val * 60 if 'hour' in unit else val
        text = re.sub(r'\bfor\s+\d+\s*(?:hour|minute)s?\b', '', text, flags=re.IGNORECASE)
    if not duration:
        duration = 60
    dt = None
    now = datetime.now()
    text_lower = text.lower()
    def extract_time(text):
        time_patterns = [
            r'(\d{1,2}(?::\d{2})?\s*(?:am|pm|AM|PM))',
            r'(\d{1,2}:\d{2})',
            r'(\d{1,2})\s*(am|pm|AM|PM)'
        ]
        for pattern in time_patterns:
            m = re.search(pattern, text, re.IGNORECASE)
            if m:
                t = dp_parse(m.group(0))
                if t:
                    return t.hour, t.minute
        return None, None
    if 'tomorrow' in text_lower:
        dt = now + timedelta(days=1)
        h, m = extract_time(text)
        if h is not None and m is not None:
            dt = dt.replace(hour=h, minute=m, second=0, microsecond=0)
    elif any(day in text_lower for day in ['monday','tuesday','wednesday','thursday','friday','saturday','sunday']):
        days_map = {
            'monday': 0, 'mon': 0,
            'tuesday': 1, 'tue': 1, 'tues': 1,
            'wednesday': 2, 'wed': 2,
            'thursday': 3, 'thu': 3, 'thurs': 3,
            'friday': 4, 'fri': 4,
            'saturday': 5, 'sat': 5,
            'sunday': 6, 'sun': 6
        }
        for day_name, day_num in days_map.items():
            if day_name in text_lower:
                current_day = now.weekday()
                days_ahead = day_num - current_day
                if 'next' in text_lower or days_ahead <= 0:
                    days_ahead += 7
                dt = now + timedelta(days=days_ahead)
                h, m = extract_time(text)
                if h is not None and m is not None:
                    dt = dt.replace(hour=h, minute=m, second=0, microsecond=0)
                break
    elif re.search(r'\b(\d{1,2})(st|nd|rd|th)?\b', text_lower) or re.search(r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\b', text_lower):
        dt = dp_parse(text, settings={
            'PREFER_DATES_FROM': 'future',
            'RELATIVE_BASE': now,
            'RETURN_AS_TIMEZONE_AWARE': False,
            'PREFER_DAY_OF_MONTH': 'first'
        })
        h, m = extract_time(text)
        if dt and h is not None and m is not None:
            dt = dt.replace(hour=h, minute=m, second=0, microsecond=0)
    if not dt:
        dt = dp_parse(
            text,
            settings={
                'PREFER_DATES_FROM': 'future',
                'RELATIVE_BASE': now,
                'RETURN_AS_TIMEZONE_AWARE': False,
                'PREFER_DAY_OF_MONTH': 'first'
            }
        )
        if not dt:
            dt = dp_parse(
                text,
                settings={
                    'PREFER_DATES_FROM': 'future',
                    'RELATIVE_BASE': now,
                    'RETURN_AS_TIMEZONE_AWARE': False,
                    'PREFER_DAY_OF_MONTH': 'current'
                }
            )
    if not dt:
        h, m = extract_time(text)
        if h is not None and m is not None:
            dt = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if not dt:
        dt = now.replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=1)
    if not dt:
        return JSONResponse({"error": "Could not parse date/time from: " + req.text}, status_code=400)
    tz = pytz.timezone(LOCAL_TIMEZONE)
    if dt.tzinfo is None:
        start = tz.localize(dt)
    else:
        start = dt.astimezone(tz)
    end = start + timedelta(minutes=duration)
    # Check for overlaps
    overlaps = find_overlaps(start.replace(tzinfo=None), end.replace(tzinfo=None))
    if overlaps:
        # Return warning and info about the first overlap, do not offer to move
        return JSONResponse({
            "warning": f"Event overlaps with another event: '{overlaps[0]['summary']}' from {overlaps[0]['start']['dateTime']} to {overlaps[0]['end']['dateTime']}",
            "overlap_event": overlaps[0],
            "new_event": {
                "summary": req.text,
                "start": start.isoformat(),
                "end": end.isoformat(),
                "duration": duration
            }
        }, status_code=409)
    # No overlaps, create event
    svc = get_calendar_service()
    event_body = {
      'summary': req.text,
      'start': {'dateTime': start.isoformat(), 'timeZone': LOCAL_TIMEZONE},
      'end':   {'dateTime': end.isoformat(),   'timeZone': LOCAL_TIMEZONE}
    }
    created = svc.events().insert(calendarId='primary', body=event_body).execute()
    return {
      "scheduled": {
        "summary": req.text,
        "start": start.isoformat(),
        "end": end.isoformat()
      },
      "link": created.get("htmlLink")
    }

@app.post("/cascade_move")
async def cascade_move(request: Request):
    data = await request.json()
    new_event = data['new_event']
    overlap_event = data['overlap_event']
    # Move the overlap_event after the new_event
    svc = get_calendar_service()
    tz = pytz.timezone(LOCAL_TIMEZONE)
    # Calculate new start/end for the overlap event
    new_start = datetime.fromisoformat(new_event['end'])
    old_start = datetime.fromisoformat(overlap_event['start']['dateTime'].replace('Z', '+00:00')).replace(tzinfo=None)
    old_end = datetime.fromisoformat(overlap_event['end']['dateTime'].replace('Z', '+00:00')).replace(tzinfo=None)
    duration = old_end - old_start
    new_end = new_start + duration
    # Update the event in Google Calendar
    event_id = overlap_event['id']
    event_patch = {
        'start': {'dateTime': new_start.isoformat(), 'timeZone': LOCAL_TIMEZONE},
        'end':   {'dateTime': new_end.isoformat(),   'timeZone': LOCAL_TIMEZONE}
    }
    svc.events().patch(calendarId='primary', eventId=event_id, body=event_patch).execute()
    # Check for further overlaps (cascade)
    further_overlaps = find_overlaps(new_start, new_end, exclude_event_id=event_id)
    if further_overlaps:
        # Recursively move the next overlap
        next_event = further_overlaps[0]
        next_new_event = {
            "summary": next_event['summary'],
            "start": new_end.isoformat(),
            "end": (new_end + (datetime.fromisoformat(next_event['end']['dateTime'].replace('Z', '+00:00')).replace(tzinfo=None) - datetime.fromisoformat(next_event['start']['dateTime'].replace('Z', '+00:00')).replace(tzinfo=None))).isoformat(),
            "duration": (datetime.fromisoformat(next_event['end']['dateTime'].replace('Z', '+00:00')).replace(tzinfo=None) - datetime.fromisoformat(next_event['start']['dateTime'].replace('Z', '+00:00')).replace(tzinfo=None)).total_seconds() // 60
        }
        await cascade_move(Request({
            "type": "http",
            "json": lambda: {"new_event": next_new_event, "overlap_event": next_event}
        }))
    return {"moved": True}

@app.get("/events")
async def get_events():
    """Get upcoming events from Google Calendar"""
    try:
        svc = get_calendar_service()
        now_iso = datetime.utcnow().isoformat() + 'Z'
        
        # Get events for the next 30 days
        end_date = (datetime.utcnow() + timedelta(days=30)).isoformat() + 'Z'
        
        events = svc.events().list(
            calendarId='primary',
            timeMin=now_iso,
            timeMax=end_date,
            singleEvents=True,
            orderBy='startTime'
        ).execute().get('items', [])
        
        return events
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

@app.get("/")
async def homepage():
    return FileResponse("static/index.html")

# parser.py
import re
import dateparser
from datetime import datetime, timedelta

def parse_text_event(text: str, default_duration=60):
    # Use regex and dateparser for title and date extraction
    title = text
    dt = dateparser.parse(
        text,
        settings={'PREFER_DATES_FROM':'future','RELATIVE_BASE':datetime.now()}
    )
    if not dt:
        dt = datetime.now().replace(hour=12, minute=0, second=0, microsecond=0)
    m = re.search(r'(\d{1,2}(:\d{2})?\s*(AM|PM|am|pm))', text)
    if m:
        t = dateparser.parse(m.group(0))
        if t is not None:
        dt = dt.replace(hour=t.hour, minute=t.minute)
    m2 = re.search(r'(\d+)\s*(hour|minute)', text.lower())
    if m2:
        val = int(m2.group(1))
        dur = timedelta(hours=val) if 'hour' in m2.group(2) else timedelta(minutes=val)
    else:
        dur = timedelta(minutes=default_duration)
    return {"title": title, "start": dt, "end": dt + dur}

import datetime

import requests

#
# Helper module (no execute()) for the collection dates of mymuell/jumomind:
# GET <url> returns a JSON list like
#   {"id": "175837311", "title": "Gelbe Tonne", "trash_name": "SRB_GT",
#    "day": "2026-12-30", "description": "", "color": "e5ff09", "default_off": 0}
# trash_name is the type (trash_appointment_type.id).
#

TIMEOUT_SEC=20

# varchar lengths of trash_appointment and trash_appointment_type
MAX_LEN={"title": 50, "description": 50, "color": 25, "type_id": 50}

# fields compared with an existing appointment
COMPARE_FIELDS=["title", "day", "description", "color", "type_id"]


class InvalidResponse(Exception):
    pass


def fetch_dates(url, timeout=TIMEOUT_SEC):
    response=requests.get(url, headers={"Accept": "application/json"}, timeout=timeout)
    response.raise_for_status()
    try:
        data=response.json()
    except ValueError as err:
        raise InvalidResponse(f"no JSON: {err}")
    if not isinstance(data, list):
        raise InvalidResponse(f"expected a list, got {type(data).__name__}")
    return data


def to_appointment(entry):
    if not isinstance(entry, dict):
        raise InvalidResponse(f"expected an object, got {type(entry).__name__}")

    try:
        id=int(str(entry['id']).strip())
        day=datetime.date.fromisoformat(str(entry['day']).strip()[:10]).isoformat()
    except (KeyError, ValueError) as err:
        raise InvalidResponse(f"invalid id or day in {entry}: {err}")

    title=_text(entry.get('title'), "title")
    type_id=_text(entry.get('trash_name'), "type_id")
    if title=="" or type_id=="":
        raise InvalidResponse(f"title or trash_name missing in {entry}")

    return {"id": id, "title": title, "day": day, "description": _text(entry.get('description'), "description"),
        "color": _text(entry.get('color'), "color"), "type_id": type_id}


def _text(value, field):
    return str(value or '').strip()[:MAX_LEN[field]]


# existing: rows of trash_appointment (day as datetime or text), today: datetime.date
# returns (inserts, updates, deletes): updates are (id, changed fields), deletes are ids.
# The calendar may deliver an appointment again with a new id (e.g. at the turn of the
# year): appointments from today up to the last day of the answer that are missing in
# the answer are deleted. Past ones stay, an empty answer deletes nothing.
def plan_changes(appointments, existing, today):
    by_id={int(row['id']): _normalize(row) for row in existing}
    ids={appointment['id'] for appointment in appointments}
    inserts=[]
    updates=[]
    deletes=[]
    if appointments!=[]:
        first=today.isoformat()
        last=max(appointment['day'] for appointment in appointments)
        deletes=sorted(id for id, row in by_id.items() if id not in ids and first<=row['day']<=last)
    for appointment in appointments:
        old=by_id.get(appointment['id'])
        if old==None:
            inserts.append(appointment)
            continue
        changed={field: appointment[field] for field in COMPARE_FIELDS if old.get(field)!=appointment[field]}
        if changed!={}:
            updates.append((appointment['id'], changed))
    return inserts, updates, deletes


def _normalize(row):
    result={field: str(row.get(field) or '') for field in COMPARE_FIELDS}
    result['day']=result['day'][:10]
    return result


# types used by the appointments but not in trash_appointment_type, name from the title
def missing_types(appointments, known_type_ids):
    known=set(known_type_ids)
    result={}
    for appointment in appointments:
        if appointment['type_id'] not in known and appointment['type_id'] not in result:
            result[appointment['type_id']]=appointment['title']
    return result

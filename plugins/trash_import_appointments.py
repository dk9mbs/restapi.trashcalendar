import datetime

import requests

from trash_lib_jumomind import fetch_dates, to_appointment, plan_changes, missing_types, InvalidResponse

#
# Action trash_import_appointments: reads the next collection dates from the online
# calendar (mymuell/jumomind, URL in the setting trash.import.url) and writes them
# to trash_appointment. New appointments are inserted, changed ones updated, future
# ones missing in the answer deleted (the calendar changes ids now and then), past
# ones stay. Unknown types are created in trash_appointment_type. Runs in the queue
# (schedule "Entsorgung: Termine importieren").
# output: inserted, updated, deleted, unchanged, types_created
#

def today():
    return datetime.date.today()

def execute(context, plugin_context, params, api):
    url=api.setting.get_value("trash.import.url", "").strip()
    if url=="":
        raise api.errors.BadRequest("setting trash.import.url is empty")

    try:
        appointments=[to_appointment(entry) for entry in fetch_dates(url)]
    except requests.RequestException as err:
        raise api.errors.BadRequest(f"calendar not reachable: {err}")
    except InvalidResponse as err:
        raise api.errors.BadRequest(f"invalid answer of the calendar: {err}")

    known_types=[row['id'] for row in api.db.by_alias("trash_appointment_type").get_result()]
    new_types=missing_types(appointments, known_types)
    for id, name in new_types.items():
        api.db.by_alias("trash_appointment_type", data={"id": id, "name": name}, type="insert")

    existing=api.db.fetchxml("""
    <restapi type="select">
        <table name="trash_appointment" alias="a"/>
        <select>
            <field name="id" table_alias="a"/>
            <field name="title" table_alias="a"/>
            <field name="day" table_alias="a"/>
            <field name="description" table_alias="a"/>
            <field name="color" table_alias="a"/>
            <field name="type_id" table_alias="a"/>
        </select>
    </restapi>
    """).get_result()

    inserts, updates, deletes=plan_changes(appointments, existing, today())
    for appointment in inserts:
        api.db.by_alias("trash_appointment", data=appointment, type="insert")
    for id, changed in updates:
        api.db.by_alias("trash_appointment", id=id, data=changed, type="update")
    for id in deletes:
        api.db.by_alias("trash_appointment", id=id, type="delete")

    output={"inserted": len(inserts), "updated": len(updates), "deleted": len(deletes),
        "unchanged": len(appointments)-len(inserts)-len(updates), "types_created": sorted(new_types)}
    params['output'].update(output)

    if appointments==[]:
        api.log.warning(f"no appointments from {url}")
    api.process.set_status_info(f"{output['inserted']} neu, {output['updated']} geändert, {output['deleted']} gelöscht, {output['unchanged']} unverändert")

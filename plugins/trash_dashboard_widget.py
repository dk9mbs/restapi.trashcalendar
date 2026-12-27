import datetime
import re

#
# Action iot_dashboard_get_widgets: tile with the next collection days for the smart
# home dashboard (format: IoTSensorNet, dashboard/README.md, "Kacheln anderer
# Lösungen"). Every solution may register a handler for this action, each one
# appends its tiles to output['widgets'].
# Reads with the rights of the caller, no tile without the right to read
# trash_appointment.
#

MAX_ITEMS=6

# An error here must not remove the tiles of the other solutions
def config():
    return {"raise_exception": False}

def execute(context, plugin_context, params, api):
    today=datetime.date.today()
    rows=api.db.fetchxml(f"""
    <restapi type="select">
        <table name="trash_appointment" alias="a"/>
        <filter type="and">
            <condition field="day" alias="a" operator="geq" value="{today.isoformat()}"/>
        </filter>
        <orderby>
            <field name="day" alias="a" sort="ASC"/>
            <field name="title" alias="a" sort="ASC"/>
        </orderby>
        <select>
            <field name="title" table_alias="a"/>
            <field name="day" table_alias="a"/>
            <field name="color" table_alias="a"/>
        </select>
    </restapi>
    """, page_size=MAX_ITEMS).get_result()

    params['output'].setdefault('widgets', []).append(create_widget(rows, today))

def create_widget(rows, today):
    items=[create_item(row) for row in rows]
    widget={"id": "trash", "type": "list", "title": "Müllabfuhr", "sorting": 100, "items": items}

    if items==[]:
        widget['items']=[{"text": "Keine Termine", "note": "Bitte neue Termine importieren", "state": "warn"}]

    summary=[]
    for label, day in [("Heute", today), ("Morgen", today+datetime.timedelta(days=1))]:
        names=[item['text'] for item in items if item['date']==day.isoformat()]
        if names!=[]:
            summary.append(f"{label}: {', '.join(names)}")
    if summary!=[]:
        widget['summary']="; ".join(summary)

    return widget

# "Restabfall (bis 240l)" => text "Restabfall", note "bis 240l"
def create_item(row):
    title=row['title'].strip()
    match=re.fullmatch(r"(.+?)\s*\((.+)\)", title)
    item={"text": match.group(1) if match else title, "date": str(row['day'])[:10]}
    if match:
        item['note']=match.group(2)

    color=str(row['color'] or '').lstrip('#')
    if re.fullmatch(r"[0-9a-fA-F]{6}", color):
        item['color']=f"#{color}"

    return item

#
# python -m unittest discover -s test     (no database, no network)
#
import datetime
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugins"))

import requests

import trash_import_appointments
from trash_lib_jumomind import to_appointment, plan_changes, missing_types, fetch_dates, InvalidResponse

TODAY=datetime.date(2026, 12, 28)

# shortened answer of the calendar API
ENTRIES=[
    {"id": "175837311", "title": "Gelbe Tonne", "trash_name": "SRB_GT", "day": "2026-12-30", "description": "", "color": "e5ff09", "default_off": 0},
    {"id": "175837277", "title": "Restabfall (bis 240l)", "trash_name": "SZ_R", "day": "2026-12-30", "description": "", "color": "2F4F4F", "default_off": 0},
    {"id": "175837400", "title": "Weihnachtsbaum", "trash_name": "SZ_W", "day": "2027-01-12", "description": None, "color": "", "default_off": 0},
]


class TestLib(unittest.TestCase):
    def test_to_appointment(self):
        self.assertEqual(to_appointment(ENTRIES[1]), {"id": 175837277, "title": "Restabfall (bis 240l)",
            "day": "2026-12-30", "description": "", "color": "2F4F4F", "type_id": "SZ_R"})
        self.assertEqual(to_appointment(ENTRIES[2])['description'], "")

    def test_to_appointment_invalid(self):
        for entry in [{"id": "x", "day": "2026-12-30", "title": "A", "trash_name": "B"},
                {"id": "1", "day": "30.12.2026", "title": "A", "trash_name": "B"},
                {"id": "1", "day": "2026-12-30", "title": "", "trash_name": "B"},
                {"id": "1", "title": "A", "trash_name": "B"}, "text"]:
            with self.assertRaises(InvalidResponse):
                to_appointment(entry)

    def test_truncate(self):
        self.assertEqual(len(to_appointment(dict(ENTRIES[0], title="x"*80))['title']), 50)

    def test_plan_changes(self):
        appointments=[to_appointment(entry) for entry in ENTRIES]
        existing=[
            {"id": 175837311, "title": "Gelbe Tonne", "day": datetime.datetime(2026, 12, 30), "description": None, "color": "e5ff09", "type_id": "SRB_GT"},
            {"id": 175837277, "title": "Restabfall (bis 240l)", "day": datetime.datetime(2026, 12, 29), "description": "", "color": "2F4F4F", "type_id": "SZ_R"},
            {"id": 1, "title": "alt", "day": datetime.datetime(2026, 1, 1), "description": "", "color": "", "type_id": "SZ_R"},
        ]
        inserts, updates, deletes=plan_changes(appointments, existing, TODAY)
        self.assertEqual([a['id'] for a in inserts], [175837400])
        self.assertEqual(updates, [(175837277, {"day": "2026-12-30"})])
        self.assertEqual(deletes, [])

    def test_plan_changes_new_ids(self):
        appointments=[to_appointment(entry) for entry in ENTRIES]
        existing=[
            {"id": 169098141, "title": "Gelbe Tonne", "day": datetime.datetime(2026, 12, 30), "description": "", "color": "e5ff09", "type_id": "SRB_GT"},
            {"id": 2, "title": "vergangen", "day": datetime.datetime(2026, 12, 27), "description": "", "color": "", "type_id": "SZ_R"},
            {"id": 3, "title": "nach der Antwort", "day": datetime.datetime(2027, 1, 13), "description": "", "color": "", "type_id": "SZ_R"},
        ]
        inserts, updates, deletes=plan_changes(appointments, existing, TODAY)
        self.assertEqual(len(inserts), 3)
        self.assertEqual(deletes, [169098141])

    def test_plan_changes_empty_answer(self):
        existing=[{"id": 1, "title": "A", "day": datetime.datetime(2026, 12, 30), "description": "", "color": "", "type_id": "SZ_R"}]
        self.assertEqual(plan_changes([], existing, TODAY), ([], [], []))

    def test_missing_types(self):
        appointments=[to_appointment(entry) for entry in ENTRIES]
        self.assertEqual(missing_types(appointments, ["SRB_GT", "SZ_R"]), {"SZ_W": "Weihnachtsbaum"})

    def test_fetch_no_list(self):
        response=mock.Mock(**{"json.return_value": {"error": "x"}})
        with mock.patch("trash_lib_jumomind.requests.get", return_value=response):
            with self.assertRaises(InvalidResponse):
                fetch_dates("https://example.invalid")


class BadRequest(Exception):
    pass


class FakeRecordset:
    def __init__(self, rows):
        self._rows=rows

    def get_result(self):
        return self._rows


class FakeApi:
    def __init__(self, url, types, existing):
        self.calls=[]
        self.status=None
        self._url=url
        self._types=types
        self._existing=existing
        self.errors=mock.Mock(BadRequest=BadRequest)
        self.log=mock.Mock()
        self.setting=mock.Mock(**{"get_value.side_effect": lambda name, default='': self._url})
        self.process=mock.Mock(**{"set_status_info.side_effect": lambda text: setattr(self, "status", text)})
        self.db=self

    def by_alias(self, alias, id=None, data=None, type="select", **kwargs):
        if type=="select":
            return FakeRecordset([{"id": t} for t in self._types])
        self.calls.append((type, alias, id, data))
        return FakeRecordset([])

    def fetchxml(self, xml, **kwargs):
        return FakeRecordset(self._existing)


class TestPlugin(unittest.TestCase):
    def run_plugin(self, api, entries=ENTRIES):
        params={"input": {}, "output": {}}
        with mock.patch.object(trash_import_appointments, "fetch_dates", return_value=entries):
            trash_import_appointments.execute(None, {}, params, api)
        return params['output']

    def test_import(self):
        existing=[{"id": 175837311, "title": "Gelbe Tonne", "day": "2026-12-30 00:00:00", "description": "", "color": "e5ff09", "type_id": "SRB_GT"},
            {"id": 169098141, "title": "Gelbe Tonne", "day": "2026-12-30 00:00:00", "description": "", "color": "e5ff09", "type_id": "SRB_GT"}]
        api=FakeApi("https://example.invalid", ["SRB_GT", "SZ_R"], existing)
        with mock.patch.object(trash_import_appointments, "today", return_value=TODAY):
            output=self.run_plugin(api)
        self.assertEqual(output, {"inserted": 2, "updated": 0, "deleted": 1, "unchanged": 1, "types_created": ["SZ_W"]})
        self.assertEqual([(c[0], c[1], c[2]) for c in api.calls], [("insert", "trash_appointment_type", None),
            ("insert", "trash_appointment", None), ("insert", "trash_appointment", None), ("delete", "trash_appointment", 169098141)])
        self.assertEqual(api.calls[0][3], {"id": "SZ_W", "name": "Weihnachtsbaum"})
        self.assertEqual(api.status, "2 neu, 0 geändert, 1 gelöscht, 1 unverändert")

    def test_no_url(self):
        with self.assertRaises(BadRequest):
            self.run_plugin(FakeApi(" ", [], []))

    def test_not_reachable(self):
        api=FakeApi("https://example.invalid", [], [])
        with mock.patch.object(trash_import_appointments, "fetch_dates", side_effect=requests.ConnectionError("down")):
            with self.assertRaises(BadRequest):
                trash_import_appointments.execute(None, {}, {"input": {}, "output": {}}, api)
        self.assertEqual(api.calls, [])

    def test_invalid_entry_writes_nothing(self):
        api=FakeApi("https://example.invalid", [], [])
        with self.assertRaises(BadRequest):
            self.run_plugin(api, ENTRIES+[{"id": "1"}])
        self.assertEqual(api.calls, [])


if __name__=='__main__':
    unittest.main()

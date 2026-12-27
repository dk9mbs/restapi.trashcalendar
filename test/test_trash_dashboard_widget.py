#
# python -m unittest discover -s test     (no database needed)
#
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugins"))

from trash_dashboard_widget import create_widget

TODAY=datetime.date(2026, 12, 29)

def row(title, day, color="2F4F4F"):
    return {"title": title, "day": f"{day}T00:00:00", "color": color}


class TestTrashDashboardWidget(unittest.TestCase):
    def test_items(self):
        widget=create_widget([row("Restabfall (bis 240l)", "2026-12-31"), row("Gelbe Tonne", "2027-01-05", "")], TODAY)
        self.assertEqual(widget['items'], [
            {"text": "Restabfall", "note": "bis 240l", "date": "2026-12-31", "color": "#2F4F4F"},
            {"text": "Gelbe Tonne", "date": "2027-01-05"}])
        self.assertNotIn('summary', widget)

    def test_summary(self):
        widget=create_widget([row("Bioabfall", "2026-12-29"), row("Gelbe Tonne", "2026-12-30"),
            row("Restabfall (bis 240l)", "2026-12-30")], TODAY)
        self.assertEqual(widget['summary'], "Heute: Bioabfall; Morgen: Gelbe Tonne, Restabfall")

    def test_no_appointments(self):
        widget=create_widget([], TODAY)
        self.assertEqual([item['state'] for item in widget['items']], ["warn"])
        self.assertNotIn('summary', widget)


if __name__=='__main__':
    unittest.main()

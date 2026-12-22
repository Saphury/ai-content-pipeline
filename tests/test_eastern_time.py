from datetime import UTC, datetime

from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils import timezone


class EasternTimeTests(SimpleTestCase):
    def test_dashboard_and_discovery_day(self):
        for month, expected, offset in [(1, "20:30:00 EST", "-05:00"), (7, "21:30:00 EDT", "-04:00")]:
            with self.subTest(month=month):
                instant = datetime(2026, month, 2, 1, 30, tzinfo=UTC)
                page = render_to_string("settings.html", {"checked": instant})
                self.assertIn(expected, page)
                self.assertIn(f'{offset}">', page)
                self.assertNotIn(" UTC", page)
                self.assertEqual(timezone.localdate(instant).day, 1)

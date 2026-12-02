#!/usr/bin/env python3
"""Offline tests of the aurora part of checker.py (idea 230). No network. Run: python3 checker_aurora_test.py"""
import datetime as dt, unittest
import checker as c

NIGHT = dt.datetime(2026, 12, 1, 8, 0, tzinfo=dt.timezone.utc)   # 8 UTC: night in Alaska / western Canada
DAY = dt.datetime(2026, 12, 1, 21, 0, tzinfo=dt.timezone.utc)    # 21 UTC: daylight there (about 1 pm local)


class T(unittest.TestCase):
    def test_sun(self):
        self.assertLess(c.sun_elevation(64.8, -147.7, NIGHT), -6)      # Fairbanks, night
        self.assertGreater(c.sun_elevation(49.3, -123.1, DAY), 0)      # Vancouver, early afternoon
        self.assertGreater(c.sun_elevation(0, 0, dt.datetime(2026, 3, 20, 12, tzinfo=dt.timezone.utc)), 85)

    def test_chance_and_direction(self):
        grid = [[210, 66, 85]]                     # lon 210 = -150, lat 66
        cells = c.aurora_cells(grid)
        self.assertEqual(cells[c.cell(66, -150)], (85, True))    # under it: look up
        self.assertEqual(cells[c.cell(61, -150)], (85, False))   # 5 degrees south: look north
        self.assertNotIn(c.cell(60, -150), cells)                # 6 degrees: too far
        south = c.aurora_cells([[150, -60, 40]])
        self.assertEqual(south[c.cell(-56, 150)], (40, False))   # southern hemisphere: equatorward is north of it

    def test_bands_zones_text(self):
        ev = c.aurora([[210, 66, 85], [210, 60, 35]], now=NIGHT, sent_cells={})
        by = {(e.level, e.key.split("-")[3]): e for e in ev}
        top = by[(80, "up")]
        self.assertTrue(top.zones[0] and top.zones[0] == top.zones[2])          # 80: in zone1..3 for old apps
        self.assertEqual(top.title, "Aurora tonight: 80% chance")
        self.assertEqual(top.body, "Look up, away from city lights, if the sky is clear.")
        low = by[(30, "up")]
        self.assertEqual(low.zones[0], [])                                      # 30: not in the 50 % zone
        self.assertTrue(low.zones[1])
        self.assertIn("Look north", by[(80, "pole")].body)
        self.assertNotIn((90, "up"), by)                                         # 85 % is the 80 band, not 90
        everyone = [x for e in ev for x in e.zones[2]]
        self.assertEqual(len(everyone), len(set(everyone)))                    # one cell, one record

    def test_daylight_and_resend(self):
        grid = [[210, 66, 85]]
        self.assertEqual(c.aurora(grid, now=DAY, sent_cells={}), [])
        first = c.aurora(grid, now=NIGHT, sent_cells={})
        sent = {x: [NIGHT.isoformat(), 80] for e in first for x in e.zones[2]}
        self.assertEqual(c.aurora(grid, now=NIGHT + dt.timedelta(hours=2), sent_cells=sent), [])
        lower = {x: [NIGHT.isoformat(), 30] for x in sent}
        self.assertTrue(c.aurora(grid, now=NIGHT + dt.timedelta(hours=1), sent_cells=lower))     # stronger band: again

    def test_resend_only_at_a_new_choice(self):
        grid = [[210, 66, 45]]
        cells = {x for e in c.aurora(grid, now=NIGHT, sent_cells={}) for x in e.zones[2]}
        at30 = {x: [NIGHT.isoformat(), 30] for x in cells}
        self.assertEqual(c.aurora(grid, now=NIGHT + dt.timedelta(hours=1), sent_cells=at30), [])   # 30 -> 40: no
        grid = [[210, 66, 55]]
        self.assertTrue(c.aurora(grid, now=NIGHT + dt.timedelta(hours=1), sent_cells=at30))        # 30 -> 50: yes
        at80 = {x: [NIGHT.isoformat(), 80] for x in cells}
        self.assertEqual(c.aurora([[210, 66, 95]], now=NIGHT + dt.timedelta(hours=1), sent_cells=at80), [])  # 80 -> 90: no

    def test_delivered_rule(self):
        both = ["development", "production"]
        self.assertTrue(c.aurora_delivered({"production"}, both))       # dev failed: no second push in production
        self.assertFalse(c.aurora_delivered({"development"}, both))     # prod failed: try again for App Store users
        self.assertTrue(c.aurora_delivered({"development"}, ["development"]))
        self.assertFalse(c.aurora_delivered(set(), both))


unittest.main()

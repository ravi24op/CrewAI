from datetime import datetime
from pathlib import Path
import unittest

from compare_trips import cost_per_person, checks_for_option, fit_arrival, parse_itinerary, recommendation, ride_limit_check, total, value_label
from streamlit.testing.v1 import AppTest


class CompareLogicTests(unittest.TestCase):
    def test_ranges_and_round_trip(self):
        days, legs, flags = parse_itinerary(
            "29 Dec night: Delhi → Kasol overnight bus | 505 km | 12–14 hours\n"
            "30 Dec: Kasol → Tosh by cab | 20 km | 45–60 minutes each way\n"
            "Walk or optional cab | 2 km | 30 min if open")
        self.assertEqual([day for day, _ in days], ["29 Dec night", "30 Dec"])
        self.assertEqual(total(legs, "distance"), (545, 545))
        self.assertEqual(value_label(total(legs, "hours"), "h"), "13.5–16 h")
        self.assertTrue(flags)

    def test_unquantified_legs_not_zero(self):
        _, legs, _ = parse_itinerary("Day 1: Delhi → Kasol bus\nEnjoy the river")
        self.assertEqual(legs[0]["mode"], "Bus")
        self.assertIsNone(total(legs, "hours"))

    def test_hard_deadline_overrides_preferences(self):
        cutoff = datetime(2027, 1, 3, 16)
        safe = fit_arrival(datetime(2027, 1, 3, 12), cutoff, 60)
        late = fit_arrival(datetime(2027, 1, 3, 19), cutoff, 60)
        self.assertEqual(safe, ("Has buffer", 180))
        self.assertEqual(late, ("Misses deadline", -240))
        self.assertEqual(recommendation([0, 2], [safe, late], cutoff, ["a", "b"])[0], 0)

    def test_no_winner_for_two_unknown_arrivals(self):
        self.assertIsNone(recommendation([0, 2], [("Not assessed", None)] * 2, True, ["x", "y"])[0])

    def test_group_cost_and_nonnegotiable_budget(self):
        self.assertEqual(cost_per_person(5500, 14400, 4), 9100)
        self.assertEqual(cost_per_person(5500, 14400, 2), 12700)
        arrivals = [("Not assessed", None)] * 2
        checks = [checks_for_option(arrivals[0], None, 9100, 10000, [], 0),
                  checks_for_option(arrivals[1], None, 10800, 10000, [], 0)]
        self.assertEqual(recommendation([0, 2], arrivals, None, ["x", "y"], checks)[0], 0)

    def test_ride_limit_preserves_uncertainty(self):
        _, legs, _ = parse_itinerary("Day 1: A → B by cab | 3–4 hours each way")
        self.assertEqual(ride_limit_check(legs, 4)[0], "pass")
        self.assertEqual(ride_limit_check(legs, 3.5)[0], "unknown")
        self.assertEqual(ride_limit_check(legs, 2)[0], "fail")
        _, legs, _ = parse_itinerary("Day 1: A → B by bus")
        self.assertEqual(ride_limit_check(legs, 4)[0], "unknown")


class CompareAppTests(unittest.TestCase):
    def test_real_entrypoint_and_unchanged_jaipur_demo(self):
        app_file = Path(__file__).with_name("streamlit_app.py")
        app = AppTest.from_file(str(app_file), default_timeout=20).run()
        self.assertFalse(app.exception)
        self.assertEqual([tab.label for tab in app.tabs], ["Trip Planner", "Compare Trips"])
        self.assertTrue(any("Recommended: Kasol + Jibhi" in x.value for x in app.success))
        self.assertTrue(any(x.value == "₹9,100" for x in app.metric))
        app.number_input(key="cmp_party").set_value(2).run()
        self.assertTrue(any(x.value == "₹12,700" for x in app.metric))
        self.assertTrue(any("Neither option fits" in x.value for x in app.info))
        app.number_input(key="cmp_budget").set_value(0).run()
        app.checkbox(key="cmp_has_deadline").uncheck().run()
        app.multiselect(key="cmp_priority").set_value(["Snow & skiing"]).run()
        self.assertFalse(app.exception)
        self.assertTrue(any("No clear winner" in x.value for x in app.info))
        app.text_area(key="cmp_raw_0").set_value("Day 1: Delhi → City A by bus | 300 km | 6 hours").run()
        self.assertFalse(app.exception)
        self.assertTrue(any(x.value == "300 km" for x in app.metric))
        self.assertFalse(app.checkbox(key="cmp_arrives_0").value)
        self.assertFalse(app.checkbox(key="cmp_arrives_1").value)
        self.assertFalse(app.checkbox(key="cmp_cost_known_0").value)
        self.assertFalse(app.checkbox(key="cmp_cost_known_1").value)
        next(b for b in app.button if b.label == "Start blank").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Enter both itineraries" in x.value for x in app.info))
        next(b for b in app.button if b.label == "Load Kasol vs. Auli demo").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Recommended: Kasol + Jibhi" in x.value for x in app.success))
        next(b for b in app.button if b.label == "Try the no-key Jaipur demo").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Jaipur sample itinerary" in x.value for x in app.info))

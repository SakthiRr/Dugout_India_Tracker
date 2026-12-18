import unittest

from dugout_india.collectors.district_html_capture import parse_district_html


class DistrictHtmlCaptureTests(unittest.TestCase):
    def test_selected_seat_keeps_available_state(self):
        html = """
        <button id="selected-seat" class="seat available" aria-pressed="true"
          aria-label="selected class ELITE, row H., column 6 price 243.8"></button>
        <button class="seat occupied"
          aria-label="class PREMIUM, row H., column 7 price 233"></button>
        <button class="seat blocked"
          aria-label="class BUDGET, row H., column 8 price 114.35"></button>
        """
        result = parse_district_html(
            html, show_id="district-pilot-session", captured_at="2026-12-19T00:00:00Z"
        )
        by_number = {seat["number"]: seat for seat in result["seats"]}
        self.assertEqual(by_number["6"]["status"], "available")
        self.assertTrue(by_number["6"]["selected"])
        self.assertEqual(by_number["6"]["area_name"], "ELITE")
        self.assertEqual(by_number["6"]["price"], 243.8)
        self.assertEqual(by_number["7"]["status"], "unavailable_unknown")
        self.assertEqual(by_number["8"]["status"], "blocked")
        self.assertFalse(result["summary"]["paid_sales_verified"])

    def test_missing_rendered_seat_dom_fails_closed(self):
        with self.assertRaises(ValueError):
            parse_district_html("<html><body>Seat map unavailable</body></html>",
                                show_id="x", captured_at="2026-12-19T00:00:00Z")

    def test_explicit_booked_class_only(self):
        html = '<div class="seat booked" aria-label="class ELITE, row A, column 1 price 100"></div>'
        result = parse_district_html(html, show_id="x", captured_at="now")
        self.assertEqual(result["seats"][0]["status"], "booked")


if __name__ == "__main__":
    unittest.main()

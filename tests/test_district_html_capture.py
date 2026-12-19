import unittest

from dugout_india.collectors.district_html_capture import parse_district_html


class DistrictHtmlCaptureTests(unittest.TestCase):
    def test_selected_seat_keeps_available_state(self):
        html = """
        <span id="selected-seat" class="seat available" aria-pressed="true"
          aria-label="selected class ELITE, row H., column 6 price 243.8">13</span>
        <span class="seat occupied"
          aria-label="class PREMIUM, row H., column 7 price 233">12</span>
        <span class="seat blocked"
          aria-label="class BUDGET, row H., column 8 price 114.35">11</span>
        """
        result = parse_district_html(html, show_id="district-pilot-session", captured_at="2026-12-19T00:00:00Z")
        by_column = {seat["column"]: seat for seat in result["seats"]}
        self.assertEqual(by_column["6"]["status"], "available")
        self.assertTrue(by_column["6"]["selected"])
        self.assertEqual(by_column["6"]["area_name"], "ELITE")
        self.assertEqual(by_column["6"]["number"], "13")
        self.assertEqual(by_column["6"]["price"], 243.8)
        self.assertEqual(by_column["7"]["status"], "unavailable_unknown")
        self.assertEqual(by_column["8"]["status"], "blocked")
        self.assertFalse(result["summary"]["paid_sales_verified"])

    def test_district_disabled_seat_data_attribute_and_aria(self):
        html = """
        <div class="xGNtvq_seatDiv">
          <span class="xGNtvq_disable" data-seat="1"
            aria-label="unavailable seat, class ELITE, row A., column 14">
            <div class="xGNtvq_unavailableIcon"></div><label>1</label>
          </span>
        </div>
        """
        result = parse_district_html(html, show_id="x", captured_at="now")
        seat = result["seats"][0]
        self.assertEqual(seat["status"], "unavailable_unknown")
        self.assertEqual(seat["row"], "A")
        self.assertEqual(seat["column"], "14")
        self.assertEqual(seat["number"], "1")
        self.assertIsNone(seat["seat_id"])

    def test_missing_rendered_seat_dom_fails_closed(self):
        with self.assertRaises(ValueError):
            parse_district_html("<html><body>Seat map unavailable</body></html>", show_id="x", captured_at="now")

    def test_explicit_booked_class_only(self):
        html = '<span class="seat booked" aria-label="class ELITE, row A, column 1">1</span>'
        result = parse_district_html(html, show_id="x", captured_at="now")
        self.assertEqual(result["seats"][0]["status"], "booked")


if __name__ == "__main__":
    unittest.main()

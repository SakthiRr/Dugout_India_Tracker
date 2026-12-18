import unittest

from dugout_india.collectors.seat_state import normalize_seat_state, normalize_pvr_status


class SeatStateNormalizationTests(unittest.TestCase):
    def test_explicit_blocked_and_held_are_separate(self):
        self.assertEqual(normalize_seat_state("blocked")["seat_status"], "blocked")
        self.assertEqual(normalize_seat_state("held")["seat_status"], "held")

    def test_explicit_booked_is_not_paid_sale_proof(self):
        result = normalize_seat_state("booked")
        self.assertEqual(result["seat_status"], "booked")
        self.assertEqual(result["status_evidence"], "explicit_source_label")

    def test_ambiguous_unavailable_is_not_booked_or_blocked(self):
        for value in ("unavailable", "taken", "sold_or_taken", "blocked_by_provider"):
            with self.subTest(value=value):
                self.assertEqual(
                    normalize_seat_state(value)["seat_status"],
                    "unavailable_unknown",
                )

    def test_not_for_sale_is_distinct(self):
        self.assertEqual(
            normalize_seat_state("not_for_sale")["seat_status"],
            "not_for_sale",
        )

    def test_pvr_code_two_remains_ambiguous(self):
        result = normalize_pvr_status(2)
        self.assertEqual(result["seat_status"], "unavailable_unknown")
        self.assertEqual(result["status_evidence"], "verified_source_code")

    def test_unknown_pvr_code_is_unknown(self):
        self.assertEqual(normalize_pvr_status(99)["seat_status"], "unknown")


if __name__ == "__main__":
    unittest.main()

import sqlite3
import unittest

from dugout_india.collectors.pvr_tamil_nadu import (
    classify_session_error,
    ensure_movie,
    matches_movie,
    norm,
    normalize_seat_status,
)


class MovieMatchingTests(unittest.TestCase):
    def test_matches_language_suffix(self):
        self.assertTrue(matches_movie("AVENGERS DOOMSDAY (ENGLISH)", "Avengers Doomsday"))

    def test_rejects_different_movie(self):
        self.assertFalse(matches_movie("AVENGERS ENDGAME", "Avengers Doomsday"))

    def test_normalizes_punctuation(self):
        self.assertEqual(norm("Avengers: Doomsday!"), "AVENGERS DOOMSDAY")


class SeatStatusTests(unittest.TestCase):
    def test_source_code_one_is_available(self):
        self.assertEqual(normalize_seat_status(1), "available")

    def test_source_code_two_is_taken_not_confirmed_paid_sale(self):
        self.assertEqual(normalize_seat_status(2), "unavailable_unknown")

    def test_unrecognized_codes_remain_unknown(self):
        for code in (None, 0, 3, "1", "2", "blocked"):
            with self.subTest(code=code):
                self.assertEqual(normalize_seat_status(code), "unknown")


class CoverageClassificationTests(unittest.TestCase):
    def test_closed_booking_window_is_unavailable_not_failure(self):
        self.assertEqual(classify_session_error("closed"), "unavailable")

    def test_upstream_block_is_blocked(self):
        self.assertEqual(classify_session_error("blocked: upstream returned 403"), "blocked")

    def test_other_errors_are_failures(self):
        self.assertEqual(classify_session_error("timeout"), "failed")


class MovieDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute(
            "CREATE TABLE movies (movie_id INTEGER PRIMARY KEY, canonical_title TEXT NOT NULL, release_date TEXT, language TEXT)"
        )

    def tearDown(self):
        self.db.close()

    def test_movie_is_created_without_guessed_release_date(self):
        movie_id = ensure_movie(self.db, "Avengers: Doomsday", "EN")
        row = self.db.execute(
            "SELECT canonical_title, release_date, language FROM movies WHERE movie_id=?",
            (movie_id,),
        ).fetchone()
        self.assertEqual(row, ("Avengers: Doomsday", None, "EN"))

    def test_same_title_and_language_reuses_record(self):
        first = ensure_movie(self.db, "Avengers: Doomsday", "EN")
        second = ensure_movie(self.db, "Avengers: Doomsday", "EN")
        self.assertEqual(first, second)

    def test_language_variants_remain_separate(self):
        english = ensure_movie(self.db, "Avengers: Doomsday", "EN")
        tamil = ensure_movie(self.db, "Avengers: Doomsday", "TA")
        self.assertNotEqual(english, tamil)


if __name__ == "__main__":
    unittest.main()

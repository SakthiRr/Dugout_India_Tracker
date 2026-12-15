import unittest

from dugout_india.collectors.pvr_tamil_nadu import matches_movie, norm


class MovieMatchingTests(unittest.TestCase):
    def test_matches_language_suffix(self):
        self.assertTrue(matches_movie("AVENGERS DOOMSDAY (ENGLISH)", "Avengers Doomsday"))

    def test_rejects_different_movie(self):
        self.assertFalse(matches_movie("AVENGERS ENDGAME", "Avengers Doomsday"))

    def test_normalizes_punctuation(self):
        self.assertEqual(norm("Avengers: Doomsday!"), "AVENGERS DOOMSDAY")


if __name__ == "__main__":
    unittest.main()

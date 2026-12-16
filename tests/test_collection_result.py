import unittest

from dugout_india.collectors.result import CollectionResult


class CollectionResultTests(unittest.TestCase):
    def test_blocked_is_not_an_empty_result(self):
        result = CollectionResult.create(
            "pvr_inox", "blocked", {"movie": "Example", "date": "2026-12-18"},
            error_code="http_403", error_message="Upstream access denied"
        )
        self.assertIsNone(result.shows_discovered)
        self.assertFalse(result.scope_complete)

    def test_no_listings_requires_complete_successful_scope(self):
        with self.assertRaises(ValueError):
            CollectionResult.create(
                "example", "no_listings", {"city": "Chennai"},
                scope_complete=False
            )

    def test_complete_empty_scope_is_explicit(self):
        result = CollectionResult.create(
            "example", "no_listings", {"city": "Chennai", "date": "2026-12-18"},
            cinemas_discovered=0, shows_discovered=0, scope_complete=True
        )
        self.assertEqual(result.status, "no_listings")
        self.assertEqual(result.shows_discovered, 0)

    def test_paid_sales_cannot_be_claimed_by_availability_adapter(self):
        with self.assertRaises(ValueError):
            CollectionResult.create(
                "example", "success", {"show_id": "s1"},
                paid_sales_verified=True
            )

    def test_failed_collection_requires_error_code(self):
        with self.assertRaises(ValueError):
            CollectionResult.create(
                "example", "failed", {"movie": "Example"}
            )


if __name__ == "__main__":
    unittest.main()

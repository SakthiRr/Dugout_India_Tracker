import tempfile
import unittest
from pathlib import Path

from dugout_india.collectors.adapter import (
    AdapterRegistry,
    CollectionRequest,
    SourceNotEnabledError,
)
from dugout_india.collectors.result import CollectionResult


class FakeAdapter:
    source_code = "manual_import"

    def collect(self, request):
        return CollectionResult.create(
            self.source_code,
            "success",
            {"movie": request.movie_title, "date": request.collection_date},
            shows_discovered=1,
            scope_complete=True,
            evidence="offline test fixture",
        )


class WrongSourceAdapter:
    source_code = "manual_import"

    def collect(self, request):
        return CollectionResult.create(
            "another_source", "success",
            {"movie": request.movie_title, "date": request.collection_date},
            scope_complete=True,
        )


class AdapterRegistryTests(unittest.TestCase):
    def setUp(self):
        self.request = CollectionRequest(
            movie_title="Avengers: Doomsday",
            language="English",
            collection_date="2026-12-18",
            region="Tamil Nadu",
        )
        self.registry = AdapterRegistry()
        self.registry.register(FakeAdapter())

    def test_verified_source_with_explicit_adapter_runs(self):
        result = self.registry.run("manual_import", self.request)
        self.assertEqual(result.status, "success")
        self.assertEqual(result.shows_discovered, 1)

    def test_blocked_source_is_rejected_before_adapter_execution(self):
        with self.assertRaises(SourceNotEnabledError):
            self.registry.run("pvr_inox", self.request)

    def test_permission_required_source_is_rejected(self):
        with self.assertRaises(SourceNotEnabledError):
            self.registry.run("district", self.request)

    def test_unregistered_source_is_rejected(self):
        with self.assertRaises(SourceNotEnabledError):
            self.registry.run("unknown_source", self.request)

    def test_adapter_cannot_return_another_sources_result(self):
        registry = AdapterRegistry()
        registry.register(WrongSourceAdapter())
        with self.assertRaises(ValueError):
            registry.run("manual_import", self.request)

    def test_duplicate_adapter_registration_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(FakeAdapter())


if __name__ == "__main__":
    unittest.main()

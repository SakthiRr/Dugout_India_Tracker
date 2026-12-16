"""Shared interface and safe execution boundary for provider adapters.

This module intentionally contains no HTTP client and performs no network access.
A provider must be explicitly registered in code and marked verified in the
source registry before its adapter can execute.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from dugout_india.collectors.result import CollectionResult
from dugout_india.source_registry import load_registry


@dataclass(frozen=True)
class CollectionRequest:
    movie_title: str
    language: str | None
    collection_date: str
    region: str | None = None
    metadata: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        if not self.movie_title.strip():
            raise ValueError("movie_title is required")
        if not self.collection_date.strip():
            raise ValueError("collection_date is required")


class CollectionAdapter(Protocol):
    source_code: str

    def collect(self, request: CollectionRequest) -> CollectionResult:
        """Collect only the permitted data described by request."""


class SourceNotEnabledError(RuntimeError):
    """Raised when registry evidence does not permit adapter execution."""


class AdapterRegistry:
    """Explicit adapter registry with a fail-closed access-status gate."""

    def __init__(self, registry_path: str | None = None) -> None:
        self._registry_path = registry_path
        self._adapters: dict[str, CollectionAdapter] = {}

    def register(self, adapter: CollectionAdapter) -> None:
        code = getattr(adapter, "source_code", None)
        if not isinstance(code, str) or not code.strip():
            raise ValueError("Adapter must declare a non-empty source_code")
        if code in self._adapters:
            raise ValueError(f"Adapter already registered: {code}")
        self._adapters[code] = adapter

    def available(self) -> list[str]:
        return sorted(self._adapters)

    def run(self, source_code: str, request: CollectionRequest) -> CollectionResult:
        registry = load_registry(self._registry_path) if self._registry_path else load_registry()
        source = next(
            (item for item in registry["sources"] if item["source_code"] == source_code),
            None,
        )
        if source is None:
            raise SourceNotEnabledError(f"Source is not present in registry: {source_code}")
        if source["access_status"] != "verified":
            raise SourceNotEnabledError(
                f"{source_code} is not enabled: access_status={source['access_status']}"
            )
        adapter = self._adapters.get(source_code)
        if adapter is None:
            raise SourceNotEnabledError(f"No explicitly registered adapter for {source_code}")
        result = adapter.collect(request)
        if not isinstance(result, CollectionResult):
            raise TypeError("Adapter must return CollectionResult")
        if result.source_code != source_code:
            raise ValueError("Adapter result source_code does not match registered adapter")
        return result

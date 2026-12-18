import sqlite3
import tempfile
import unittest
from pathlib import Path

from dugout_india.db import initialize_database

ROOT = Path(__file__).resolve().parents[1]


class SchemaTests(unittest.TestCase):
    def test_schema_initializes_with_core_tables(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database = Path(temp_dir) / "tracker.db"
            initialize_database(database, ROOT / "sql" / "schema.sql")
            with sqlite3.connect(database) as connection:
                tables = {row[0] for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )}
            expected = {
                "platforms", "cinema_operators", "theatres",
                "theatre_platform_listings", "screens", "movies",
                "collection_runs", "showtimes", "seat_definitions",
                "seat_snapshots", "seat_state_snapshots", "price_categories", "price_snapshots",
                "coverage_observations",
            }
            self.assertTrue(expected.issubset(tables))

    def test_detailed_seat_states_are_accepted_and_invalid_states_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database = Path(temp_dir) / "tracker.db"
            initialize_database(database, ROOT / "sql" / "schema.sql")
            with sqlite3.connect(database) as connection:
                connection.execute("INSERT INTO platforms(platform_code, platform_name, platform_type) VALUES ('p', 'Platform', 'test')")
                connection.execute("INSERT INTO theatres(canonical_name, city, state) VALUES ('Theatre', 'Chennai', 'Tamil Nadu')")
                connection.execute("INSERT INTO movies(canonical_title) VALUES ('Movie')")
                connection.execute("INSERT INTO collection_runs(collector_name, started_at, status) VALUES ('test', '2026-01-01T00:00:00Z', 'success')")
                connection.execute("INSERT INTO showtimes(movie_id, theatre_id, platform_id, source_showtime_id, show_date) VALUES (1, 1, 1, 's1', '2026-01-02')")
                connection.execute("INSERT INTO seat_definitions(showtime_id, source_seat_id) VALUES (1, 'A1')")
                connection.execute("INSERT INTO seat_definitions(showtime_id, source_seat_id) VALUES (1, 'A2')")
                connection.execute("INSERT INTO seat_state_snapshots(run_id, showtime_id, seat_id, observed_at, seat_status, status_evidence) VALUES (1, 1, 1, '2026-01-01T00:00:00Z', 'blocked', 'explicit_source_label')")
                with self.assertRaises(sqlite3.IntegrityError):
                    connection.execute("INSERT INTO seat_state_snapshots(run_id, showtime_id, seat_id, observed_at, seat_status) VALUES (1, 1, 2, '2026-01-01T00:01:00Z', 'sold_or_taken')")

    def test_unknown_seat_status_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database = Path(temp_dir) / "tracker.db"
            initialize_database(database, ROOT / "sql" / "schema.sql")
            with sqlite3.connect(database) as connection:
                connection.execute("INSERT INTO platforms(platform_code, platform_name, platform_type) VALUES ('p', 'Platform', 'test')")
                connection.execute("INSERT INTO theatres(canonical_name, city, state) VALUES ('Theatre', 'Chennai', 'Tamil Nadu')")
                connection.execute("INSERT INTO movies(canonical_title) VALUES ('Movie')")
                connection.execute("INSERT INTO collection_runs(collector_name, started_at, status) VALUES ('test', '2026-01-01T00:00:00Z', 'success')")
                connection.execute("INSERT INTO showtimes(movie_id, theatre_id, platform_id, source_showtime_id, show_date) VALUES (1, 1, 1, 's1', '2026-01-02')")
                connection.execute("INSERT INTO seat_definitions(showtime_id, source_seat_id) VALUES (1, 'A1')")
                with self.assertRaises(sqlite3.IntegrityError):
                    connection.execute("INSERT INTO seat_snapshots(run_id, showtime_id, seat_id, observed_at, seat_status) VALUES (1, 1, 1, '2026-01-01T00:00:00Z', 'sold')")


if __name__ == "__main__":
    unittest.main()

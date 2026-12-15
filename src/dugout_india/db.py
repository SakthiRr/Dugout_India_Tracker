from pathlib import Path
import sqlite3


def initialize_database(database_path: str | Path, schema_path: str | Path) -> None:
    """Create the SQLite database and apply the project schema."""
    database_path = Path(database_path)
    schema_path = Path(schema_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        connection.executescript(schema_path.read_text(encoding="utf-8"))
        connection.commit()

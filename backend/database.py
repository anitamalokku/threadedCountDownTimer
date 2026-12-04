import sqlite3
from pathlib import Path

from models import CATEGORY_COLORS

DEFAULT_DATABASE_PATH = Path(__file__).resolve().with_name("timers.db")


class Database:
    def __init__(self, database_path=DEFAULT_DATABASE_PATH):
        self.database_path = Path(database_path)

    def connect(self):
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS timers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                duration_seconds INTEGER NOT NULL CHECK (duration_seconds > 0),
                remaining_seconds INTEGER NOT NULL CHECK (remaining_seconds >= 0),
                status TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'General'
            )
            """
        )
        self._add_category_column_if_missing(connection)
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS categories (
                name TEXT PRIMARY KEY,
                color TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        seeded = connection.execute(
            "SELECT value FROM app_settings WHERE key = 'default_categories_seeded'"
        ).fetchone()
        if seeded is None:
            for name, color in CATEGORY_COLORS.items():
                connection.execute(
                    "INSERT OR IGNORE INTO categories (name, color) VALUES (?, ?)",
                    (name, color),
                )
            connection.execute(
                """
                INSERT INTO app_settings (key, value)
                VALUES ('default_categories_seeded', 'true')
                """
            )
        existing_categories = {
            row["name"]
            for row in connection.execute("SELECT name FROM categories")
        }
        timer_categories = [
            row["category"]
            for row in connection.execute(
                "SELECT DISTINCT category FROM timers"
            )
        ]
        for name in timer_categories:
            if name not in existing_categories:
                color = self._generated_category_color(len(existing_categories))
                connection.execute(
                    "INSERT INTO categories (name, color) VALUES (?, ?)",
                    (name, color),
                )
                existing_categories.add(name)
        connection.commit()
        return connection

    @staticmethod
    def _generated_category_color(index):
        hue = (index * 137.508) % 360
        return f"hsl({hue:.1f} 68% 55%)"

    @staticmethod
    def _add_category_column_if_missing(connection):
        columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(timers)")
        }
        if "category" not in columns:
            connection.execute(
                "ALTER TABLE timers ADD COLUMN category TEXT NOT NULL DEFAULT 'General'"
            )
            connection.commit()

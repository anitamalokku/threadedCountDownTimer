from models import CATEGORY_COLORS, Timer


class TimerRepository:
    ALLOWED_UPDATE_FIELDS = {
        "name",
        "duration_seconds",
        "remaining_seconds",
        "status",
        "category",
    }

    def __init__(self, database):
        self.database = database

    def create(self, name, duration_seconds, category="General"):
        connection = self.database.connect()
        try:
            cursor = connection.execute(
                """
                INSERT INTO timers (
                    name,
                    duration_seconds,
                    remaining_seconds,
                    status,
                    category
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, duration_seconds, duration_seconds, "Ready", category),
            )
            row = connection.execute(
                """
                SELECT timers.*, categories.color AS category_color
                FROM timers
                JOIN categories ON categories.name = timers.category
                WHERE timers.id = ?
                """,
                (cursor.lastrowid,),
            ).fetchone()
            connection.commit()
            return Timer.from_row(row)
        finally:
            connection.close()

    def get_all(self):
        connection = self.database.connect()
        try:
            rows = connection.execute(
                """
                SELECT timers.*, categories.color AS category_color
                FROM timers
                JOIN categories ON categories.name = timers.category
                ORDER BY timers.id
                """
            ).fetchall()
            return [Timer.from_row(row) for row in rows]
        finally:
            connection.close()

    def get_by_id(self, timer_id):
        connection = self.database.connect()
        try:
            row = connection.execute(
                """
                SELECT timers.*, categories.color AS category_color
                FROM timers
                JOIN categories ON categories.name = timers.category
                WHERE timers.id = ?
                """,
                (timer_id,),
            ).fetchone()
            return Timer.from_row(row) if row is not None else None
        finally:
            connection.close()

    def update(self, timer_id, **fields):
        if not fields:
            return self.get_by_id(timer_id)
        if not set(fields).issubset(self.ALLOWED_UPDATE_FIELDS):
            raise ValueError("Unsupported timer update field.")

        assignments = ", ".join(f"{field} = ?" for field in fields)
        values = list(fields.values()) + [timer_id]
        connection = self.database.connect()
        try:
            cursor = connection.execute(
                f"UPDATE timers SET {assignments} WHERE id = ?",
                values,
            )
            if cursor.rowcount == 0:
                return None
            row = connection.execute(
                """
                SELECT timers.*, categories.color AS category_color
                FROM timers
                JOIN categories ON categories.name = timers.category
                WHERE timers.id = ?
                """,
                (timer_id,),
            ).fetchone()
            connection.commit()
            return Timer.from_row(row)
        finally:
            connection.close()

    def delete(self, timer_id):
        connection = self.database.connect()
        try:
            cursor = connection.execute(
                "DELETE FROM timers WHERE id = ?",
                (timer_id,),
            )
            connection.commit()
            return cursor.rowcount > 0
        finally:
            connection.close()

    def get_categories(self):
        connection = self.database.connect()
        try:
            rows = connection.execute(
                """
                SELECT name, color FROM categories
                ORDER BY CASE name
                    WHEN 'General' THEN 0
                    WHEN 'Homework' THEN 1
                    WHEN 'Course' THEN 2
                    WHEN 'Personal' THEN 3
                    ELSE 4
                END, name COLLATE NOCASE
                """
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            connection.close()

    def get_category(self, name):
        connection = self.database.connect()
        try:
            row = connection.execute(
                "SELECT name, color FROM categories WHERE name = ?",
                (name,),
            ).fetchone()
            return dict(row) if row is not None else None
        finally:
            connection.close()

    def create_category(self, name):
        connection = self.database.connect()
        try:
            count = connection.execute(
                "SELECT COUNT(*) FROM categories"
            ).fetchone()[0]
            color = CATEGORY_COLORS.get(name)
            if color is None:
                color = self.database._generated_category_color(count)
            connection.execute(
                "INSERT INTO categories (name, color) VALUES (?, ?)",
                (name, color),
            )
            connection.commit()
            return {"name": name, "color": color}
        finally:
            connection.close()

    def delete_category(self, name):
        connection = self.database.connect()
        try:
            connection.execute("BEGIN")
            cursor = connection.execute(
                "DELETE FROM categories WHERE name = ?",
                (name,),
            )
            if cursor.rowcount == 0:
                connection.rollback()
                return False
            connection.execute("DELETE FROM timers WHERE category = ?", (name,))
            connection.commit()
            return True
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

from models import Timer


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
                "SELECT * FROM timers WHERE id = ?",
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
                "SELECT * FROM timers ORDER BY id"
            ).fetchall()
            return [Timer.from_row(row) for row in rows]
        finally:
            connection.close()

    def get_by_id(self, timer_id):
        connection = self.database.connect()
        try:
            row = connection.execute(
                "SELECT * FROM timers WHERE id = ?",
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
                "SELECT * FROM timers WHERE id = ?",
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

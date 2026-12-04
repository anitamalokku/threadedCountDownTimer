import sqlite3
import tempfile
import unittest
from pathlib import Path

from database import Database
from repositories.timer_repository import TimerRepository
from services.timer_manager import TimerManager, TimerManagerError


class FakeClock:
    def __init__(self):
        self.value = 100.0

    def __call__(self):
        return self.value


class FakeTimer:
    def __init__(self, interval, function, args=None):
        self.interval = interval
        self.function = function
        self.args = args or ()
        self.daemon = False
        self.cancelled = False
        self.started = False

    def start(self):
        self.started = True

    def cancel(self):
        self.cancelled = True

    def fire(self):
        if not self.cancelled:
            self.function(*self.args)


class TimerManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_dir.name) / "test.db"
        self.repository = TimerRepository(Database(database_path))
        self.clock = FakeClock()
        self.created_threads = []

        def timer_factory(interval, function, args=None):
            timer = FakeTimer(interval, function, args)
            self.created_threads.append(timer)
            return timer

        self.manager = TimerManager(
            self.repository,
            clock=self.clock,
            timer_factory=timer_factory,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_timer(self, name="Test", seconds=12):
        return self.repository.create(name, seconds)

    def test_pause_resume_reset_and_multiple_timers(self):
        first = self.create_timer("First", 12)
        second = self.create_timer("Second", 20)

        self.manager.start(first.id)
        self.manager.start(second.id)
        self.assertEqual(len(self.manager._active), 2)
        self.assertEqual(self.manager.get_timer(first.id).status, "Running")

        self.clock.value += 4.2
        paused = self.manager.pause(first.id)
        self.assertEqual(paused.status, "Paused")
        self.assertEqual(paused.remaining_seconds, 8)

        resumed = self.manager.resume(first.id)
        self.assertEqual(resumed.status, "Running")
        reset = self.manager.reset(first.id)
        self.assertEqual(reset.status, "Ready")
        self.assertEqual(reset.remaining_seconds, 12)
        self.assertEqual(self.manager.get_timer(second.id).status, "Running")

    def test_completion_callback_marks_timer_finished(self):
        timer = self.create_timer(seconds=3)
        self.manager.start(timer.id)
        running_thread = self.created_threads[-1]
        self.clock.value += 3
        running_thread.fire()

        completed = self.repository.get_by_id(timer.id)
        self.assertEqual(completed.status, "Completed")
        self.assertEqual(completed.remaining_seconds, 0)

    def test_edit_rules_allow_name_but_reject_running_duration(self):
        timer = self.create_timer()
        self.manager.start(timer.id)
        renamed = self.manager.edit(timer.id, {"name": "New name"})
        self.assertEqual(renamed.name, "New name")

        with self.assertRaises(TimerManagerError) as error:
            self.manager.edit(timer.id, {"duration_seconds": 30})
        self.assertEqual(error.exception.status_code, 409)

    def test_editing_completed_timer_resets_it_to_ready(self):
        timer = self.create_timer()
        self.repository.update(
            timer.id, status="Completed", remaining_seconds=0
        )
        updated = self.manager.edit(
            timer.id, {"name": "Updated", "duration_seconds": 25}
        )
        self.assertEqual(updated.status, "Ready")
        self.assertEqual(updated.duration_seconds, 25)
        self.assertEqual(updated.remaining_seconds, 25)

    def test_missing_timer_returns_not_found(self):
        with self.assertRaises(TimerManagerError) as error:
            self.manager.start(999)
        self.assertEqual(error.exception.status_code, 404)

    def test_delete_cancels_running_timer(self):
        timer = self.create_timer()
        self.manager.start(timer.id)
        timer_thread = self.created_threads[-1]

        self.manager.delete(timer.id)

        self.assertTrue(timer_thread.cancelled)
        self.assertIsNone(self.repository.get_by_id(timer.id))
        self.assertNotIn(timer.id, self.manager._active)

    def test_old_database_without_category_column_is_migrated(self):
        old_path = Path(self.temp_dir.name) / "old.db"
        connection = sqlite3.connect(old_path)
        connection.execute(
            """
            CREATE TABLE timers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                duration_seconds INTEGER NOT NULL CHECK (duration_seconds > 0),
                remaining_seconds INTEGER NOT NULL CHECK (remaining_seconds >= 0),
                status TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "INSERT INTO timers (name, duration_seconds, remaining_seconds, status)"
            " VALUES ('Legacy', 30, 30, 'Ready')"
        )
        connection.commit()
        connection.close()

        repository = TimerRepository(Database(old_path))
        timers = repository.get_all()
        self.assertEqual(len(timers), 1)
        self.assertEqual(timers[0].category, "General")

    def test_edit_category_only(self):
        timer = self.repository.create("Cat", 10, "Homework")
        self.assertEqual(timer.category, "Homework")
        self.manager.create_category("Reading")
        updated = self.manager.edit(timer.id, {"category": "Reading"})
        self.assertEqual(updated.category, "Reading")
        with self.assertRaises(TimerManagerError):
            self.manager.edit(timer.id, {"category": "x" * 31})

    def test_deleting_category_removes_timers_and_cancels_running_timer(self):
        self.manager.create_category("Reading")
        timer = self.repository.create("Reading timer", 10, "Reading")
        self.manager.start(timer.id)
        active_thread = self.created_threads[-1]

        self.manager.delete_category("Reading")

        self.assertIsNone(self.repository.get_by_id(timer.id))
        self.assertIsNone(self.repository.get_category("Reading"))
        self.assertTrue(active_thread.cancelled)


if __name__ == "__main__":
    unittest.main()

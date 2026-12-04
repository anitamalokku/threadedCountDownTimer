"""Thread-safe execution and state transitions for countdown timers."""

import math
import threading
from dataclasses import replace

from models import DEFAULT_CATEGORY, MAX_CATEGORY_LENGTH


class TimerManagerError(Exception):
    """An expected timer/API error with its HTTP status code."""

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


class TimerManager:
    """Manage independent countdown threads while SQLite remains authoritative."""

    def __init__(self, repository, clock=None, timer_factory=None):
        self.repository = repository
        self._clock = clock or __import__("time").monotonic
        self._timer_factory = timer_factory or threading.Timer
        self._lock = threading.RLock()
        self._active = {}
        self._generations = {}

    def recover_after_restart(self):
        """Reset timers left Running by a previous backend process.

        threading.Timer instances do not survive a process restart. For this
        MVP, a timer found Running at startup is returned to Ready at its full
        configured duration instead of displaying a countdown that is not live.
        """
        with self._lock:
            for timer in self.repository.get_all():
                if timer.status == "Running":
                    self.repository.update(
                        timer.id,
                        status="Ready",
                        remaining_seconds=timer.duration_seconds,
                    )

    def list_timers(self):
        with self._lock:
            timers = self.repository.get_all()
            return [self._with_live_remaining(timer) for timer in timers]

    def create_timer(self, name, duration_seconds, category=None):
        if not isinstance(name, str) or not name.strip():
            raise TimerManagerError("Name must be a non-empty string.")

        if (
            isinstance(duration_seconds, bool)
            or not isinstance(duration_seconds, int)
            or duration_seconds <= 0
        ):
            raise TimerManagerError(
                "duration_seconds must be a positive integer."
            )

        if category is None:
            category = DEFAULT_CATEGORY
        category = self._validate_category(category)
        with self._lock:
            if self.repository.get_category(category) is None:
                raise TimerManagerError("Create the category before using it.")
            return self.repository.create(
                name.strip(),
                duration_seconds,
                category,
            )

    def delete(self, timer_id):
        with self._lock:
            self._require_timer(timer_id)
            if not self.repository.delete(timer_id):
                raise TimerManagerError("Timer not found.", 404)
            self._cancel_locked(timer_id)
            self._generations.pop(timer_id, None)

    def get_timer(self, timer_id):
        with self._lock:
            timer = self._require_timer(timer_id)
            return self._with_live_remaining(timer)

    def start(self, timer_id):
        with self._lock:
            timer = self._require_timer(timer_id)
            if timer.status != "Ready":
                raise TimerManagerError(
                    "Only a Ready timer can be started.", 409
                )

            updated = self.repository.update(
                timer_id,
                status="Running",
                remaining_seconds=timer.duration_seconds,
            )
            self._schedule_locked(timer_id, timer.duration_seconds)
            return updated

    def pause(self, timer_id):
        with self._lock:
            timer = self._require_timer(timer_id)
            if timer.status != "Running":
                raise TimerManagerError(
                    "Only a Running timer can be paused.", 409
                )

            active = self._active.get(timer_id)
            if active is None:
                raise TimerManagerError(
                    "The running timer has no active countdown.", 409
                )

            remaining = max(0, math.ceil(active["deadline"] - self._clock()))
            self._cancel_locked(timer_id)
            if remaining == 0:
                return self.repository.update(
                    timer_id, status="Completed", remaining_seconds=0
                )
            return self.repository.update(
                timer_id, status="Paused", remaining_seconds=remaining
            )

    def resume(self, timer_id):
        with self._lock:
            timer = self._require_timer(timer_id)
            if timer.status != "Paused":
                raise TimerManagerError(
                    "Only a Paused timer can be resumed.", 409
                )
            if timer.remaining_seconds <= 0:
                return self.repository.update(
                    timer_id, status="Completed", remaining_seconds=0
                )

            updated = self.repository.update(timer_id, status="Running")
            self._schedule_locked(timer_id, timer.remaining_seconds)
            return updated

    def reset(self, timer_id):
        with self._lock:
            timer = self._require_timer(timer_id)
            self._cancel_locked(timer_id)
            return self.repository.update(
                timer_id,
                status="Ready",
                remaining_seconds=timer.duration_seconds,
            )

    def edit(self, timer_id, changes):
        if not isinstance(changes, dict):
            raise TimerManagerError("Request body must be a JSON object.")
        if not changes:
            raise TimerManagerError(
                "Provide a name, duration_seconds and/or category."
            )

        unsupported = set(changes) - {"name", "duration_seconds", "category"}
        if unsupported:
            raise TimerManagerError(
                "Only name, duration_seconds and category can be edited."
            )

        fields = {}
        if "name" in changes:
            name = changes["name"]
            if not isinstance(name, str) or not name.strip():
                raise TimerManagerError("Name must be a non-empty string.")
            fields["name"] = name.strip()

        if "category" in changes:
            category = self._validate_category(changes["category"])
            fields["category"] = category

        has_duration = "duration_seconds" in changes
        if has_duration:
            duration = changes["duration_seconds"]
            if (
                isinstance(duration, bool)
                or not isinstance(duration, int)
                or duration <= 0
            ):
                raise TimerManagerError(
                    "duration_seconds must be a positive integer."
                )

        with self._lock:
            if (
                "category" in fields
                and self.repository.get_category(fields["category"]) is None
            ):
                raise TimerManagerError("Create the category before using it.")
            timer = self._require_timer(timer_id)
            if has_duration and timer.status == "Running":
                raise TimerManagerError(
                    "Pause the timer before changing its duration.", 409
                )

            if has_duration:
                fields["duration_seconds"] = duration
                fields["remaining_seconds"] = duration
                if timer.status == "Completed":
                    fields["status"] = "Ready"

            return self.repository.update(timer_id, **fields)

    def _require_timer(self, timer_id):
        timer = self.repository.get_by_id(timer_id)
        if timer is None:
            raise TimerManagerError("Timer not found.", 404)
        return timer

    @staticmethod
    def _validate_category(category):
        if not isinstance(category, str) or not category.strip():
            raise TimerManagerError("category must be a non-empty string.")
        category = category.strip()
        if len(category) > MAX_CATEGORY_LENGTH:
            raise TimerManagerError(
                f"category must be at most {MAX_CATEGORY_LENGTH} characters."
            )
        return category

    def create_category(self, name):
        name = self._validate_category(name)
        with self._lock:
            if self.repository.get_category(name) is not None:
                raise TimerManagerError("That category already exists.", 409)
            return self.repository.create_category(name)

    def delete_category(self, name):
        name = self._validate_category(name)
        if name == DEFAULT_CATEGORY:
            raise TimerManagerError("The default category cannot be deleted.")
        with self._lock:
            matching = [
                timer for timer in self.repository.get_all()
                if timer.category == name
            ]
            if not self.repository.delete_category(name):
                raise TimerManagerError("Category not found.", 404)
            for timer in matching:
                self._cancel_locked(timer.id)

    def _with_live_remaining(self, timer):
        if timer.status != "Running":
            return timer
        active = self._active.get(timer.id)
        if active is None:
            return timer
        remaining = max(0, math.ceil(active["deadline"] - self._clock()))
        return replace(timer, remaining_seconds=remaining)

    def _schedule_locked(self, timer_id, seconds):
        generation = self._generations.get(timer_id, 0) + 1
        self._generations[timer_id] = generation
        deadline = self._clock() + seconds
        timer_thread = self._timer_factory(
            seconds,
            self._finish_if_current,
            args=(timer_id, generation),
        )
        timer_thread.daemon = True
        self._active[timer_id] = {
            "deadline": deadline,
            "generation": generation,
            "thread": timer_thread,
        }
        timer_thread.start()

    def _cancel_locked(self, timer_id):
        active = self._active.pop(timer_id, None)
        if active is not None:
            self._generations[timer_id] = active["generation"] + 1
            active["thread"].cancel()

    def _finish_if_current(self, timer_id, generation):
        with self._lock:
            active = self._active.get(timer_id)
            if active is None or active["generation"] != generation:
                return

            remaining = active["deadline"] - self._clock()
            if remaining > 0:
                # A timer thread can wake slightly early; keep the original
                # deadline and schedule only the remaining interval.
                retry = self._timer_factory(
                    remaining,
                    self._finish_if_current,
                    args=(timer_id, generation),
                )
                retry.daemon = True
                active["thread"] = retry
                retry.start()
                return

            timer = self.repository.get_by_id(timer_id)
            if timer is not None and timer.status == "Running":
                self.repository.update(
                    timer_id, status="Completed", remaining_seconds=0
                )
            self._active.pop(timer_id, None)

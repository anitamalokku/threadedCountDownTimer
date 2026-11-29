from models import CATEGORIES, DEFAULT_CATEGORY


class TimerService:
    def __init__(self, timer_repository):
        self.timer_repository = timer_repository

    def list_timers(self):
        return self.timer_repository.get_all()

    def create_timer(self, name, duration_seconds, category=None):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Name must be a non-empty string.")

        if (
            isinstance(duration_seconds, bool)
            or not isinstance(duration_seconds, int)
            or duration_seconds <= 0
        ):
            raise ValueError(
                "duration_seconds must be a positive integer."
            )

        if category is None:
            category = DEFAULT_CATEGORY
        if category not in CATEGORIES:
            raise ValueError(
                "category must be one of: " + ", ".join(CATEGORIES) + "."
            )

        return self.timer_repository.create(
            name.strip(),
            duration_seconds,
            category,
        )

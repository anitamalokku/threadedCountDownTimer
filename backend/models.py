from dataclasses import asdict, dataclass

CATEGORIES = ("General", "Homework", "Course", "Personal")
DEFAULT_CATEGORY = "General"


@dataclass(frozen=True)
class Timer:
    id: int
    name: str
    duration_seconds: int
    remaining_seconds: int
    status: str
    category: str = DEFAULT_CATEGORY

    @classmethod
    def from_row(cls, row):
        return cls(**dict(row))

    def to_dict(self):
        return asdict(self)

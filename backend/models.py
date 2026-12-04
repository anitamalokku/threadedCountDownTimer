from dataclasses import asdict, dataclass

CATEGORIES = ("General", "Homework", "Course", "Personal")
DEFAULT_CATEGORY = "General"
MAX_CATEGORY_LENGTH = 30
CATEGORY_COLORS = {
    "General": "#94a3b8",
    "Homework": "#fb923c",
    "Course": "#60a5fa",
    "Personal": "#f472b6",
}


@dataclass(frozen=True)
class Timer:
    id: int
    name: str
    duration_seconds: int
    remaining_seconds: int
    status: str
    category: str = DEFAULT_CATEGORY
    category_color: str = CATEGORY_COLORS[DEFAULT_CATEGORY]

    @classmethod
    def from_row(cls, row):
        return cls(**dict(row))

    def to_dict(self):
        return asdict(self)

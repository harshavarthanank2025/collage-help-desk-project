from dataclasses import dataclass


@dataclass(frozen=True)
class Category:
    id: int
    name: str

    @classmethod
    def from_row(cls, row):
        return cls(id=row["id"], name=row["name"])

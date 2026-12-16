from dataclasses import dataclass


@dataclass(frozen=True)
class Complaint:
    id: int
    student_id: int
    category_id: int
    assigned_staff_id: int | None
    subject: str
    description: str
    status: str
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row):
        return cls(**{field: row[field] for field in cls.__dataclass_fields__})

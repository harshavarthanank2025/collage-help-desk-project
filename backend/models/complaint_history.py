from dataclasses import dataclass


@dataclass(frozen=True)
class ComplaintHistory:
    id: int
    ticket_id: int
    actor_id: int
    event_type: str
    from_status: str | None
    to_status: str | None
    from_staff_id: int | None
    to_staff_id: int | None
    note: str | None
    created_at: str

    @classmethod
    def from_row(cls, row):
        return cls(**{field: row[field] for field in cls.__dataclass_fields__})

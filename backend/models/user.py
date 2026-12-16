from dataclasses import dataclass


@dataclass(frozen=True)
class User:
    id: int
    name: str
    email: str
    role: str
    active: int
    session_version: int
    must_change_password: int

    @classmethod
    def from_row(cls, row):
        return cls(
            id=row["id"], name=row["name"], email=row["email"],
            role=row["role"], active=row["active"],
            session_version=row["session_version"],
            must_change_password=row["must_change_password"],
        )

    def __getitem__(self, key):
        return getattr(self, key)

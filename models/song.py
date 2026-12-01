"""Validated song value object."""

from dataclasses import dataclass


@dataclass
class Song:
    """A track with a nonempty title, artist, and genre."""
    name: str
    singer: str
    genre: str

    def __post_init__(self) -> None:
        """Normalize fields and reject missing required values."""
        for field in ("name", "singer", "genre"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Song {field} cannot be empty.")
            setattr(self, field, value.strip())

    def to_dict(self) -> dict[str, str]:
        """Serialize this song to a JSON-compatible mapping."""
        return {"name": self.name, "singer": self.singer, "genre": self.genre}

    @classmethod
    def from_dict(cls, data: dict) -> "Song":
        """Build a song from validated persisted fields."""
        if not isinstance(data, dict):
            raise ValueError("Each song must be a JSON object.")
        return cls(data.get("name"), data.get("singer"), data.get("genre"))

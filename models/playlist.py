"""Playlist aggregate containing an ordered collection of songs."""

from dataclasses import dataclass, field
from models.song import Song


@dataclass
class Playlist:
    """A named collection of songs."""
    name: str
    songs: list[Song] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Validate playlist name and contained song values."""
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Playlist name cannot be empty.")
        self.name = self.name.strip()
        if not all(isinstance(song, Song) for song in self.songs):
            raise ValueError("Playlist songs must be Song objects.")

    def to_dict(self) -> dict:
        """Serialize the playlist and its songs."""
        return {"name": self.name, "songs": [song.to_dict() for song in self.songs]}

    @classmethod
    def from_dict(cls, data: dict) -> "Playlist":
        """Validate and construct a playlist from JSON data."""
        if not isinstance(data, dict) or not isinstance(data.get("songs", []), list):
            raise ValueError("Each playlist must contain a name and song list.")
        return cls(data.get("name"), [Song.from_dict(song) for song in data.get("songs", [])])

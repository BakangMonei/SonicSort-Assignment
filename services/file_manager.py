"""Safe JSON persistence and playlist TXT import/export."""

import json
import os
import re
import tempfile
from pathlib import Path

from models.playlist import Playlist
from models.song import Song


class FileManager:
    """Read and write playlist collections without partial JSON writes."""

    def __init__(self, data_path: Path):
        """Set the persistent JSON path and its containing directory."""
        self.data_path = Path(data_path)

    def load(self) -> list[Playlist]:
        """Load and validate stored playlists, returning an empty list if absent."""
        if not self.data_path.exists():
            return []
        try:
            with self.data_path.open("r", encoding="utf-8") as stream:
                raw = json.load(stream)
            if not isinstance(raw, list):
                raise ValueError("The JSON root must be a list of playlists.")
            playlists = [Playlist.from_dict(item) for item in raw]
            names = [" ".join(p.name.split()).casefold() for p in playlists]
            if len(names) != len(set(names)):
                raise ValueError("Duplicate playlist names in data file.")
            return playlists
        except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
            raise ValueError(f"Could not load playlist data from {self.data_path}: {exc}") from exc

    def save(self, playlists: list[Playlist]) -> None:
        """Atomically replace the JSON data file using a same-directory temp file."""
        self.data_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=self.data_path.parent,
                                             delete=False, suffix=".tmp") as stream:
                temporary = Path(stream.name)
                json.dump([p.to_dict() for p in playlists], stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            temporary.replace(self.data_path)
        except OSError as exc:
            if temporary and temporary.exists():
                temporary.unlink(missing_ok=True)
            raise OSError(f"Could not safely save playlist data: {exc}") from exc

    @staticmethod
    def export_txt(playlists: list[Playlist], destination: Path) -> Path:
        """Export playlists using the documented PLAYLIST/numbered-track format."""
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        lines = ["MUSIC PLAYLIST SORTER - PLAYLIST EXPORT", "=" * 42, ""]
        for playlist in playlists:
            lines.extend([f"PLAYLIST: {playlist.name}", "-" * (10 + len(playlist.name))])
            if not playlist.songs:
                lines.append("(No songs)")
            for number, song in enumerate(playlist.songs, 1):
                lines.append(f"{number}. Song: {song.name} | Artist: {song.singer} | Genre: {song.genre}")
            lines.append("")
        destination.write_text("\n".join(lines), encoding="utf-8")
        return destination

    @staticmethod
    def import_file(source: Path) -> list[Playlist]:
        """Import a validated JSON file or the documented TXT export format."""
        source = Path(source)
        if not source.is_file():
            raise FileNotFoundError(f"Import file not found: {source}")
        if source.suffix.casefold() == ".json":
            try:
                raw = json.loads(source.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise ValueError(f"Invalid JSON file: {exc}") from exc
            if not isinstance(raw, list):
                raise ValueError("JSON root must be a list of playlists.")
            return [Playlist.from_dict(item) for item in raw]
        if source.suffix.casefold() == ".txt":
            return FileManager._import_txt(source.read_text(encoding="utf-8"))
        raise ValueError("Choose a .json file or a TXT export produced by this application.")

    @staticmethod
    def _import_txt(content: str) -> list[Playlist]:
        """Parse only the app's explicit PLAYLIST and numbered Song format."""
        playlists = []
        current = None
        track = re.compile(r"^\d+\.\s+Song:\s*(.*?)\s+\|\s+Artist:\s*(.*?)\s+\|\s+Genre:\s*(.*?)\s*$")
        for line in content.splitlines():
            if line.startswith("PLAYLIST: "):
                current = Playlist(line[len("PLAYLIST: "):])
                playlists.append(current)
            elif line.strip() in {"(No songs)", ""} or set(line.strip()) == {"="} or set(line.strip()) == {"-"}:
                continue
            elif match := track.match(line):
                if current is None:
                    raise ValueError("TXT song appears before a playlist heading.")
                current.songs.append(Song(*match.groups()))
            elif line.strip() and line != "MUSIC PLAYLIST SORTER - PLAYLIST EXPORT":
                raise ValueError(f"Unrecognized TXT export line: {line}")
        if not playlists:
            raise ValueError("No playlist headings found in TXT file.")
        return playlists

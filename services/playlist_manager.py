"""Business operations for playlist lifecycle and song management."""

from models.playlist import Playlist
from models.song import Song
from services.duplicate_detector import DuplicateDetector
from services.playlist_sorter import PlaylistSorter


class PlaylistManager:
    """Own the playlist collection and enforce domain-level invariants."""

    def __init__(self, playlists=None, on_change=None):
        """Initialize from playlists and optional persistence callback."""
        self._playlists = list(playlists or [])
        self._on_change = on_change
        self._validate_unique(self._playlists)

    @property
    def playlists(self) -> list[Playlist]:
        """Return a shallow copy of the playlist collection."""
        return list(self._playlists)

    def _changed(self) -> None:
        """Notify the configured persistence callback after mutations."""
        if self._on_change:
            self._on_change(self._playlists)

    def set_change_callback(self, callback) -> None:
        """Set or replace the callback invoked after a successful mutation."""
        self._on_change = callback

    @staticmethod
    def _key(name: str) -> str:
        """Normalize a playlist name for case-insensitive uniqueness."""
        return " ".join(name.split()).casefold()

    @classmethod
    def _validate_unique(cls, playlists) -> None:
        """Reject duplicate playlist names without regard to case."""
        keys = set()
        for playlist in playlists:
            key = cls._key(playlist.name)
            if key in keys:
                raise ValueError("Playlist names must be unique (case-insensitive).")
            keys.add(key)

    def get_playlist(self, name: str) -> Playlist:
        """Find a playlist by case-insensitive name or raise ValueError."""
        key = self._key(name)
        for playlist in self._playlists:
            if self._key(playlist.name) == key:
                return playlist
        raise ValueError(f"Playlist '{name}' was not found.")

    def add_playlist(self, name: str) -> Playlist:
        """Create a playlist after validating its name is unique."""
        playlist = Playlist(name)
        if any(self._key(item.name) == self._key(playlist.name) for item in self._playlists):
            raise ValueError(f"Playlist '{playlist.name}' already exists.")
        self._playlists.append(playlist)
        self._changed()
        return playlist

    def add_song(self, playlist_name: str, name: str, singer: str, genre: str) -> Song:
        """Add a validated song, creating its playlist if absent."""
        song = Song(name, singer, genre)
        try:
            playlist = self.get_playlist(playlist_name)
        except ValueError:
            playlist = self.add_playlist(playlist_name)
        playlist.songs.append(song)
        self._changed()
        return song

    def edit_song(self, playlist_name: str, index: int, name=None, singer=None, genre=None) -> Song:
        """Update supplied song fields while preserving omitted attributes."""
        playlist = self.get_playlist(playlist_name)
        if index < 0 or index >= len(playlist.songs):
            raise ValueError("Song selection does not exist.")
        old = playlist.songs[index]
        song = Song(name if name is not None and name.strip() else old.name,
                    singer if singer is not None and singer.strip() else old.singer,
                    genre if genre is not None and genre.strip() else old.genre)
        playlist.songs[index] = song
        self._changed()
        return song

    def rename_playlist(self, old_name: str, new_name: str) -> None:
        """Rename a playlist while retaining its song objects."""
        playlist = self.get_playlist(old_name)
        normalized = Playlist(new_name).name
        if any(item is not playlist and self._key(item.name) == self._key(normalized) for item in self._playlists):
            raise ValueError(f"Playlist '{normalized}' already exists.")
        playlist.name = normalized
        self._changed()

    def remove_playlist(self, name: str) -> Playlist:
        """Remove and return the named playlist."""
        playlist = self.get_playlist(name)
        self._playlists.remove(playlist)
        self._changed()
        return playlist

    def remove_song(self, playlist_name: str, index: int) -> Song:
        """Remove and return one song by zero-based position."""
        playlist = self.get_playlist(playlist_name)
        if index < 0 or index >= len(playlist.songs):
            raise ValueError("Song selection does not exist.")
        song = playlist.songs.pop(index)
        self._changed()
        return song

    def duplicates(self) -> list[dict]:
        """Find duplicate songs across the full collection."""
        return DuplicateDetector.detect(self._playlists)

    def sort_playlists(self) -> None:
        """Sort the playlist collection alphabetically."""
        self._playlists = PlaylistSorter.playlists(self._playlists)
        self._changed()

    def sort_songs(self, playlist_name=None) -> None:
        """Sort one playlist's songs or all playlist songs."""
        for playlist in ([self.get_playlist(playlist_name)] if playlist_name else self._playlists):
            PlaylistSorter.songs(playlist)
        self._changed()

    def shuffle_songs(self, playlist_name: str, rng=None) -> None:
        """Shuffle songs in the selected playlist only."""
        if rng is None:
            PlaylistSorter.shuffle(self.get_playlist(playlist_name))
        else:
            PlaylistSorter.shuffle(self.get_playlist(playlist_name), rng)
        self._changed()

    def import_playlists(self, playlists: list[Playlist]) -> int:
        """Merge non-conflicting playlists without overwriting existing data."""
        known = {self._key(p.name) for p in self._playlists}
        incoming = []
        for playlist in playlists:
            key = self._key(playlist.name)
            if key not in known:
                incoming.append(playlist)
                known.add(key)
        self._playlists.extend(incoming)
        if incoming:
            self._changed()
        return len(incoming)

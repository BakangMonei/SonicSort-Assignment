"""Deterministic playlist and song ordering helpers."""

import random


class PlaylistSorter:
    """Sort playlist collections and shuffle songs within one playlist."""

    @staticmethod
    def playlists(playlists: list) -> list:
        """Return playlists sorted by case-insensitive name, then original name."""
        return sorted(playlists, key=lambda playlist: (playlist.name.casefold(), playlist.name))

    @staticmethod
    def songs(playlist) -> None:
        """Sort one playlist's songs in place by name and singer."""
        playlist.songs.sort(key=lambda song: (song.name.casefold(), song.singer.casefold(), song.name, song.singer))

    @staticmethod
    def shuffle(playlist, rng=random) -> None:
        """Shuffle songs in one playlist in place using an injectable RNG."""
        rng.shuffle(playlist.songs)

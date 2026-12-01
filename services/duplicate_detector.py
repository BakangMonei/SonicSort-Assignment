"""Cross-playlist duplicate song detection."""

from collections import defaultdict


class DuplicateDetector:
    """Group repeated song identities by normalized title and singer."""

    @staticmethod
    def detect(playlists: list) -> list[dict]:
        """Return duplicate groups, including occurrence playlist and count."""
        groups = defaultdict(list)
        for playlist in playlists:
            for song in playlist.songs:
                key = (" ".join(song.name.split()).casefold(), " ".join(song.singer.split()).casefold())
                groups[key].append({"song": song, "playlist": playlist.name})
        return [
            {"song": occurrences[0]["song"], "occurrences": occurrences,
             "playlists": list(dict.fromkeys(item["playlist"] for item in occurrences))}
            for occurrences in groups.values() if len(occurrences) > 1
        ]

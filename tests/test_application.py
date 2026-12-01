"""End-to-end unit coverage for services and domain behavior."""

import random
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from models.playlist import Playlist
from models.song import Song
from services.authentication import AuthenticationManager
from services.file_manager import FileManager
from services.playlist_manager import PlaylistManager


class FakeClock:
    """Manually advanced monotonic clock for lockout tests."""
    def __init__(self):
        """Start test time at zero."""
        self.now = 0

    def __call__(self):
        """Return the current fake time."""
        return self.now


class AuthenticationTests(unittest.TestCase):
    """Cover credential checks, logout and enforced lockout."""
    def test_success_and_reset(self):
        """Accept exact credentials and reset failure counter."""
        clock = FakeClock()
        auth = AuthenticationManager(clock)
        auth.login("bad", "bad")
        self.assertTrue(auth.login("user123", "Givemetheykey123")[0])
        self.assertEqual(auth.failed_attempts, 0)
        auth.logout()
        self.assertFalse(auth.authenticated)

    def test_lockout_after_three_failures(self):
        """Reject authentication during five-minute lockout."""
        clock = FakeClock()
        auth = AuthenticationManager(clock)
        for _ in range(3):
            success, _ = auth.login("user123", "wrong")
        self.assertFalse(success)
        self.assertEqual(auth.remaining_lockout, 300)
        self.assertFalse(auth.login("user123", "Givemetheykey123")[0])
        clock.now += 301
        self.assertFalse(auth.login("user123", "wrong")[0])
        self.assertEqual(auth.failed_attempts, 1)
        self.assertTrue(auth.login("user123", "Givemetheykey123")[0])


class PlaylistTests(unittest.TestCase):
    """Cover playlist mutations, validation, detection and ordering."""
    def setUp(self):
        """Create an in-memory manager for each case."""
        self.manager = PlaylistManager()

    def test_add_edit_rename_remove(self):
        """Exercise common song and playlist lifecycle actions."""
        self.manager.add_song("Road", "Song A", "Singer", "Pop")
        self.manager.edit_song("Road", 0, name="Song B")
        self.assertEqual(self.manager.get_playlist("Road").songs[0].singer, "Singer")
        self.manager.rename_playlist("Road", "Travel")
        self.assertEqual(self.manager.get_playlist("Travel").songs[0].name, "Song B")
        self.manager.remove_song("Travel", 0)
        self.assertEqual(self.manager.get_playlist("Travel").songs, [])
        self.manager.remove_playlist("Travel")
        self.assertEqual(self.manager.playlists, [])

    def test_validation_and_missing_entities(self):
        """Reject empty required values, conflicts and missing selection."""
        with self.assertRaises(ValueError):
            self.manager.add_playlist(" ")
        with self.assertRaises(ValueError):
            Song("", "Singer", "Pop")
        for args in (("A", "", "Pop"), ("A", "Singer", "")):
            with self.assertRaises(ValueError):
                self.manager.add_song("P", *args)
        self.manager.add_playlist("P")
        with self.assertRaises(ValueError):
            self.manager.add_playlist("p")
        with self.assertRaises(ValueError):
            self.manager.get_playlist("missing")
        with self.assertRaises(ValueError):
            self.manager.remove_song("P", 0)

    def test_duplicate_detection_normalizes_title_and_singer(self):
        """Detect repeats by trimmed/collapsed casefolded identity."""
        self.manager.add_song("A", "  Blue  Moon ", "Singer", "Jazz")
        self.manager.add_song("B", "blue moon", "sINGER", "Pop")
        self.manager.add_song("B", "Blue Moon", "Other", "Jazz")
        result = self.manager.duplicates()
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["playlists"], ["A", "B"])
        self.assertEqual(len(result[0]["occurrences"]), 2)

    def test_sort_and_shuffle(self):
        """Sort playlist/song order and shuffle only one playlist."""
        for name in ("zeta", "Alpha", "beta"):
            self.manager.add_playlist(name)
        self.manager.add_song("Alpha", "Zulu", "A", "Rock")
        self.manager.add_song("Alpha", "apple", "A", "Rock")
        self.manager.sort_playlists()
        self.assertEqual([p.name for p in self.manager.playlists], ["Alpha", "beta", "zeta"])
        self.manager.sort_songs()
        self.assertEqual([s.name for s in self.manager.get_playlist("Alpha").songs], ["apple", "Zulu"])
        before = [p.name for p in self.manager.playlists]
        self.manager.shuffle_songs("Alpha", random.Random(7))
        self.assertEqual([p.name for p in self.manager.playlists], before)

    def test_import_skips_existing_names(self):
        """Import adds new playlists and leaves conflicts untouched."""
        self.manager.add_song("Keep", "Original", "A", "Pop")
        added = self.manager.import_playlists([
            Playlist("Keep", [Song("Overwrite", "B", "Rock")]),
            Playlist("New", [Song("Added", "C", "Jazz")]),
        ])
        self.assertEqual(added, 1)
        self.assertEqual(self.manager.get_playlist("Keep").songs[0].name, "Original")

    def test_change_callback_persists_successful_mutation(self):
        """Invoke the configured storage callback when manager data changes."""
        saved = []
        manager = PlaylistManager(on_change=lambda playlists: saved.extend(playlists))
        manager.add_song("Persisted", "Title", "Artist", "Pop")
        self.assertEqual(saved[-1].name, "Persisted")


class FileManagerTests(unittest.TestCase):
    """Cover JSON/TXT import, export, persistence and malformed input."""
    def setUp(self):
        """Use an isolated temporary directory."""
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.files = FileManager(self.root / "data" / "playlists.json")

    def tearDown(self):
        """Remove isolated test files."""
        self.temp.cleanup()

    def test_json_persistence_and_import(self):
        """Round-trip JSON and load it into a fresh manager."""
        manager = PlaylistManager()
        manager.add_song("One", "Title", "Artist", "Pop")
        self.files.save(manager.playlists)
        reloaded = PlaylistManager(self.files.load())
        self.assertEqual(reloaded.get_playlist("One").songs[0].name, "Title")
        self.assertEqual(self.files.import_file(self.files.data_path)[0].name, "One")

    def test_txt_export_and_import_empty_playlist(self):
        """Export readable fields and parse the documented TXT format."""
        manager = PlaylistManager()
        manager.add_song("Favourite", "Halo", "Beyoncé", "R&B")
        manager.add_playlist("Empty")
        path = self.files.export_txt(manager.playlists, self.root / "out.txt")
        content = path.read_text(encoding="utf-8")
        self.assertIn("PLAYLIST: Favourite", content)
        self.assertIn("Artist: Beyoncé", content)
        self.assertEqual([p.name for p in self.files.import_file(path)], ["Favourite", "Empty"])

    def test_invalid_files(self):
        """Report empty, malformed, and missing import files clearly."""
        empty = self.root / "empty.json"
        empty.write_text("", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.files.import_file(empty)
        bad = self.root / "bad.json"
        bad.write_text("{", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.files.import_file(bad)
        with self.assertRaises(FileNotFoundError):
            self.files.import_file(self.root / "missing.json")
        self.files.data_path.parent.mkdir(parents=True)
        self.files.data_path.write_text("", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.files.load()


class ConsoleTests(unittest.TestCase):
    """Verify invalid menu selections do not terminate the interface."""
    def test_invalid_menu_choice_is_reported(self):
        """Handle an unknown selection and allow the menu loop to continue."""
        from interfaces.console_interface import ConsoleInterface
        interface = ConsoleInterface(PlaylistManager(), FileManager(Path("unused.json")),
                                     AuthenticationManager())
        with patch("builtins.print") as output:
            self.assertTrue(interface._run_choice("99"))
        self.assertIn("Choose a menu option from 0 to 16.", str(output.call_args_list))


if __name__ == "__main__":
    unittest.main()

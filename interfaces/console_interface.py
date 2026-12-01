"""Command-line application interface."""

from getpass import getpass
from pathlib import Path
import time

from services.authentication import AuthenticationManager
from services.file_manager import FileManager
from services.playlist_manager import PlaylistManager


class ConsoleInterface:
    """Present authenticated playlist workflows in a text terminal."""
    MENU = """\n==================================================
             MUSIC PLAYLIST SORTER
==================================================
1. Add a Song to a Playlist
2. Change Song Details
3. Rename a Playlist
4. Remove a Playlist
5. Remove a Song
6. Detect Duplicate Songs
7. Sort Playlists Alphabetically
8. Sort Songs Alphabetically
9. Shuffle Songs
10. Export Playlists to TXT
11. Import/Download Playlists
12. View All Playlists
13. Search for a Song
14. Launch Graphical User Interface
15. Save Data
16. Logout
0. Exit Application
=================================================="""

    def __init__(self, manager: PlaylistManager, files: FileManager, auth: AuthenticationManager):
        """Keep references to shared application services."""
        self.manager, self.files, self.auth = manager, files, auth

    def _input(self, prompt: str) -> str:
        """Read a line from the current console input."""
        return input(prompt).strip()

    def _login(self) -> bool:
        """Prompt for credentials until success, lockout, or EOF."""
        while not self.auth.authenticated:
            try:
                username = self._input("Username: ")
                password = getpass("Password: ")
            except (EOFError, KeyboardInterrupt):
                print("\nLogin cancelled.")
                return False
            success, message = self.auth.login(username, password)
            print(message)
            if success:
                return True
            if self.auth.remaining_lockout:
                # Keep the process gated until the five-minute timer expires.
                while self.auth.remaining_lockout:
                    remaining = self.auth.remaining_lockout
                    print(f"Login available in {remaining} seconds.", end="\r", flush=True)
                    time.sleep(1)
                print()
        return False

    def _show(self) -> None:
        """Print all playlists and numbered songs in readable form."""
        if not self.manager.playlists:
            print("No playlists yet.")
        for playlist in self.manager.playlists:
            print(f"\n{playlist.name} ({len(playlist.songs)} songs)")
            if not playlist.songs:
                print("  (empty)")
            for number, song in enumerate(playlist.songs, 1):
                print(f"  {number:>2}. {song.name} | {song.singer} | {song.genre}")

    def _song_index(self, playlist_name: str) -> int:
        """Display tracks and request a validated one-based song number."""
        playlist = self.manager.get_playlist(playlist_name)
        for number, song in enumerate(playlist.songs, 1):
            print(f"{number}. {song.name} | {song.singer} | {song.genre}")
        return int(self._input("Song number: ")) - 1

    def _run_choice(self, choice: str) -> bool:
        """Run one menu action; return false only when exiting application."""
        try:
            if choice == "1":
                name = self._input("Playlist name (new or existing): ")
                self.manager.add_song(name, self._input("Song name: "), self._input("Singer: "), self._input("Genre: "))
                print("Song added.")
            elif choice == "2":
                playlist = self._input("Playlist: ")
                index = self._song_index(playlist)
                self.manager.edit_song(playlist, index, self._input("New name (Enter keeps current): "),
                                       self._input("New singer (Enter keeps current): "),
                                       self._input("New genre (Enter keeps current): "))
                print("Song updated.")
            elif choice == "3":
                self.manager.rename_playlist(self._input("Current playlist: "), self._input("New name: "))
                print("Playlist renamed.")
            elif choice == "4":
                name = self._input("Playlist to remove: ")
                playlist = self.manager.get_playlist(name)
                print(f"{playlist.name}: {len(playlist.songs)} song(s)")
                if self._input("Delete this playlist and its songs? (y/N): ").casefold() == "y":
                    self.manager.remove_playlist(name)
                    print("Playlist removed.")
            elif choice == "5":
                name = self._input("Playlist: ")
                index = self._song_index(name)
                if self._input("Remove selected song? (y/N): ").casefold() == "y":
                    self.manager.remove_song(name, index)
                    print("Song removed.")
            elif choice == "6":
                groups = self.manager.duplicates()
                if not groups:
                    print("No duplicate songs found.")
                for group in groups:
                    song = group["song"]
                    print(f"{song.name} — {song.singer} ({len(group['occurrences'])} occurrences)")
                    for item in group["occurrences"]:
                        print(f"  • {item['playlist']}")
            elif choice == "7":
                self.manager.sort_playlists()
                print("Playlists sorted.")
            elif choice == "8":
                self.manager.sort_songs()
                print("Songs sorted in all playlists.")
            elif choice == "9":
                name = self._input("Playlist: ")
                self.manager.shuffle_songs(name)
                print("Songs shuffled.")
                self._show()
            elif choice == "10":
                target = self._input("Export path (Enter for exports/playlists.txt): ")
                path = Path(target) if target else Path(__file__).resolve().parents[1] / "exports" / "playlists.txt"
                print(f"Export saved to {self.files.export_txt(self.manager.playlists, path)}")
            elif choice == "11":
                imported = self.files.import_file(Path(self._input("JSON or TXT file path: ")))
                count = self.manager.import_playlists(imported)
                print(f"Imported {count} new playlist(s); existing names were preserved.")
            elif choice == "12":
                self._show()
            elif choice == "13":
                query = self._input("Song name or singer: ").casefold()
                matches = [(p.name, s) for p in self.manager.playlists for s in p.songs
                           if query in s.name.casefold() or query in s.singer.casefold()]
                if matches:
                    for playlist, song in matches:
                        print(f"{song.name} | {song.singer} | {song.genre} — {playlist}")
                else:
                    print("No matching songs.")
            elif choice == "14":
                from interfaces.gui_interface import MusicPlaylistGUI
                MusicPlaylistGUI(self.manager, self.files, self.auth).run()
            elif choice == "15":
                self.files.save(self.manager.playlists)
                print("Data saved.")
            elif choice == "16":
                self.auth.logout()
                print("Logged out.")
                return True
            elif choice == "0":
                return False
            else:
                print("Choose a menu option from 0 to 16.")
        except (ValueError, OSError, FileNotFoundError) as exc:
            print(f"Error: {exc}")
        except (EOFError, KeyboardInterrupt):
            print("\nAction cancelled.")
        return True

    def run(self) -> None:
        """Authenticate and run the main menu until logout or exit."""
        while True:
            if not self.auth.authenticated and not self._login():
                return
            while self.auth.authenticated:
                print(self.MENU)
                try:
                    choice = self._input("Select an option: ")
                except (EOFError, KeyboardInterrupt):
                    choice = "0"
                if not self._run_choice(choice):
                    return

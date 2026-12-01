"""Entry point for the Music Playlist Sorter application."""

from pathlib import Path
import sys

from interfaces.console_interface import ConsoleInterface
from services.authentication import AuthenticationManager
from services.file_manager import FileManager
from services.playlist_manager import PlaylistManager


def main() -> None:
    """Create application services and launch the authenticated console."""
    root = Path(__file__).resolve().parent
    files = FileManager(root / "data" / "playlists.json")
    try:
        manager = PlaylistManager(files.load(), on_change=files.save)
    except ValueError as exc:
        print(f"Playlist data could not be loaded: {exc}", file=sys.stderr)
        print("The data file was left untouched. Correct it or restore a backup before restarting.", file=sys.stderr)
        return
    ConsoleInterface(manager, files, AuthenticationManager()).run()


if __name__ == "__main__":
    main()

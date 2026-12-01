# Requirements Traceability

| Requirement | Implementation | Evidence |
|---|---|---|
| Fixed login, three failures, enforced 300 second lockout | AuthenticationManager | tests/test_application.py |
| Song and playlist domain objects | models/song.py, models/playlist.py | validation and lifecycle tests |
| Add/edit/remove songs and create/rename/remove playlists | PlaylistManager and interfaces | lifecycle tests and menu actions 1–5 |
| Duplicate identity by normalized title and singer | DuplicateDetector | duplicate test |
| Case-insensitive sorting and scoped shuffle | PlaylistSorter | ordering test |
| JSON persistence and TXT export/import | FileManager | file tests |
| CLI login, menu, search, save, GUI launch | ConsoleInterface | manual demonstration |
| Shared optional GUI | MusicPlaylistGUI receives manager/files/auth | GUI calls shared services |
| Sample dataset without replacing user data | data/sample_playlists.json; not auto-copied | startup path review |
| Automated tests and instructions | tests/, README | python -m unittest discover -v |
| Ten-minute presentation | docs/demonstration_script.md | timestamps, commands, outputs |

## Design decisions

- Playlist names are unique case-insensitively; import skips colliding names.
- Song identity is collapsed whitespace plus case-insensitive title and singer. Genre does not change identity.
- Genres are free text but must be nonempty because no allowed catalog was provided.
- Working data is stored beside the application in data/playlists.json, independent of terminal directory.
- The academic fixed password is hashed for comparison, but a shipped fixed account is not production authentication.
- Invalid persisted JSON raises a clear error and remains on disk; it is not silently replaced.
- TXT import accepts only this application's explicit exported format.

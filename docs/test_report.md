# Test Report

Run from the repository root:

    .\.venv\Scripts\python.exe -m unittest discover -v

The suite uses unittest, a temporary filesystem directory, a fake clock, and a seeded random generator. It covers login/logout and lockout; playlist/song add, edit, rename, remove and validation; duplicate normalization; sorting and scoped shuffle; import conflict behavior; JSON persistence/import; TXT export/import including empty playlists; and malformed/missing files.

Result in the implementation workspace: 12 tests passed (unittest reports Ran 12 tests ... OK). Coverage includes login/logout and lockout; playlist/song add, edit, rename, remove and validation; duplicate normalization; sorting and scoped shuffle; persistence callback and import conflict behavior; JSON persistence/import; TXT export/import including empty playlists; malformed/missing files; and invalid menu selections.

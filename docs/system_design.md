# System Design

## Layers

models contains validated Song and Playlist objects. services applies authentication, playlist rules, duplicate grouping, sorting, and filesystem serialization. interfaces presents these services through either a console or Tkinter view. main.py constructs services and loads application data.

## Data and mutation flow

Both interfaces call PlaylistManager. A successful manager mutation triggers the persistence callback installed by main.py, which writes JSON through a same-directory temporary file and atomically replaces the prior file. Imports validate models before merging. Existing case-insensitive playlist names are skipped.

## Error handling

Domain validation raises ValueError; file operations raise OSError or ValueError; the console and GUI convert these into user-readable messages. Corrupt startup JSON is reported and is not overwritten automatically.

## Security scope

The academic credentials are fixed by the assignment. The password is compared using a SHA-256 digest and constant-time digest comparison. Lockout uses a monotonic clock and rejects login calls for five minutes. This is a single-user teaching example, not production identity management.

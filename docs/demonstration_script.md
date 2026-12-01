# Ten-Minute Demonstration Script

Use a clean application data file. From PowerShell at the project root:

    .\.venv\Scripts\python.exe main.py

Expected prompts: Username and masked Password. Use the credentials in README. Success prints "Login successful." and the numbered menu.

| Time | Demonstration |
|---|---|
| 00:00–00:45 | Introduce the goal: authenticated, local playlist management with CLI-first design. |
| 00:45–01:45 | Explain model/service/interface separation and the shared manager between CLI and Tkinter. |
| 01:45–02:30 | Log in; describe three-failure, five-minute enforced lockout. Automated fake-clock tests demonstrate timing without waiting five minutes. |
| 02:30–04:30 | Add a song and playlist (1), add another, edit details (2), rename (3), remove a song (5), and show delete confirmation (4). |
| 04:30–05:30 | Add the same title/artist with different capitalization to another playlist; choose 6 and show occurrences. |
| 05:30–06:30 | Run 7 and 8. Run 9 twice to demonstrate shuffle; membership remains unchanged. |
| 06:30–07:15 | Export with 10 to exports/playlists.txt; import a copy with 11 and explain collisions are skipped. |
| 07:15–08:00 | Launch 14 and demonstrate add/edit, sorting, duplicate detection, and import/export in the shared GUI. |
| 08:00–09:00 | Run the unittest command below and summarize isolated tests and fake-clock lockout. |
| 09:00–10:00 | Reflect on strengths, limitations, improvements, and close. |

## Test command

    .\.venv\Scripts\python.exe -m unittest discover -v

Expected final line resembles "Ran N tests ... OK". Use the actual count and result printed.

## Critical reflection

Strengths include clear layers, shared business rules, local JSON persistence, atomic replacement, input validation, duplicate reporting without deletion, deterministic sorting, isolated tests, and an optional UI. Limitations include one fixed academic account, no password recovery or multi-user support, JSON rather than concurrent database storage, no genre catalog, and TXT import limited to the export format. Future work could add database storage, account lifecycle and recovery, richer search, playlist metadata, and broader interchange formats.

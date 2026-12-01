"""Optional Tkinter interface backed by shared application services."""

import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk


class MusicPlaylistGUI:
    """Desktop view of the same manager and authentication services."""

    def __init__(self, manager, files, auth):
        """Store shared services without creating a second business model."""
        self.manager, self.files, self.auth = manager, files, auth
        self.root = None
        self.tree = None

    def run(self):
        """Open login if needed, then run the desktop dashboard."""
        if not self.auth.authenticated and not self._login():
            return
        self.root = tk.Tk()
        self.root.title("Music Playlist Sorter")
        self.root.geometry("900x560")
        self._build()
        self.refresh()
        self.root.mainloop()

    def _login(self):
        """Show a small masked-password login dialog."""
        dialog = tk.Tk()
        dialog.title("Music Playlist Sorter Login")
        dialog.geometry("340x180")
        user = tk.StringVar()
        password = tk.StringVar()
        ttk.Label(dialog, text="Username").pack(pady=(15, 2))
        ttk.Entry(dialog, textvariable=user).pack()
        ttk.Label(dialog, text="Password").pack(pady=(8, 2))
        ttk.Entry(dialog, textvariable=password, show="*").pack()
        result = {"ok": False}

        def submit():
            ok, message = self.auth.login(user.get(), password.get())
            if ok:
                result["ok"] = True
                dialog.destroy()
            else:
                messagebox.showerror("Login", message, parent=dialog)

        ttk.Button(dialog, text="Log in", command=submit).pack(pady=12)
        dialog.mainloop()
        return result["ok"]

    def _build(self):
        """Create the main table and operation buttons."""
        frame = ttk.Frame(self.root, padding=12)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Music Playlist Sorter", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        self.tree = ttk.Treeview(frame, columns=("playlist", "song", "singer", "genre"),
                                 show="headings", selectmode="browse")
        for col, width in (("playlist", 180), ("song", 260), ("singer", 220), ("genre", 120)):
            self.tree.heading(col, text=col.title())
            self.tree.column(col, width=width)
        self.tree.pack(fill="both", expand=True, pady=12)
        actions = [
            ("Add Song", self.add_song), ("Edit Song", self.edit_song),
            ("Rename Playlist", self.rename_playlist), ("Delete Playlist", self.delete_playlist),
            ("Delete Song", self.delete_song), ("Duplicates", self.duplicates),
            ("Sort Playlists", self.sort_playlists), ("Sort Songs", self.sort_songs),
            ("Shuffle", self.shuffle), ("Import", self.import_file),
            ("Export", self.export_file), ("Refresh", self.refresh),
            ("Logout", self.logout),
        ]
        bar = ttk.Frame(frame)
        bar.pack(fill="x")
        for label, command in actions:
            ttk.Button(bar, text=label, command=command).pack(side="left", padx=2, pady=2)

    def refresh(self):
        """Replace table rows from the shared playlist manager."""
        if not self.tree:
            return
        self.tree.delete(*self.tree.get_children())
        for playlist in self.manager.playlists:
            if not playlist.songs:
                self.tree.insert("", "end", values=(playlist.name, "(empty)", "", ""))
            for index, song in enumerate(playlist.songs):
                self.tree.insert("", "end", iid=f"{id(playlist)}-{index}",
                                 values=(playlist.name, song.name, song.singer, song.genre))

    def _selection(self):
        """Return selected row values or raise a friendly selection error."""
        selected = self.tree.selection()
        if not selected:
            raise ValueError("Select a song row first.")
        return self.tree.item(selected[0], "values")

    def add_song(self):
        """Create a song from dialog input and refresh the view."""
        name = simpledialog.askstring("Add Song", "Playlist name:", parent=self.root)
        if name is None:
            return
        song = simpledialog.askstring("Add Song", "Song name:", parent=self.root)
        singer = simpledialog.askstring("Add Song", "Singer:", parent=self.root)
        genre = simpledialog.askstring("Add Song", "Genre:", parent=self.root)
        try:
            self.manager.add_song(name, song, singer, genre)
            self.refresh()
        except (ValueError, TypeError) as exc:
            messagebox.showerror("Add Song", str(exc), parent=self.root)

    def edit_song(self):
        """Edit selected song fields; blank dialog values preserve existing."""
        try:
            playlist, name, singer, genre = self._selection()
            index = next(i for i, s in enumerate(self.manager.get_playlist(playlist).songs)
                         if (s.name, s.singer, s.genre) == (name, singer, genre))
            values = [simpledialog.askstring("Edit Song", f"New {label} (blank keeps current):",
                                             parent=self.root) for label in ("name", "singer", "genre")]
            self.manager.edit_song(playlist, index, *values)
            self.refresh()
        except (ValueError, StopIteration) as exc:
            messagebox.showerror("Edit Song", str(exc), parent=self.root)

    def rename_playlist(self):
        """Rename the selected playlist."""
        try:
            playlist, *_ = self._selection()
            new = simpledialog.askstring("Rename Playlist", "New playlist name:", parent=self.root)
            if new:
                self.manager.rename_playlist(playlist, new)
                self.refresh()
        except ValueError as exc:
            messagebox.showerror("Rename Playlist", str(exc), parent=self.root)

    def delete_playlist(self):
        """Delete selected playlist after confirmation."""
        try:
            playlist, *_ = self._selection()
            if messagebox.askyesno("Delete Playlist", f"Delete {playlist} and all its songs?", parent=self.root):
                self.manager.remove_playlist(playlist)
                self.refresh()
        except ValueError as exc:
            messagebox.showerror("Delete Playlist", str(exc), parent=self.root)

    def delete_song(self):
        """Delete selected track after confirmation."""
        try:
            playlist, name, singer, genre = self._selection()
            target = next((i, s) for i, s in enumerate(self.manager.get_playlist(playlist).songs)
                          if (s.name, s.singer, s.genre) == (name, singer, genre))
            if messagebox.askyesno("Delete Song", f"Remove {name}?", parent=self.root):
                self.manager.remove_song(playlist, target[0])
                self.refresh()
        except (ValueError, StopIteration) as exc:
            messagebox.showerror("Delete Song", str(exc), parent=self.root)

    def duplicates(self):
        """Display every duplicate occurrence and its playlist."""
        groups = self.manager.duplicates()
        message = "\n".join(f"{g['song'].name} — {g['song'].singer}: " +
                            ", ".join(x["playlist"] for x in g["occurrences"]) for g in groups)
        messagebox.showinfo("Duplicate Songs", message or "No duplicates found.", parent=self.root)

    def sort_playlists(self):
        """Sort playlists by name and refresh."""
        self.manager.sort_playlists()
        self.refresh()

    def sort_songs(self):
        """Sort all playlist songs and refresh."""
        self.manager.sort_songs()
        self.refresh()

    def shuffle(self):
        """Shuffle selected playlist songs."""
        try:
            playlist, *_ = self._selection()
            self.manager.shuffle_songs(playlist)
            self.refresh()
        except ValueError as exc:
            messagebox.showerror("Shuffle", str(exc), parent=self.root)

    def import_file(self):
        """Import playlists using the shared file service."""
        path = filedialog.askopenfilename(filetypes=[("Playlist files", "*.json *.txt")], parent=self.root)
        if path:
            try:
                count = self.manager.import_playlists(self.files.import_file(path))
                self.refresh()
                messagebox.showinfo("Import", f"Imported {count} new playlist(s).", parent=self.root)
            except (ValueError, OSError) as exc:
                messagebox.showerror("Import", str(exc), parent=self.root)

    def export_file(self):
        """Export all playlists to a user-selected TXT destination."""
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")],
                                            parent=self.root)
        if path:
            try:
                self.files.export_txt(self.manager.playlists, path)
                messagebox.showinfo("Export", f"Saved to {path}", parent=self.root)
            except OSError as exc:
                messagebox.showerror("Export", str(exc), parent=self.root)

    def logout(self):
        """Close the dashboard and end the shared authenticated session."""
        self.auth.logout()
        self.root.destroy()

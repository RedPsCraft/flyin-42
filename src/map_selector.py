"""Interactive map selector for the Fly-in project.

Provides a Tkinter-based menu that lets the user browse the ``maps``
directory (and any of its sub-directories) and pick a map file to
launch the simulation on.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from pathlib import Path
from typing import Optional


class MapSelector:
    """A Tkinter window allowing the user to pick a map file.

    The selector walks a root directory recursively and displays every
    ``.txt`` file found inside a scrollable tree view, preserving the
    sub-directory structure (e.g. ``easy/``, ``medium/``, ``custom/``).

    Attributes:
        maps_dir: Root directory containing the map files.
        selected_path: Path of the map chosen by the user, or ``None``
            if the window was closed without a selection.
    """

    def __init__(self, maps_dir: str = "maps") -> None:
        """Initialise the selector window.

        Args:
            maps_dir: Path to the directory containing the maps.
        """
        self.maps_dir = Path(maps_dir)
        self.selected_path: Optional[str] = None
        self._leaf_paths: dict[str, str] = {}

        self.root = tk.Tk()
        self.root.title("🛸 Fly-in — Sélection de carte")
        self.root.configure(bg="#1a1c24")
        self.root.geometry("560x620")
        self.root.minsize(420, 400)

        self._build_ui()
        self._populate_tree()

    def _build_ui(self) -> None:
        """Build the static widgets of the selector window."""
        title = tk.Label(
            self.root,
            text="Choisis une carte",
            bg="#1a1c24",
            fg="#ffffff",
            font=("Consolas", 16, "bold"),
        )
        title.pack(pady=(20, 5))

        subtitle = tk.Label(
            self.root,
            text=f"Dossier scanné : {self.maps_dir}",
            bg="#1a1c24",
            fg="#8a99ad",
            font=("Consolas", 9),
        )
        subtitle.pack(pady=(0, 15))

        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Maps.Treeview",
            background="#111319",
            fieldbackground="#111319",
            foreground="#ffffff",
            rowheight=26,
            borderwidth=0,
        )
        style.map("Maps.Treeview", background=[("selected", "#2575fc")])

        tree_frame = tk.Frame(self.root, bg="#1a1c24")
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=20)

        scrollbar = ttk.Scrollbar(tree_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree = ttk.Treeview(
            tree_frame,
            style="Maps.Treeview",
            show="tree",
            yscrollcommand=scrollbar.set,
        )
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.tree.yview)

        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.root.bind("<Return>", lambda _e: self._confirm_selection())

        button_frame = tk.Frame(self.root, bg="#1a1c24")
        button_frame.pack(fill=tk.X, padx=20, pady=15)

        hint_label = tk.Label(
            button_frame,
            text="Double-clique une carte, ou sélectionne puis CHARGER",
            bg="#1a1c24",
            fg="#8a99ad",
            font=("Consolas", 8),
        )
        hint_label.pack(side=tk.LEFT)

        self.load_button = tk.Button(
            button_frame,
            text="▶ CHARGER",
            bg="#2c3e50",
            fg="white",
            font=("Consolas", 10, "bold"),
            bd=0,
            width=14,
            cursor="hand2",
            state=tk.DISABLED,
            command=self._confirm_selection,
        )
        self.load_button.pack(side=tk.RIGHT)

    def _populate_tree(self) -> None:
        """Recursively scan ``maps_dir`` and fill the tree view.

        Sub-directories become expandable nodes; every ``.txt`` file
        found becomes a selectable leaf carrying its full path.
        """
        if not self.maps_dir.is_dir():
            self.tree.insert(
                "", "end", text=f"⚠ Dossier introuvable : {self.maps_dir}"
            )
            return

        self._insert_directory("", self.maps_dir)

        if not self._leaf_paths:
            self.tree.insert("", "end", text="⚠ Aucune carte (.txt) trouvée")

    def _insert_directory(self, parent_id: str, directory: Path) -> None:
        """Insert one directory level into the tree, recursively.

        Args:
            parent_id: Tree item id of the parent node (``""`` for root).
            directory: Directory to scan for sub-folders and map files.
        """
        try:
            entries = sorted(
                directory.iterdir(), key=lambda p: (p.is_file(), p.name.lower())
            )
        except OSError:
            return

        for entry in entries:
            if entry.is_dir():
                node_id = self.tree.insert(
                    parent_id, "end", text=f"📁 {entry.name}", open=True
                )
                self._insert_directory(node_id, entry)
            elif entry.suffix == ".txt":
                leaf_id = self.tree.insert(parent_id, "end", text=f"📄 {entry.name}")
                self._leaf_paths[leaf_id] = str(entry)

    def _on_select(self, _event: object) -> None:
        """Enable the load button only when a map file (leaf) is selected."""
        item = self.tree.focus()
        if item in self._leaf_paths:
            self.load_button.config(state=tk.NORMAL, bg="#2ecc71")
        else:
            self.load_button.config(state=tk.DISABLED, bg="#2c3e50")

    def _on_double_click(self, _event: object) -> None:
        """Immediately confirm the selection on double-click of a leaf."""
        item = self.tree.focus()
        if item in self._leaf_paths:
            self.selected_path = self._leaf_paths[item]
            self.root.destroy()

    def _confirm_selection(self) -> None:
        """Confirm the currently selected map and close the window."""
        item = self.tree.focus()
        if item in self._leaf_paths:
            self.selected_path = self._leaf_paths[item]
            self.root.destroy()

    def run(self) -> Optional[str]:
        """Show the selector window and block until a choice is made.

        Returns:
            The path of the chosen map file, or ``None`` if the window
            was closed without selecting a map.
        """
        self.root.mainloop()
        return self.selected_path
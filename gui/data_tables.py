"""
LabGuard – Data Table Widget
==============================
A custom scrollable table widget for displaying tabular data such as
logged-in users and top processes.

Uses only plain tk widgets to avoid CTkFrame ↔ Canvas conflicts.
"""

import tkinter as tk
from tkinter import ttk

from .themes import get_theme


class DataTable(tk.Frame):
    """
    Scrollable data table with alternating row colours.
    """

    def __init__(
        self,
        parent,
        title: str = 'Data',
        columns: list = None,
        icon: str = '📋',
        theme: dict = None,
        max_rows: int = 10,
        **kwargs,
    ):
        self._theme = theme or get_theme('dark')
        t = self._theme

        super().__init__(
            parent,
            bg=t['card_bg'],
            highlightbackground=t['border'],
            highlightthickness=1,
        )

        self._columns = columns or []
        self._title = title
        self._icon = icon
        self._max_rows = max_rows

        self._build()

    # ------------------------------------------------------------------
    # Build
    # ------------------------------------------------------------------

    def _build(self) -> None:
        t = self._theme

        # Title bar
        header = tk.Frame(self, bg=t['card_bg'])
        header.pack(fill='x', padx=14, pady=(12, 6))

        tk.Label(
            header,
            text=f'{self._icon}  {self._title}',
            fg=t['text'],
            bg=t['card_bg'],
            font=('Segoe UI', 12, 'bold'),
            anchor='w',
        ).pack(side='left')

        self._count_label = tk.Label(
            header, text='(0)',
            fg=t['text_secondary'], bg=t['card_bg'],
            font=('Segoe UI', 10),
        )
        self._count_label.pack(side='right')

        # Configure Treeview style
        style = ttk.Style()
        style_name = f'LabGuard_{id(self)}.Treeview'
        style.configure(
            style_name,
            background=t['table_row_even'],
            foreground=t['text'],
            fieldbackground=t['table_row_even'],
            borderwidth=0,
            font=('Consolas', 10),
            rowheight=28,
        )
        style.configure(
            f'{style_name}.Heading',
            background=t['table_header_bg'],
            foreground=t['text_secondary'],
            font=('Segoe UI', 10, 'bold'),
            borderwidth=0,
        )
        style.map(
            style_name,
            background=[('selected', t['accent'])],
            foreground=[('selected', '#ffffff')],
        )

        # Treeview
        tree_frame = tk.Frame(self, bg=t['card_bg'])
        tree_frame.pack(fill='both', expand=True, padx=10, pady=(0, 10))

        self._tree = ttk.Treeview(
            tree_frame,
            columns=self._columns,
            show='headings',
            style=style_name,
            height=min(self._max_rows, 5),
        )

        for col in self._columns:
            self._tree.heading(col, text=col, anchor='w')
            self._tree.column(col, anchor='w', minwidth=60, stretch=True)

        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=self._tree.yview)
        self._tree.configure(yscrollcommand=scrollbar.set)

        self._tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def update_data(self, rows: list) -> None:
        for item in self._tree.get_children():
            self._tree.delete(item)

        t = self._theme
        for i, row in enumerate(rows):
            tag = 'even' if i % 2 == 0 else 'odd'
            self._tree.insert('', 'end', values=row, tags=(tag,))

        self._tree.tag_configure('even', background=t['table_row_even'])
        self._tree.tag_configure('odd', background=t['table_row_odd'])

        self._count_label.configure(text=f'({len(rows)})')

    def clear(self) -> None:
        for item in self._tree.get_children():
            self._tree.delete(item)
        self._count_label.configure(text='(0)')

    def set_column_widths(self, widths: dict) -> None:
        for col, w in widths.items():
            if col in self._columns:
                self._tree.column(col, width=w, minwidth=w)

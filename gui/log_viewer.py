"""
LabGuard – Log Viewer Window
===============================
A pop-out window for browsing, searching, and filtering the
LabGuard activity log.  Supports level filtering, keyword search,
and log export.
"""

import tkinter as tk
from tkinter import ttk, filedialog

try:
    import customtkinter as ctk
    _HAS_CTK = True
except ImportError:
    _HAS_CTK = False

from .themes import get_theme


class LogViewer(tk.Toplevel):
    """
    Activity log viewer with search and filter capabilities.

    Parameters
    ----------
    parent : widget
        Parent (main) window.
    logger : ActivityLogger
        The LabGuard activity logger instance.
    theme : dict
        Theme colour palette.
    """

    def __init__(self, parent, logger, theme: dict = None, **kwargs):
        super().__init__(parent, **kwargs)
        self._theme = theme or get_theme('dark')
        self._logger = logger

        self.title('📜 LabGuard – Activity Log Viewer')
        self.configure(bg=self._theme['bg'])
        self.geometry('820x540')
        self.minsize(600, 400)

        self._build()
        self.refresh()

        self.transient(parent)
        self.attributes('-topmost', False)

    # ------------------------------------------------------------------
    # Build UI
    # ------------------------------------------------------------------

    def _build(self) -> None:
        t = self._theme

        # ---- Toolbar ----
        toolbar = tk.Frame(self, bg=t['card_bg'], pady=8, padx=12)
        toolbar.pack(fill='x')

        # Search entry
        tk.Label(toolbar, text='🔍', bg=t['card_bg'],
                 font=('Segoe UI', 12)).pack(side='left')
        self._search_var = tk.StringVar()
        self._search_entry = tk.Entry(
            toolbar, textvariable=self._search_var,
            bg=t['input_bg'], fg=t['text'],
            insertbackground=t['text'],
            font=('Consolas', 11), width=25,
            relief='flat', highlightthickness=1,
            highlightcolor=t['accent'],
            highlightbackground=t['border'],
        )
        self._search_entry.pack(side='left', padx=(6, 12))
        self._search_entry.bind('<Return>', lambda e: self.refresh())

        # Level filter
        tk.Label(toolbar, text='Level:', fg=t['text_secondary'],
                 bg=t['card_bg'], font=('Segoe UI', 10)).pack(side='left')
        self._level_var = tk.StringVar(value='ALL')
        level_combo = ttk.Combobox(
            toolbar, textvariable=self._level_var,
            values=['ALL', 'INFO', 'WARNING', 'ERROR'],
            state='readonly', width=10,
            font=('Segoe UI', 10),
        )
        level_combo.pack(side='left', padx=(4, 12))
        level_combo.bind('<<ComboboxSelected>>', lambda e: self.refresh())

        # Buttons
        btn_style = dict(
            bg=t['button_bg'], fg=t['button_text'],
            font=('Segoe UI', 9, 'bold'), relief='flat',
            cursor='hand2', padx=10, pady=4,
            activebackground=t['button_bg_hover'],
        )

        tk.Button(toolbar, text='🔄 Refresh', command=self.refresh,
                  **btn_style).pack(side='left', padx=2)
        tk.Button(toolbar, text='💾 Export', command=self._export,
                  **btn_style).pack(side='left', padx=2)
        tk.Button(toolbar, text='🗑️ Clear Filter', command=self._clear_filter,
                  **btn_style).pack(side='left', padx=2)

        # ---- Log count ----
        self._count_label = tk.Label(
            toolbar, text='0 entries',
            fg=t['text_secondary'], bg=t['card_bg'],
            font=('Segoe UI', 9),
        )
        self._count_label.pack(side='right')

        # ---- Log table ----
        table_frame = tk.Frame(self, bg=t['bg'])
        table_frame.pack(fill='both', expand=True, padx=8, pady=(0, 8))

        style = ttk.Style()
        sn = f'LogViewer_{id(self)}.Treeview'
        style.configure(sn, background=t['table_row_even'],
                        foreground=t['text'],
                        fieldbackground=t['table_row_even'],
                        borderwidth=0, font=('Consolas', 10), rowheight=26)
        style.configure(f'{sn}.Heading', background=t['table_header_bg'],
                        foreground=t['text_secondary'],
                        font=('Segoe UI', 10, 'bold'), borderwidth=0)

        cols = ('Timestamp', 'Level', 'Message')
        self._tree = ttk.Treeview(table_frame, columns=cols,
                                  show='headings', style=sn, height=18)
        self._tree.heading('Timestamp', text='Timestamp', anchor='w')
        self._tree.heading('Level', text='Level', anchor='center')
        self._tree.heading('Message', text='Message', anchor='w')
        self._tree.column('Timestamp', width=170, minwidth=150, stretch=False)
        self._tree.column('Level', width=80, minwidth=70, stretch=False, anchor='center')
        self._tree.column('Message', width=500, minwidth=200, stretch=True)

        scrollbar = ttk.Scrollbar(table_frame, orient='vertical',
                                  command=self._tree.yview)
        self._tree.configure(yscrollcommand=scrollbar.set)

        self._tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def refresh(self) -> None:
        """Reload log entries with current filters applied."""
        keyword = self._search_var.get().strip()
        level = self._level_var.get()
        if level == 'ALL':
            level = ''

        entries = self._logger.search_logs(keyword=keyword, level=level)

        # Reverse to show newest first
        entries = list(reversed(entries))

        # Clear tree
        for item in self._tree.get_children():
            self._tree.delete(item)

        t = self._theme
        for i, entry in enumerate(entries):
            lvl = entry.get('level', 'INFO')
            tag = lvl.lower()
            self._tree.insert(
                '', 'end',
                values=(entry['timestamp'], lvl, entry['message']),
                tags=(tag,),
            )

        # Colour-code by level
        self._tree.tag_configure('info', foreground=t['text'])
        self._tree.tag_configure('warning', foreground=t['warning'])
        self._tree.tag_configure('error', foreground=t['danger'])

        self._count_label.configure(text=f'{len(entries)} entries')

    def _clear_filter(self) -> None:
        """Reset search and level filter."""
        self._search_var.set('')
        self._level_var.set('ALL')
        self.refresh()

    def _export(self) -> None:
        """Export currently displayed log entries to a text file."""
        filepath = filedialog.asksaveasfilename(
            parent=self,
            title='Export Logs',
            defaultextension='.txt',
            filetypes=[('Text Files', '*.txt'), ('All Files', '*.*')],
        )
        if not filepath:
            return

        rows = []
        for item in self._tree.get_children():
            vals = self._tree.item(item, 'values')
            rows.append(f'[{vals[0]}] [{vals[1]:7s}] {vals[2]}')

        with open(filepath, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(rows))

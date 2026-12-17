"""
LabGuard – Settings Dialog
============================
A preferences window for editing LabGuard configuration:
thresholds, network settings, UI preferences, and refresh interval.
"""

import tkinter as tk

try:
    import customtkinter as ctk
    _HAS_CTK = True
except ImportError:
    _HAS_CTK = False

from .themes import get_theme


class SettingsDialog(tk.Toplevel):
    """
    Settings / Preferences window.

    Parameters
    ----------
    parent : widget
        Parent window.
    config : ConfigManager
        LabGuard configuration manager.
    on_save : callable
        Callback invoked after the user saves settings.
    theme : dict
        Theme colour palette.
    """

    def __init__(self, parent, config, on_save=None, theme=None, **kwargs):
        super().__init__(parent, **kwargs)
        self._theme = theme or get_theme('dark')
        self._config = config
        self._on_save = on_save

        self.title('⚙️ LabGuard – Settings')
        self.configure(bg=self._theme['bg'])
        self.geometry('500x580')
        self.resizable(False, False)

        self._vars = {}
        self._build()

        self.transient(parent)
        self.grab_set()

    # ------------------------------------------------------------------
    # Build UI
    # ------------------------------------------------------------------

    def _build(self) -> None:
        t = self._theme
        canvas = tk.Canvas(self, bg=t['bg'], highlightthickness=0)
        scrollbar = tk.Scrollbar(self, orient='vertical', command=canvas.yview)
        content = tk.Frame(canvas, bg=t['bg'])

        content.bind('<Configure>', lambda e: canvas.configure(
            scrollregion=canvas.bbox('all')))
        canvas.create_window((0, 0), window=content, anchor='nw')
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        # ---- Sections ----
        self._section(content, '⚡ Thresholds (Alerts)', [
            ('RAM Warning %', 'THRESHOLDS', 'ram_warning'),
            ('RAM Critical %', 'THRESHOLDS', 'ram_critical'),
            ('Disk Warning %', 'THRESHOLDS', 'disk_warning'),
            ('Disk Critical %', 'THRESHOLDS', 'disk_critical'),
            ('CPU Warning %', 'THRESHOLDS', 'cpu_warning'),
            ('CPU Critical %', 'THRESHOLDS', 'cpu_critical'),
        ])

        self._section(content, '🌐 Network', [
            ('Router IP (or "auto")', 'NETWORK', 'router_ip'),
            ('Ping Count', 'NETWORK', 'ping_count'),
            ('Ping Timeout (s)', 'NETWORK', 'ping_timeout'),
        ])

        self._section(content, '🔧 Apache', [
            ('Service Name (or "auto")', 'APACHE', 'service_name'),
            ('Lab Website URL', 'APACHE', 'lab_website_url'),
            ('HTTP Timeout (s)', 'APACHE', 'http_timeout'),
        ])

        self._section(content, '🖥️ System', [
            ('Refresh Interval (s)', 'SYSTEM', 'refresh_interval'),
            ('Top Processes Count', 'UI', 'top_processes'),
        ])

        # ---- Buttons ----
        btn_frame = tk.Frame(content, bg=t['bg'])
        btn_frame.pack(fill='x', padx=20, pady=16)

        tk.Button(
            btn_frame, text='💾  Save Settings',
            bg=t['button_primary_bg'], fg='#ffffff',
            font=('Segoe UI', 11, 'bold'),
            relief='flat', cursor='hand2', padx=20, pady=6,
            activebackground=t['button_primary_hover'],
            command=self._save,
        ).pack(side='right', padx=4)

        tk.Button(
            btn_frame, text='Cancel',
            bg=t['button_bg'], fg=t['button_text'],
            font=('Segoe UI', 11), relief='flat',
            cursor='hand2', padx=16, pady=6,
            command=self.destroy,
        ).pack(side='right', padx=4)

    def _section(self, parent, title: str, fields: list) -> None:
        """Build a labelled section with entry fields."""
        t = self._theme

        frame = tk.LabelFrame(
            parent, text=f'  {title}  ',
            fg=t['accent'], bg=t['card_bg'],
            font=('Segoe UI', 11, 'bold'),
            padx=16, pady=12,
            highlightbackground=t['border'],
            highlightthickness=1,
        )
        frame.pack(fill='x', padx=20, pady=(12, 0))

        for label_text, section, key in fields:
            row = tk.Frame(frame, bg=t['card_bg'])
            row.pack(fill='x', pady=3)

            tk.Label(
                row, text=label_text,
                fg=t['text_secondary'], bg=t['card_bg'],
                font=('Segoe UI', 10), width=24, anchor='w',
            ).pack(side='left')

            var = tk.StringVar(value=self._config.get(section, key))
            self._vars[(section, key)] = var

            entry = tk.Entry(
                row, textvariable=var,
                bg=t['input_bg'], fg=t['text'],
                insertbackground=t['text'],
                font=('Consolas', 11), width=18,
                relief='flat',
                highlightthickness=1,
                highlightcolor=t['accent'],
                highlightbackground=t['border'],
            )
            entry.pack(side='right', padx=(4, 0))

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _save(self) -> None:
        """Write all fields back to config and invoke the callback."""
        for (section, key), var in self._vars.items():
            self._config.set(section, key, var.get())
        self._config.save()

        if self._on_save:
            self._on_save()

        self.destroy()

"""
LabGuard – Alert Popup
========================
Reusable alert / notification popup dialogs and in-app toast
notifications for the LabGuard dashboard.
"""

import tkinter as tk

try:
    import customtkinter as ctk
    _HAS_CTK = True
except ImportError:
    _HAS_CTK = False

from .themes import get_theme


class AlertPopup:
    """Static factory for alert dialogs and toast notifications."""

    @staticmethod
    def show_warning(parent, title: str, message: str, theme: dict = None) -> None:
        """Display a warning popup dialog."""
        AlertPopup._show(parent, title, message, 'warning', theme)

    @staticmethod
    def show_error(parent, title: str, message: str, theme: dict = None) -> None:
        """Display an error popup dialog."""
        AlertPopup._show(parent, title, message, 'critical', theme)

    @staticmethod
    def show_success(parent, title: str, message: str, theme: dict = None) -> None:
        """Display a success popup dialog."""
        AlertPopup._show(parent, title, message, 'success', theme)

    @staticmethod
    def show_info(parent, title: str, message: str, theme: dict = None) -> None:
        """Display an informational popup dialog."""
        AlertPopup._show(parent, title, message, 'info', theme)

    # ------------------------------------------------------------------
    # Toast notification (auto-dismiss)
    # ------------------------------------------------------------------

    @staticmethod
    def toast(parent, message: str, level: str = 'info',
              duration: int = 3000, theme: dict = None) -> None:
        """
        Show a brief toast notification that auto-dismisses.

        Parameters
        ----------
        parent : widget
            Root or main window.
        message : str
            Text to display.
        level : str
            ``'info'``, ``'success'``, ``'warning'``, ``'critical'``.
        duration : int
            Milliseconds before the toast fades out.
        """
        t = theme or get_theme('dark')
        colors = {
            'info': (t['accent'], t['text']),
            'success': (t['success'], '#ffffff'),
            'warning': (t['warning'], '#ffffff'),
            'critical': (t['danger'], '#ffffff'),
        }
        bg, fg = colors.get(level, colors['info'])

        icons = {
            'info': 'ℹ️',
            'success': '✅',
            'warning': '⚠️',
            'critical': '🔴',
        }
        icon = icons.get(level, 'ℹ️')

        toast_win = tk.Toplevel(parent)
        toast_win.overrideredirect(True)
        toast_win.attributes('-topmost', True)

        frame = tk.Frame(toast_win, bg=bg, padx=16, pady=10)
        frame.pack(fill='both')

        tk.Label(
            frame, text=f'{icon}  {message}',
            fg=fg, bg=bg,
            font=('Segoe UI', 11, 'bold'),
        ).pack()

        # Position at top-right of parent
        parent.update_idletasks()
        px = parent.winfo_rootx() + parent.winfo_width() - 400
        py = parent.winfo_rooty() + 10
        toast_win.geometry(f'+{max(px, 0)}+{max(py, 0)}')

        toast_win.after(duration, toast_win.destroy)

    # ------------------------------------------------------------------
    # Private dialog builder
    # ------------------------------------------------------------------

    @staticmethod
    def _show(parent, title: str, message: str,
              level: str, theme: dict = None) -> None:
        t = theme or get_theme('dark')

        colors = {
            'info': t['accent'],
            'success': t['success'],
            'warning': t['warning'],
            'critical': t['danger'],
        }
        accent = colors.get(level, t['accent'])

        icons = {
            'info': 'ℹ️',
            'success': '✅',
            'warning': '⚠️',
            'critical': '❌',
        }
        icon = icons.get(level, 'ℹ️')

        dialog = tk.Toplevel(parent)
        dialog.title(title)
        dialog.configure(bg=t['bg'])
        dialog.geometry('420x200')
        dialog.resizable(False, False)
        dialog.attributes('-topmost', True)

        # Try to center on parent
        dialog.update_idletasks()
        px = parent.winfo_rootx() + (parent.winfo_width() - 420) // 2
        py = parent.winfo_rooty() + (parent.winfo_height() - 200) // 2
        dialog.geometry(f'+{max(px, 0)}+{max(py, 0)}')

        # Accent bar at top
        tk.Frame(dialog, bg=accent, height=4).pack(fill='x')

        # Content
        content = tk.Frame(dialog, bg=t['bg'], padx=24, pady=16)
        content.pack(fill='both', expand=True)

        # Icon + Title
        tk.Label(
            content,
            text=f'{icon}  {title}',
            fg=accent, bg=t['bg'],
            font=('Segoe UI', 14, 'bold'),
            anchor='w',
        ).pack(fill='x', pady=(0, 10))

        # Message
        tk.Label(
            content,
            text=message,
            fg=t['text'], bg=t['bg'],
            font=('Segoe UI', 11),
            anchor='w', justify='left',
            wraplength=370,
        ).pack(fill='x')

        # OK button
        ok_btn = tk.Button(
            content,
            text='  OK  ',
            bg=accent, fg='#ffffff',
            font=('Segoe UI', 10, 'bold'),
            relief='flat', cursor='hand2',
            command=dialog.destroy,
            activebackground=accent,
            activeforeground='#ffffff',
        )
        ok_btn.pack(side='right', pady=(12, 0))

        dialog.transient(parent)
        dialog.grab_set()
        dialog.focus_force()

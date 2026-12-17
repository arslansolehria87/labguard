"""
LabGuard – Metric Card Widget
================================
A composite card widget that combines a CircularGauge, a SparkLine,
a title, and a subtitle into a single reusable component.

Each metric on the dashboard (CPU, RAM, Disk, Health Score) is
rendered as a MetricCard.

Uses only plain tk.Frame to avoid CustomTkinter ↔ Canvas conflicts.
"""

import tkinter as tk

from .circular_gauge import CircularGauge
from .sparkline import SparkLine
from .themes import get_theme, level_color


class MetricCard(tk.Frame):
    """
    A dashboard metric card with a gauge, sparkline, and labels.
    """

    def __init__(
        self,
        parent,
        title: str = 'Metric',
        icon: str = '📊',
        theme: dict = None,
        show_sparkline: bool = True,
        gauge_size: int = 130,
        **kwargs,
    ):
        self._theme = theme or get_theme('dark')
        t = self._theme

        super().__init__(
            parent,
            bg=t['card_bg'],
            highlightbackground=t['border'],
            highlightthickness=1,
            padx=4, pady=4,
        )

        self._title = title
        self._icon = icon
        self._show_spark = show_sparkline
        self._level = 'normal'

        self._build(gauge_size)

    # ------------------------------------------------------------------
    # Build
    # ------------------------------------------------------------------

    def _build(self, gauge_size: int) -> None:
        t = self._theme

        # Header row: icon + title
        header = tk.Frame(self, bg=t['card_bg'])
        header.pack(fill='x', padx=14, pady=(12, 2))

        tk.Label(
            header, text=f'{self._icon} {self._title}',
            fg=t['text_secondary'], bg=t['card_bg'],
            font=('Segoe UI', 11, 'bold'),
            anchor='w',
        ).pack(side='left')

        # Level badge
        self._badge = tk.Label(
            header, text='● NORMAL', fg=t['success'], bg=t['card_bg'],
            font=('Segoe UI', 8, 'bold'),
        )
        self._badge.pack(side='right')

        # Gauge
        self._gauge = CircularGauge(
            self,
            size=gauge_size,
            track_color=t['gauge_track'],
            text_color=t['gauge_text'],
            label='',
            bg=t['card_bg'],
        )
        self._gauge.pack(pady=(4, 2))

        # Subtitle
        self._subtitle = tk.Label(
            self, text='—',
            fg=t['text_secondary'], bg=t['card_bg'],
            font=('Segoe UI', 10),
        )
        self._subtitle.pack(pady=(0, 2))

        # Sparkline
        if self._show_spark:
            self._sparkline = SparkLine(
                self,
                width=180,
                height=32,
                line_color=t['success'],
                fill_color=t['success'],
                track_color=t['border_light'],
                bg=t['card_bg'],
            )
            self._sparkline.pack(padx=14, pady=(0, 10))
        else:
            self._sparkline = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def update_value(
        self,
        value: float,
        max_value: float = 100,
        unit: str = '%',
        subtitle: str = '',
        level: str = 'normal',
    ) -> None:
        self._level = level
        t = self._theme
        color = level_color(t, level)

        # Gauge
        self._gauge.set_color(color)
        self._gauge.set_value(value, max_value, unit)

        # Subtitle
        if subtitle:
            self._subtitle.configure(text=subtitle)

        # Badge
        badge_text = {
            'normal': '● NORMAL',
            'warning': '▲ WARNING',
            'critical': '◆ CRITICAL',
        }.get(level, '● NORMAL')
        self._badge.configure(text=badge_text, fg=color)

        # Sparkline
        if self._sparkline:
            self._sparkline.set_line_color(color)
            self._sparkline.add_value(value / max_value * 100 if max_value else 0)

        # Flash card border on critical
        if level == 'critical':
            self.configure(highlightbackground=t['danger'])
        else:
            self.configure(highlightbackground=t['border'])

    @property
    def level(self) -> str:
        return self._level

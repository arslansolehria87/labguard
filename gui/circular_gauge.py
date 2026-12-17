"""
LabGuard – Circular Gauge Widget
==================================
A custom Canvas-based animated circular gauge that displays a percentage
value with a coloured arc.  Used for CPU, RAM, Disk, and Health Score
metric cards on the dashboard.
"""

import math
import tkinter as tk


class CircularGauge(tk.Frame):
    """
    Animated circular progress gauge drawn on a ``tk.Canvas``
    inside a ``tk.Frame`` wrapper (compatible with CTkFrame parents).
    """

    def __init__(
        self,
        parent,
        size: int = 130,
        thickness: int = 12,
        track_color: str = '#21262d',
        fg_color: str = '#3fb950',
        text_color: str = '#e6edf3',
        label: str = '',
        font_family: str = 'Segoe UI',
        **kwargs,
    ):
        bg = kwargs.pop('bg', kwargs.pop('background', '#161b22'))
        super().__init__(parent, bg=bg, highlightthickness=0, bd=0)

        self._size = size
        self._thick = thickness
        self._track_color = track_color
        self._fg_color = fg_color
        self._text_color = text_color
        self._label = label
        self._font = font_family
        self._value = 0.0
        self._target = 0.0
        self._unit = '%'
        self._display_value = 0.0

        self._canvas = tk.Canvas(
            self, width=size, height=size,
            bg=bg, highlightthickness=0, bd=0,
        )
        self._canvas.pack()

        self._draw()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_value(self, value: float, max_value: float = 100, unit: str = '%') -> None:
        pct = min(max(value / max_value * 100, 0), 100)
        self._target = pct
        self._unit = unit
        self._display_value = value
        self._animate()

    def set_color(self, color: str) -> None:
        self._fg_color = color
        self._draw()

    def set_colors_by_level(self, level: str) -> None:
        colors = {
            'normal': '#3fb950',
            'warning': '#d29922',
            'critical': '#f85149',
        }
        self._fg_color = colors.get(level, '#3fb950')
        self._draw()

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def _draw(self) -> None:
        c = self._canvas
        c.delete('all')
        pad = self._thick // 2 + 4
        bbox = (pad, pad, self._size - pad, self._size - pad)
        cx = self._size / 2
        cy = self._size / 2

        # Background track arc
        c.create_arc(
            *bbox, start=90, extent=-360,
            style='arc', outline=self._track_color, width=self._thick,
        )

        # Foreground arc
        if self._value > 0:
            extent = -(self._value / 100) * 360
            c.create_arc(
                *bbox, start=90, extent=extent,
                style='arc', outline=self._fg_color, width=self._thick,
            )

        # Value text
        if self._unit == '%':
            val_text = f'{int(round(self._value))}{self._unit}'
        else:
            val_text = f'{self._display_value}{self._unit}'

        c.create_text(
            cx, cy - 6,
            text=val_text,
            fill=self._fg_color,
            font=(self._font, int(self._size * 0.17), 'bold'),
        )

        if self._label:
            c.create_text(
                cx, cy + self._size * 0.2,
                text=self._label,
                fill=self._text_color,
                font=(self._font, int(self._size * 0.085)),
            )

    # ------------------------------------------------------------------
    # Animation
    # ------------------------------------------------------------------

    def _animate(self, step: float = 2.0) -> None:
        diff = self._target - self._value
        if abs(diff) < 0.5:
            self._value = self._target
            self._draw()
            return

        self._value += diff * 0.15
        self._draw()
        self._canvas.after(16, lambda: self._animate(step))

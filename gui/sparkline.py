"""
LabGuard – Sparkline Widget
=============================
A compact, real-time line chart drawn on a ``tk.Canvas``.
Shows the last N data points as a continuous line — used for
CPU and RAM history on the dashboard.
"""

import tkinter as tk
from collections import deque


class SparkLine(tk.Frame):
    """
    Minimal line chart inside a tk.Frame wrapper.
    """

    def __init__(
        self,
        parent,
        width: int = 200,
        height: int = 40,
        max_points: int = 60,
        line_color: str = '#58a6ff',
        fill_color: str = '#58a6ff',
        track_color: str = '#161b22',
        grid_color: str = '#21262d',
        **kwargs,
    ):
        bg = kwargs.pop('bg', kwargs.pop('background', '#161b22'))
        super().__init__(parent, bg=bg, highlightthickness=0, bd=0)

        self._chart_w = width
        self._chart_h = height
        self._max = max_points
        self._data: deque = deque(maxlen=max_points)
        self._line_color = line_color
        self._fill_color = fill_color
        self._track_color = track_color
        self._grid_color = grid_color

        self._canvas = tk.Canvas(
            self, width=width, height=height,
            bg=track_color, highlightthickness=0, bd=0,
        )
        self._canvas.pack()

        self._draw_empty()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def add_value(self, value: float) -> None:
        self._data.append(min(max(value, 0), 100))
        self._draw()

    def clear(self) -> None:
        self._data.clear()
        self._draw_empty()

    def set_line_color(self, color: str) -> None:
        self._line_color = color
        self._draw()

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def _draw_empty(self) -> None:
        c = self._canvas
        c.delete('all')

        for pct in (0.25, 0.50, 0.75):
            y = self._chart_h * pct
            c.create_line(0, y, self._chart_w, y, fill=self._grid_color, dash=(2, 4))

    def _draw(self) -> None:
        self._draw_empty()
        c = self._canvas

        n = len(self._data)
        if n < 2:
            return

        x_step = self._chart_w / (self._max - 1)
        pad_top = 3
        pad_bot = 3
        usable_h = self._chart_h - pad_top - pad_bot

        points = []
        x_offset = (self._max - n) * x_step
        for i, val in enumerate(self._data):
            x = x_offset + i * x_step
            y = pad_top + usable_h * (1 - val / 100)
            points.append((x, y))

        # Area fill
        if self._fill_color:
            fill_points = list(points)
            fill_points.append((points[-1][0], self._chart_h))
            fill_points.append((points[0][0], self._chart_h))
            flat = [coord for pt in fill_points for coord in pt]
            c.create_polygon(
                *flat,
                fill=self._fill_color,
                outline='',
                stipple='gray25',
            )

        # Main line
        flat_line = [coord for pt in points for coord in pt]
        c.create_line(
            *flat_line,
            fill=self._line_color,
            width=2,
            smooth=True,
        )

        # Current value dot
        last_x, last_y = points[-1]
        r = 3
        c.create_oval(
            last_x - r, last_y - r, last_x + r, last_y + r,
            fill=self._line_color, outline='',
        )

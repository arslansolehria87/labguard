"""
LabGuard – Theme Definitions
==============================
Dark and Light colour palettes for the LabGuard dashboard.
Provides a simple ``get_theme()`` function used by every GUI widget.
"""


DARK_THEME = {
    'name': 'dark',

    # Backgrounds
    'bg': '#0d1117',
    'card_bg': '#161b22',
    'card_bg_hover': '#1c2129',
    'sidebar_bg': '#010409',
    'header_bg': '#0d1117',
    'input_bg': '#0d1117',

    # Text
    'text': '#e6edf3',
    'text_secondary': '#8b949e',
    'text_muted': '#484f58',

    # Accent
    'accent': '#58a6ff',
    'accent_hover': '#79c0ff',

    # Status colours
    'success': '#3fb950',
    'success_dim': '#1a4731',
    'warning': '#d29922',
    'warning_dim': '#4b3a12',
    'danger': '#f85149',
    'danger_dim': '#5a1e1e',

    # Borders
    'border': '#30363d',
    'border_light': '#21262d',

    # Gauges
    'gauge_track': '#21262d',
    'gauge_text': '#e6edf3',

    # Scrollbar
    'scrollbar': '#30363d',
    'scrollbar_hover': '#484f58',

    # Table
    'table_header_bg': '#161b22',
    'table_row_even': '#0d1117',
    'table_row_odd': '#161b22',
    'table_row_hover': '#1c2129',

    # Button
    'button_bg': '#21262d',
    'button_bg_hover': '#30363d',
    'button_text': '#e6edf3',
    'button_primary_bg': '#238636',
    'button_primary_hover': '#2ea043',
    'button_danger_bg': '#da3633',
    'button_danger_hover': '#f85149',
}


LIGHT_THEME = {
    'name': 'light',

    # Backgrounds
    'bg': '#ffffff',
    'card_bg': '#f6f8fa',
    'card_bg_hover': '#eef1f5',
    'sidebar_bg': '#f0f3f6',
    'header_bg': '#ffffff',
    'input_bg': '#ffffff',

    # Text
    'text': '#1f2328',
    'text_secondary': '#656d76',
    'text_muted': '#8b949e',

    # Accent
    'accent': '#0969da',
    'accent_hover': '#0550ae',

    # Status colours
    'success': '#1a7f37',
    'success_dim': '#dafbe1',
    'warning': '#9a6700',
    'warning_dim': '#fff8c5',
    'danger': '#cf222e',
    'danger_dim': '#ffebe9',

    # Borders
    'border': '#d0d7de',
    'border_light': '#e1e4e8',

    # Gauges
    'gauge_track': '#e1e4e8',
    'gauge_text': '#1f2328',

    # Scrollbar
    'scrollbar': '#d0d7de',
    'scrollbar_hover': '#afb8c1',

    # Table
    'table_header_bg': '#f6f8fa',
    'table_row_even': '#ffffff',
    'table_row_odd': '#f6f8fa',
    'table_row_hover': '#eef1f5',

    # Button
    'button_bg': '#f3f4f6',
    'button_bg_hover': '#e1e4e8',
    'button_text': '#1f2328',
    'button_primary_bg': '#2da44e',
    'button_primary_hover': '#1a7f37',
    'button_danger_bg': '#cf222e',
    'button_danger_hover': '#a40e26',
}


_THEMES = {
    'dark': DARK_THEME,
    'light': LIGHT_THEME,
}


def get_theme(name: str = 'dark') -> dict:
    """
    Return a theme dict by name.

    Parameters
    ----------
    name : str
        ``'dark'`` or ``'light'``.
    """
    return _THEMES.get(name, DARK_THEME)


def level_color(theme: dict, level: str) -> str:
    """
    Return the colour hex string for the given alert level.

    Parameters
    ----------
    level : str
        ``'normal'``, ``'warning'``, or ``'critical'``.
    """
    if level == 'critical':
        return theme['danger']
    if level == 'warning':
        return theme['warning']
    return theme['success']


def level_bg(theme: dict, level: str) -> str:
    """Return the dimmed background colour for an alert level."""
    if level == 'critical':
        return theme['danger_dim']
    if level == 'warning':
        return theme['warning_dim']
    return theme['success_dim']

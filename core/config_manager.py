"""
LabGuard – Configuration Manager
=================================
Loads, reads, and saves application settings from config.ini.
Creates a default configuration file if one does not exist.
"""

import os
import configparser


class ConfigManager:
    """Manages LabGuard configuration stored in an INI file."""

    # Default values used when creating a fresh config.ini
    DEFAULTS = {
        'SYSTEM': {
            'app_name': 'LabGuard',
            'refresh_interval': '5',
            'auto_refresh': 'true',
        },
        'APACHE': {
            'service_name': 'auto',
            'lab_website_url': 'http://127.0.0.1/',
            'http_timeout': '3',
        },
        'NETWORK': {
            'router_ip': 'auto',
            'ping_count': '3',
            'ping_timeout': '2',
        },
        'THRESHOLDS': {
            'ram_warning': '75',
            'ram_critical': '90',
            'disk_warning': '80',
            'disk_critical': '95',
            'cpu_warning': '85',
            'cpu_critical': '95',
        },
        'LOGGING': {
            'log_dir': 'logs',
            'max_display_logs': '100',
        },
        'REPORTS': {
            'report_dir': 'reports',
            'default_format': 'txt',
        },
        'UI': {
            'theme': 'dark',
            'window_width': '1280',
            'window_height': '800',
            'top_processes': '5',
        },
    }

    def __init__(self, config_path: str = None):
        """
        Initialise the configuration manager.

        Parameters
        ----------
        config_path : str, optional
            Absolute or relative path to the INI file.
            Defaults to ``config.ini`` next to the LabGuard package root.
        """
        if config_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            config_path = os.path.join(base_dir, 'config.ini')

        self._path = config_path
        self._parser = configparser.ConfigParser()

        if os.path.exists(self._path):
            self._parser.read(self._path, encoding='utf-8')
        else:
            self._create_default()

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    def get(self, section: str, key: str, fallback: str = '') -> str:
        """Return a string value from *section/key*."""
        return self._parser.get(section, key, fallback=fallback)

    def getint(self, section: str, key: str, fallback: int = 0) -> int:
        """Return an integer value from *section/key*."""
        return self._parser.getint(section, key, fallback=fallback)

    def getfloat(self, section: str, key: str, fallback: float = 0.0) -> float:
        """Return a float value from *section/key*."""
        return self._parser.getfloat(section, key, fallback=fallback)

    def getboolean(self, section: str, key: str, fallback: bool = False) -> bool:
        """Return a boolean value from *section/key*."""
        return self._parser.getboolean(section, key, fallback=fallback)

    def set(self, section: str, key: str, value) -> None:
        """Set a value; creates the section if it does not exist."""
        if not self._parser.has_section(section):
            self._parser.add_section(section)
        self._parser.set(section, key, str(value))

    def save(self) -> None:
        """Persist current configuration back to the INI file."""
        os.makedirs(os.path.dirname(self._path) or '.', exist_ok=True)
        with open(self._path, 'w', encoding='utf-8') as fh:
            self._parser.write(fh)

    @property
    def path(self) -> str:
        """Return the resolved config file path."""
        return self._path

    # ------------------------------------------------------------------
    # Threshold convenience methods
    # ------------------------------------------------------------------

    def get_threshold(self, metric: str, level: str) -> float:
        """
        Return a threshold value.

        Parameters
        ----------
        metric : str
            One of ``ram``, ``disk``, ``cpu``.
        level : str
            One of ``warning``, ``critical``.
        """
        key = f'{metric}_{level}'
        return self.getfloat('THRESHOLDS', key, fallback=80.0)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _create_default(self) -> None:
        """Write the default configuration file."""
        for section, values in self.DEFAULTS.items():
            self._parser[section] = values
        self.save()

"""
LabGuard – Activity Logger
===========================
Provides timestamped audit-trail logging for every action performed
inside LabGuard.  Entries are written to daily log files and can be
queried, filtered, and exported by the GUI log viewer.
"""

import os
import logging
import datetime
from typing import List, Optional


class ActivityLogger:
    """
    Thread-safe activity logger backed by Python's ``logging`` module.

    Log files are stored as ``labguard_YYYY-MM-DD.log`` inside the
    configured log directory.
    """

    _FMT = '[%(asctime)s] [%(levelname)-7s] %(message)s'
    _DATE_FMT = '%Y-%m-%d %H:%M:%S'

    def __init__(self, log_dir: str = 'logs'):
        """
        Parameters
        ----------
        log_dir : str
            Directory where log files are stored (created if missing).
        """
        # Resolve path relative to LabGuard root
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self._log_dir = os.path.join(base_dir, log_dir)
        os.makedirs(self._log_dir, exist_ok=True)

        today = datetime.date.today().isoformat()
        self._log_file = os.path.join(self._log_dir, f'labguard_{today}.log')

        # Configure a named logger so multiple imports share one instance
        self._logger = logging.getLogger('labguard')
        self._logger.setLevel(logging.DEBUG)

        # Avoid duplicate handlers when re-instantiated
        if not self._logger.handlers:
            # File handler
            fh = logging.FileHandler(self._log_file, encoding='utf-8')
            fh.setLevel(logging.DEBUG)
            fh.setFormatter(logging.Formatter(self._FMT, datefmt=self._DATE_FMT))
            self._logger.addHandler(fh)

            # Console handler (for development / terminal mode)
            ch = logging.StreamHandler()
            ch.setLevel(logging.INFO)
            ch.setFormatter(logging.Formatter(self._FMT, datefmt=self._DATE_FMT))
            self._logger.addHandler(ch)

    # ------------------------------------------------------------------
    # Logging shortcuts
    # ------------------------------------------------------------------

    def info(self, message: str) -> None:
        """Log an INFO-level message."""
        self._logger.info(message)

    def warning(self, message: str) -> None:
        """Log a WARNING-level message."""
        self._logger.warning(message)

    def error(self, message: str) -> None:
        """Log an ERROR-level message."""
        self._logger.error(message)

    def debug(self, message: str) -> None:
        """Log a DEBUG-level message."""
        self._logger.debug(message)

    # ------------------------------------------------------------------
    # Log retrieval
    # ------------------------------------------------------------------

    def get_recent_logs(self, n: int = 50) -> List[dict]:
        """
        Return the last *n* log entries from today's log file.

        Each entry is a dict with keys ``timestamp``, ``level``, ``message``.
        """
        return self._read_log_file(self._log_file, limit=n)

    def get_all_logs(self) -> List[dict]:
        """Return every entry from today's log file."""
        return self._read_log_file(self._log_file)

    def search_logs(
        self,
        keyword: str = '',
        level: str = '',
        date_from: str = '',
        date_to: str = '',
    ) -> List[dict]:
        """
        Search and filter log entries.

        Parameters
        ----------
        keyword : str
            Free-text substring search in the message.
        level : str
            Filter by log level (INFO, WARNING, ERROR).
        date_from, date_to : str
            ISO-format date range (applies to log file names).
        """
        entries: List[dict] = []
        for log_file in self._get_log_files(date_from, date_to):
            entries.extend(self._read_log_file(log_file))

        # Apply filters
        if level:
            level_up = level.upper()
            entries = [e for e in entries if e['level'] == level_up]
        if keyword:
            kw_lower = keyword.lower()
            entries = [e for e in entries if kw_lower in e['message'].lower()]

        return entries

    def get_log_file_path(self) -> str:
        """Return the absolute path of today's log file."""
        return self._log_file

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _read_log_file(self, path: str, limit: Optional[int] = None) -> List[dict]:
        """Parse a log file into a list of dicts."""
        if not os.path.exists(path):
            return []

        entries = []
        try:
            with open(path, 'r', encoding='utf-8') as fh:
                for line in fh:
                    parsed = self._parse_line(line)
                    if parsed:
                        entries.append(parsed)
        except (OSError, PermissionError):
            pass

        if limit:
            entries = entries[-limit:]
        return entries

    @staticmethod
    def _parse_line(line: str) -> Optional[dict]:
        """
        Parse a single log line into a dict.

        Expected format: ``[2026-11-24 18:25:03] [INFO   ] Some message``
        """
        line = line.strip()
        if not line or not line.startswith('['):
            return None
        try:
            # Extract timestamp
            ts_end = line.index(']')
            timestamp = line[1:ts_end]

            # Extract level
            rest = line[ts_end + 2:]  # skip '] '
            if rest.startswith('['):
                lv_end = rest.index(']')
                level = rest[1:lv_end].strip()
                message = rest[lv_end + 2:]  # skip '] '
            else:
                level = 'INFO'
                message = rest

            return {
                'timestamp': timestamp,
                'level': level,
                'message': message,
            }
        except (ValueError, IndexError):
            return None

    def _get_log_files(self, date_from: str = '', date_to: str = '') -> List[str]:
        """Return sorted list of log files, optionally filtered by date range."""
        if not os.path.isdir(self._log_dir):
            return []

        files = []
        for name in sorted(os.listdir(self._log_dir)):
            if not name.startswith('labguard_') or not name.endswith('.log'):
                continue
            # Extract date from filename: labguard_2026-11-24.log
            file_date = name.replace('labguard_', '').replace('.log', '')
            if date_from and file_date < date_from:
                continue
            if date_to and file_date > date_to:
                continue
            files.append(os.path.join(self._log_dir, name))

        return files

"""
LabGuard – Process Analyzer
=============================
Retrieves the top-N system processes sorted by memory usage (or CPU).

Uses ``psutil`` for a cross-platform, real-time process listing.
Falls back to demo data when ``psutil`` is not installed.
"""

from typing import Dict, List

try:
    import psutil
    _HAS_PSUTIL = True
except ImportError:
    _HAS_PSUTIL = False


class ProcessAnalyzer:
    """Analyse running processes and return the heaviest consumers."""

    @staticmethod
    def get_top_processes(n: int = 5, sort_by: str = 'memory') -> List[Dict]:
        """
        Return the top *n* processes sorted by the chosen metric.

        Parameters
        ----------
        n : int
            Number of processes to return.
        sort_by : str
            ``'memory'`` (default) or ``'cpu'``.

        Returns
        -------
        list[dict]
            Each dict has ``pid``, ``name``, ``username``,
            ``memory_percent``, ``cpu_percent``.
        """
        if not _HAS_PSUTIL:
            return ProcessAnalyzer._demo_processes(n)

        procs = []
        for proc in psutil.process_iter(['pid', 'name', 'username',
                                          'memory_percent', 'cpu_percent']):
            try:
                info = proc.info
                procs.append({
                    'pid': info['pid'],
                    'name': info['name'] or '—',
                    'username': info['username'] or '—',
                    'memory_percent': round(info['memory_percent'] or 0, 2),
                    'cpu_percent': round(info['cpu_percent'] or 0, 2),
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

        key = 'memory_percent' if sort_by == 'memory' else 'cpu_percent'
        procs.sort(key=lambda p: p[key], reverse=True)
        return procs[:n]

    @staticmethod
    def get_total_process_count() -> int:
        """Return the total number of running processes."""
        if _HAS_PSUTIL:
            return len(list(psutil.process_iter()))
        return 142  # demo value

    # ------------------------------------------------------------------
    # Demo data
    # ------------------------------------------------------------------

    @staticmethod
    def _demo_processes(n: int = 5) -> List[Dict]:
        """Simulated process list for Windows demo mode."""
        demo = [
            {'pid': 1234, 'name': 'firefox', 'username': 'arslan',
             'memory_percent': 8.21, 'cpu_percent': 4.5},
            {'pid': 1842, 'name': 'httpd', 'username': 'apache',
             'memory_percent': 3.14, 'cpu_percent': 1.2},
            {'pid': 2901, 'name': 'python3', 'username': 'admin',
             'memory_percent': 2.87, 'cpu_percent': 6.8},
            {'pid': 3456, 'name': 'mysqld', 'username': 'mysql',
             'memory_percent': 2.11, 'cpu_percent': 0.9},
            {'pid': 512, 'name': 'sshd', 'username': 'root',
             'memory_percent': 0.93, 'cpu_percent': 0.1},
            {'pid': 789, 'name': 'systemd', 'username': 'root',
             'memory_percent': 0.72, 'cpu_percent': 0.3},
            {'pid': 1100, 'name': 'NetworkManager', 'username': 'root',
             'memory_percent': 0.55, 'cpu_percent': 0.2},
        ]
        return demo[:n]

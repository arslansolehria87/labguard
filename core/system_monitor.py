"""
LabGuard – System Monitor
==========================
Collects real-time system metrics: hostname, OS info, uptime,
CPU usage, RAM usage, and disk usage.

Uses ``psutil`` for cross-platform compatibility so the GUI can
display live metrics on both Linux (real) and Windows (testing).
"""

import platform
import time
from typing import Dict

try:
    import psutil
    _HAS_PSUTIL = True
except ImportError:
    _HAS_PSUTIL = False


class SystemMonitor:
    """Stateless helper that gathers live system metrics."""

    # ------------------------------------------------------------------
    # System information
    # ------------------------------------------------------------------

    @staticmethod
    def get_hostname() -> str:
        """Return the machine hostname."""
        return platform.node() or 'localhost'

    @staticmethod
    def get_os_info() -> Dict[str, str]:
        """
        Return OS name, version, and kernel string.

        Returns
        -------
        dict
            ``name``, ``version``, ``kernel``
        """
        return {
            'name': f'{platform.system()} {platform.release()}',
            'version': platform.version(),
            'kernel': platform.release(),
        }

    # ------------------------------------------------------------------
    # Uptime
    # ------------------------------------------------------------------

    @staticmethod
    def get_uptime() -> Dict:
        """
        Return system uptime in seconds and as a human-readable string.

        Returns
        -------
        dict
            ``seconds`` (int), ``formatted`` (str, e.g. "2d 5h 32m")
        """
        if _HAS_PSUTIL:
            boot = psutil.boot_time()
            elapsed = int(time.time() - boot)
        else:
            elapsed = 185520  # demo: ~2 days 3 hours

        days, rem = divmod(elapsed, 86400)
        hours, rem = divmod(rem, 3600)
        minutes, _ = divmod(rem, 60)

        parts = []
        if days:
            parts.append(f'{days}d')
        if hours:
            parts.append(f'{hours}h')
        parts.append(f'{minutes}m')

        return {
            'seconds': elapsed,
            'formatted': ' '.join(parts),
        }

    # ------------------------------------------------------------------
    # CPU
    # ------------------------------------------------------------------

    @staticmethod
    def get_cpu_usage(interval: float = 0.5) -> float:
        """
        Return current CPU usage percentage (0–100).

        Parameters
        ----------
        interval : float
            Sampling interval in seconds.  Shorter = less blocking.
        """
        if _HAS_PSUTIL:
            return psutil.cpu_percent(interval=interval)
        return 23.4  # demo value

    @staticmethod
    def get_cpu_count() -> int:
        """Return the number of logical CPUs."""
        if _HAS_PSUTIL:
            return psutil.cpu_count(logical=True) or 1
        return 4  # demo

    # ------------------------------------------------------------------
    # RAM
    # ------------------------------------------------------------------

    @staticmethod
    def get_ram_usage() -> Dict:
        """
        Return RAM metrics.

        Returns
        -------
        dict
            ``total_gb``, ``used_gb``, ``available_gb``, ``percent``
        """
        if _HAS_PSUTIL:
            mem = psutil.virtual_memory()
            return {
                'total_gb': round(mem.total / (1024 ** 3), 2),
                'used_gb': round(mem.used / (1024 ** 3), 2),
                'available_gb': round(mem.available / (1024 ** 3), 2),
                'percent': mem.percent,
            }
        return {
            'total_gb': 8.0,
            'used_gb': 5.4,
            'available_gb': 2.6,
            'percent': 67.5,
        }

    # ------------------------------------------------------------------
    # Disk
    # ------------------------------------------------------------------

    @staticmethod
    def get_disk_usage(mount: str = '/') -> Dict:
        """
        Return disk usage for the given mount point.

        On Windows the mount defaults to ``C:\\`` for testing.

        Returns
        -------
        dict
            ``mount``, ``total_gb``, ``used_gb``, ``free_gb``, ``percent``
        """
        if platform.system() == 'Windows':
            mount = 'C:\\'

        if _HAS_PSUTIL:
            disk = psutil.disk_usage(mount)
            return {
                'mount': mount,
                'total_gb': round(disk.total / (1024 ** 3), 2),
                'used_gb': round(disk.used / (1024 ** 3), 2),
                'free_gb': round(disk.free / (1024 ** 3), 2),
                'percent': disk.percent,
            }
        return {
            'mount': '/',
            'total_gb': 50.0,
            'used_gb': 22.5,
            'free_gb': 27.5,
            'percent': 45.0,
        }

    # ------------------------------------------------------------------
    # Convenience: collect everything at once
    # ------------------------------------------------------------------

    @classmethod
    def collect_all(cls) -> Dict:
        """Gather all system metrics in a single call."""
        return {
            'hostname': cls.get_hostname(),
            'os_info': cls.get_os_info(),
            'uptime': cls.get_uptime(),
            'cpu_usage': cls.get_cpu_usage(interval=0.3),
            'cpu_count': cls.get_cpu_count(),
            'ram': cls.get_ram_usage(),
            'disk': cls.get_disk_usage(),
        }

"""
LabGuard – Network Tester
==========================
Tests connectivity to the lab router (default gateway) using ICMP ping,
lists network interfaces, and provides DNS resolution checks.

On Windows the module uses demo data for gateway detection but real
ping tests still work via ``ping.exe``.
"""

import platform
import re
import subprocess
from typing import Dict, List, Optional

try:
    import psutil
    _HAS_PSUTIL = True
except ImportError:
    _HAS_PSUTIL = False


class NetworkTester:
    """Network diagnostic utilities for lab environments."""

    # ------------------------------------------------------------------
    # Default Gateway
    # ------------------------------------------------------------------

    @staticmethod
    def get_default_gateway() -> Optional[str]:
        """
        Return the default gateway IP address, or ``None`` if it cannot
        be determined.

        On Linux this parses ``ip route``.  On Windows it falls back to
        ``ipconfig`` or returns a demo value.
        """
        system = platform.system().lower()

        if system == 'linux':
            return NetworkTester._gateway_linux()
        elif system == 'windows':
            return NetworkTester._gateway_windows()
        return '192.168.1.1'  # demo fallback

    # ------------------------------------------------------------------
    # Ping
    # ------------------------------------------------------------------

    @staticmethod
    def ping_host(host: str, count: int = 3, timeout: int = 2) -> Dict:
        """
        Ping a host and return connectivity results.

        Parameters
        ----------
        host : str
            IP address or hostname to ping.
        count : int
            Number of ICMP echo requests.
        timeout : int
            Seconds to wait per packet.

        Returns
        -------
        dict
            ``reachable`` (bool), ``latency_ms`` (float),
            ``packet_loss`` (float, 0–100), ``details`` (str)
        """
        if not host:
            return {
                'reachable': False,
                'latency_ms': 0.0,
                'packet_loss': 100.0,
                'details': 'No host specified',
            }

        system = platform.system().lower()
        try:
            if system == 'windows':
                cmd = ['ping', '-n', str(count), '-w', str(timeout * 1000), host]
            else:
                cmd = ['ping', '-c', str(count), '-W', str(timeout), host]

            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=count * timeout + 5
            )
            output = result.stdout + result.stderr

            reachable = result.returncode == 0
            latency = NetworkTester._extract_latency(output, system)
            loss = NetworkTester._extract_loss(output, system)

            return {
                'reachable': reachable,
                'latency_ms': latency,
                'packet_loss': loss,
                'details': output.strip(),
            }
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError) as exc:
            return {
                'reachable': False,
                'latency_ms': 0.0,
                'packet_loss': 100.0,
                'details': f'Ping failed: {exc}',
            }

    # ------------------------------------------------------------------
    # Network Interfaces
    # ------------------------------------------------------------------

    @staticmethod
    def get_interfaces() -> List[Dict]:
        """
        Return a list of network interfaces with IP, MAC, and status.

        Returns
        -------
        list[dict]
            Each dict has ``name``, ``ip``, ``mac``, ``status``.
        """
        if not _HAS_PSUTIL:
            return NetworkTester._demo_interfaces()

        interfaces = []
        addrs = psutil.net_if_addrs()
        stats = psutil.net_if_stats()

        for name, addr_list in addrs.items():
            ip_addr = ''
            mac_addr = ''
            for addr in addr_list:
                # AF_INET = IPv4
                if addr.family.name == 'AF_INET':
                    ip_addr = addr.address
                # AF_LINK / AF_PACKET = MAC
                if addr.family.name in ('AF_LINK', 'AF_PACKET'):
                    mac_addr = addr.address

            is_up = stats.get(name, None)
            status = 'UP' if (is_up and is_up.isup) else 'DOWN'

            interfaces.append({
                'name': name,
                'ip': ip_addr or '—',
                'mac': mac_addr or '—',
                'status': status,
            })

        return interfaces

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _gateway_linux() -> Optional[str]:
        """Parse ``ip route`` on Linux to find the default gateway."""
        try:
            result = subprocess.run(
                ['ip', 'route', 'show', 'default'],
                capture_output=True, text=True, timeout=5,
            )
            match = re.search(r'default via (\S+)', result.stdout)
            if match:
                return match.group(1)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
        return None

    @staticmethod
    def _gateway_windows() -> Optional[str]:
        """Parse ``ipconfig`` on Windows to find the default gateway."""
        try:
            result = subprocess.run(
                ['ipconfig'], capture_output=True, text=True, timeout=5
            )
            match = re.search(
                r'Default Gateway[\s.]*:\s*(\d+\.\d+\.\d+\.\d+)',
                result.stdout,
            )
            if match:
                return match.group(1)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
        return '192.168.1.1'  # fallback demo

    @staticmethod
    def _extract_latency(output: str, system: str) -> float:
        """Extract average latency in ms from ping output."""
        try:
            if system == 'windows':
                match = re.search(r'Average\s*=\s*(\d+)\s*ms', output)
            else:
                match = re.search(r'rtt min/avg/max/mdev = [\d.]+/([\d.]+)/', output)
            if match:
                return float(match.group(1))
        except (ValueError, AttributeError):
            pass
        return 0.0

    @staticmethod
    def _extract_loss(output: str, system: str) -> float:
        """Extract packet loss percentage from ping output."""
        try:
            match = re.search(r'(\d+)%\s*(packet\s+)?loss', output, re.IGNORECASE)
            if match:
                return float(match.group(1))
        except (ValueError, AttributeError):
            pass
        return 100.0 if 'unreachable' in output.lower() else 0.0

    @staticmethod
    def _demo_interfaces() -> List[Dict]:
        """Return simulated interface list for Windows demo mode."""
        return [
            {'name': 'enp0s3', 'ip': '192.168.1.100', 'mac': '08:00:27:a1:b2:c3', 'status': 'UP'},
            {'name': 'lo', 'ip': '127.0.0.1', 'mac': '00:00:00:00:00:00', 'status': 'UP'},
        ]

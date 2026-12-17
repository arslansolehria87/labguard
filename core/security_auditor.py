"""
LabGuard – Security Auditor
============================
Collects open listening TCP ports (socket audit) and system/security
service statuses (Apache, SSH, Firewall, Database) on Linux and
provides a clean fallback in Windows Demo Mode.
"""

import platform
import subprocess
from typing import Dict, List

try:
    import psutil
    _HAS_PSUTIL = True
except ImportError:
    _HAS_PSUTIL = False


_WELL_KNOWN_PORTS = {
    21: 'vsftpd',
    22: 'sshd',
    25: 'postfix',
    53: 'named',
    80: 'httpd',
    443: 'httpd-ssl',
    3306: 'mysqld',
    5050: 'labguard',
    5051: 'labguard',
    5432: 'postgresql',
    6379: 'redis',
    8080: 'http-alt',
}


class SecurityAuditor:
    """Audits open listening TCP ports and key Linux security services."""

    @staticmethod
    def get_listening_ports(limit: int = 8) -> List[Dict]:
        """
        Return a list of listening TCP sockets.

        Each dict contains: ``port``, ``service``, ``pid``, ``state``.
        """
        if not _HAS_PSUTIL:
            return []

        seen_ports = set()
        ports: List[Dict] = []
        try:
            for conn in psutil.net_connections(kind='tcp'):
                if conn.status != 'LISTEN' or not conn.laddr:
                    continue
                port = conn.laddr.port
                if (conn.laddr.ip, port) in seen_ports:
                    continue
                seen_ports.add((conn.laddr.ip, port))

                svc = _WELL_KNOWN_PORTS.get(port, '')
                pid = conn.pid
                if not svc and pid:
                    try:
                        svc = psutil.Process(pid).name()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        svc = 'unknown'
                if not svc:
                    svc = 'tcp-listen'

                ports.append({
                    'address': conn.laddr.ip,
                    'port': f'{port}/tcp',
                    'port_num': port,
                    'service': svc,
                    'pid': pid or '-',
                    'state': 'LISTEN',
                })
        except (psutil.AccessDenied, PermissionError, OSError):
            return []

        ports.sort(key=lambda x: x['port_num'])
        return ports[:limit]

    @staticmethod
    def get_services_status(distro: Dict, apache_running: bool) -> List[Dict]:
        """
        Check status of key Linux services & firewall.

        Returns list of dicts: ``name``, ``label``, ``active`` (bool).
        """
        apache_svc = distro.get('apache_service', 'httpd')
        fw_svc = distro.get('firewall', 'firewalld')
        is_linux = platform.system().lower() == 'linux'

        if not is_linux:
            return [
                {'name': f'{apache_svc}.service', 'label': 'Web', 'active': apache_running},
                {'name': 'sshd.service', 'label': 'SSH', 'active': True},
                {'name': f'{fw_svc}.service', 'label': 'Firewall', 'active': True},
                {'name': 'mysqld.service', 'label': 'Database', 'active': False},
            ]

        targets = [
            (apache_svc, 'Web'),
            ('ssh' if distro.get('family') == 'debian' else 'sshd', 'SSH'),
            (fw_svc, 'Firewall'),
            ('mysqld', 'Database'),
        ]
        results = []
        for svc, label in targets:
            active = SecurityAuditor._check_systemd(svc)
            # On Ubuntu/CentOS MariaDB is often named 'mariadb' instead of 'mysqld'
            if svc == 'mysqld' and not active:
                if SecurityAuditor._check_systemd('mariadb'):
                    svc = 'mariadb'
                    active = True
            # On Ubuntu ufw is often checked via ufw status rather than systemd unit
            if svc == 'ufw' and not active:
                active = SecurityAuditor._check_ufw()
            results.append({
                'name': f'{svc}.service',
                'label': label,
                'active': active,
            })
        return results

    @staticmethod
    def _check_systemd(service: str) -> bool:
        try:
            res = subprocess.run(
                ['systemctl', 'is-active', service],
                capture_output=True, text=True, timeout=3,
            )
            return res.stdout.strip() == 'active'
        except Exception:
            return False

    @staticmethod
    def _check_ufw() -> bool:
        try:
            res = subprocess.run(
                ['sudo', '-n', 'ufw', 'status'],
                capture_output=True, text=True, timeout=3,
            )
            return 'Status: active' in res.stdout
        except Exception:
            return False

    @staticmethod
    def _demo_ports() -> List[Dict]:
        return [
            {'port': '22/tcp', 'port_num': 22, 'service': 'sshd', 'pid': 512, 'state': 'LISTEN'},
            {'port': '80/tcp', 'port_num': 80, 'service': 'httpd', 'pid': 1842, 'state': 'LISTEN'},
            {'port': '5050/tcp', 'port_num': 5050, 'service': 'labguard', 'pid': 2048, 'state': 'LISTEN'},
        ]

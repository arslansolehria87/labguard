"""
LabGuard – Distribution Detector
=================================
Auto-detects the Linux distribution (CentOS / RHEL / Ubuntu / Debian)
and returns the correct service names, package manager, and firewall tool.

On non-Linux platforms (Windows / macOS) it returns a *demo* profile so the
GUI can still be tested without a Linux environment.
"""

import platform
import os


class DistroDetector:
    """Detect the running Linux distribution and derive admin tool names."""

    # Maps distro ID → Apache service name
    _APACHE_MAP = {
        'centos': 'httpd',
        'rhel': 'httpd',
        'rocky': 'httpd',
        'almalinux': 'httpd',
        'fedora': 'httpd',
        'ol': 'httpd',           # Oracle Linux
        'ubuntu': 'apache2',
        'debian': 'apache2',
        'linuxmint': 'apache2',
        'pop': 'apache2',        # Pop!_OS
    }

    _FIREWALL_MAP = {
        'centos': 'firewalld',
        'rhel': 'firewalld',
        'rocky': 'firewalld',
        'almalinux': 'firewalld',
        'fedora': 'firewalld',
        'ol': 'firewalld',
        'ubuntu': 'ufw',
        'debian': 'ufw',
        'linuxmint': 'ufw',
        'pop': 'ufw',
    }

    _PKG_MAP = {
        'centos': 'yum',
        'rhel': 'yum',
        'rocky': 'dnf',
        'almalinux': 'dnf',
        'fedora': 'dnf',
        'ol': 'yum',
        'ubuntu': 'apt',
        'debian': 'apt',
        'linuxmint': 'apt',
        'pop': 'apt',
    }

    @staticmethod
    def detect() -> dict:
        """
        Detect the current operating system and return a profile dict.

        Returns
        -------
        dict
            Keys:
            - ``is_linux``      : bool
            - ``id``            : str   e.g. 'centos', 'ubuntu', 'demo'
            - ``name``          : str   e.g. 'CentOS Stream release 9'
            - ``version``       : str   e.g. '9'
            - ``kernel``        : str   e.g. '5.14.0-362.el9.x86_64'
            - ``apache_service``: str   e.g. 'httpd' or 'apache2'
            - ``firewall``      : str   e.g. 'firewalld' or 'ufw'
            - ``pkg_manager``   : str   e.g. 'yum', 'dnf', 'apt'
            - ``family``        : str   'rhel' or 'debian' or 'unknown'
        """
        is_linux = platform.system().lower() == 'linux'

        if not is_linux:
            return DistroDetector._demo_profile()

        info = DistroDetector._parse_os_release()
        distro_id = info.get('id', 'unknown').lower().strip('"')

        return {
            'is_linux': True,
            'id': distro_id,
            'name': info.get('pretty_name', info.get('name', 'Linux')).strip('"'),
            'version': info.get('version_id', '').strip('"'),
            'kernel': platform.release(),
            'apache_service': DistroDetector._APACHE_MAP.get(distro_id, 'httpd'),
            'firewall': DistroDetector._FIREWALL_MAP.get(distro_id, 'firewalld'),
            'pkg_manager': DistroDetector._PKG_MAP.get(distro_id, 'yum'),
            'family': DistroDetector._family(distro_id),
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_os_release() -> dict:
        """Parse ``/etc/os-release`` into a plain dict."""
        result = {}
        release_path = '/etc/os-release'
        if not os.path.exists(release_path):
            return result
        try:
            with open(release_path, 'r', encoding='utf-8') as fh:
                for line in fh:
                    line = line.strip()
                    if '=' in line:
                        key, _, value = line.partition('=')
                        result[key.lower()] = value.strip('"\'')
        except (OSError, PermissionError):
            pass
        return result

    @staticmethod
    def _family(distro_id: str) -> str:
        """Return 'rhel', 'debian', or 'unknown'."""
        if distro_id in ('centos', 'rhel', 'rocky', 'almalinux', 'fedora', 'ol'):
            return 'rhel'
        if distro_id in ('ubuntu', 'debian', 'linuxmint', 'pop'):
            return 'debian'
        return 'unknown'

    @staticmethod
    def _demo_profile() -> dict:
        """Return a simulated CentOS profile for GUI testing on Windows."""
        return {
            'is_linux': False,
            'id': 'centos',
            'name': 'CentOS Stream release 9 (Demo Mode)',
            'version': '9',
            'kernel': '5.14.0-362.el9.x86_64',
            'apache_service': 'httpd',
            'firewall': 'firewalld',
            'pkg_manager': 'dnf',
            'family': 'rhel',
        }

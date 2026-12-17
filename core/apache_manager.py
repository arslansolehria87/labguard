"""
LabGuard – Apache Manager
==========================
Manages the Apache HTTP Server service (``httpd`` on CentOS/RHEL,
``apache2`` on Ubuntu/Debian).  Provides status checks, restart,
and website HTTP verification.

On non-Linux platforms, all operations return simulated results so the
GUI can be demonstrated without a real Apache installation.
"""

import platform
import subprocess
import time
import urllib.request
import urllib.error
from typing import Dict

from .distro_detector import DistroDetector


class ApacheManager:
    """Controls the Apache web server and verifies the lab website."""

    def __init__(self, service_name: str = 'auto'):
        """
        Parameters
        ----------
        service_name : str
            Explicit service name (``httpd`` or ``apache2``) or ``'auto'``
            to auto-detect based on the running distribution.
        """
        self._is_linux = platform.system().lower() == 'linux'
        self._demo_running = True  # simulated state for Windows demo

        if service_name == 'auto':
            distro = DistroDetector.detect()
            self._service = distro['apache_service']
        else:
            self._service = service_name

    @property
    def service_name(self) -> str:
        """Return the resolved service name."""
        return self._service

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    def get_status(self) -> Dict:
        """
        Check whether Apache is running.

        Returns
        -------
        dict
            ``running`` (bool), ``status_text`` (str), ``pid`` (int | None)
        """
        if not self._is_linux:
            return self._demo_status()

        try:
            result = subprocess.run(
                ['systemctl', 'is-active', self._service],
                capture_output=True, text=True, timeout=10,
            )
            is_active = result.stdout.strip() == 'active'

            # Grab PID from systemctl show
            pid = None
            if is_active:
                pid_result = subprocess.run(
                    ['systemctl', 'show', self._service,
                     '--property=MainPID', '--value'],
                    capture_output=True, text=True, timeout=10,
                )
                try:
                    pid = int(pid_result.stdout.strip())
                except ValueError:
                    pid = None

            status_text = 'active (running)' if is_active else result.stdout.strip()

            return {
                'running': is_active,
                'status_text': status_text,
                'pid': pid if is_active else None,
            }
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError) as exc:
            return {
                'running': False,
                'status_text': f'Error checking status: {exc}',
                'pid': None,
            }

    # ------------------------------------------------------------------
    # Restart
    # ------------------------------------------------------------------

    def restart(self) -> Dict:
        """
        Restart the Apache service.

        Returns
        -------
        dict
            ``success`` (bool), ``message`` (str)
        """
        if not self._is_linux:
            return self._demo_restart()

        try:
            result = subprocess.run(
                ['sudo', '-n', 'systemctl', 'restart', self._service],
                capture_output=True, text=True, timeout=15,
            )

            if result.returncode == 0:
                # Allow the service a moment to start
                time.sleep(1.5)
                # Verify it is now active
                status = self.get_status()
                if status['running']:
                    return {
                        'success': True,
                        'message': f'{self._service} restarted successfully (PID {status["pid"]})',
                    }
                else:
                    return {
                        'success': False,
                        'message': f'{self._service} restart command succeeded but service is not active: {status["status_text"]}',
                    }
            else:
                error_msg = result.stderr.strip() or result.stdout.strip()
                return {
                    'success': False,
                    'message': f'Restart failed: {error_msg}',
                }
        except subprocess.TimeoutExpired:
            return {'success': False, 'message': 'Restart command timed out'}
        except (FileNotFoundError, OSError) as exc:
            return {'success': False, 'message': f'Restart error: {exc}'}

    # ------------------------------------------------------------------
    # Website Verification
    # ------------------------------------------------------------------

    def verify_website(self, url: str = 'http://127.0.0.1/', timeout: int = 3) -> Dict:
        """
        Send an HTTP GET request to the lab website and check the response.

        Parameters
        ----------
        url : str
            URL to check (default: localhost).
        timeout : int
            Seconds to wait for a response.

        Returns
        -------
        dict
            ``reachable`` (bool), ``status_code`` (int),
            ``response_time_ms`` (float), ``message`` (str)
        """
        if not self._is_linux:
            return self._demo_verify(url)

        start = time.time()
        try:
            req = urllib.request.Request(url, method='GET')
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                elapsed = (time.time() - start) * 1000
                return {
                    'reachable': True,
                    'status_code': resp.status,
                    'response_time_ms': round(elapsed, 1),
                    'message': f'HTTP {resp.status} OK ({round(elapsed, 1)} ms)',
                }
        except urllib.error.HTTPError as exc:
            elapsed = (time.time() - start) * 1000
            return {
                'reachable': True,
                'status_code': exc.code,
                'response_time_ms': round(elapsed, 1),
                'message': f'HTTP {exc.code} {exc.reason}',
            }
        except (urllib.error.URLError, OSError) as exc:
            elapsed = (time.time() - start) * 1000
            return {
                'reachable': False,
                'status_code': 0,
                'response_time_ms': round(elapsed, 1),
                'message': f'Website unreachable: {exc}',
            }

    # ------------------------------------------------------------------
    # Port Check
    # ------------------------------------------------------------------

    def check_port_80(self) -> bool:
        """Return ``True`` if something is listening on TCP port 80."""
        if not self._is_linux:
            return self._demo_running

        try:
            import psutil as _ps
            for conn in _ps.net_connections(kind='tcp'):
                if conn.laddr.port == 80 and conn.status == 'LISTEN':
                    return True
        except Exception:
            # Fallback: use ss command
            try:
                result = subprocess.run(
                    ['ss', '-tlnp'],
                    capture_output=True, text=True, timeout=5,
                )
                return ':80 ' in result.stdout or ':80\t' in result.stdout
            except Exception:
                pass
        return False

    # ------------------------------------------------------------------
    # Demo helpers (Windows testing)
    # ------------------------------------------------------------------

    def _demo_status(self) -> Dict:
        return {
            'running': self._demo_running,
            'status_text': 'active (running)' if self._demo_running else 'inactive (dead)',
            'pid': 1842 if self._demo_running else None,
        }

    def _demo_restart(self) -> Dict:
        self._demo_running = True
        return {
            'success': True,
            'message': f'{self._service} restarted successfully [DEMO MODE] (PID 1842)',
        }

    def _demo_verify(self, url: str) -> Dict:
        if self._demo_running:
            return {
                'reachable': True,
                'status_code': 200,
                'response_time_ms': 42.5,
                'message': f'HTTP 200 OK (42.5 ms) [DEMO MODE]',
            }
        return {
            'reachable': False,
            'status_code': 0,
            'response_time_ms': 0.0,
            'message': 'Website unreachable – Apache is stopped [DEMO MODE]',
        }

    def demo_toggle(self) -> None:
        """Toggle the simulated Apache state (for Windows GUI testing)."""
        self._demo_running = not self._demo_running

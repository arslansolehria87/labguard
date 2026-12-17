#!/usr/bin/env python3
"""
LabGuard Server v2.0
====================
Linux Lab Health Monitoring, Security Audit & Service Recovery System.
Serves the Red/Green Dark & Light Telemetry Console and REST APIs.
"""

import os
import sys
import json
import time
import threading
import urllib.parse
import webbrowser
import secrets
import hmac
import getpass
import hashlib
import base64
import html
from collections import deque
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT_DIR)

from core.config_manager import ConfigManager
from core.distro_detector import DistroDetector
from core.activity_logger import ActivityLogger
from core.system_monitor import SystemMonitor
from core.network_tester import NetworkTester
from core.apache_manager import ApacheManager
from core.user_tracker import UserTracker
from core.process_analyzer import ProcessAnalyzer
from core.alert_engine import AlertEngine
from core.report_generator import ReportGenerator
from core.security_auditor import SecurityAuditor
from core.intrusion_monitor import IntrusionMonitor

for folder in ('logs', 'reports'):
    os.makedirs(os.path.join(ROOT_DIR, folder), exist_ok=True)

config = ConfigManager()
logger = ActivityLogger(config.get('LOGGING', 'log_dir', fallback='logs'))
distro = DistroDetector.detect()
apache_svc = config.get('APACHE', 'service_name', fallback='auto')
apache = ApacheManager(apache_svc)
alert_engine = AlertEngine(config)
report_gen = ReportGenerator(config.get('REPORTS', 'report_dir', fallback='reports'))
intrusion_monitor = IntrusionMonitor(ROOT_DIR, distro)

logger.info(f"LabGuard Server started - OS: {distro['name']}, Host: {SystemMonitor.get_hostname()}")

# Auto-heal state & telemetry history
auto_heal_enabled = False
ACTION_TOKEN = secrets.token_urlsafe(32)
_cfg_pass = config.get('AUTH', 'password', fallback='labguard123').strip()
AUTH_SECRET = secrets.token_urlsafe(6) if (not _cfg_pass or _cfg_pass.lower() == 'auto') else _cfg_pass
_snapshot = None
_snapshot_lock = threading.Lock()
_auto_heal_lock = threading.Lock()
_history_lock = threading.Lock()
history_cpu = deque(maxlen=20)
history_ram = deque(maxlen=20)
history_latency = deque(maxlen=20)

cached_net = {
    'reachable': False,
    'latency_ms': 0,
    'packet_loss': 0.0,
    'details': 'Cached gateway check'
}
cached_gateway = ''


def background_ping_worker():
    """Periodically ping gateway in background to keep metrics instant."""
    global cached_net, cached_gateway
    while True:
        try:
            router_ip_cfg = config.get('NETWORK', 'router_ip', fallback='auto')
            gw = NetworkTester.get_default_gateway() if router_ip_cfg == 'auto' else router_ip_cfg
            cached_gateway = gw or ''
            cached_net = NetworkTester.ping_host(cached_gateway, count=3, timeout=1) if cached_gateway else {'reachable': False, 'latency_ms': 0, 'packet_loss': 100, 'details': 'No default gateway'}
        except Exception:
            pass
        time.sleep(6)


threading.Thread(target=background_ping_worker, daemon=True).start()


def gather_snapshot():
    """Collect full system, network, security, and service telemetry."""
    cpu = SystemMonitor.get_cpu_usage(interval=0.1)
    ram = SystemMonitor.get_ram_usage()
    disk = SystemMonitor.get_disk_usage()
    uptime = SystemMonitor.get_uptime()
    users = UserTracker.get_logged_in_users()
    n = config.getint('UI', 'top_processes', fallback=5)
    procs = ProcessAnalyzer.get_top_processes(n=n)
    apache_st = apache.get_status()
    port80 = apache.check_port_80()
    url = config.get('APACHE', 'lab_website_url', fallback='http://127.0.0.1/')
    website = apache.verify_website(url)

    services = SecurityAuditor.get_services_status(distro, apache_st.get('running', False))
    listening_ports = SecurityAuditor.get_listening_ports(limit=8)
    ssh_intrusions = intrusion_monitor.get_ssh_intrusions()
    fim_status = intrusion_monitor.check_file_integrity()
    apache_errors = intrusion_monitor.get_apache_error_logs(limit=5)
    active_connections = intrusion_monitor.get_active_connections(limit=6)

    with _history_lock:
        history_cpu.append(round(cpu, 1))
        history_ram.append(round(ram.get('percent', 0), 1))
        history_latency.append(round(cached_net.get('latency_ms', 0), 1))
        hist = {
            'cpu': list(history_cpu),
            'ram': list(history_ram),
            'latency': list(history_latency),
        }

    evaluation = alert_engine.evaluate_all({
        'cpu_usage': cpu,
        'ram': ram,
        'disk': disk,
        'apache': apache_st,
        'network': cached_net
    })

    return {
        'hostname': SystemMonitor.get_hostname(),
        'sample_time': time.time(),
        'demo': not distro['is_linux'],
        'distro': distro,
        'uptime': uptime,
        'cpu_usage': cpu,
        'cpu_count': SystemMonitor.get_cpu_count(),
        'ram': ram,
        'disk': disk,
        'apache': apache_st,
        'port80': port80,
        'website': website,
        'website_url': url,
        'network': cached_net,
        'gateway': cached_gateway,
        'service_name': apache.service_name,
        'services': services,
        'listening_ports': listening_ports,
        'ssh_intrusions': ssh_intrusions,
        'fim_status': fim_status,
        'apache_errors': apache_errors,
        'active_connections': active_connections,
        'blocked_ips': intrusion_monitor.blocked_ips,
        'users': users,
        'processes': procs,
        'health_score': evaluation['health_score'],
        'health_status': evaluation['health_status'],
        'alerts': evaluation['alerts'],
        'history': hist,
        'auto_heal': auto_heal_enabled,
        'recent_logs': logger.get_recent_logs(25),
        'log_file': os.path.basename(logger.get_log_file_path()),
    }


def snapshot_worker():
    global _snapshot
    last_attempt = float('-inf')
    failures = 0
    while True:
        try:
            data = gather_snapshot()
            with _snapshot_lock:
                _snapshot = data
            failures = failures + 1 if data['apache'].get('status_text') .split(' ')[0] in ('inactive', 'failed') else 0
            if auto_heal_enabled and failures >= 2 and time.monotonic() - last_attempt >= 60:
                with _auto_heal_lock:
                    if auto_heal_enabled and apache.get_status().get('status_text') .split(' ')[0] in ('inactive', 'failed'):
                        last_attempt = time.monotonic()
                        result = apache.restart()
                        probe = apache.verify_website(data['website_url'])
                        logger.info('Auto-heal: ' + str(result) + '; HTTP: ' + str(probe))
        except Exception as exc:
            logger.error('Collector error: ' + str(exc))
        time.sleep(3)


def latest_snapshot():
    with _snapshot_lock:
        return _snapshot


class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
    """Multi-threaded HTTP server so background API calls don't block."""
    daemon_threads = True


class LabGuardRequestHandler(BaseHTTPRequestHandler):
    """Handles REST API requests and serves the telemetry dashboard."""

    def log_message(self, format, *args):
        pass

    def _send_json(self, data, status_code=200):
        body = json.dumps(data).encode('utf-8')
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, file_path, content_type='text/html; charset=utf-8'):
        if not os.path.exists(file_path):
            self.send_error(404, "File Not Found")
            return
        with open(file_path, 'rb') as f:
            content = f.read()
        self.send_response(200)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def authorized(self, action=False):
        host = self.headers.get('Host', '')
        expected = '127.0.0.1:' + str(self.server.server_port)
        if host != expected:
            self.send_error(403)
            return False
        expected_auth = 'Basic ' + base64.b64encode(('admin:' + AUTH_SECRET).encode()).decode()
        if not hmac.compare_digest(self.headers.get('Authorization', '').encode(), expected_auth.encode()):
            self.send_response(401)
            self.send_header('WWW-Authenticate', 'Basic realm="LabGuard"')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return False
        if action and (self.headers.get('Origin') != 'http://' + expected or not hmac.compare_digest(self.headers.get('X-LabGuard-Token', '').encode(), ACTION_TOKEN.encode())):
            self.send_error(403)
            return False
        return True

    def do_GET(self):
        if not self.authorized():
            return
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path

        if path in ('/', '/index.html'):
            html_path = os.path.join(ROOT_DIR, 'web_dashboard.html')
            with open(html_path, 'r', encoding='utf-8') as f:
                html_content = f.read()

            snapshot_json = json.dumps(latest_snapshot()).replace("<", "\\u003c")
            inject_script = f"<script>window.__INITIAL_DATA__ = {snapshot_json}; window.__ACTION_TOKEN__ = {json.dumps(ACTION_TOKEN)};</script>"
            html_content = html_content.replace('</head>', f'{inject_script}\n</head>')

            body = html_content.encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path.startswith('/reports/'):
            filename = os.path.basename(path)
            report_path = os.path.join(ROOT_DIR, 'reports', filename)
            c_type = 'text/html; charset=utf-8' if filename.endswith('.html') else 'text/plain; charset=utf-8'
            self._send_file(report_path, c_type)
            return

        if path == '/api/metrics':
            self._send_json(latest_snapshot() or {}, 200 if latest_snapshot() else 503)
            return

        if path == '/api/logs':
            self._send_json({'logs': logger.get_recent_logs(50)})
            return

        self.send_error(404, "Endpoint Not Found")

    def do_POST(self):
        global auto_heal_enabled, cached_net, cached_gateway
        if not self.authorized(action=True):
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 <= length <= 4096: raise ValueError()
        except ValueError:
            self.send_error(400)
            return
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        query = urllib.parse.parse_qs(parsed_url.query)

        if path == '/api/apache/restart':
            logger.info("Manual Apache recovery triggered from console")
            with _auto_heal_lock:
                result = apache.restart()
            url = config.get('APACHE', 'lab_website_url', fallback='http://127.0.0.1/')
            web = apache.verify_website(url)

            if result['success']:
                logger.info(f"Apache recovered: {result['message']}")
                if web['reachable']:
                    logger.info(f"HTTP probe verified: {web['message']}")
            else:
                logger.error(f"Apache recovery failed: {result['message']}")

            self._send_json({
                'success': result['success'],
                'message': result['message'],
                'website': web
            })
            return

        if path == '/api/auto-heal':
            auto_heal_enabled = not auto_heal_enabled
            state_str = 'ENABLED' if auto_heal_enabled else 'DISABLED'
            logger.info(f"Auto-Heal policy set to {state_str}")
            self._send_json({'auto_heal': auto_heal_enabled})
            return

        if path == '/api/router/ping':
            router_ip_cfg = config.get('NETWORK', 'router_ip', fallback='auto')
            gw = NetworkTester.get_default_gateway() if router_ip_cfg == 'auto' else router_ip_cfg
            gw = gw or ''
            logger.info(f"Manual ICMP probe sent to gateway {gw}")
            result = NetworkTester.ping_host(gw, count=2, timeout=2) if gw else {"reachable": False, "latency_ms": 0, "packet_loss": 100}
            cached_net = result
            cached_gateway = gw
            self._send_json(result)
            return

        if path == '/api/report/export':
            fmt = query.get('format', ['html'])[0].lower()
            metrics_snapshot = latest_snapshot()
            if fmt not in ("html", "txt") or not metrics_snapshot:
                self._send_json({"success": False, "error": "Invalid format or collector warming up"}, 400)
                return
            try:
                if fmt == 'html':
                    file_path = report_gen.generate_html(metrics_snapshot)
                else:
                    file_path = report_gen.generate_txt(metrics_snapshot)

                filename = os.path.basename(file_path)
                logger.info(f"Audit report exported: {filename}")
                self._send_json({
                    'success': True,
                    'filename': filename,
                    'path': file_path,
                    'url': f'/reports/{filename}'
                })
            except Exception as e:
                logger.error(f"Report export error: {e}")
                self._send_json({'success': False, 'error': str(e)}, status_code=500)
            return

        if path == '/api/fim/baseline':
            res = intrusion_monitor.reset_fim_baseline()
            logger.info(f"FIM SHA-256 baseline updated ({res.get('files_baselined', 0)} files)")
            self._send_json(res)
            return

        if path == '/api/process/kill':
            length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(length).decode('utf-8') if length else '{}'
            try:
                payload = json.loads(body)
                pid = int(payload.get('pid', 0))
            except Exception:
                self._send_json({'success': False, 'message': 'Invalid PID payload'}, status_code=400)
                return
            res = intrusion_monitor.kill_process(pid)
            if res['success']:
                logger.warning(f"Active Defense: {res['message']}")
            else:
                logger.error(f"Process kill failed: {res['message']}")
            self._send_json(res)
            return

        if path == '/api/firewall/block':
            length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(length).decode('utf-8') if length else '{}'
            try:
                payload = json.loads(body)
                ip = str(payload.get('ip', '')).strip()
            except Exception:
                self._send_json({'success': False, 'message': 'Invalid IP payload'}, status_code=400)
                return
            res = intrusion_monitor.block_ip(ip)
            if res['success']:
                logger.warning(f"Firewall Defense: {res['message']}")
            else:
                logger.error(f"Firewall block failed: {res['message']}")
            self._send_json(res)
            return

        self.send_error(404, "Endpoint Not Found")


def start_server(port=5050):
    server_address = ('127.0.0.1', port)
    try:
        httpd = ThreadingHTTPServer(server_address, LabGuardRequestHandler)
    except OSError:
        server_address = ('127.0.0.1', port + 1)
        httpd = ThreadingHTTPServer(server_address, LabGuardRequestHandler)
        port = port + 1

    url = f"http://127.0.0.1:{port}/"
    threading.Thread(target=snapshot_worker, daemon=True).start()
    print('Login username: admin; session password: ' + AUTH_SECRET)
    print()
    print("=" * 60)
    print("  LABGUARD // HOST TELEMETRY & SERVICE RECOVERY SERVER")
    print("=" * 60)
    print(f"  Console URL  : {url}")
    print(f"  Host Node    : {SystemMonitor.get_hostname()}")
    print(f"  Linux Distro : {distro['name']}")
    print("  Press Ctrl+C to stop the server")
    print("=" * 60)
    print()

    try:
        webbrowser.open(url)
    except Exception:
        pass

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[INFO] LabGuard Server shutting down gracefully.")
        httpd.server_close()


if __name__ == '__main__':
    if hasattr(os, 'geteuid') and os.geteuid() == 0:
        sys.exit('Run LabGuard as a regular user, not root.')
    start_server()

"""
LabGuard – Report Generator
==============================
Generates on-demand system health reports in TXT and HTML formats.
Clean, zero-emoji, security-audit style formatting.
"""

import os
import datetime
from typing import Dict


class ReportGenerator:
    """Create and export health report snapshots."""

    def __init__(self, report_dir: str = 'reports'):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self._report_dir = os.path.join(base_dir, report_dir)
        os.makedirs(self._report_dir, exist_ok=True)

    def generate_txt(self, data: Dict) -> str:
        """Generate a clean ASCII TXT health report and save it."""
        now = datetime.datetime.now()
        ts = now.strftime('%Y-%m-%d_%H-%M-%S')
        filename = f'LabGuard_Report_{ts}.txt'
        filepath = os.path.join(self._report_dir, filename)

        lines = []
        w = 64

        lines.append('=' * w)
        lines.append('  LABGUARD // SYSTEM HEALTH & SECURITY AUDIT REPORT')
        lines.append(f'  Generated: {now.strftime("%Y-%m-%d %H:%M:%S")}')
        lines.append('=' * w)

        # System Info
        distro = data.get('distro', {})
        uptime = data.get('uptime', {})
        lines.append('')
        lines.append('[ SYSTEM INFORMATION ]')
        lines.append(f'  Hostname : {data.get("hostname", "N/A")}')
        lines.append(f'  OS       : {distro.get("name", "N/A")}')
        lines.append(f'  Kernel   : {distro.get("kernel", "N/A")}')
        lines.append(f'  Uptime   : {uptime.get("formatted", "N/A")}')

        # Resources
        cpu = data.get('cpu_usage', 0)
        ram = data.get('ram', {})
        disk = data.get('disk', {})
        cpu_tag = '[OK]' if cpu < 85 else ('[WARN]' if cpu < 95 else '[CRIT]')
        ram_tag = '[OK]' if ram.get('percent', 0) < 75 else ('[WARN]' if ram.get('percent', 0) < 90 else '[CRIT]')
        disk_tag = '[OK]' if disk.get('percent', 0) < 80 else ('[WARN]' if disk.get('percent', 0) < 95 else '[CRIT]')

        lines.append('')
        lines.append('[ RESOURCE UTILIZATION ]')
        lines.append(f'  CPU      : {cpu:.1f}% {cpu_tag}')
        lines.append(f'  RAM      : {ram.get("percent", 0):.1f}% ({ram.get("used_gb", 0)}/{ram.get("total_gb", 0)} GB) {ram_tag}')
        lines.append(f'  Disk (/) : {disk.get("percent", 0):.1f}% ({disk.get("used_gb", 0)}/{disk.get("total_gb", 0)} GB) {disk_tag}')

        # Network
        net = data.get('network', {})
        gw = data.get('gateway', 'N/A')
        net_tag = 'REACHABLE' if net.get('reachable', False) else 'UNREACHABLE'
        lines.append('')
        lines.append('[ NETWORK & GATEWAY ]')
        lines.append(f'  Gateway     : {gw}')
        lines.append(f'  Status      : {net_tag}')
        lines.append(f'  Latency     : {net.get("latency_ms", 0):.1f} ms')
        lines.append(f'  Packet Loss : {net.get("packet_loss", 0):.0f}%')

        # Apache
        apache = data.get('apache', {})
        website = data.get('website', {})
        svc_name = data.get('service_name', 'httpd')
        a_status = 'ACTIVE' if apache.get('running', False) else 'INACTIVE'
        lines.append('')
        lines.append('[ APACHE WEB SERVICE ]')
        lines.append(f'  Service : {svc_name} ({a_status}, PID: {apache.get("pid") or "-"})')
        lines.append(f'  Website : {website.get("message", "N/A")}')

        # Services
        services = data.get('services', [])
        if services:
            lines.append('')
            lines.append('[ SECURITY SERVICES & FIREWALL ]')
            for s in services:
                st = 'ACTIVE' if s.get('active') else 'INACTIVE'
                lines.append(f'  {s["name"]:<22s} ({s["label"]:<8s}) : {st}')

        # Open Ports
        ports = data.get('listening_ports', [])
        if ports:
            lines.append('')
            lines.append('[ OPEN LISTENING PORTS ]')
            for p in ports:
                lines.append(f'  {p["port"]:<10s} {p["service"]:<16s} PID: {str(p["pid"]):<8s} {p["state"]}')

        # Users
        users = data.get('users', [])
        lines.append('')
        lines.append(f'[ LOGGED-IN USERS ({len(users)}) ]')
        for u in users:
            lines.append(f'  {u["username"]:<16s} {u["terminal"]:<8s} {u["login_time"]:<10s} {u["host"]}')

        # Top Processes
        procs = data.get('processes', [])
        lines.append('')
        lines.append(f'[ TOP {len(procs)} PROCESSES BY RAM ]')
        for p in procs:
            lines.append(f'  PID {p["pid"]:<6d} {p["name"]:<18s} {p["memory_percent"]:>5.1f}%  {p["username"]}')

        # Health Score
        score = data.get('health_score', 0)
        status = data.get('health_status', 'N/A')
        lines.append('')
        lines.append('=' * w)
        lines.append(f'  OVERALL POSTURE SCORE: {score}/100 ({status})')
        lines.append('=' * w)

        with open(filepath, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(lines))

        return filepath

    def generate_html(self, data: Dict) -> str:
        """Generate a clean, zero-emoji Red/Green HTML security audit report."""
        from html import escape
        def safe(value):
            if isinstance(value, str): return escape(value)
            if isinstance(value, dict): return {k: safe(v) for k,v in value.items()}
            if isinstance(value, list): return [safe(v) for v in value]
            return value
        data = safe(data)
        now = datetime.datetime.now()
        ts = now.strftime('%Y-%m-%d_%H-%M-%S')
        filename = f'LabGuard_Report_{ts}.html'
        filepath = os.path.join(self._report_dir, filename)

        score = data.get('health_score', 0)
        status = data.get('health_status', 'N/A')
        sc = '#22c55e' if score >= 80 else '#ef4444'

        ram = data.get('ram', {})
        disk = data.get('disk', {})
        apache = data.get('apache', {})
        website = data.get('website', {})
        net = data.get('network', {})
        distro = data.get('distro', {})
        uptime = data.get('uptime', {})
        users = data.get('users', [])
        procs = data.get('processes', [])
        services = data.get('services', [])
        ports = data.get('listening_ports', [])

        user_rows = ''.join(
            f'<tr><td>{u["username"]}</td><td>{u["terminal"]}</td>'
            f'<td>{u["login_time"]}</td><td>{u["host"]}</td></tr>'
            for u in users
        )
        proc_rows = ''.join(
            f'<tr><td>{p["pid"]}</td><td>{p["name"]}</td>'
            f'<td>{p["memory_percent"]:.1f}%</td><td>{p["username"]}</td></tr>'
            for p in procs
        )
        svc_rows = ''.join(
            f'<tr><td>{s["name"]}</td><td>{s["label"]}</td>'
            f'<td style="color:{"#22c55e" if s["active"] else "#ef4444"};font-weight:bold;">'
            f'{"ACTIVE" if s["active"] else "INACTIVE"}</td></tr>'
            for s in services
        )
        port_rows = ''.join(
            f'<tr><td>{p["port"]}</td><td>{p["service"]}</td>'
            f'<td>{p["pid"]}</td><td style="color:#22c55e;font-weight:bold;">{p["state"]}</td></tr>'
            for p in ports
        )

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>LabGuard // Security &amp; Health Audit Report</title>
<style>
  body {{ font-family: "Inter", "Segoe UI", sans-serif; background: #08090b; color: #f0f2f5; padding: 32px; font-size: 13px; }}
  .container {{ max-width: 900px; margin: 0 auto; }}
  .mono {{ font-family: "JetBrains Mono", Consolas, monospace; }}
  h1 {{ color: #f0f2f5; border-bottom: 1px solid #232832; padding-bottom: 12px; font-size: 18px; letter-spacing: 0.05em; text-transform: uppercase; }}
  h2 {{ color: #8f96a3; margin-top: 24px; font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em; }}
  .summary-box {{ background: #101216; border: 1px solid #232832; border-radius: 5px; padding: 16px; display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }}
  .score {{ font-size: 32px; font-weight: bold; color: {sc}; }}
  .badge {{ border: 1px solid {sc}; color: {sc}; padding: 3px 10px; border-radius: 4px; font-weight: bold; font-size: 11px; }}
  .grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 16px; }}
  .card {{ background: #101216; border: 1px solid #232832; border-radius: 5px; padding: 14px; }}
  .card .lbl {{ color: #8f96a3; font-size: 11px; text-transform: uppercase; }}
  .card .val {{ font-size: 22px; font-weight: bold; margin-top: 6px; }}
  table {{ width: 100%; border-collapse: collapse; background: #101216; border: 1px solid #232832; margin-top: 8px; }}
  th {{ background: #161920; color: #8f96a3; text-align: left; padding: 8px 12px; font-size: 11px; text-transform: uppercase; border-bottom: 1px solid #232832; }}
  td {{ padding: 8px 12px; border-bottom: 1px solid #1b2029; }}
</style>
</head>
<body>
<div class="container">
  <h1>LabGuard // System Health &amp; Security Audit Report</h1>
  <div class="summary-box">
    <div>
      <div class="mono"><strong>NODE:</strong> {data.get('hostname','N/A')} | <strong>OS:</strong> {distro.get('name','N/A')}</div>
      <div class="mono" style="color:#8f96a3; margin-top:4px;">KERNEL: {distro.get('kernel','N/A')} | UPTIME: {uptime.get('formatted','N/A')} | GENERATED: {now.strftime('%Y-%m-%d %H:%M:%S')}</div>
    </div>
    <div style="text-align:right;">
      <div class="score mono">{score}/100</div>
      <span class="badge mono">{status}</span>
    </div>
  </div>

  <div class="grid">
    <div class="card"><div class="lbl mono">CPU Usage</div><div class="val mono">{data.get('cpu_usage',0):.1f}%</div></div>
    <div class="card"><div class="lbl mono">Memory (RAM)</div><div class="val mono">{ram.get('percent',0):.1f}% ({ram.get('used_gb',0)}/{ram.get('total_gb',0)} GB)</div></div>
    <div class="card"><div class="lbl mono">Root Disk (/)</div><div class="val mono">{disk.get('percent',0):.1f}% ({disk.get('used_gb',0)}/{disk.get('total_gb',0)} GB)</div></div>
  </div>

  <h2>Gateway &amp; Apache Service</h2>
  <table class="mono">
    <tr><th>Default Gateway</th><td>{data.get('gateway','N/A')}</td><th>Link Status</th><td style="color:{'#22c55e' if net.get('reachable') else '#ef4444'};font-weight:bold;">{'REACHABLE' if net.get('reachable') else 'UNREACHABLE'} ({net.get('latency_ms',0):.1f} ms, {net.get('packet_loss',0):.0f}% loss)</td></tr>
    <tr><th>Apache ({data.get('service_name','httpd')})</th><td style="color:{'#22c55e' if apache.get('running') else '#ef4444'};font-weight:bold;">{'ACTIVE' if apache.get('running') else 'INACTIVE'} (PID: {apache.get('pid') or '-'})</td><th>HTTP Probe</th><td>{website.get('message','N/A')}</td></tr>
  </table>

  <h2>Security Services &amp; Firewall</h2>
  <table class="mono"><tr><th>Service</th><th>Role</th><th>State</th></tr>{svc_rows}</table>

  <h2>Open Listening Ports</h2>
  <table class="mono"><tr><th>Port</th><th>Service</th><th>PID</th><th>State</th></tr>{port_rows}</table>

  <h2>Logged-In Users ({len(users)})</h2>
  <table class="mono"><tr><th>User</th><th>Terminal</th><th>Login Time</th><th>Source</th></tr>{user_rows}</table>

  <h2>Top Processes by RAM</h2>
  <table class="mono"><tr><th>PID</th><th>Process</th><th>RAM %</th><th>User</th></tr>{proc_rows}</table>
  <h2>SSH and file integrity findings</h2>
  <pre>{data.get('ssh_intrusions', {})}</pre>
  <pre>{data.get('fim_status', {})}</pre>
</div>
</body>
</html>"""

        with open(filepath, 'w', encoding='utf-8') as fh:
            fh.write(html)

        return filepath

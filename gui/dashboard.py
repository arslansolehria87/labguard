"""
LabGuard – Main Dashboard
============================
The primary GUI window that assembles all metric cards, data tables,
status panels, and action buttons into a modern dark-themed dashboard.

This is the heart of LabGuard's frontend — it coordinates the core
engine modules to fetch real-time data and refreshes the UI on a
configurable timer.
"""

import os
import sys
import platform
import threading
import tkinter as tk
from tkinter import messagebox

try:
    import customtkinter as ctk
    _HAS_CTK = True
except ImportError:
    _HAS_CTK = False

# Core engine imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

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

# GUI widget imports
from .themes import get_theme, level_color
from .metric_cards import MetricCard
from .data_tables import DataTable
from .log_viewer import LogViewer
from .settings_dialog import SettingsDialog
from .alert_popup import AlertPopup


class LabGuardDashboard:
    """
    Main application dashboard window.

    Builds the full GUI layout and manages the auto-refresh loop
    that keeps all metrics up to date in real time.
    """

    def __init__(self):
        # ── Initialise core services ──
        self._config = ConfigManager()
        self._logger = ActivityLogger(
            self._config.get('LOGGING', 'log_dir', fallback='logs')
        )
        self._distro = DistroDetector.detect()
        self._apache = ApacheManager(
            self._config.get('APACHE', 'service_name', fallback='auto')
        )
        self._alert_engine = AlertEngine(self._config)
        self._report_gen = ReportGenerator(
            self._config.get('REPORTS', 'report_dir', fallback='reports')
        )

        # Theme
        theme_name = self._config.get('UI', 'theme', fallback='dark')
        self._theme = get_theme(theme_name)

        # State
        self._auto_refresh = self._config.getboolean('SYSTEM', 'auto_refresh', fallback=True)
        self._refresh_interval = self._config.getint('SYSTEM', 'refresh_interval', fallback=5)
        self._refresh_job = None
        self._countdown = 0
        self._is_dark = theme_name == 'dark'

        # Latest metrics cache
        self._metrics = {}

        self._logger.info(
            f'LabGuard started – OS: {self._distro["name"]}, '
            f'Host: {SystemMonitor.get_hostname()}'
        )

        self._build_window()

    # ==================================================================
    #  WINDOW CONSTRUCTION
    # ==================================================================

    def _build_window(self) -> None:
        """Create the main CTk/Tk window and all child widgets."""
        t = self._theme

        if _HAS_CTK:
            ctk.set_appearance_mode('dark' if self._is_dark else 'light')
            ctk.set_default_color_theme('blue')
            self._root = ctk.CTk()
        else:
            self._root = tk.Tk()

        self._root.title('🛡️ LabGuard – Linux Lab Health Monitor')
        w = self._config.getint('UI', 'window_width', fallback=1280)
        h = self._config.getint('UI', 'window_height', fallback=800)
        self._root.geometry(f'{w}x{h}')
        self._root.minsize(1024, 700)
        self._root.configure(bg=t['bg'])
        self._root.protocol('WM_DELETE_WINDOW', self._on_close)

        # ── Main scrollable container ──
        self._canvas = tk.Canvas(self._root, bg=t['bg'], highlightthickness=0)
        self._scrollbar = tk.Scrollbar(self._root, orient='vertical',
                                        command=self._canvas.yview)
        self._main_frame = tk.Frame(self._canvas, bg=t['bg'])

        self._main_frame.bind('<Configure>', lambda e: self._canvas.configure(
            scrollregion=self._canvas.bbox('all')))
        self._canvas_window = self._canvas.create_window(
            (0, 0), window=self._main_frame, anchor='nw')
        self._canvas.configure(yscrollcommand=self._scrollbar.set)

        # Stretch the inner frame to canvas width
        self._canvas.bind('<Configure>', self._on_canvas_resize)

        # Mouse wheel scrolling
        self._canvas.bind_all('<MouseWheel>', self._on_mousewheel)

        self._scrollbar.pack(side='right', fill='y')
        self._canvas.pack(side='left', fill='both', expand=True)

        # Build sections top-to-bottom
        self._build_header()
        self._build_metric_cards()
        self._build_status_panels()
        self._build_data_tables()
        self._build_log_strip()
        self._build_action_bar()

    def _on_canvas_resize(self, event):
        self._canvas.itemconfig(self._canvas_window, width=event.width)

    def _on_mousewheel(self, event):
        self._canvas.yview_scroll(int(-1 * (event.delta / 120)), 'units')

    # ------------------------------------------------------------------
    #  HEADER BAR
    # ------------------------------------------------------------------

    def _build_header(self) -> None:
        t = self._theme
        header = tk.Frame(self._main_frame, bg=t['header_bg'], pady=10)
        header.pack(fill='x', padx=0)

        inner = tk.Frame(header, bg=t['header_bg'])
        inner.pack(fill='x', padx=20)

        # App name
        tk.Label(
            inner, text='🛡️ LABGUARD',
            fg=t['accent'], bg=t['header_bg'],
            font=('Segoe UI', 18, 'bold'),
        ).pack(side='left')

        # Separator
        tk.Label(inner, text='│', fg=t['border'],
                 bg=t['header_bg'], font=('Segoe UI', 16)).pack(side='left', padx=8)

        # Hostname
        hostname = SystemMonitor.get_hostname()
        tk.Label(
            inner, text=f'🖥️ {hostname}',
            fg=t['text'], bg=t['header_bg'],
            font=('Segoe UI', 12),
        ).pack(side='left')

        tk.Label(inner, text='│', fg=t['border'],
                 bg=t['header_bg'], font=('Segoe UI', 16)).pack(side='left', padx=8)

        # OS info
        mode_tag = '' if self._distro['is_linux'] else ' [DEMO]'
        tk.Label(
            inner, text=f'{self._distro["name"]}{mode_tag}',
            fg=t['text_secondary'], bg=t['header_bg'],
            font=('Segoe UI', 11),
        ).pack(side='left')

        tk.Label(inner, text='│', fg=t['border'],
                 bg=t['header_bg'], font=('Segoe UI', 16)).pack(side='left', padx=8)

        # Uptime
        self._uptime_label = tk.Label(
            inner, text='⏰ Up: ...',
            fg=t['text_secondary'], bg=t['header_bg'],
            font=('Segoe UI', 11),
        )
        self._uptime_label.pack(side='left')

        # ---- Right side ----
        # Health score badge
        self._health_badge = tk.Label(
            inner, text='  ● 100  ',
            fg='#ffffff', bg=t['success'],
            font=('Segoe UI', 13, 'bold'),
            padx=12, pady=2,
        )
        self._health_badge.pack(side='right', padx=(12, 0))

        # Theme toggle
        self._theme_btn = tk.Button(
            inner, text='🌙' if self._is_dark else '☀️',
            bg=t['button_bg'], fg=t['text'],
            font=('Segoe UI', 12), relief='flat',
            cursor='hand2', bd=0,
            command=self._toggle_theme,
        )
        self._theme_btn.pack(side='right', padx=4)

        # Auto-refresh indicator
        self._refresh_label = tk.Label(
            inner, text='⏱️ Auto: ON',
            fg=t['success'], bg=t['header_bg'],
            font=('Segoe UI', 10),
        )
        self._refresh_label.pack(side='right', padx=8)

        # Divider line
        tk.Frame(self._main_frame, bg=t['border'], height=1).pack(fill='x')

    # ------------------------------------------------------------------
    #  METRIC CARDS ROW
    # ------------------------------------------------------------------

    def _build_metric_cards(self) -> None:
        t = self._theme
        row = tk.Frame(self._main_frame, bg=t['bg'])
        row.pack(fill='x', padx=16, pady=(14, 4))

        # CPU card
        self._cpu_card = MetricCard(row, title='CPU', icon='🖥️', theme=t,
                                     show_sparkline=True, gauge_size=120)
        self._cpu_card.pack(side='left', fill='both', expand=True, padx=6)

        # RAM card
        self._ram_card = MetricCard(row, title='RAM', icon='🧠', theme=t,
                                     show_sparkline=True, gauge_size=120)
        self._ram_card.pack(side='left', fill='both', expand=True, padx=6)

        # Disk card
        self._disk_card = MetricCard(row, title='DISK', icon='💾', theme=t,
                                      show_sparkline=False, gauge_size=120)
        self._disk_card.pack(side='left', fill='both', expand=True, padx=6)

        # Health score card
        self._health_card = MetricCard(row, title='HEALTH', icon='🌡️', theme=t,
                                        show_sparkline=False, gauge_size=120)
        self._health_card.pack(side='left', fill='both', expand=True, padx=6)

    # ------------------------------------------------------------------
    #  STATUS PANELS (Router + Apache)
    # ------------------------------------------------------------------

    def _build_status_panels(self) -> None:
        t = self._theme
        row = tk.Frame(self._main_frame, bg=t['bg'])
        row.pack(fill='x', padx=16, pady=6)

        # ── Router panel ──
        router_frame = tk.Frame(row, bg=t['card_bg'], highlightbackground=t['border'],
                                highlightthickness=1, padx=16, pady=12)
        router_frame.pack(side='left', fill='both', expand=True, padx=(6, 4))

        tk.Label(router_frame, text='🌐  ROUTER CONNECTIVITY',
                 fg=t['text'], bg=t['card_bg'],
                 font=('Segoe UI', 12, 'bold')).pack(anchor='w')

        self._router_info = tk.Frame(router_frame, bg=t['card_bg'])
        self._router_info.pack(fill='x', pady=(8, 4))

        self._gw_label = self._info_row(self._router_info, 'Gateway:', '...', t)
        self._router_status = self._info_row(self._router_info, 'Status:', '...', t)
        self._latency_label = self._info_row(self._router_info, 'Latency:', '...', t)
        self._loss_label = self._info_row(self._router_info, 'Loss:', '...', t)

        tk.Button(
            router_frame, text='🔁  Test Again',
            bg=t['button_bg'], fg=t['button_text'],
            font=('Segoe UI', 10, 'bold'), relief='flat',
            cursor='hand2', padx=14, pady=4,
            activebackground=t['button_bg_hover'],
            command=self._test_router,
        ).pack(anchor='w', pady=(6, 0))

        # ── Apache panel ──
        apache_frame = tk.Frame(row, bg=t['card_bg'], highlightbackground=t['border'],
                                highlightthickness=1, padx=16, pady=12)
        apache_frame.pack(side='left', fill='both', expand=True, padx=(4, 6))

        tk.Label(apache_frame, text='🔧  APACHE WEB SERVER',
                 fg=t['text'], bg=t['card_bg'],
                 font=('Segoe UI', 12, 'bold')).pack(anchor='w')

        self._apache_info = tk.Frame(apache_frame, bg=t['card_bg'])
        self._apache_info.pack(fill='x', pady=(8, 4))

        self._svc_label = self._info_row(self._apache_info, 'Service:', self._apache.service_name, t)
        self._apache_status = self._info_row(self._apache_info, 'Status:', '...', t)
        self._web_label = self._info_row(self._apache_info, 'Website:', '...', t)
        self._port_label = self._info_row(self._apache_info, 'Port 80:', '...', t)

        tk.Button(
            apache_frame, text='🛠️  Restart & Verify',
            bg=t['button_primary_bg'], fg='#ffffff',
            font=('Segoe UI', 10, 'bold'), relief='flat',
            cursor='hand2', padx=14, pady=4,
            activebackground=t['button_primary_hover'],
            command=self._restart_apache,
        ).pack(anchor='w', pady=(6, 0))

    def _info_row(self, parent, label, value, t) -> tk.Label:
        """Helper: create a label: value row and return the value label."""
        row = tk.Frame(parent, bg=t['card_bg'])
        row.pack(fill='x', pady=1)
        tk.Label(row, text=label, fg=t['text_secondary'], bg=t['card_bg'],
                 font=('Segoe UI', 10), width=10, anchor='w').pack(side='left')
        val = tk.Label(row, text=value, fg=t['text'], bg=t['card_bg'],
                       font=('Consolas', 10, 'bold'), anchor='w')
        val.pack(side='left')
        return val

    # ------------------------------------------------------------------
    #  DATA TABLES (Users + Processes)
    # ------------------------------------------------------------------

    def _build_data_tables(self) -> None:
        t = self._theme
        row = tk.Frame(self._main_frame, bg=t['bg'])
        row.pack(fill='x', padx=16, pady=6)

        self._users_table = DataTable(
            row, title='LOGGED-IN USERS', icon='👥',
            columns=['User', 'Terminal', 'Login Time', 'Host'],
            theme=t,
        )
        self._users_table.pack(side='left', fill='both', expand=True, padx=(6, 4))

        n = self._config.getint('UI', 'top_processes', fallback=5)
        self._procs_table = DataTable(
            row, title=f'TOP {n} PROCESSES (by RAM)', icon='📈',
            columns=['PID', 'Name', 'RAM %', 'User'],
            theme=t,
        )
        self._procs_table.pack(side='left', fill='both', expand=True, padx=(4, 6))

    # ------------------------------------------------------------------
    #  RECENT LOG STRIP
    # ------------------------------------------------------------------

    def _build_log_strip(self) -> None:
        t = self._theme
        frame = tk.Frame(self._main_frame, bg=t['card_bg'],
                         highlightbackground=t['border'], highlightthickness=1)
        frame.pack(fill='x', padx=22, pady=6)

        hdr = tk.Frame(frame, bg=t['card_bg'])
        hdr.pack(fill='x', padx=12, pady=(10, 4))

        tk.Label(hdr, text='📜  RECENT ACTIVITY LOG', fg=t['text'],
                 bg=t['card_bg'], font=('Segoe UI', 12, 'bold')).pack(side='left')

        tk.Button(
            hdr, text='View All ▸',
            bg=t['card_bg'], fg=t['accent'],
            font=('Segoe UI', 10, 'bold'), relief='flat',
            cursor='hand2', bd=0,
            command=self._open_log_viewer,
        ).pack(side='right')

        self._log_text = tk.Text(
            frame, height=5, bg=t['bg'], fg=t['text'],
            font=('Consolas', 10), relief='flat', padx=12, pady=6,
            state='disabled', wrap='word',
            insertbackground=t['text'],
            selectbackground=t['accent'],
        )
        self._log_text.pack(fill='x', padx=10, pady=(0, 10))

        # Tag colours
        self._log_text.tag_configure('info', foreground=t['text'])
        self._log_text.tag_configure('warning', foreground=t['warning'])
        self._log_text.tag_configure('error', foreground=t['danger'])
        self._log_text.tag_configure('time', foreground=t['text_muted'])

    # ------------------------------------------------------------------
    #  ACTION BAR
    # ------------------------------------------------------------------

    def _build_action_bar(self) -> None:
        t = self._theme
        bar = tk.Frame(self._main_frame, bg=t['bg'], pady=10)
        bar.pack(fill='x', padx=22)

        btn_style = dict(
            font=('Segoe UI', 11, 'bold'), relief='flat',
            cursor='hand2', padx=16, pady=6,
        )

        tk.Button(
            bar, text='🔄  Refresh All',
            bg=t['accent'], fg='#ffffff',
            activebackground=t['accent_hover'],
            command=self._manual_refresh,
            **btn_style,
        ).pack(side='left', padx=4)

        tk.Button(
            bar, text='📄  Export Report (TXT)',
            bg=t['button_bg'], fg=t['button_text'],
            activebackground=t['button_bg_hover'],
            command=lambda: self._export_report('txt'),
            **btn_style,
        ).pack(side='left', padx=4)

        tk.Button(
            bar, text='🌐  Export Report (HTML)',
            bg=t['button_bg'], fg=t['button_text'],
            activebackground=t['button_bg_hover'],
            command=lambda: self._export_report('html'),
            **btn_style,
        ).pack(side='left', padx=4)

        tk.Button(
            bar, text='📜  Full Logs',
            bg=t['button_bg'], fg=t['button_text'],
            activebackground=t['button_bg_hover'],
            command=self._open_log_viewer,
            **btn_style,
        ).pack(side='left', padx=4)

        tk.Button(
            bar, text='⚙️  Settings',
            bg=t['button_bg'], fg=t['button_text'],
            activebackground=t['button_bg_hover'],
            command=self._open_settings,
            **btn_style,
        ).pack(side='left', padx=4)

        # Auto-refresh toggle
        self._auto_btn = tk.Button(
            bar,
            text='⏸️  Pause Auto' if self._auto_refresh else '▶️  Resume Auto',
            bg=t['warning'] if self._auto_refresh else t['success'],
            fg='#ffffff',
            activebackground=t['warning'],
            command=self._toggle_auto_refresh,
            **btn_style,
        )
        self._auto_btn.pack(side='right', padx=4)

        # Countdown label
        self._countdown_label = tk.Label(
            bar, text='',
            fg=t['text_muted'], bg=t['bg'],
            font=('Segoe UI', 10),
        )
        self._countdown_label.pack(side='right', padx=8)

    # ==================================================================
    #  DATA COLLECTION & UI UPDATE
    # ==================================================================

    def _collect_and_update(self) -> None:
        """Gather all metrics from the core engine and update every widget."""
        # ── System metrics (psutil – fast) ──
        cpu = SystemMonitor.get_cpu_usage(interval=0.3)
        ram = SystemMonitor.get_ram_usage()
        disk = SystemMonitor.get_disk_usage()
        uptime = SystemMonitor.get_uptime()
        users = UserTracker.get_logged_in_users()
        n = self._config.getint('UI', 'top_processes', fallback=5)
        procs = ProcessAnalyzer.get_top_processes(n=n)

        # ── Apache status ──
        apache_st = self._apache.get_status()
        website_url = self._config.get('APACHE', 'lab_website_url',
                                        fallback='http://127.0.0.1/')
        website = self._apache.verify_website(website_url,
                      timeout=self._config.getint('APACHE', 'http_timeout', fallback=3))
        port80 = self._apache.check_port_80()

        # ── Network ──
        router_ip_cfg = self._config.get('NETWORK', 'router_ip', fallback='auto')
        if router_ip_cfg == 'auto':
            gateway = NetworkTester.get_default_gateway()
        else:
            gateway = router_ip_cfg

        ping_count = self._config.getint('NETWORK', 'ping_count', fallback=3)
        ping_timeout = self._config.getint('NETWORK', 'ping_timeout', fallback=2)
        net_result = NetworkTester.ping_host(
            gateway or '192.168.1.1', count=ping_count, timeout=ping_timeout
        )

        # ── Alerts & Health Score ──
        metrics_for_alert = {
            'cpu_usage': cpu,
            'ram': ram,
            'disk': disk,
            'apache': apache_st,
            'network': net_result,
        }
        evaluation = self._alert_engine.evaluate_all(metrics_for_alert)

        # Cache for report export
        self._metrics = {
            'hostname': SystemMonitor.get_hostname(),
            'distro': self._distro,
            'uptime': uptime,
            'cpu_usage': cpu,
            'ram': ram,
            'disk': disk,
            'apache': apache_st,
            'website': website,
            'network': net_result,
            'gateway': gateway,
            'service_name': self._apache.service_name,
            'users': users,
            'processes': procs,
            'health_score': evaluation['health_score'],
            'health_status': evaluation['health_status'],
            'alerts': evaluation['alerts'],
        }

        t = self._theme

        # ── Update header ──
        self._uptime_label.configure(text=f'⏰ Up: {uptime["formatted"]}')
        score = evaluation['health_score']
        sc = evaluation['health_color']
        self._health_badge.configure(text=f'  ● {score}  ', bg=sc)

        # ── Update metric cards ──
        cpu_level = self._alert_engine.get_level(cpu, 'cpu')
        self._cpu_card.update_value(
            cpu, 100, '%',
            subtitle=f'{SystemMonitor.get_cpu_count()} cores',
            level=cpu_level,
        )

        ram_level = self._alert_engine.get_level(ram['percent'], 'ram')
        self._ram_card.update_value(
            ram['percent'], 100, '%',
            subtitle=f'{ram["used_gb"]} / {ram["total_gb"]} GB',
            level=ram_level,
        )

        disk_level = self._alert_engine.get_level(disk['percent'], 'disk')
        self._disk_card.update_value(
            disk['percent'], 100, '%',
            subtitle=f'{disk["used_gb"]} / {disk["total_gb"]} GB',
            level=disk_level,
        )

        h_level = 'normal' if score >= 90 else ('warning' if score >= 70 else 'critical')
        self._health_card.update_value(
            score, 100, '',
            subtitle=evaluation['health_status'],
            level=h_level,
        )

        # ── Update router panel ──
        self._gw_label.configure(text=gateway or 'N/A')
        if net_result['reachable']:
            self._router_status.configure(text='🟢 REACHABLE', fg=t['success'])
        else:
            self._router_status.configure(text='🔴 UNREACHABLE', fg=t['danger'])
        self._latency_label.configure(text=f'{net_result["latency_ms"]:.1f} ms')
        self._loss_label.configure(text=f'{net_result["packet_loss"]:.0f}%')

        # ── Update apache panel ──
        if apache_st['running']:
            self._apache_status.configure(
                text=f'🟢 RUNNING (PID {apache_st["pid"]})', fg=t['success'])
        else:
            self._apache_status.configure(text='🔴 STOPPED', fg=t['danger'])

        if website['reachable']:
            self._web_label.configure(
                text=f'🟢 HTTP {website["status_code"]} ({website["response_time_ms"]}ms)',
                fg=t['success'])
        else:
            self._web_label.configure(text='🔴 UNREACHABLE', fg=t['danger'])

        self._port_label.configure(
            text='LISTENING' if port80 else 'NOT LISTENING',
            fg=t['success'] if port80 else t['danger'],
        )

        # ── Update data tables ──
        user_rows = [
            [u['username'], u['terminal'], u['login_time'], u['host']]
            for u in users
        ]
        self._users_table.update_data(user_rows)

        proc_rows = [
            [str(p['pid']), p['name'], f'{p["memory_percent"]:.1f}%', p['username']]
            for p in procs
        ]
        self._procs_table.update_data(proc_rows)

        # ── Update log strip ──
        recent = self._logger.get_recent_logs(n=5)
        self._log_text.configure(state='normal')
        self._log_text.delete('1.0', 'end')
        for entry in reversed(recent):
            ts = entry['timestamp']
            lvl = entry['level']
            msg = entry['message']
            tag = lvl.lower() if lvl.lower() in ('warning', 'error') else 'info'
            icon = {'INFO': '✅', 'WARNING': '⚠️', 'ERROR': '🔴'}.get(lvl, 'ℹ️')
            self._log_text.insert('end', f'🕐 {ts}  {icon}  ', 'time')
            self._log_text.insert('end', f'{msg}\n', tag)
        self._log_text.configure(state='disabled')

        # ── Log alerts ──
        for alert in evaluation['alerts']:
            if alert['level'] == 'critical':
                self._logger.error(f'{alert["metric"]}: {alert["message"]}')
            elif alert['level'] == 'warning':
                self._logger.warning(f'{alert["metric"]}: {alert["message"]}')

        self._logger.info('System scan completed')

    # ==================================================================
    #  AUTO-REFRESH ENGINE
    # ==================================================================

    def _start_auto_refresh(self) -> None:
        """Begin the auto-refresh countdown loop."""
        if not self._auto_refresh:
            return
        self._countdown = self._refresh_interval
        self._tick()

    def _tick(self) -> None:
        """Countdown tick — refresh at zero, otherwise schedule next tick."""
        if not self._auto_refresh:
            return

        if self._countdown <= 0:
            self._do_refresh()
            self._countdown = self._refresh_interval
        else:
            self._countdown_label.configure(
                text=f'Next refresh in: {self._countdown}s')

        self._countdown -= 1
        self._refresh_job = self._root.after(1000, self._tick)

    def _do_refresh(self) -> None:
        """Run data collection in a background thread to keep UI responsive."""
        threading.Thread(target=self._threaded_refresh, daemon=True).start()

    def _threaded_refresh(self) -> None:
        """Collect data and schedule UI update on the main thread."""
        try:
            self._collect_and_update()
        except Exception as exc:
            self._logger.error(f'Refresh error: {exc}')

    # ==================================================================
    #  USER ACTIONS
    # ==================================================================

    def _manual_refresh(self) -> None:
        self._logger.info('Manual refresh triggered')
        AlertPopup.toast(self._root, 'Refreshing all metrics…', 'info',
                         duration=1500, theme=self._theme)
        self._do_refresh()

    def _test_router(self) -> None:
        self._logger.info('Router connectivity test initiated')
        AlertPopup.toast(self._root, 'Testing router connectivity…', 'info',
                         duration=2000, theme=self._theme)

        def _run():
            router_ip_cfg = self._config.get('NETWORK', 'router_ip', fallback='auto')
            gw = router_ip_cfg if router_ip_cfg != 'auto' else NetworkTester.get_default_gateway()
            result = NetworkTester.ping_host(gw or '192.168.1.1')

            t = self._theme
            self._gw_label.configure(text=gw or 'N/A')
            if result['reachable']:
                self._router_status.configure(text='🟢 REACHABLE', fg=t['success'])
                self._logger.info(
                    f'Router ping: {gw} – {result["latency_ms"]:.1f}ms, '
                    f'{result["packet_loss"]:.0f}% loss')
            else:
                self._router_status.configure(text='🔴 UNREACHABLE', fg=t['danger'])
                self._logger.error(f'Router {gw} unreachable')
            self._latency_label.configure(text=f'{result["latency_ms"]:.1f} ms')
            self._loss_label.configure(text=f'{result["packet_loss"]:.0f}%')

        threading.Thread(target=_run, daemon=True).start()

    def _restart_apache(self) -> None:
        self._logger.info('Apache recovery initiated')
        AlertPopup.toast(self._root, 'Restarting Apache…', 'warning',
                         duration=3000, theme=self._theme)

        def _run():
            t = self._theme
            result = self._apache.restart()
            if result['success']:
                self._logger.info(result['message'])
                self._apache_status.configure(text='🟢 RUNNING', fg=t['success'])

                # Verify website
                url = self._config.get('APACHE', 'lab_website_url',
                                       fallback='http://127.0.0.1/')
                web = self._apache.verify_website(url)
                if web['reachable']:
                    self._web_label.configure(
                        text=f'🟢 HTTP {web["status_code"]} ({web["response_time_ms"]}ms)',
                        fg=t['success'])
                    self._logger.info(f'Website verified: {web["message"]}')
                    AlertPopup.toast(self._root, 'Apache restarted & website verified! ✅',
                                     'success', theme=t)
                else:
                    self._web_label.configure(text='🔴 UNREACHABLE', fg=t['danger'])
                    self._logger.warning(f'Website check failed after restart: {web["message"]}')
            else:
                self._logger.error(result['message'])
                self._apache_status.configure(text='🔴 RESTART FAILED', fg=t['danger'])
                AlertPopup.toast(self._root, f'Apache restart failed!', 'critical', theme=t)

        threading.Thread(target=_run, daemon=True).start()

    def _export_report(self, fmt: str = 'txt') -> None:
        if not self._metrics:
            self._do_refresh()

        try:
            if fmt == 'html':
                path = self._report_gen.generate_html(self._metrics)
            else:
                path = self._report_gen.generate_txt(self._metrics)

            self._logger.info(f'Health report exported: {path}')
            AlertPopup.show_success(
                self._root, 'Report Exported',
                f'Report saved to:\n{path}', theme=self._theme)
        except Exception as exc:
            self._logger.error(f'Report export failed: {exc}')
            AlertPopup.show_error(
                self._root, 'Export Failed',
                str(exc), theme=self._theme)

    def _open_log_viewer(self) -> None:
        LogViewer(self._root, self._logger, theme=self._theme)

    def _open_settings(self) -> None:
        SettingsDialog(self._root, self._config,
                       on_save=self._on_settings_saved, theme=self._theme)

    def _on_settings_saved(self) -> None:
        self._refresh_interval = self._config.getint('SYSTEM', 'refresh_interval', fallback=5)
        self._logger.info('Settings updated and saved')
        AlertPopup.toast(self._root, 'Settings saved ✅', 'success', theme=self._theme)

    def _toggle_auto_refresh(self) -> None:
        t = self._theme
        self._auto_refresh = not self._auto_refresh
        if self._auto_refresh:
            self._auto_btn.configure(text='⏸️  Pause Auto', bg=t['warning'])
            self._refresh_label.configure(text='⏱️ Auto: ON', fg=t['success'])
            self._start_auto_refresh()
            self._logger.info('Auto-refresh enabled')
        else:
            self._auto_btn.configure(text='▶️  Resume Auto', bg=t['success'])
            self._refresh_label.configure(text='⏱️ Auto: OFF', fg=t['danger'])
            self._countdown_label.configure(text='Paused')
            if self._refresh_job:
                self._root.after_cancel(self._refresh_job)
                self._refresh_job = None
            self._logger.info('Auto-refresh paused')

    def _toggle_theme(self) -> None:
        self._is_dark = not self._is_dark
        new_theme = 'dark' if self._is_dark else 'light'
        self._config.set('UI', 'theme', new_theme)
        self._config.save()
        self._logger.info(f'Theme switched to {new_theme}')
        AlertPopup.toast(self._root, f'Theme → {new_theme.title()} (restart to apply fully)',
                         'info', theme=self._theme)

    def _on_close(self) -> None:
        self._logger.info('LabGuard shutting down')
        if self._refresh_job:
            self._root.after_cancel(self._refresh_job)
        self._root.destroy()

    # ==================================================================
    #  RUN
    # ==================================================================

    def run(self) -> None:
        """Start LabGuard: initial scan then enter the main event loop."""
        # Initial data load
        self._do_refresh()
        # Start auto-refresh
        self._start_auto_refresh()
        # Enter GUI event loop
        self._root.mainloop()

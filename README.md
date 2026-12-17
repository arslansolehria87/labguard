# LabGuard v2 — upgraded web console

## Start on Linux
Run `sudo bash setup_linux.sh` from a regular user account in a disposable lab VM, then `python3 labguard_server.py` without sudo. Open the printed loopback URL and use username `admin` and the random session password printed in the terminal. Restart the server to rotate credentials; browser Basic authentication may cache credentials.

On Windows, install dependencies and run `python labguard_server.py`. Linux services are simulated; host telemetry may be real.

Safety limits: live firewall changes are disabled pending a restricted privileged helper; process termination is limited to owned sleep processes. SSH log access may be unavailable. Sidebar links navigate dashboard sections, not separate applications. The desktop GUI is legacy and not covered by the web security changes. Do not expose the server remotely.

## Original project documentation

# 🛡️ LabGuard v2.0

## Linux Lab Health Monitoring & Service Recovery System

> **Course:** System & Network Administration (SNA)  
> **Author:** Arslan (CEO HexaSolv)  
> **Platform:** Red Hat Linux (CentOS / RHEL), Ubuntu

---

## 📖 Overview

**LabGuard** is a professional-grade, GUI-based tool designed for university lab administrators. It provides real-time health monitoring, automated Apache service recovery, network diagnostics, and comprehensive audit logging — all through a sleek, modern dark-themed dashboard.

### Key Capabilities

| Feature | Description |
|---------|-------------|
| 🖥️ System Overview | Hostname, OS version, kernel, uptime |
| 🧠 RAM Monitoring | Usage gauge with low-memory alerts |
| 💾 Disk Monitoring | Root partition usage with warnings |
| 📊 CPU Monitoring | Real-time usage with history sparkline |
| 🌐 Router Connectivity | Ping tests with latency & packet loss |
| 🔧 Apache Recovery | Detect → Restart → Verify website |
| 👥 User Tracking | Active sessions with login details |
| 📈 Top Processes | Heaviest 5 processes by RAM usage |
| 🌡️ Health Score | Composite 0–100 health rating |
| 📝 Activity Logging | Timestamped audit trail |
| 📄 Report Export | TXT & HTML health reports |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or later
- Oracle VirtualBox with CentOS or Ubuntu installed
- Desktop environment (GNOME / KDE) for GUI

### Installation (Linux)

```bash
# 1. Copy the LabGuard folder into your Linux VM

# 2. Run the automated setup script
cd LabGuard/
chmod +x setup_linux.sh
sudo ./setup_linux.sh

# 3. Launch LabGuard
python3 labguard_gui.py
```

### Windows Demo Mode

The GUI can also be run on Windows for testing and demonstration purposes:

```powershell
cd LabGuard
pip install -r requirements.txt
python labguard_gui.py
```

> On Windows, LabGuard runs in **Demo Mode** with simulated system data so you can preview the full GUI without a Linux environment.

---

## 📂 Project Structure

```
LabGuard/
├── labguard_gui.py          # Main entry point
├── config.ini               # Configuration file
├── requirements.txt         # Python dependencies
├── setup_linux.sh           # One-click Linux setup
├── README.md                # This file
│
├── core/                    # Backend engine modules
│   ├── config_manager.py    # Configuration loader
│   ├── distro_detector.py   # OS auto-detection
│   ├── system_monitor.py    # CPU, RAM, Disk metrics
│   ├── network_tester.py    # Router ping & interfaces
│   ├── apache_manager.py    # Apache status & recovery
│   ├── user_tracker.py      # Logged-in user sessions
│   ├── process_analyzer.py  # Top processes by RAM
│   ├── alert_engine.py      # Thresholds & health score
│   ├── activity_logger.py   # Audit trail logging
│   └── report_generator.py  # TXT & HTML report export
│
├── gui/                     # Frontend dashboard widgets
│   ├── themes.py            # Dark / Light themes
│   ├── circular_gauge.py    # Animated gauge widget
│   ├── sparkline.py         # Mini history chart
│   ├── metric_cards.py      # Dashboard metric cards
│   ├── data_tables.py       # Scrollable data tables
│   ├── log_viewer.py        # Activity log browser
│   ├── settings_dialog.py   # Preferences window
│   ├── alert_popup.py       # Toast & popup alerts
│   └── dashboard.py         # Main dashboard window
│
├── logs/                    # Activity log files
└── reports/                 # Exported health reports
```

---

## 🎨 Screenshots

### Dashboard (Dark Theme)
The main dashboard displays all metrics at a glance with animated gauges, live sparklines, and colour-coded alerts.

### Apache Recovery
One-click Apache restart with automatic HTTP verification — the star feature for the SNA demo.

---

## ⚙️ Configuration

Edit `config.ini` to customise thresholds, network settings, and UI preferences:

```ini
[THRESHOLDS]
ram_warning = 75
ram_critical = 90
disk_warning = 80
disk_critical = 95
cpu_warning = 85
cpu_critical = 95

[NETWORK]
router_ip = auto
ping_count = 3

[APACHE]
service_name = auto
lab_website_url = http://127.0.0.1/

[SYSTEM]
refresh_interval = 5
auto_refresh = true
```

---

## 🌡️ Health Score Algorithm

The composite health score (0–100) is calculated as:

```
Score = (CPU × 0.20) + (RAM × 0.25) + (Disk × 0.20)
      + (Apache × 0.20) + (Network × 0.15)

Each sub-score:
  Below warning threshold → 100
  At warning threshold    → 50
  At critical threshold   → 10
  Service DOWN            → 0

Grades:
  90–100 → 🟢 HEALTHY
  70–89  → 🟡 FAIR
  50–69  → 🟠 DEGRADED
   0–49  → 🔴 CRITICAL
```

---

## 🔧 Technology Stack

| Component | Technology |
|-----------|-----------|
| Language | Python 3.8+ |
| GUI | CustomTkinter |
| System Metrics | psutil |
| Networking | subprocess (ping), urllib |
| Logging | Python logging module |
| Configuration | configparser |
| Reports | Built-in TXT/HTML generator |

---

## 📄 License

This project is developed for academic purposes as part of the SNA course curriculum.

---

*Built with ❤️ by Arslan (HexaSolv) + Alex (AI Architect)*

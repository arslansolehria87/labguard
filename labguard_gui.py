#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════╗
║  🛡️  LabGuard v2.0                                      ║
║  Linux Lab Health Monitoring & Service Recovery System   ║
║                                                          ║
║  Author : Arslan (CEO HexaSolv)                          ║
║  Course : System & Network Administration (SNA)          ║
║  Usage  : python3 labguard_gui.py                        ║
╚══════════════════════════════════════════════════════════╝

Entry point for the LabGuard application.
Launches the GUI dashboard with all monitoring modules.
"""

import sys
import os

# Ensure the LabGuard root is on the Python path
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT_DIR)

# Create required directories
for d in ('logs', 'reports'):
    os.makedirs(os.path.join(ROOT_DIR, d), exist_ok=True)


def main():
    """Launch the LabGuard GUI dashboard."""
    print()
    print('  ╔══════════════════════════════════════════════╗')
    print('  ║   🛡️  LabGuard v2.0                          ║')
    print('  ║   Linux Lab Health Monitoring System         ║')
    print('  ║   Starting dashboard ...                     ║')
    print('  ╚══════════════════════════════════════════════╝')
    print()

    try:
        from gui.dashboard import LabGuardDashboard
        app = LabGuardDashboard()
        app.run()
    except ImportError as exc:
        print(f'[ERROR] Missing dependency: {exc}')
        print()
        print('Please install required packages:')
        print('  pip3 install -r requirements.txt')
        print()
        print('Or install manually:')
        print('  pip3 install customtkinter psutil Pillow')
        sys.exit(1)
    except Exception as exc:
        print(f'[ERROR] LabGuard failed to start: {exc}')
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()

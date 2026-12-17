#!/bin/bash
# ============================================================
#  LabGuard – One-Click Linux Setup Script
#  ============================================================
#  Installs all dependencies, configures Apache, creates a
#  sample lab website, and sets up passwordless restart for
#  the LabGuard tool.
#
#  Usage:
#    chmod +x setup_linux.sh
#    sudo ./setup_linux.sh
# ============================================================

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'  # No Colour

echo ""
echo -e "${BLUE}╔══════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   🛡️  LabGuard – Linux Setup Script              ║${NC}"
echo -e "${BLUE}║   Automated environment configuration            ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════╝${NC}"
echo ""

# --- Must run as root ---
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}[ERROR] Please run as root:  sudo ./setup_linux.sh${NC}"
    exit 1
fi

# --- Detect distro ---
if [ -f /etc/os-release ]; then
    . /etc/os-release
    DISTRO_ID="${ID}"
    DISTRO_NAME="${PRETTY_NAME}"
else
    echo -e "${RED}[ERROR] Cannot detect distribution (/etc/os-release missing)${NC}"
    exit 1
fi

echo -e "${GREEN}[INFO] Detected OS: ${DISTRO_NAME}${NC}"
echo ""

# --- Install packages based on distro ---
case "$DISTRO_ID" in
    centos|rhel|rocky|almalinux|ol)
        APACHE_SVC="httpd"
        FIREWALL="firewalld"
        echo -e "${YELLOW}[STEP 1/6] Installing packages (yum/dnf)...${NC}"
        if command -v dnf &> /dev/null; then
            dnf install -y httpd python3 python3-pip python3-tkinter
        else
            yum install -y httpd python3 python3-pip python3-tkinter
        fi
        ;;
    ubuntu|debian|linuxmint|pop)
        APACHE_SVC="apache2"
        FIREWALL="ufw"
        echo -e "${YELLOW}[STEP 1/6] Installing packages (apt)...${NC}"
        apt update -y
        apt install -y apache2 python3 python3-pip python3-tk
        ;;
    fedora)
        APACHE_SVC="httpd"
        FIREWALL="firewalld"
        echo -e "${YELLOW}[STEP 1/6] Installing packages (dnf)...${NC}"
        dnf install -y httpd python3 python3-pip python3-tkinter
        ;;
    *)
        echo -e "${RED}[ERROR] Unsupported distro: ${DISTRO_ID}${NC}"
        echo "Supported: CentOS, RHEL, Rocky, Ubuntu, Debian, Fedora"
        exit 1
        ;;
esac
echo -e "${GREEN}[OK] System packages installed.${NC}"

# --- Install Python dependencies ---
echo ""
echo -e "${YELLOW}[STEP 2/6] Installing Python dependencies...${NC}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [[ "$FIREWALL" == ufw ]]; then
    apt install -y python3-psutil
else
    dnf install -y python3-psutil
fi
# Optional desktop GUI dependencies can be installed in a user virtualenv.
echo -e "${GREEN}[OK] Python packages installed.${NC}"

# --- Enable and start Apache ---
echo ""
echo -e "${YELLOW}[STEP 3/6] Enabling and starting Apache (${APACHE_SVC})...${NC}"
systemctl enable "${APACHE_SVC}"
systemctl start "${APACHE_SVC}"
echo -e "${GREEN}[OK] ${APACHE_SVC} is running.${NC}"

# --- Create sample lab website ---
echo ""
echo -e "${YELLOW}[STEP 4/6] Creating sample lab website...${NC}"
if [ ! -e /var/www/html/index.html ]; then
cat > /var/www/html/index.html <<'WEBPAGE'
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>LabGuard - University Lab Portal</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #0d1117 0%, #161b22 100%);
            color: #e6edf3;
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .container {
            text-align: center;
            padding: 48px;
            background: rgba(22, 27, 34, 0.9);
            border: 1px solid #30363d;
            border-radius: 16px;
            max-width: 600px;
        }
        .shield { font-size: 64px; margin-bottom: 16px; }
        h1 { color: #58a6ff; margin-bottom: 8px; font-size: 28px; }
        p { color: #8b949e; margin-bottom: 6px; }
        .status {
            display: inline-block;
            background: #238636;
            color: #fff;
            padding: 6px 20px;
            border-radius: 20px;
            font-weight: bold;
            margin-top: 16px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="shield">🛡️</div>
        <h1>LabGuard – University Lab Portal</h1>
        <p>Computer Lab Management System</p>
        <p>System & Network Administration Project</p>
        <div class="status">● Status: Online</div>
        <p style="margin-top: 20px; color: #484f58; font-size: 13px;">
            Monitored by LabGuard v2.0
        </p>
    </div>
</body>
</html>
WEBPAGE
fi
echo -e "${GREEN}[OK] Lab website created at /var/www/html/index.html${NC}"

# --- Configure firewall ---
echo ""
echo -e "${YELLOW}[STEP 5/6] Configuring firewall for HTTP (port 80)...${NC}"
case "$FIREWALL" in
    firewalld)
        if systemctl is-active --quiet firewalld; then
            firewall-cmd --permanent --add-service=http
            firewall-cmd --reload
            echo -e "${GREEN}[OK] firewalld: HTTP allowed.${NC}"
        else
            echo -e "${YELLOW}[SKIP] firewalld is not running.${NC}"
        fi
        ;;
    ufw)
        if ufw status | grep -q "active"; then
            ufw allow 80/tcp
            echo -e "${GREEN}[OK] ufw: port 80 allowed.${NC}"
        else
            echo -e "${YELLOW}[SKIP] ufw is not active.${NC}"
        fi
        ;;
esac

# --- Configure sudoers for passwordless Apache restart ---
echo ""
echo -e "${YELLOW}[STEP 6/6] Configuring passwordless Apache restart...${NC}"
SUDOERS_FILE="/etc/sudoers.d/labguard"
LAB_USER="${SUDO_USER:-}"
if [[ -z "$LAB_USER" || "$LAB_USER" == root || ! "$LAB_USER" =~ ^[a-zA-Z_][a-zA-Z0-9_-]*$ ]]; then
    echo "Run setup using sudo from a regular user account"; exit 1
fi
SYSTEMCTL="$(command -v systemctl)"
TMP_RULE="$(mktemp)"
printf '%s ALL=(root) NOPASSWD: %s restart %s\n' "$LAB_USER" "$SYSTEMCTL" "$APACHE_SVC" > "$TMP_RULE"
visudo -cf "$TMP_RULE"
install -m 0440 "$TMP_RULE" "$SUDOERS_FILE"
rm -f "$TMP_RULE"
echo -e "${GREEN}[OK] Sudoers configured: ${SUDOERS_FILE}${NC}"

# --- Done ---
echo ""
echo -e "${BLUE}╔══════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   ✅  Setup Complete!                             ║${NC}"
echo -e "${BLUE}╠══════════════════════════════════════════════════╣${NC}"
echo -e "${BLUE}║                                                  ║${NC}"
echo -e "${BLUE}║   To launch Modern Dashboard (Recommended):      ║${NC}"
echo -e "${BLUE}║     cd ${SCRIPT_DIR}${NC}"
echo -e "${BLUE}║     python3 labguard_server.py                   ║${NC}"
echo -e "${BLUE}║   (Or Classic Desktop GUI: python3 labguard_gui.py) ║${NC}"
echo -e "${BLUE}║                                                  ║${NC}"
echo -e "${BLUE}║   Lab Website:  http://localhost/                 ║${NC}"
echo -e "${BLUE}║   Apache:       systemctl status ${APACHE_SVC}${NC}"
echo -e "${BLUE}║                                                  ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════╝${NC}"
echo ""

#!/usr/bin/env bash
# ==============================================================================
# AWS EC2 Installer for FTP Home Directory MRTG Monitor (Python 3.6+ / Bash)
# Automatically uses Python 3.6+ (ftp_home_monitor.py + SQLite3) when python3
# is installed on AWS, with Pure Bash fallback support.
# ==============================================================================
set -euo pipefail

INSTALL_DIR="/opt/ftp-home-monitor"
CONF_DIR="/etc/ftp-home-monitor"
CONF_FILE="${CONF_DIR}/config.env"
DATA_DIR="/var/lib/ftp-home-monitor"
BUNDLE_DIR="${DATA_DIR}/bundle"
BUNDLE_TAR="${DATA_DIR}/ftp-monitor-bundle.tar.gz"
CRON_FILE="/etc/cron.d/ftp-home-monitor"

if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
    echo "[ERROR] Please run as root: sudo ./install.sh"
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo ">>> Installing FTP Home Directory MRTG Monitor..."
mkdir -p "$INSTALL_DIR" "$CONF_DIR" "$DATA_DIR" "$BUNDLE_DIR"

cp -f "${SCRIPT_DIR}/ftp_home_monitor.py" "${INSTALL_DIR}/ftp_home_monitor.py"
cp -f "${SCRIPT_DIR}/ftp_home_monitor.sh" "${INSTALL_DIR}/ftp_home_monitor.sh"
chmod 0755 "${INSTALL_DIR}/ftp_home_monitor.py" "${INSTALL_DIR}/ftp_home_monitor.sh"

if command -v python3 >/dev/null 2>&1; then
    PY_VER="$(python3 -c 'import sys; print("{0}.{1}".format(sys.version_info[0], sys.version_info[1]))' 2>/dev/null || echo "3.x")"
    echo " [OK] Detected Python ${PY_VER} -> Using Python + SQLite3 backend (ftp_home_monitor.py)"
    RUNNER_CMD="/usr/bin/env python3 ${INSTALL_DIR}/ftp_home_monitor.py"
    MAIN_BIN="${INSTALL_DIR}/ftp_home_monitor.py"
elif command -v python >/dev/null 2>&1; then
    PY_VER="$(python -c 'import sys; print("{0}.{1}".format(sys.version_info[0], sys.version_info[1]))' 2>/dev/null || echo "2.x")"
    echo " [OK] Detected Python ${PY_VER} -> Using Python + SQLite3 backend (ftp_home_monitor.py)"
    RUNNER_CMD="/usr/bin/env python ${INSTALL_DIR}/ftp_home_monitor.py"
    MAIN_BIN="${INSTALL_DIR}/ftp_home_monitor.py"
else
    echo " [INFO] python3/python not found -> Falling back to Pure Bash backend (ftp_home_monitor.sh)"
    RUNNER_CMD="${INSTALL_DIR}/ftp_home_monitor.sh"
    MAIN_BIN="${INSTALL_DIR}/ftp_home_monitor.sh"
fi

if [[ ! -f "$CONF_FILE" ]]; then
    cp -f "${SCRIPT_DIR}/config.env.example" "$CONF_FILE"
    chmod 0640 "$CONF_FILE"
    echo " [OK] Created default configuration at ${CONF_FILE}"
else
    echo " [INFO] Keeping existing configuration at ${CONF_FILE}"
fi

# Allow non-root SSH user (e.g. ec2-user/rocky/alma) to read the generated bundle/tar via SCP
chmod 0755 "$DATA_DIR" "$BUNDLE_DIR"

# Install 5-minute MRTG-style polling cron job
cat > "$CRON_FILE" <<EOF
# Poll FTP home directories every 5 minutes and package bundle dir + tar.gz
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
*/5 * * * * root (${RUNNER_CMD} -c ${CONF_FILE} && chmod -R a+rX ${BUNDLE_DIR} ${BUNDLE_TAR}) >> /var/log/ftp-home-monitor.log 2>&1
EOF
chmod 0644 "$CRON_FILE"
chown root:root "$CRON_FILE" 2>/dev/null || true
restorecon "$CRON_FILE" 2>/dev/null || true
echo " [OK] Installed 5-minute cron schedule: ${CRON_FILE}"

ln -sf "$MAIN_BIN" /usr/local/bin/ftp-home-monitor

echo ">>> Running initial scan and packaging bundle + tar.gz..."
$RUNNER_CMD -c "$CONF_FILE"
chmod -R a+rX "$BUNDLE_DIR" "$BUNDLE_TAR" 2>/dev/null || true
$RUNNER_CMD -c "$CONF_FILE" --status

cat <<EOF

================================================================================
 AWS Collector Installation Complete! (Python 3.6+ & SQLite3 Backend)
================================================================================
 Every 5 minutes, AWS updates both:
   1. Bundle Directory : ${BUNDLE_DIR}/ (index.html, data.json, ftp_growth.db)
   2. Single Tar File  : ${BUNDLE_TAR}

 Quick CLI check on AWS:
   sudo ftp-home-monitor --status

 On your On-Prem AlmaLinux 8.10 machine, pull & unpack with:
   AWS_HOST="ec2-user@<AWS_IP>" SSH_KEY="~/.ssh/id_rsa" ./pull_and_render.sh
================================================================================
EOF

#!/usr/bin/env bash
# ==============================================================================
# On-Premises AlmaLinux 8.10 Pull & Display Script
# - Pulls the pre-packaged MRTG bundle (.tar.gz or directory) from the AWS FTP
#   server via SCP / Rsync and extracts it directly into your local AlmaLinux
#   HTML directory (e.g. /var/www/html/ftp-monitor).
# - Does NOT require running any Python collector on the AlmaLinux side!
# ==============================================================================
set -euo pipefail

# --- Configuration (Override via environment variables or edit directly) ---
AWS_HOST="${AWS_HOST:-ec2-user@YOUR_AWS_EC2_IP}"
SSH_KEY="${SSH_KEY:-}"
SSH_PORT="${SSH_PORT:-22}"

# Mode: "tar" (pulls single ftp-monitor-bundle.tar.gz) or "dir" (rsyncs bundle folder)
PULL_MODE="${PULL_MODE:-tar}"

# Remote paths on AWS FTP server
REMOTE_BUNDLE_TAR="${REMOTE_BUNDLE_TAR:-/var/lib/ftp-home-monitor/ftp-monitor-bundle.tar.gz}"
REMOTE_BUNDLE_DIR="${REMOTE_BUNDLE_DIR:-/var/lib/ftp-home-monitor/bundle/}"

# Local target directory on AlmaLinux 8.10 where HTML files will be displayed/served
LOCAL_HTML_DIR="${LOCAL_HTML_DIR:-/var/www/html/ftp-monitor}"

# --- Execution ---
mkdir -p "$LOCAL_HTML_DIR"

SSH_OPTS=(-p "$SSH_PORT" -o BatchMode=yes -o StrictHostKeyChecking=accept-new)
SCP_OPTS=(-P "$SSH_PORT" -o BatchMode=yes -o StrictHostKeyChecking=accept-new)
if [[ -n "$SSH_KEY" ]]; then
    SSH_OPTS+=(-i "$SSH_KEY")
    SCP_OPTS+=(-i "$SSH_KEY")
fi

if [[ "$PULL_MODE" == "tar" ]]; then
    # Optimization: Check remote tar.gz mtime first to avoid redundant AWS outbound data transfer
    STATE_FILE="${LOCAL_HTML_DIR}/.last_remote_mtime"
    REMOTE_MTIME="$(ssh "${SSH_OPTS[@]}" "$AWS_HOST" "stat -c %Y '${REMOTE_BUNDLE_TAR}' 2>/dev/null || echo 0" || echo 0)"
    if [[ -f "$STATE_FILE" && -f "${LOCAL_HTML_DIR}/index.html" && "$REMOTE_MTIME" != "0" ]]; then
        LAST_MTIME="$(cat "$STATE_FILE" 2>/dev/null || echo "")"
        if [[ "$REMOTE_MTIME" == "$LAST_MTIME" ]]; then
            echo "[SKIP] ($(date '+%F %T')) Remote bundle unchanged (mtime=${REMOTE_MTIME}); 0 bytes transferred."
            exit 0
        fi
    fi

    TMP_TAR="$(mktemp /tmp/ftp-monitor-bundle.XXXXXX.tar.gz)"
    trap 'rm -f "$TMP_TAR"' EXIT

    echo ">>> [1/2] Pulling lightweight bundle tar from AWS (${AWS_HOST}:${REMOTE_BUNDLE_TAR})..."
    scp -C "${SCP_OPTS[@]}" "${AWS_HOST}:${REMOTE_BUNDLE_TAR}" "$TMP_TAR"

    echo ">>> [2/2] Safely extracting MRTG HTML bundle to ${LOCAL_HTML_DIR}..."
    tar -xzf "$TMP_TAR" --no-same-owner --no-same-permissions -C "$LOCAL_HTML_DIR"
    [[ "$REMOTE_MTIME" != "0" ]] && echo "$REMOTE_MTIME" > "$STATE_FILE"
else
    echo ">>> [1/1] Delta-syncing bundle directory from AWS (${AWS_HOST}:${REMOTE_BUNDLE_DIR}) to ${LOCAL_HTML_DIR}..."
    rsync -az --exclude="ftp_growth.db" --exclude="data.json" --delete -e "ssh ${SSH_OPTS[*]}" "${AWS_HOST}:${REMOTE_BUNDLE_DIR}" "${LOCAL_HTML_DIR}/"
fi

chmod -R a+rX "$LOCAL_HTML_DIR" 2>/dev/null || true
echo "[OK] ($(date '+%F %T')) Updated MRTG HTML dashboard at: ${LOCAL_HTML_DIR}/index.html"

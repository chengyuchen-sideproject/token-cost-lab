# FTP Home Directory MRTG-Style Growth Monitor (AWS EC2 Python 3.6+ -> On-Prem AlmaLinux 8.10)

An **MRTG-inspired** directory capacity & file-count growth monitor built for AWS EC2 FTP servers running **Python 3.6+** (zero third-party pip packages required; uses standard library `sqlite3`, `os.scandir`, `tarfile`, etc., plus an optional Pure Bash fallback `ftp_home_monitor.sh`).

Just like classic **MRTG (Multi Router Traffic Grapher)** polls network traffic every 5 minutes and renders **Daily / Weekly / Monthly / Yearly** green-area & blue-line graphs, `ftp_home_monitor.py` scans your FTP home directories (`/home/<ftp_user>`) every 5 minutes, stores RRD-style compacted time-series data in SQLite (`ftp_growth.db`), and packages a self-contained HTML bundle & `.tar.gz` archive for your On-Premises **AlmaLinux 8.10** host to pull and display.

---

## Key Features

1. **Interactive Classic MRTG 4-Period Graphs**:
   - **Daily Graph** (5-minute resolution, last 48 hours)
   - **Weekly Graph** (last 8 days)
   - **Monthly Graph** (last 35 days)
   - **Yearly Graph** (daily rollups, last 400 days)
   - **Green Filled Area** = Directory Capacity (MB/GB/TB) | **Blue Line** = File Count (`Max / Avg / Current` legend under each chart)
   - **Hover Crosshair & Tooltip**: Move your mouse over any chart to inspect the exact timestamp (`YYYY-MM-DD HH:MM`), capacity, file count, and delta from the previous sample.
   - **Drag-to-Zoom Interval Selection**: Click and drag horizontally across any chart to isolate and zoom into a specific time window (with dynamic Y-axis scaling and interval growth calculation). Double-click or click **"重置區間"** to reset.
2. **Per-User FTP Directory Tracking, IT Cross-Directory Account Classification & ProFTPD Audit Drill-Down**:
   - Tracks every `/home/<user>` directory individually and automatically classifies accounts into **`📁 一般 FTP 專屬目錄`** vs **`🛠️ IT 專屬帳號 (跨目錄上傳權限)`**.
   - **Automatic IT Cross-Directory Account Detection**:
     - Automatically detects IT accounts that can upload to every FTP directory via:
       1. `/etc/passwd` or ProFTPD `AuthUserFile` accounts whose home directory is set to `FTP_ROOT` itself (e.g. `/home` or `/data/ftp_home`) or has UID 0.
       2. ProFTPD `DefaultRoot ~ !group` / `DefaultRoot /home group` / `AllowUser` / `AllowGroup` and vsftpd `chroot_list`.
       3. Multi-directory group permissions (`/etc/group`) or POSIX ACLs (`getfacl`).
       4. ProFTPD logs (`xferlog`, `proftpd.log`, `access.log`, `sftp.log`) showing cross-directory uploads/operations, or explicit `IT_USERS` in `config.env`.
     - Cross-directory uploads by IT accounts are linked to **both** the target FTP directory (showing `🛠️ <it_account> [IT 專屬]` as the actor) and the IT account's own audit log (showing `📁 目錄: <target_dir>`).
   - Displays **24h / 7d / 30d growth deltas** (`+GB / -GB`), percentage share of total FTP storage, and **Last Login Time / Client IP**.
   - Click directly on any **username** or **"📊 圖表與紀錄"** button to open the user's MRTG growth graph alongside a searchable table of their recent **Login Time, Actor Account, Client IP, Action, Target Directory, and File Path/Size**.
3. **Capacity Forecasting ("Days Until Disk Full")**:
   - Automatically calculates remaining days before the disk fills up based on the 24h / 7d growth rate.
4. **AWS CloudWatch & Webhook Alerts (Optional)**:
   - Can push `FTPTotalBytes`, `FTPTotalFiles`, `FTPGrowth24hBytes`, and `DiskUsagePercent` directly to **AWS CloudWatch** (`Custom/FTPHomeMonitor`).
   - Supports Slack / Discord / Teams / Custom Webhook alerts when disk usage or 24-hour growth exceeds your threshold.
5. **Python 3.6+ Standard Library Compatible**:
   - Fully compatible with Python 3.6+ on AWS Linux / RHEL / CentOS / AlmaLinux (`sqlite3`, `os.scandir`, `shutil`, `tarfile`), requiring zero `pip install`.

---

## Architecture (AWS Headless Bundle -> On-Prem AlmaLinux 8.10 HTML Display)

1. **On AWS FTP Server (No Python / No Web Server / No HTTP Port Required)**:
   - Runs `/opt/ftp-home-monitor/ftp_home_monitor.sh` every 5 minutes via Cron.
   - Scans `/home/<user>`, updates historical time-series data (`system_samples.tsv` & `user_samples.tsv`), and packages everything into:
     - **A self-contained directory**: `/var/lib/ftp-home-monitor/bundle/` (`index.html`, `data.json`, `*.tsv`)
     - **A single compressed archive**: `/var/lib/ftp-home-monitor/ftp-monitor-bundle.tar.gz`
2. **On On-Premises AlmaLinux 8.10**:
   - Periodically pulls `ftp-monitor-bundle.tar.gz` (or rsyncs the `bundle/` directory) over SSH/SCP using `pull_and_render.sh` and extracts it into `/var/www/html/ftp-monitor/`.
   - Open `/var/www/html/ftp-monitor/index.html` directly in a browser or serve it via internal Nginx/Apache on AlmaLinux 8.10!

---

## Step 1: Install on AWS EC2 FTP Server

```bash
chmod +x install.sh
sudo ./install.sh
```

### Configuration (`/etc/ftp-home-monitor/config.env`)

```ini
FTP_ROOT="/home"
EXCLUDE_DIRS="lost+found,ec2-user,ubuntu,centos,admin,Rocky"
DB_PATH="/var/lib/ftp-home-monitor/ftp_growth.db"
HTML_DIR="/var/lib/ftp-home-monitor/bundle"
BUNDLE_TAR="/var/lib/ftp-home-monitor/ftp-monitor-bundle.tar.gz"
DAILY_GROWTH_WARN_MB=10240
ENABLE_CLOUDWATCH="false"
```

---

## Step 2: Pull & Display on On-Premises AlmaLinux 8.10

Copy `pull_and_render.sh` to your AlmaLinux 8.10 host (e.g., `/opt/ftp-home-monitor/pull_and_render.sh`):

```bash
chmod +x /opt/ftp-home-monitor/pull_and_render.sh

# Test pulling the tar.gz bundle from AWS and extracting to /var/www/html/ftp-monitor
AWS_HOST="ec2-user@<AWS_IP>" \
SSH_KEY="/root/.ssh/aws_ftp.pem" \
LOCAL_HTML_DIR="/var/www/html/ftp-monitor" \
/opt/ftp-home-monitor/pull_and_render.sh
```
*(Set `PULL_MODE="dir"` if you prefer `rsync` over pulling the `.tar.gz` archive.)*

### Automate every 5 minutes on AlmaLinux 8.10 (`/etc/cron.d/pull-ftp-monitor`)

```cron
*/5 * * * * root AWS_HOST="ec2-user@<AWS_IP>" SSH_KEY="/root/.ssh/aws_ftp.pem" LOCAL_HTML_DIR="/var/www/html/ftp-monitor" /opt/ftp-home-monitor/pull_and_render.sh >> /var/log/pull-ftp-monitor.log 2>&1
```

### Terminal & Demo Commands

- **Terminal CLI Status Table (on AWS)**:
  ```bash
  sudo ftp-home-monitor --status
  ```
- **Preview with 35 Days of Demo Data (Pure Bash)**:
  ```bash
  ./ftp_home_monitor.sh --demo --data-dir ./demo_data --html-dir ./demo_bundle --bundle-tar ./demo-bundle.tar.gz
  ```

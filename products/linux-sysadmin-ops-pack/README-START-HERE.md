# Linux SysAdmin Automation & Identity Ops Pack (v1.0)
# Linux 企業網管自動化與身分認證維運工具包（SysAdminPlaybook 出品）

Two battle-tested, zero-dependency production tools for RHEL / CentOS / Rocky / AlmaLinux / Oracle Linux (EL7, EL8, EL9) and AWS EC2 Linux administrators.

---

## 📦 What's Included

### 1. `01-freeipa-manager/` — FreeIPA Quick Manager & Best Practice Auditor (v2.0)
- **`freeipa_manager.sh`**: Menu-driven & cron-friendly Bash toolkit for EL7 / EL8 / EL9.
  - **Live Status Dashboard**: `ipactl`, NTP/Chrony sync, SSSD/Certmonger, ports, certificate expiry (sorted soonest first), live replication agreements, topology, and `ipa-healthcheck`.
  - **Backup & Export**: Full / online-data / offline-data backups, `.tar.gz` + SHA256 + optional GPG export, automated retention purge, and cron installer.
  - **Restore & Maintenance**: Pre-flight checks, safety backup, SSSD cache flush, forced cert renewal, and last-24h error inspection.
  - **Best-Practice Auditor (`--audit`)**: Checks platform, DNS/firewall, 389-ds tuning, replication, certs/crypto, and DR—outputs a score + copy-paste remediation commands.

### 2. `02-ftp-home-monitor/` — MRTG-Style FTP Home Directory Growth & Audit Monitor
- **`ftp_home_monitor.py`** (Python 3.6+ standard library, zero `pip install`) & **`ftp_home_monitor.sh`** (Pure Bash fallback).
  - **Classic MRTG 4-Period Interactive Graphs**: Daily (5-min), Weekly, Monthly, Yearly capacity + file count charts with hover tooltips & drag-to-zoom.
  - **IT Cross-Directory Account Detection**: Auto-classifies normal FTP directories vs. IT admin accounts across `/etc/passwd`, ProFTPD (`AuthUserFile` / `DefaultRoot`), vsftpd, POSIX ACLs, and transfer logs.
  - **Capacity Forecasting**: Automatically estimates **"Days Until Disk Full"** based on 24h / 7d growth.
  - **Headless Bundle → On-Prem Display**: Generates a self-contained HTML bundle + `.tar.gz` archive; pull to your internal admin workstation or AlmaLinux server with `pull_and_render.sh` or `pull_and_render.ps1`.
  - **Optional Alerts**: AWS CloudWatch custom metrics + Slack / Discord / Teams webhook alerts.

---

## ⚡ Quickstart

### FreeIPA Manager
```bash
cd 01-freeipa-manager
sed -i 's/\r$//' freeipa_manager.sh
chmod +x freeipa_manager.sh
sudo ./freeipa_manager.sh                 # Interactive menu
sudo ./freeipa_manager.sh --audit         # Automated best-practice audit
```

### FTP Home Monitor
```bash
cd 02-ftp-home-monitor
chmod +x install.sh
sudo ./install.sh
```
See each subfolder's `README.md` for full flags, cron examples, and configuration options.

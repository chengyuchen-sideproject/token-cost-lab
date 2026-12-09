# Gumroad Listing Copy — Linux SysAdmin Automation & Identity Ops Pack ($24)

## Product Title
**Linux SysAdmin Automation & Identity Ops Pack — FreeIPA Manager/Auditor + MRTG-Style FTP Disk Growth Monitor**

## Pricing Tiers
- **Tier 1 — Standard Toolkit (`$24 USD`)**: Full source code (`freeipa_manager.sh`, `ftp_home_monitor.py`, `ftp_home_monitor.sh`, installers, pull/render scripts, docs & lifetime v1.x updates).
- **Tier 2 — Done-For-You / Team License (`$99 USD`)**: Team-wide commercial license + 1 custom setup review (customizing `config.env`, cron schedules, webhook/CloudWatch alerts, or FreeIPA audit remediation checklist for your EL7/8/9 environment).

## Suggested Gumroad URL Slug
`linux-sysadmin-ops-pack`

---

## Description (Bilingual EN + 繁體中文 — Ready to Paste)

### 🇬🇧 English — Battle-Tested, Zero-Dependency Linux Ops Tools for EL7 / EL8 / EL9 & AWS

Tired of cobbling together fragile one-liners every time a FreeIPA certificate is about to expire or an FTP server disk silently hits 99% at 3 AM?

Built by **SysAdminPlaybook**, this pack bundles **two production-grade, zero-dependency automation toolkits** you can deploy in 5 minutes on RHEL, CentOS, Rocky, AlmaLinux, Oracle Linux, or Amazon Linux—without installing a single third-party `pip` package or heavy monitoring agent.

**What's Inside:**
1. **🛡️ FreeIPA Quick Manager & Best-Practice Auditor (EL7 / EL8 / EL9)**
   - Interactive menu + cron-friendly CLI (`--status`, `--audit`, `--backup`).
   - Instant status dashboard: `ipactl`, NTP/Chrony, SSSD/Certmonger, soonest-expiring certs, live replication agreements & `ipa-healthcheck`.
   - Automated backups with `.tar.gz` + SHA256 + optional GPG encryption & retention purge.
   - Full Best-Practice Security & 389-ds Auditor that outputs a health score + copy-paste fix commands.
2. **📊 MRTG-Style FTP Home Directory Growth & ProFTPD Audit Monitor**
   - Pure Python 3.6+ stdlib (`sqlite3`, `os.scandir`) + Pure Bash fallback (`ftp_home_monitor.sh`).
   - Generates self-contained interactive **Daily / Weekly / Monthly / Yearly MRTG graphs** (capacity + file count) with drag-to-zoom and **"Days Until Disk Full"** forecasting.
   - Automatically detects IT cross-directory accounts & parses ProFTPD/vsftpd logs for per-user drill-down audits.
   - Includes `install.sh`, `config.env.example`, `pull_and_render.sh` (Linux), `pull_and_render.ps1` (Windows), plus optional AWS CloudWatch & Slack/Teams webhook alerts.

**Zero pip dependencies. 100% readable Bash & Python source code. Company expense-report friendly.**

---

### 🇹🇼 繁體中文 — 零相依、開箱即用的企業級 Linux 網管自動化工具包

專為 RHEL / CentOS / Rocky / AlmaLinux / AWS EC2 系統管理員打造，一次帶走兩套可直接上線 Production 的實戰工具：

1. **🛡️ FreeIPA 快速維運與最佳實踐稽核腳本（支援 EL7 / EL8 / EL9）**：
   - 支援互動選單與 Cron 自動化巡檢（狀態儀表板、憑證到期預警、複製狀態、備份/還原含 SHA256/GPG、389-ds 與資安最佳實踐評分與一鍵修復指令）。
2. **📊 MRTG 風格 FTP 家目錄容量成長與稽核監控器**：
   - 零外部套件（Python 3.6+ 內建標準庫，另附純 Bash 版），每 5 分鐘掃描並繪製日／週／月／年互動成長圖表、自動預估磁碟爆滿天數、自動辨識 IT 跨目錄權限帳號與 ProFTPD 上傳紀錄，並附跨機拉取腳本與 CloudWatch／Webhook 告警。

👉 Click **I want this!** to download instantly and save hours of manual Linux troubleshooting.

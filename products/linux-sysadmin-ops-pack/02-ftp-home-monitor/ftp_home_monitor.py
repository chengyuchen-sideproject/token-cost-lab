#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
FTP Home Directory Growth Monitor (MRTG-Style Collector & Dashboard Generator)
- Fully compatible with Python 2.6, Python 2.7, and Python 3.6+ (Zero external dependencies).
- Scans FTP home directories, records historical capacity & file counts,
  calculates growth rates (per hour / 24h / 7d / 30d), and renders a static
  MRTG-style HTML dashboard with Day / Week / Month / Year trend graphs.
- Optional AWS CloudWatch metric publishing and webhook alerts.
"""
from __future__ import division, print_function, unicode_literals

import calendar
import datetime
import errno
import fnmatch
import io
import json
import optparse
import os
import re
import shutil
import socket
import sqlite3
import stat
import subprocess
import sys
import tarfile
import time

try:
    from urllib.request import Request as UrlRequest, urlopen as url_open
except ImportError:
    from urllib2 import Request as UrlRequest, urlopen as url_open

try:
    text_type = unicode
except NameError:
    text_type = str


def _html_escape(val):
    s = text_type(val if val is not None else "")
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )


def _safe_print(text=""):
    """Print text to stdout without crashing on latin-1/ascii locale terminals."""
    s = text_type(text)
    try:
        sys.stdout.write(s + "\n")
    except UnicodeEncodeError:
        enc = getattr(sys.stdout, "encoding", None) or "ascii"
        safe_bytes = s.encode(enc, "replace")
        if hasattr(sys.stdout, "buffer"):
            sys.stdout.buffer.write(safe_bytes + b"\n")
        else:
            sys.stdout.write(safe_bytes.decode(enc, "replace") + "\n")


def _makedirs(path):
    if not path or os.path.isdir(path):
        return
    try:
        os.makedirs(path)
    except OSError as e:
        if e.errno != errno.EEXIST or not os.path.isdir(path):
            raise


def _atomic_replace(src, dst):
    if hasattr(os, "replace"):
        os.replace(src, dst)
    else:
        if os.name == "nt" and os.path.exists(dst):
            try:
                os.remove(dst)
            except OSError:
                pass
        os.rename(src, dst)


def _dt_to_epoch(dt):
    return int(time.mktime(dt.timetuple()))


def _disk_usage(path):
    if hasattr(shutil, "disk_usage"):
        du = shutil.disk_usage(path)
        return int(du.total), int(du.used), int(du.free)
    if hasattr(os, "statvfs"):
        st = os.statvfs(path)
        total = int(st.f_blocks) * int(st.f_frsize)
        free = int(st.f_bavail) * int(st.f_frsize)
        used = (int(st.f_blocks) - int(st.f_bfree)) * int(st.f_frsize)
        return total, used, free
    return 0, 0, 0


def _fmt_int_commas(n):
    try:
        val = int(n)
    except (ValueError, TypeError):
        return "0"
    neg = val < 0
    s = str(abs(val))
    parts = []
    while s:
        parts.append(s[-3:])
        s = s[:-3]
    res = ",".join(reversed(parts))
    return ("-" + res) if neg else res


def load_env_config(config_path):
    cfg = {
        "FTP_ROOT": "/home",
        "EXCLUDE_DIRS": "lost+found,ec2-user,ubuntu,centos,rocky,alma,ssm-user",
        "IT_USERS": "",
        "DB_PATH": "/var/lib/ftp-home-monitor/ftp_growth.db",
        "HTML_DIR": "/var/lib/ftp-home-monitor/bundle",
        "BUNDLE_TAR": "/var/lib/ftp-home-monitor/ftp-monitor-bundle.tar.gz",
        "BUNDLE_INCLUDE_DATA_JSON": "false",
        "BUNDLE_INCLUDE_DB": "false",
        "RAW_RETENTION_DAYS": "35",
        "PROFTPD_LOG_PATHS": "/var/log/proftpd/proftpd.log,/var/log/proftpd/xferlog,/var/log/proftpd/access.log,/var/log/proftpd/auth.log,/var/log/proftpd/sftp.log,/var/log/xferlog,/var/log/messages,/var/log/secure",
        "MAX_EVENTS_PER_USER": "30",
        "DISK_USAGE_WARN_PCT": "80",
        "DISK_USAGE_CRIT_PCT": "90",
        "DAILY_GROWTH_WARN_MB": "10240",
        "ENABLE_CLOUDWATCH": "false",
        "CLOUDWATCH_NAMESPACE": "Custom/FTPHomeMonitor",
        "AWS_REGION": "ap-northeast-1",
        "ALERT_WEBHOOK_URL": "",
    }
    if config_path and os.path.isfile(config_path):
        with io.open(config_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                if k.startswith("export "):
                    k = k[len("export "):].strip()
                v = v.strip()
                if v[:1] in ("'", '"') and v[0] in v[1:]:
                    v = v[1:v.index(v[0], 1)]
                else:
                    v = v.split(" #", 1)[0].strip()
                cfg[k] = v
    return cfg


def init_db(db_path):
    _makedirs(os.path.dirname(os.path.abspath(db_path)))
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
    except sqlite3.Error:
        pass
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS system_samples (
            ts INTEGER PRIMARY KEY,
            ftp_total_bytes INTEGER NOT NULL,
            ftp_total_files INTEGER NOT NULL,
            fs_total_bytes INTEGER NOT NULL,
            fs_used_bytes INTEGER NOT NULL,
            fs_free_bytes INTEGER NOT NULL
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS user_samples (
            ts INTEGER NOT NULL,
            username TEXT NOT NULL,
            bytes INTEGER NOT NULL,
            files INTEGER NOT NULL,
            PRIMARY KEY (ts, username)
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            val TEXT NOT NULL
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS user_events (
            ts INTEGER NOT NULL,
            event_time TEXT NOT NULL,
            username TEXT NOT NULL,
            ip TEXT NOT NULL,
            action TEXT NOT NULL,
            detail TEXT NOT NULL,
            PRIMARY KEY (ts, username, ip, action, detail)
        );
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_user_ts ON user_samples(username, ts);")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_event_user_ts ON user_events(username, ts DESC);")
    conn.commit()
    return conn


_MONTH_MAP = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}


def _parse_log_timestamp(line, now_dt):
    """Extracts (unix_ts, 'YYYY-MM-DD HH:MM:SS') from common ProFTPD / xferlog / syslog lines."""
    # 1. ISO or YYYY-MM-DD HH:MM:SS
    m_iso = re.match(r"^\s*(\d{4}-\d{2}-\d{2})[T\s](\d{2}:\d{2}:\d{2})", line)
    if m_iso:
        dt_str = "{0} {1}".format(m_iso.group(1), m_iso.group(2))
        try:
            dt = datetime.datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
            return _dt_to_epoch(dt), dt_str
        except ValueError:
            pass

    # 2. Apache / ProFTPD ExtendedLog style: [19/Nov/2026:21:05:12 +0800]
    m_ext = re.search(r"\[(\d{2})/([A-Z][a-z]{2})/(\d{4}):(\d{2}:\d{2}:\d{2})", line)
    if m_ext:
        day, mon_s, yr, tm_s = int(m_ext.group(1)), m_ext.group(2), int(m_ext.group(3)), m_ext.group(4)
        mon = _MONTH_MAP.get(mon_s, 1)
        dt_str = "{0:04d}-{1:02d}-{2:02d} {3}".format(yr, mon, day, tm_s)
        try:
            dt = datetime.datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
            return _dt_to_epoch(dt), dt_str
        except ValueError:
            pass

    # 3. xferlog style: Thu Nov 19 21:05:12 2026 ...
    m_xfer = re.match(r"^[A-Z][a-z]{2}\s+([A-Z][a-z]{2})\s+(\d+)\s+(\d{2}:\d{2}:\d{2})\s+(\d{4})\b", line)
    if m_xfer:
        mon_s, day, tm_s, yr = m_xfer.group(1), int(m_xfer.group(2)), m_xfer.group(3), int(m_xfer.group(4))
        mon = _MONTH_MAP.get(mon_s, 1)
        dt_str = "{0:04d}-{1:02d}-{2:02d} {3}".format(yr, mon, day, tm_s)
        try:
            dt = datetime.datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
            return _dt_to_epoch(dt), dt_str
        except ValueError:
            pass

    # 4. Syslog style: Nov 19 21:05:12 ...
    m_sys = re.match(r"^([A-Z][a-z]{2})\s+(\d+)\s+(\d{2}:\d{2}:\d{2})\b", line)
    if m_sys:
        mon_s, day, tm_s = m_sys.group(1), int(m_sys.group(2)), m_sys.group(3)
        mon = _MONTH_MAP.get(mon_s, now_dt.month)
        yr = now_dt.year
        if mon > now_dt.month + 1:
            yr -= 1
        dt_str = "{0:04d}-{1:02d}-{2:02d} {3}".format(yr, mon, day, tm_s)
        try:
            dt = datetime.datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
            return _dt_to_epoch(dt), dt_str
        except ValueError:
            pass

    return 0, ""


def _extract_proftpd_ip(line):
    """Extracts client IPv4/IPv6 address from ProFTPD log lines without matching proftpd[PID]."""
    m_client = re.search(
        r"\([^\)]*\[(?:::ffff:)?(\d{1,3}(?:\.\d{1,3}){3}|[0-9a-fA-F]*:[0-9a-fA-F:]+)\]\)",
        line,
    )
    if m_client:
        return m_client.group(1)
    m_br = re.search(
        r"\[(?:::ffff:)?(\d{1,3}(?:\.\d{1,3}){3}|[0-9a-fA-F]*:[0-9a-fA-F:]+)\]",
        line,
    )
    if m_br:
        return m_br.group(1)
    m_ip = re.search(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b", line)
    if m_ip:
        return m_ip.group(1)
    return "-"


def _parse_ftp_roots(ftp_root_cfg):
    """Parses comma-separated FTP_ROOT directories (e.g. '/home,/data/ftp_home')."""
    roots = []
    for r in (ftp_root_cfg or "/home").split(","):
        r = r.strip()
        if r and r not in roots:
            roots.append(r)
    return roots or ["/home"]


_SYS_IGNORE_USERS = set([
    "root", "bin", "daemon", "adm", "lp", "sync", "shutdown", "halt", "mail",
    "operator", "games", "ftp", "nobody", "nfsnobody", "dbus", "polkitd", "sshd",
    "postfix", "chrony", "tcpdump", "tss", "rpc", "rpcuser", "ec2-user", "ubuntu",
    "centos", "rocky", "alma", "almalinux", "ssm-user", "cloud-user", "apache",
    "nginx", "mysql", "postgres", "redis", "mongod", "zabbix", "nrpe", "ntp",
    "saslauth", "mailnull", "smmsp", "vc", "vcsa", "abrt", "haldaemon", "gdm",
    "avahi", "pcap", "systemd-network", "systemd-resolve", "systemd-bus-proxy",
    "clevis", "cockpit-ws", "sssd", "unbound", "rngd", "lost+found",
])


def _norm_posix(p):
    if not p:
        return ""
    s = os.path.normpath(p).replace("\\", "/")
    if len(s) > 1:
        s = s.rstrip("/")
    return s


def _detect_it_accounts_and_user_map(cfg, ftp_roots, known_dirs, conn=None):
    """
    Builds:
      1) u_map: login username -> single home directory name under FTP_ROOT
      2) it_accounts: username -> {"scope": ..., "reason": ..., "home_dir": ...}
         Detects IT / Cross-Directory FTP accounts via:
         - Explicit IT_USERS config (exact or wildcard patterns)
         - /etc/passwd & ProFTPD AuthUserFile users whose home directory IS an FTP_ROOT (e.g. /home)
           or parent of FTP_ROOT, or non-root accounts with UID 0
         - ProFTPD DefaultRoot exceptions (DefaultRoot ~ !group / DefaultRoot /home group) & AllowUser/AllowGroup
         - vsftpd chroot_list
         - /etc/group & AuthGroupFile multi-directory group membership (>= 2 FTP user groups)
         - POSIX ACL (getfacl) cross-directory write permissions
         - Directory symlinks pointing across multiple FTP directories
         - Historical cross-directory upload records persisted in SQLite meta ('it_account:<user>')
    """
    if isinstance(ftp_roots, (str, text_type)):
        ftp_roots = _parse_ftp_roots(ftp_roots)
    known_set = set(known_dirs or [])
    u_map = dict((d, d) for d in known_set)
    it_accounts = {}

    norm_roots = [_norm_posix(r) for r in ftp_roots if r]
    root_prefixes = [r.rstrip("/") + "/" for r in norm_roots]
    default_scope = ", ".join(norm_roots) if norm_roots else "/home"

    def _add_it(uname, scope, reason, home_dir=""):
        if not uname or uname in ("-", "UNKNOWN"):
            return
        if uname not in it_accounts:
            it_accounts[uname] = {
                "username": uname,
                "scope": scope or default_scope,
                "reason": reason,
                "home_dir": home_dir or scope or default_scope,
            }

    # 1. Explicit IT_USERS from config.env
    raw_it_cfg = cfg.get("IT_USERS", "") if cfg else ""
    it_patterns = [x.strip() for x in raw_it_cfg.split(",") if x.strip()]
    for pat in it_patterns:
        if "*" not in pat and "?" not in pat and "[" not in pat:
            _add_it(pat, default_scope, "設定檔指定 IT 專屬帳號 (IT_USERS)")
        else:
            for d in known_set:
                if fnmatch.fnmatchcase(d.lower(), pat.lower()):
                    _add_it(d, default_scope, "符合設定檔 IT 帳號規則 ({0})".format(pat))

    # 2. Parse ProFTPD / vsftpd config files for AuthUserFile, DefaultRoot exceptions, AllowUser/AllowGroup
    passwd_files = ["/etc/passwd", "/etc/proftpd/ftpd.passwd", "/etc/ftpd.passwd"]
    group_files = ["/etc/group", "/etc/proftpd/ftpd.group", "/etc/ftpd.group"]
    it_groups = {}

    proftpd_confs = ["/etc/proftpd.conf", "/etc/proftpd/proftpd.conf"]
    conf_d = "/etc/proftpd/conf.d"
    if os.path.isdir(conf_d):
        try:
            for fn in sorted(os.listdir(conf_d)):
                if fn.endswith(".conf"):
                    proftpd_confs.append(os.path.join(conf_d, fn))
        except OSError:
            pass

    for pconf in proftpd_confs:
        if not os.path.isfile(pconf):
            continue
        try:
            with io.open(pconf, "r", encoding="utf-8", errors="replace") as f:
                in_root_dir_block = False
                for raw_line in f:
                    line = raw_line.split("#", 1)[0].strip()
                    if not line:
                        continue
                    tokens = line.split()
                    if not tokens:
                        continue
                    kw = tokens[0].lower()
                    if kw == "authuserfile" and len(tokens) >= 2:
                        af = tokens[1].strip("'\"")
                        if af not in passwd_files:
                            passwd_files.append(af)
                    elif kw == "authgroupfile" and len(tokens) >= 2:
                        gf = tokens[1].strip("'\"")
                        if gf not in group_files:
                            group_files.append(gf)
                    elif kw == "defaultroot" and len(tokens) >= 2:
                        droot = _norm_posix(tokens[1].strip("'\""))
                        grp_expr = " ".join(tokens[2:]) if len(tokens) >= 3 else ""
                        if droot == "~" and grp_expr:
                            for g_tok in grp_expr.replace(",", " ").split():
                                g_tok = g_tok.strip()
                                if g_tok.startswith("!") and len(g_tok) > 1:
                                    gname = g_tok[1:].strip()
                                    it_groups[gname] = "ProFTPD DefaultRoot 跨目錄豁免群組 (!{0})".format(gname)
                        elif droot in norm_roots or droot == "/":
                            if grp_expr:
                                for g_tok in grp_expr.replace(",", " ").split():
                                    g_tok = g_tok.strip()
                                    if g_tok and not g_tok.startswith("!"):
                                        it_groups[g_tok] = "ProFTPD DefaultRoot 根目錄權限 ({0})".format(droot)
                                        _add_it(g_tok, droot, "ProFTPD DefaultRoot 根目錄權限 ({0})".format(droot))
                    elif kw.startswith("<directory") and len(tokens) >= 2:
                        dpath = _norm_posix(tokens[1].rstrip(">").strip("'\"*"))
                        if dpath in norm_roots or dpath == "/":
                            in_root_dir_block = True
                    elif kw.startswith("</directory"):
                        in_root_dir_block = False
                    elif in_root_dir_block and kw in ("allowuser", "allowgroup") and len(tokens) >= 2:
                        for item in " ".join(tokens[1:]).replace(",", " ").split():
                            item = item.strip()
                            if not item or item.startswith("!"):
                                continue
                            if kw == "allowuser":
                                _add_it(item, default_scope, "ProFTPD Directory AllowUser 跨目錄權限")
                            else:
                                it_groups[item] = "ProFTPD Directory AllowGroup 跨目錄權限 ({0})".format(item)
        except OSError:
            pass

    vsftpd_chroot = "/etc/vsftpd/chroot_list"
    if os.path.isfile(vsftpd_chroot):
        try:
            with io.open(vsftpd_chroot, "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    u = line.split("#", 1)[0].strip()
                    if u and u not in _SYS_IGNORE_USERS and not u.lower().startswith("systemd-"):
                        _add_it(u, default_scope, "vsftpd chroot_list 跨目錄存取權限")
        except OSError:
            pass

    # 3. Parse /etc/passwd and ProFTPD AuthUserFile(s)
    passwd_users = {}
    for pf in passwd_files:
        if not os.path.isfile(pf):
            continue
        is_virtual = os.path.basename(pf) != "passwd"
        try:
            with io.open(pf, "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or ":" not in line:
                        continue
                    parts = line.split(":")
                    if len(parts) < 6:
                        continue
                    uname = parts[0].strip()
                    if not uname:
                        continue
                    try:
                        uid = int(parts[2].strip())
                    except ValueError:
                        uid = -1
                    try:
                        gid = int(parts[3].strip())
                    except ValueError:
                        gid = -1
                    homedir = _norm_posix(parts[5].strip())
                    shell = parts[6].strip() if len(parts) >= 7 else ""
                    passwd_users[uname] = {
                        "uid": uid,
                        "gid": gid,
                        "homedir": homedir,
                        "shell": shell,
                        "is_virtual": is_virtual,
                    }

                    for pat in it_patterns:
                        if ("*" in pat or "?" in pat or "[" in pat) and fnmatch.fnmatchcase(uname.lower(), pat.lower()):
                            _add_it(uname, homedir or default_scope, "符合設定檔 IT 帳號規則 ({0})".format(pat), homedir)

                    is_sys = (uname in _SYS_IGNORE_USERS or uname.lower() in _SYS_IGNORE_USERS or uname.startswith("systemd-"))

                    # Direct FTP_ROOT home directory check (e.g. homedir == '/home' or '/data/ftp_home')
                    if homedir in norm_roots and (is_virtual or not is_sys):
                        _add_it(
                            uname,
                            homedir,
                            "Home 目錄為 FTP 根目錄 ({0})，可上傳至每個 FTP 目錄".format(homedir),
                            homedir,
                        )
                    elif is_virtual and homedir and any(r.startswith(homedir.rstrip("/") + "/") for r in norm_roots):
                        _add_it(
                            uname,
                            homedir,
                            "ProFTPD 虛擬帳號根目錄 ({0}) 涵蓋所有 FTP 目錄".format(homedir),
                            homedir,
                        )
                    elif uid == 0 and uname != "root" and (is_virtual or not is_sys):
                        _add_it(
                            uname,
                            homedir if homedir in norm_roots else default_scope,
                            "具備 Root UID (0) 全域目錄寫入權限",
                            homedir,
                        )

                    # Map subdir users: homedir inside FTP_ROOT/<dir>
                    for prefix in root_prefixes:
                        if homedir.startswith(prefix):
                            rel = homedir[len(prefix):].split("/")[0]
                            if rel in known_set:
                                u_map[uname] = rel
                            break
        except OSError:
            pass

    # 4. Parse /etc/group & AuthGroupFile(s) for IT exempt groups & multi-directory group permissions
    group_members = {}
    gid_to_gname = {}
    for gf in group_files:
        if not os.path.isfile(gf):
            continue
        try:
            with io.open(gf, "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or ":" not in line:
                        continue
                    parts = line.split(":")
                    if len(parts) < 4:
                        continue
                    gname = parts[0].strip()
                    try:
                        gid = int(parts[2].strip())
                        gid_to_gname[gid] = gname
                    except ValueError:
                        pass
                    members = [m.strip() for m in parts[3].split(",") if m.strip()]
                    if gname not in group_members:
                        group_members[gname] = set()
                    group_members[gname].update(members)
        except OSError:
            pass

    for uname, pinfo in passwd_users.items():
        gname = gid_to_gname.get(pinfo["gid"])
        if gname:
            if gname not in group_members:
                group_members[gname] = set()
            group_members[gname].add(uname)

    for gname, reason in it_groups.items():
        for m in group_members.get(gname, set()):
            if m not in _SYS_IGNORE_USERS and m.lower() not in _SYS_IGNORE_USERS:
                _add_it(m, default_scope, reason)

    # Check if any user is a supplementary member of >= 2 different FTP directory groups
    user_ftp_groups = {}
    for d in known_set:
        for m in group_members.get(d, set()):
            if m != d and m not in _SYS_IGNORE_USERS and m.lower() not in _SYS_IGNORE_USERS:
                if m not in user_ftp_groups:
                    user_ftp_groups[m] = set()
                user_ftp_groups[m].add(d)
    for m, dset in user_ftp_groups.items():
        if len(dset) >= 2:
            _add_it(
                m,
                default_scope,
                "具備多個 FTP 目錄群組寫入權限 (加入 {0} 個目錄群組)".format(len(dset)),
            )

    # 5. Inspect filesystem directories for cross-directory symlinks or POSIX ACLs (getfacl)
    sample_dirs = []
    for r in ftp_roots:
        if not os.path.isdir(r):
            continue
        for d in sorted(known_set):
            full_d = os.path.join(r, d)
            if os.path.isdir(full_d):
                sample_dirs.append((d, full_d))
                # Check if this directory contains symlinks pointing to >= 2 other known_dirs or FTP_ROOT
                try:
                    linked_targets = set()
                    for sub in os.listdir(full_d)[:40]:
                        sub_p = os.path.join(full_d, sub)
                        if os.path.islink(sub_p):
                            target_p = _norm_posix(os.path.realpath(sub_p))
                            if target_p in norm_roots:
                                linked_targets.add("*ALL*")
                            else:
                                for prefix in root_prefixes:
                                    if target_p.startswith(prefix):
                                        rel = target_p[len(prefix):].split("/")[0]
                                        if rel in known_set and rel != d:
                                            linked_targets.add(rel)
                    if "*ALL*" in linked_targets or len(linked_targets) >= 2:
                        _add_it(d, default_scope, "目錄內含跨 FTP 目錄連結 (Symlinks)")
                except OSError:
                    pass

    getfacl_bin = None
    for candidate in ("/usr/bin/getfacl", "/bin/getfacl"):
        if os.path.isfile(candidate):
            getfacl_bin = candidate
            break
    if getfacl_bin and sample_dirs:
        acl_user_dirs = {}
        acl_group_dirs = {}
        check_paths = [fd for _, fd in sample_dirs[:6]] + [r for r in ftp_roots if os.path.isdir(r)]
        try:
            proc = subprocess.Popen(
                [getfacl_bin, "-p"] + check_paths,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            out_b, _ = proc.communicate()
            out_s = out_b.decode("utf-8", errors="replace")
            cur_dir_name = ""
            for line in out_s.splitlines():
                line = line.strip()
                if line.startswith("# file:"):
                    fp = _norm_posix(line.split(":", 1)[1].strip())
                    cur_dir_name = os.path.basename(fp)
                elif line.startswith("user:") or line.startswith("default:user:"):
                    segs = line.split(":")
                    if len(segs) >= 3:
                        u_acl, perms = segs[-2].strip(), segs[-1].strip()
                        if u_acl and "w" in perms and u_acl != cur_dir_name and u_acl not in _SYS_IGNORE_USERS:
                            acl_user_dirs.setdefault(u_acl, set()).add(cur_dir_name)
                elif line.startswith("group:") or line.startswith("default:group:"):
                    segs = line.split(":")
                    if len(segs) >= 3:
                        g_acl, perms = segs[-2].strip(), segs[-1].strip()
                        if g_acl and "w" in perms and g_acl != cur_dir_name and g_acl not in _SYS_IGNORE_USERS:
                            acl_group_dirs.setdefault(g_acl, set()).add(cur_dir_name)
            for u_acl, dset in acl_user_dirs.items():
                if len(dset) >= 2 or any(_norm_posix(r).endswith("/" + d) or _norm_posix(r) == d for d in dset for r in ftp_roots):
                    _add_it(u_acl, default_scope, "具備 POSIX ACL 跨目錄寫入權限 (rwx)")
            for g_acl, dset in acl_group_dirs.items():
                if len(dset) >= 2:
                    for m in group_members.get(g_acl, set()):
                        if m not in known_set and m not in _SYS_IGNORE_USERS:
                            _add_it(m, default_scope, "所屬群組 ({0}) 具備 POSIX ACL 跨目錄寫入權限".format(g_acl))
        except Exception:
            pass

    # 6. Persisted IT accounts from SQLite meta table (discovered via ProFTPD logs)
    if conn is not None:
        try:
            cur = conn.execute("SELECT key, val FROM meta WHERE key LIKE 'it_account:%'")
            for k, v in cur.fetchall():
                u_it = k.split(":", 1)[1]
                if u_it:
                    _add_it(u_it, default_scope, v or "ProFTPD 跨目錄上傳/存取紀錄")
        except Exception:
            pass

    return u_map, it_accounts


def _resolve_dir_from_path(fpath, ftp_roots, known_dirs, allow_relative=False):
    """Extracts the target monitored directory name from an absolute or root-relative FTP file path."""
    if not fpath:
        return ""
    if isinstance(ftp_roots, (str, text_type)):
        ftp_roots = _parse_ftp_roots(ftp_roots)
    fp = fpath.strip().replace("\\", "/")
    # Normalize '..' segments safely while keeping forward slashes
    parts_clean = []
    for seg in fp.split("/"):
        if not seg or seg == ".":
            continue
        if seg == "..":
            if parts_clean:
                parts_clean.pop()
        else:
            parts_clean.append(seg)
    fp_norm = ("/" if fp.startswith("/") else "") + "/".join(parts_clean)

    for r in ftp_roots:
        prefix = _norm_posix(r).rstrip("/") + "/"
        if fp_norm.startswith(prefix):
            rel = fp_norm[len(prefix):].split("/")[0]
            if rel in known_dirs:
                return rel

    if allow_relative and parts_clean:
        first_seg = parts_clean[0]
        if first_seg in known_dirs:
            return first_seg
    return ""


def _resolve_target_dir(uname, fpath, ftp_roots, known_dirs, u_map, it_accounts=None):
    """
    Resolves a ProFTPD event's target FTP directory name.
    IMPORTANT: Checks file path (fpath) FIRST so that when an IT cross-directory account
    uploads into /home/<target_user>/..., the file event is accurately linked to <target_user>
    while preserving the IT account as the actor!
    """
    it_accounts = it_accounts or {}
    is_cross_user = (uname in it_accounts) or (uname not in u_map)

    if fpath:
        path_dir = _resolve_dir_from_path(fpath, ftp_roots, known_dirs, allow_relative=is_cross_user)
        if path_dir:
            return path_dir

    if uname in u_map:
        return u_map[uname]
    uname_low = uname.lower()
    for k, v in u_map.items():
        if k.lower() == uname_low:
            return v
    if uname in it_accounts:
        return uname
    for k in it_accounts:
        if k.lower() == uname_low:
            return k
    return ""


def _read_tail_lines(filepath, max_bytes=4 * 1024 * 1024):
    try:
        size = os.path.getsize(filepath)
        with open(filepath, "rb") as f:
            if size > max_bytes:
                f.seek(size - max_bytes)
                raw = f.read()
                nl = raw.find(b"\n")
                if nl != -1:
                    raw = raw[nl + 1:]
            else:
                raw = f.read()
        return raw.decode("utf-8", errors="replace").splitlines()
    except OSError:
        return []


def collect_proftpd_events(conn, cfg, known_users):
    """
    Parses ProFTPD main logs, xferlog, ExtendedLog, and syslog for per-user login & file events.
    Automatically detects IT cross-directory accounts that upload/operate across FTP directories
    and records cross-directory events under both the target FTP directory and the IT account.
    """
    raw_paths = cfg.get(
        "PROFTPD_LOG_PATHS",
        "/var/log/proftpd/proftpd.log,/var/log/proftpd/xferlog,/var/log/proftpd/access.log,"
        "/var/log/proftpd/auth.log,/var/log/proftpd/sftp.log,/var/log/xferlog,/var/log/messages,/var/log/secure",
    )
    log_paths = [p.strip() for p in raw_paths.split(",") if p.strip()]
    ftp_root = cfg.get("FTP_ROOT", "/home")
    u_map, it_accounts = _detect_it_accounts_and_user_map(cfg, ftp_root, known_users, conn)
    now_dt = datetime.datetime.now()

    conn.execute("DELETE FROM user_events WHERE ip GLOB '[0-9]*' AND ip NOT LIKE '%.%' AND ip NOT LIKE '%:%';")

    re_xfer = re.compile(
        r"^[A-Z][a-z]{2}\s+[A-Z][a-z]{2}\s+\d+\s+\d{2}:\d{2}:\d{2}\s+\d{4}\s+"
        r"\d+\s+(?:::ffff:)?(\S+)\s+(\d+)\s+(\S+)\s+[ab]\s+\S+\s+([iod])\s+[agr]\s+(\S+)\s+\S+"
    )
    re_login_ok = re.compile(r"USER\s+([^\s:,'\"]+)\s*:\s*Login successful", re.IGNORECASE)
    re_login_fail = re.compile(r"USER\s+([^\s:(,'\"]+)\s*(?:\(Login failed\)|:\s*no such user)", re.IGNORECASE)
    re_sftp_ok = re.compile(r"USER\s+'([^']+)'\s+authenticated", re.IGNORECASE)
    re_ext_cmd = re.compile(
        r"^(?:::ffff:)?(\d{1,3}(?:\.\d{1,3}){3}|\S+)\s+\S+\s+(\S+)\s+\[[^\]]+\]\s+"
        r"\"(USER|PASS|STOR|APPE|RETR|DELE|MKD|XMKD|RMD|XRMD|RNTO)\s*([^\"]*)\"\s+(\d{3})\s+(\S+)",
        re.IGNORECASE,
    )

    cmd_action_map = {
        "STOR": "上傳 (STOR)",
        "APPE": "續傳 (APPE)",
        "RETR": "下載 (RETR)",
        "DELE": "刪除 (DELE)",
        "MKD": "建目錄 (MKD)",
        "XMKD": "建目錄 (MKD)",
        "RMD": "刪目錄 (RMD)",
        "XRMD": "刪目錄 (RMD)",
        "RNTO": "改名 (RNTO)",
    }

    raw_file_events = []
    raw_auth_events = []
    user_touched_dirs = {}

    for lpath in log_paths:
        if not os.path.isfile(lpath):
            continue
        is_generic_syslog = os.path.basename(lpath) in ("messages", "secure", "syslog", "auth.log")
        for line in _read_tail_lines(lpath):
            if not line:
                continue
            if is_generic_syslog:
                low_line = line.lower()
                if "proftpd" not in low_line and "sftp" not in low_line:
                    continue

            mx = re_xfer.match(line)
            if mx:
                ip, fsize_s, fpath, direction, uname = mx.group(1), mx.group(2), mx.group(3), mx.group(4), mx.group(5)
                ts, dt_str = _parse_log_timestamp(line, now_dt)
                if not ts:
                    continue
                if direction == "i":
                    act = "上傳 (UPLOAD)"
                elif direction == "o":
                    act = "下載 (DOWNLOAD)"
                else:
                    act = "刪除 (DELETE)"
                try:
                    fsize = int(fsize_s)
                    base_detail = "{0} ({1} B)".format(fpath, _fmt_int_commas(fsize)) if direction != "d" else fpath
                except ValueError:
                    base_detail = fpath
                raw_file_events.append((ts, dt_str, uname, ip, act, fpath, base_detail))
                continue

            me = re_ext_cmd.match(line)
            if me:
                ip, uname, cmd, arg, status_code, bytes_s = (
                    me.group(1),
                    me.group(2),
                    me.group(3).upper(),
                    me.group(4).strip(),
                    me.group(5),
                    me.group(6),
                )
                if uname in ("-", "UNKNOWN") and cmd == "USER" and arg:
                    uname = arg.split()[0]
                if not uname or uname == "-":
                    continue
                ts, dt_str = _parse_log_timestamp(line, now_dt)
                if not ts:
                    continue
                if cmd == "PASS":
                    act = "登入成功 (LOGIN)" if status_code == "230" else "登入失敗 ({0})".format(status_code)
                    base_detail = "HTTP/FTP Status {0}".format(status_code)
                    raw_auth_events.append((ts, dt_str, uname, ip, act, base_detail))
                elif cmd in cmd_action_map and status_code.startswith("2"):
                    act = cmd_action_map[cmd]
                    base_detail = "{0} ({1} B)".format(arg, bytes_s) if bytes_s.isdigit() and cmd in ("STOR", "RETR", "APPE") else arg
                    raw_file_events.append((ts, dt_str, uname, ip, act, arg, base_detail))
                continue

            ml_ok = re_login_ok.search(line) or re_sftp_ok.search(line)
            if ml_ok:
                uname = ml_ok.group(1).strip("'\"")
                ts, dt_str = _parse_log_timestamp(line, now_dt)
                if ts:
                    ip = _extract_proftpd_ip(line)
                    raw_auth_events.append((ts, dt_str, uname, ip, "登入成功 (LOGIN)", "ProFTPD Auth OK"))
                continue

            ml_fail = re_login_fail.search(line)
            if ml_fail:
                uname = ml_fail.group(1).strip("'\"")
                ts, dt_str = _parse_log_timestamp(line, now_dt)
                if ts:
                    ip = _extract_proftpd_ip(line)
                    raw_auth_events.append((ts, dt_str, uname, ip, "登入失敗 (FAILED)", "ProFTPD Auth Failed"))
                continue

    # Pass 1: Resolve file paths & detect accounts that upload/operate across other FTP directories
    resolved_file_events = []
    for ts, dt_str, uname, ip, act, fpath, base_detail in raw_file_events:
        target_dir = _resolve_target_dir(uname, fpath, ftp_root, known_users, u_map, it_accounts)
        if not target_dir:
            continue
        if target_dir in known_users:
            user_touched_dirs.setdefault(uname, set()).add(target_dir)
            own_dir = u_map.get(uname)
            # If uname operates on a directory other than its own single mapped directory, it's an IT/cross-dir account!
            if uname != target_dir and (own_dir != target_dir or len(user_touched_dirs[uname]) >= 2):
                if uname not in it_accounts:
                    it_accounts[uname] = {
                        "username": uname,
                        "scope": ftp_root,
                        "reason": "ProFTPD 跨目錄上傳/操作紀錄 (存取 {0})".format(target_dir),
                        "home_dir": ftp_root,
                    }
        resolved_file_events.append((ts, dt_str, uname, target_dir, ip, act, base_detail))

    for uname, dset in user_touched_dirs.items():
        if len(dset) >= 2 and uname not in it_accounts:
            it_accounts[uname] = {
                "username": uname,
                "scope": ftp_root,
                "reason": "ProFTPD 跨目錄操作紀錄 (存取 {0} 個 FTP 目錄)".format(len(dset)),
                "home_dir": ftp_root,
            }

    # Persist all detected IT accounts in SQLite meta table
    for u_it, info in it_accounts.items():
        conn.execute(
            "INSERT OR REPLACE INTO meta (key, val) VALUES (?, ?)",
            ("it_account:{0}".format(u_it), info.get("reason", "IT 專屬跨目錄帳號")),
        )

    # Pass 2: Build final user_events rows (linking cross-directory actions to BOTH target_dir and IT account)
    events = []
    for ts, dt_str, uname, target_dir, ip, act, base_detail in resolved_file_events:
        if uname != target_dir:
            dir_detail = "[帳號: {0}] {1}".format(uname, base_detail)
            events.append((ts, dt_str, target_dir, ip, act, dir_detail))
            actor_detail = "[目標目錄: {0}] {1}".format(target_dir, base_detail)
            events.append((ts, dt_str, uname, ip, act, actor_detail))
        else:
            events.append((ts, dt_str, target_dir, ip, act, base_detail))

    for ts, dt_str, uname, ip, act, base_detail in raw_auth_events:
        if uname in it_accounts:
            events.append((ts, dt_str, uname, ip, act, base_detail))
        else:
            target_dir = _resolve_target_dir(uname, "", ftp_root, known_users, u_map, it_accounts)
            if not target_dir:
                continue
            detail = "{0} (帳號: {1})".format(base_detail, uname) if uname != target_dir else base_detail
            events.append((ts, dt_str, target_dir, ip, act, detail))

    events = [e for e in events if e[0]]
    if events:
        conn.executemany(
            """
            INSERT OR IGNORE INTO user_events (ts, event_time, username, ip, action, detail)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            events,
        )
    retention_days = int(cfg.get("RAW_RETENTION_DAYS", "35"))
    cutoff_ts = _dt_to_epoch(now_dt) - (retention_days * 86400)
    conn.execute("DELETE FROM user_events WHERE ts < ?", (cutoff_ts,))
    conn.commit()
    return len(events)


def scan_directory(path, max_depth=30):
    """Fast recursive scan compatible with Python 2.6+ and Python 3.x with depth & hardlink protection."""
    total_bytes = 0
    total_files = 0
    seen_inodes = set()
    has_scandir = hasattr(os, "scandir")
    stack = [(path, 0)]
    while stack:
        current, depth = stack.pop()
        if depth > max_depth:
            continue
        if has_scandir:
            try:
                it = os.scandir(current)
            except OSError:
                continue
            for entry in it:
                try:
                    if entry.is_symlink():
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        stack.append((entry.path, depth + 1))
                    elif entry.is_file(follow_symlinks=False):
                        st = entry.stat(follow_symlinks=False)
                        if st.st_nlink > 1 and st.st_ino:
                            key = (st.st_dev, st.st_ino)
                            if key in seen_inodes:
                                continue
                            seen_inodes.add(key)
                        total_files += 1
                        total_bytes += st.st_size
                except OSError:
                    continue
        else:
            try:
                names = os.listdir(current)
            except OSError:
                continue
            for name in names:
                full_p = os.path.join(current, name)
                try:
                    st = os.lstat(full_p)
                except OSError:
                    continue
                mode = st.st_mode
                if stat.S_ISLNK(mode):
                    continue
                if stat.S_ISDIR(mode):
                    stack.append((full_p, depth + 1))
                elif stat.S_ISREG(mode):
                    if st.st_nlink > 1 and st.st_ino:
                        key = (st.st_dev, st.st_ino)
                        if key in seen_inodes:
                            continue
                        seen_inodes.add(key)
                    total_files += 1
                    total_bytes += st.st_size
    return total_bytes, total_files


def collect_sample(conn, cfg):
    ftp_roots = _parse_ftp_roots(cfg["FTP_ROOT"])
    excludes = set(x.strip() for x in cfg["EXCLUDE_DIRS"].split(",") if x.strip())
    now_ts = int(time.time())

    valid_roots = [r for r in ftp_roots if os.path.isdir(r)]
    if not valid_roots:
        raise IOError("No valid FTP_ROOT directories found: {0}".format(cfg["FTP_ROOT"]))

    users_data = {}
    ftp_total_bytes = 0
    ftp_total_files = 0
    seen_fs_devs = set()
    fs_total_bytes = 0
    fs_used_bytes = 0
    fs_free_bytes = 0
    root_stats_list = []

    for root_dir in valid_roots:
        r_tot, r_used, r_free = 0, 0, 0
        try:
            r_tot, r_used, r_free = _disk_usage(root_dir)
            st_root = os.stat(root_dir)
            if st_root.st_dev not in seen_fs_devs:
                seen_fs_devs.add(st_root.st_dev)
                fs_total_bytes += r_tot
                fs_used_bytes += r_used
                fs_free_bytes += r_free
        except OSError:
            pass

        r_ftp_bytes = 0
        r_ftp_files = 0
        r_dir_count = 0

        try:
            names = os.listdir(root_dir)
        except OSError:
            names = []
        for name in sorted(names):
            if isinstance(name, bytes):
                try:
                    uname = name.decode("utf-8", errors="replace")
                except Exception:
                    uname = text_type(name)
            else:
                uname = name
            if uname in excludes or uname.startswith("."):
                continue
            full_dir = os.path.join(root_dir, name)
            try:
                st = os.lstat(full_dir)
            except OSError:
                continue
            if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
                continue
            b, f_cnt = scan_directory(full_dir)
            if uname in users_data:
                users_data[uname]["bytes"] += b
                users_data[uname]["files"] += f_cnt
            else:
                users_data[uname] = {"bytes": b, "files": f_cnt, "home_root": root_dir}
            ftp_total_bytes += b
            ftp_total_files += f_cnt
            r_ftp_bytes += b
            r_ftp_files += f_cnt
            r_dir_count += 1
            conn.execute(
                "INSERT OR REPLACE INTO meta (key, val) VALUES (?, ?)",
                ("user_root:{0}".format(uname), root_dir),
            )

        root_stats_list.append(
            {
                "path": root_dir,
                "fs_total_bytes": r_tot,
                "fs_used_bytes": r_used,
                "fs_free_bytes": r_free,
                "fs_used_pct": round((r_used / float(r_tot) * 100.0), 2) if r_tot else 0.0,
                "ftp_bytes": r_ftp_bytes,
                "ftp_files": r_ftp_files,
                "dir_count": r_dir_count,
            }
        )

    if fs_total_bytes == 0:
        fs_total_bytes, fs_used_bytes, fs_free_bytes = _disk_usage(valid_roots[0])

    conn.execute(
        "INSERT OR REPLACE INTO meta (key, val) VALUES ('root_stats_json', ?)",
        (json.dumps(root_stats_list),),
    )

    conn.execute(
        """
        INSERT OR REPLACE INTO system_samples
        (ts, ftp_total_bytes, ftp_total_files, fs_total_bytes, fs_used_bytes, fs_free_bytes)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (now_ts, ftp_total_bytes, ftp_total_files, fs_total_bytes, fs_used_bytes, fs_free_bytes),
    )

    user_rows = [(now_ts, u, d["bytes"], d["files"]) for u, d in users_data.items()]
    conn.executemany(
        "INSERT OR REPLACE INTO user_samples (ts, username, bytes, files) VALUES (?, ?, ?, ?)",
        user_rows,
    )
    conn.execute("INSERT OR REPLACE INTO meta (key, val) VALUES ('hostname', ?)", (socket.gethostname(),))
    conn.execute("INSERT OR REPLACE INTO meta (key, val) VALUES ('ftp_root', ?)", (", ".join(valid_roots),))

    try:
        collect_proftpd_events(conn, cfg, set(users_data.keys()))
    except Exception as exc:
        sys.stderr.write("[WARN] ProFTPD log parsing failed: {0}\n".format(exc))

    retention_days = int(cfg.get("RAW_RETENTION_DAYS", "35"))
    cutoff_raw = now_ts - (retention_days * 86400)
    cutoff_max = now_ts - (400 * 86400)
    conn.execute("DELETE FROM system_samples WHERE ts < ?", (cutoff_max,))
    conn.execute("DELETE FROM user_samples WHERE ts < ?", (cutoff_max,))
    conn.execute(
        """
        DELETE FROM system_samples
        WHERE ts < ? AND ts NOT IN (
            SELECT MAX(ts) FROM system_samples WHERE ts < ? GROUP BY (ts / 86400)
        )
        """,
        (cutoff_raw, cutoff_raw),
    )
    conn.execute(
        """
        DELETE FROM user_samples
        WHERE ts < ? AND ts NOT IN (
            SELECT ts FROM system_samples
        )
        """,
        (cutoff_raw,),
    )
    conn.commit()

    return {
        "ts": now_ts,
        "ftp_total_bytes": ftp_total_bytes,
        "ftp_total_files": ftp_total_files,
        "fs_total_bytes": fs_total_bytes,
        "fs_used_bytes": fs_used_bytes,
        "fs_free_bytes": fs_free_bytes,
        "users": users_data,
    }


def downsample_series(rows, max_points=300):
    if len(rows) <= max_points:
        return rows
    step = max(1, len(rows) // max_points)
    sampled = rows[::step]
    if sampled[-1] != rows[-1]:
        sampled.append(rows[-1])
    return sampled


def get_historical_delta(conn, current_ts, current_bytes, seconds_ago):
    target_ts = current_ts - seconds_ago
    cur = conn.execute(
        "SELECT ftp_total_bytes FROM system_samples WHERE ts <= ? ORDER BY ts DESC LIMIT 1",
        (target_ts,),
    )
    row = cur.fetchone()
    if not row:
        cur = conn.execute("SELECT ftp_total_bytes FROM system_samples ORDER BY ts ASC LIMIT 1")
        row = cur.fetchone()
    if not row:
        return 0
    return current_bytes - int(row[0])


def get_user_delta(conn, username, current_ts, current_bytes, seconds_ago):
    target_ts = current_ts - seconds_ago
    cur = conn.execute(
        "SELECT bytes FROM user_samples WHERE username = ? AND ts <= ? ORDER BY ts DESC LIMIT 1",
        (username, target_ts),
    )
    row = cur.fetchone()
    if not row:
        cur = conn.execute(
            "SELECT bytes FROM user_samples WHERE username = ? ORDER BY ts ASC LIMIT 1",
            (username,),
        )
        row = cur.fetchone()
    if not row:
        return 0
    return current_bytes - int(row[0])


def publish_cloudwatch(cfg, sample, delta_24h_bytes):
    if cfg.get("ENABLE_CLOUDWATCH", "false").lower() != "true":
        return
    ns = cfg.get("CLOUDWATCH_NAMESPACE", "Custom/FTPHomeMonitor")
    region = cfg.get("AWS_REGION", "ap-northeast-1")
    hostname = socket.gethostname()
    fs_pct = round((sample["fs_used_bytes"] / float(sample["fs_total_bytes"])) * 100.0, 2) if sample["fs_total_bytes"] else 0

    metrics = [
        {"MetricName": "FTPTotalBytes", "Dimensions": [{"Name": "Host", "Value": hostname}], "Value": sample["ftp_total_bytes"], "Unit": "Bytes"},
        {"MetricName": "FTPTotalFiles", "Dimensions": [{"Name": "Host", "Value": hostname}], "Value": sample["ftp_total_files"], "Unit": "Count"},
        {"MetricName": "FTPGrowth24hBytes", "Dimensions": [{"Name": "Host", "Value": hostname}], "Value": delta_24h_bytes, "Unit": "Bytes"},
        {"MetricName": "DiskUsagePercent", "Dimensions": [{"Name": "Host", "Value": hostname}], "Value": fs_pct, "Unit": "Percent"},
    ]
    try:
        devnull = open(os.devnull, "wb")
        try:
            subprocess.call(
                ["aws", "cloudwatch", "put-metric-data", "--region", region, "--namespace", ns, "--metric-data", json.dumps(metrics)],
                stdout=devnull,
                stderr=devnull,
            )
        finally:
            devnull.close()
    except Exception:
        pass


def check_and_send_alerts(cfg, sample, delta_24h_bytes):
    alerts = []
    fs_pct = (sample["fs_used_bytes"] / float(sample["fs_total_bytes"]) * 100.0) if sample["fs_total_bytes"] else 0
    warn_pct = float(cfg.get("DISK_USAGE_WARN_PCT", 80))
    crit_pct = float(cfg.get("DISK_USAGE_CRIT_PCT", 90))
    growth_warn_bytes = float(cfg.get("DAILY_GROWTH_WARN_MB", 10240)) * 1024 * 1024

    if fs_pct >= crit_pct:
        alerts.append({"level": "CRITICAL", "msg": "Disk usage is at {0:.1f}% (>= {1}%)".format(fs_pct, crit_pct)})
    elif fs_pct >= warn_pct:
        alerts.append({"level": "WARNING", "msg": "Disk usage is at {0:.1f}% (>= {1}%)".format(fs_pct, warn_pct)})

    if delta_24h_bytes >= growth_warn_bytes:
        gb = delta_24h_bytes / float(1024 ** 3)
        alerts.append({"level": "WARNING", "msg": "High 24h FTP growth detected: +{0:.2f} GB in the last 24 hours".format(gb)})

    webhook = cfg.get("ALERT_WEBHOOK_URL", "").strip()
    if alerts and webhook and webhook.lower().startswith("https://"):
        hostname = socket.gethostname()
        text = "[FTP Home Monitor - {0}]\n".format(hostname) + "\n".join("- [{0}] {1}".format(a["level"], a["msg"]) for a in alerts)
        payload = json.dumps({"text": text, "content": text}).encode("utf-8")
        try:
            req = UrlRequest(webhook, data=payload, headers={"Content-Type": "application/json"})
            url_open(req, timeout=10)
        except Exception:
            pass
    return alerts


def _enrich_event_dict(row_tuple, owner_name, it_accounts):
    """Extracts actor account and target directory from event detail tags."""
    ts, ev_time, ip, action, detail = row_tuple[0], row_tuple[1], row_tuple[2], row_tuple[3], row_tuple[4]
    actor = owner_name
    target_dir = owner_name
    clean_detail = detail

    m_act = re.match(r"^\[帳號:\s*([^\]]+)\]\s*(.*)$", detail)
    if m_act:
        actor = m_act.group(1).strip()
        clean_detail = m_act.group(2)
    else:
        m_act2 = re.search(r"\(帳號:\s*([^\)]+)\)", detail)
        if m_act2:
            actor = m_act2.group(1).strip()

    m_tdir = re.match(r"^\[目標目錄:\s*([^\]]+)\]\s*(.*)$", detail)
    if m_tdir:
        target_dir = m_tdir.group(1).strip()
        clean_detail = m_tdir.group(2)

    is_it_actor = (actor in it_accounts) or (actor != target_dir)
    return {
        "ts": ts,
        "time": ev_time,
        "ip": ip,
        "action": action,
        "detail": detail,
        "clean_detail": clean_detail,
        "actor": actor,
        "target_dir": target_dir,
        "is_it_actor": is_it_actor,
    }


def _select_last_active_event(u_events):
    """Prefers latest LOGIN event, falling back to latest non-failed transfer/action event."""
    for e in u_events:
        if "LOGIN" in e["action"]:
            return e
    for e in u_events:
        if "失敗" not in e["action"] and "FAIL" not in e["action"]:
            return e
    return u_events[0] if u_events else None


def build_dashboard_payload(conn, cfg):
    cur = conn.execute(
        "SELECT ts, ftp_total_bytes, ftp_total_files, fs_total_bytes, fs_used_bytes, fs_free_bytes "
        "FROM system_samples ORDER BY ts DESC LIMIT 1"
    )
    latest = cur.fetchone()
    if not latest:
        return {}

    now_ts, ftp_bytes, ftp_files, fs_total, fs_used, fs_free = latest
    delta_1h = get_historical_delta(conn, now_ts, ftp_bytes, 3600)
    delta_24h = get_historical_delta(conn, now_ts, ftp_bytes, 86400)
    delta_7d = get_historical_delta(conn, now_ts, ftp_bytes, 7 * 86400)
    delta_30d = get_historical_delta(conn, now_ts, ftp_bytes, 30 * 86400)

    daily_rate = max(delta_7d / 7.0, delta_24h) if delta_7d > 0 else delta_24h
    days_until_full = round(fs_free / float(daily_rate), 1) if daily_rate > (10 * 1024 * 1024) else None

    ranges = {
        "day": 48 * 3600,
        "week": 8 * 86400,
        "month": 35 * 86400,
        "year": 400 * 86400,
    }
    series = {}
    for key, span in ranges.items():
        c = conn.execute(
            "SELECT ts, ftp_total_bytes, ftp_total_files, fs_used_bytes FROM system_samples WHERE ts >= ? ORDER BY ts ASC",
            (now_ts - span,),
        )
        rows = [[r[0], r[1], r[2], r[3]] for r in c.fetchall()]
        series[key] = downsample_series(rows, 300)

    meta = dict(conn.execute("SELECT key, val FROM meta").fetchall())
    ftp_roots = _parse_ftp_roots(cfg["FTP_ROOT"])
    default_root = ftp_roots[0]
    max_events = int(cfg.get("MAX_EVENTS_PER_USER", "30"))
    u_cur = conn.execute(
        "SELECT username, bytes, files FROM user_samples WHERE ts = ? ORDER BY bytes DESC",
        (now_ts,),
    )
    dir_rows = u_cur.fetchall()
    known_dir_names = set(r[0] for r in dir_rows)

    _, it_accounts = _detect_it_accounts_and_user_map(cfg, ftp_roots, known_dir_names, conn)

    # Also scan user_events for any cross-directory actors ([帳號: xxx] or [目標目錄: yyy])
    it_target_dirs = {}
    cross_ev_cur = conn.execute(
        "SELECT username, detail FROM user_events WHERE detail LIKE '[帳號:%' OR detail LIKE '[目標目錄:%'"
    )
    for ev_user, ev_det in cross_ev_cur.fetchall():
        m_a = re.match(r"^\[帳號:\s*([^\]]+)\]", ev_det)
        if m_a:
            actor_u = m_a.group(1).strip()
            if actor_u and actor_u != ev_user:
                it_target_dirs.setdefault(actor_u, set()).add(ev_user)
                if actor_u not in it_accounts:
                    it_accounts[actor_u] = {
                        "username": actor_u,
                        "scope": ", ".join(ftp_roots),
                        "reason": "ProFTPD 跨目錄上傳/操作紀錄",
                        "home_dir": ", ".join(ftp_roots),
                    }
        m_t = re.match(r"^\[目標目錄:\s*([^\]]+)\]", ev_det)
        if m_t:
            t_dir = m_t.group(1).strip()
            if t_dir and t_dir != ev_user:
                it_target_dirs.setdefault(ev_user, set()).add(t_dir)
                if ev_user not in it_accounts:
                    it_accounts[ev_user] = {
                        "username": ev_user,
                        "scope": ", ".join(ftp_roots),
                        "reason": "ProFTPD 跨目錄上傳/操作紀錄",
                        "home_dir": ", ".join(ftp_roots),
                    }

    users_list = []
    seen_usernames = set()

    for idx, (uname, ubytes, ufiles) in enumerate(dir_rows):
        seen_usernames.add(uname)
        u_d24 = get_user_delta(conn, uname, now_ts, ubytes, 86400)
        u_d7d = get_user_delta(conn, uname, now_ts, ubytes, 7 * 86400)
        u_d30d = get_user_delta(conn, uname, now_ts, ubytes, 30 * 86400)
        uc = conn.execute(
            "SELECT ts, bytes, files FROM user_samples WHERE username = ? AND ts >= ? ORDER BY ts ASC",
            (uname, now_ts - 35 * 86400),
        )
        max_u_pts = 150 if idx < 15 else (80 if idx < 50 else 48)
        u_series = downsample_series([[r[0], r[1], r[2]] for r in uc.fetchall()], max_u_pts)
        ev_cur = conn.execute(
            "SELECT ts, event_time, ip, action, detail FROM user_events WHERE username = ? ORDER BY ts DESC LIMIT ?",
            (uname, max_events),
        )
        u_events = [_enrich_event_dict(r, uname, it_accounts) for r in ev_cur.fetchall()]
        last_ev = _select_last_active_event(u_events)
        u_root = meta.get("user_root:{0}".format(uname)) or default_root
        is_it = uname in it_accounts
        it_info = it_accounts.get(uname, {})
        t_dirs = sorted(list(it_target_dirs.get(uname, set())))
        users_list.append(
            {
                "username": uname,
                "category": "it" if is_it else "user",
                "is_it": is_it,
                "has_own_dir": True,
                "it_reason": it_info.get("reason", "IT 專屬跨目錄帳號") if is_it else "",
                "target_dirs": t_dirs,
                "home_root": u_root,
                "bytes": ubytes,
                "files": ufiles,
                "pct_of_ftp": round((ubytes / float(ftp_bytes) * 100.0), 2) if ftp_bytes > 0 else 0.0,
                "delta_24h": u_d24,
                "delta_7d": u_d7d,
                "delta_30d": u_d30d,
                "series": u_series,
                "events": u_events,
                "last_time": last_ev["time"] if last_ev else "-",
                "last_ts": last_ev["ts"] if last_ev else 0,
                "last_ip": last_ev["ip"] if last_ev else "-",
            }
        )

    # Append root-level / cross-directory IT accounts that do not have a dedicated subdirectory in user_samples
    for it_uname in sorted(it_accounts.keys()):
        if it_uname in seen_usernames:
            continue
        it_info = it_accounts[it_uname]
        ev_cur = conn.execute(
            """
            SELECT ts, event_time, ip, action, detail FROM user_events
            WHERE username = ? OR detail LIKE ?
            ORDER BY ts DESC LIMIT ?
            """,
            (it_uname, "[帳號: {0}]%".format(it_uname), max_events),
        )
        u_events = [_enrich_event_dict(r, it_uname, it_accounts) for r in ev_cur.fetchall()]
        last_ev = _select_last_active_event(u_events)
        t_dirs = sorted(list(it_target_dirs.get(it_uname, set())))
        op_files = len([e for e in u_events if "LOGIN" not in e["action"] and "FAIL" not in e["action"]])
        users_list.append(
            {
                "username": it_uname,
                "category": "it",
                "is_it": True,
                "has_own_dir": False,
                "it_reason": it_info.get("reason", "Home 目錄為 FTP 根目錄，可上傳至每個 FTP 目錄"),
                "target_dirs": t_dirs,
                "home_root": it_info.get("scope") or ", ".join(ftp_roots),
                "bytes": 0,
                "files": op_files,
                "pct_of_ftp": 0.0,
                "delta_24h": 0,
                "delta_7d": 0,
                "delta_30d": 0,
                "series": [],
                "events": u_events,
                "last_time": last_ev["time"] if last_ev else "-",
                "last_ts": last_ev["ts"] if last_ev else 0,
                "last_ip": last_ev["ip"] if last_ev else "-",
            }
        )

    it_count = len([u for u in users_list if u.get("is_it")])
    std_dir_count = len([u for u in users_list if u.get("has_own_dir")])

    active_roots = _parse_ftp_roots(meta.get("ftp_root") or cfg["FTP_ROOT"])
    saved_roots_map = {}
    if meta.get("root_stats_json"):
        try:
            for rs in json.loads(meta["root_stats_json"]):
                if rs.get("path"):
                    saved_roots_map[rs["path"]] = rs
        except Exception:
            pass

    roots_summary = []
    for r_idx, r_path in enumerate(active_roots):
        r_users = [u for u in users_list if u.get("has_own_dir") and u.get("home_root") == r_path]
        r_ftp_b = sum(int(u.get("bytes", 0)) for u in r_users)
        r_ftp_f = sum(int(u.get("files", 0)) for u in r_users)
        r_dirs = len(r_users)

        sv = saved_roots_map.get(r_path)
        if sv and sv.get("fs_total_bytes"):
            r_tot = int(sv["fs_total_bytes"])
            r_used = int(sv["fs_used_bytes"])
            r_free = int(sv["fs_free_bytes"])
        elif os.path.isdir(r_path):
            r_tot, r_used, r_free = _disk_usage(r_path)
        elif len(active_roots) == 1:
            r_tot, r_used, r_free = fs_total, fs_used, fs_free
        else:
            r_tot = int(fs_total // len(active_roots))
            r_used = max(r_ftp_b, int(fs_used // len(active_roots)))
            r_free = max(0, r_tot - r_used)

        r_pct = round((r_used / float(r_tot) * 100.0), 2) if r_tot else 0.0
        roots_summary.append(
            {
                "index": r_idx + 1,
                "label": "HOME 目錄 {0}".format(r_idx + 1) if len(active_roots) > 1 else "HOME 目錄",
                "path": r_path,
                "fs_total_bytes": r_tot,
                "fs_used_bytes": r_used,
                "fs_free_bytes": r_free,
                "fs_used_pct": r_pct,
                "ftp_bytes": r_ftp_b,
                "ftp_files": r_ftp_f,
                "dir_count": r_dirs,
            }
        )

    return {
        "hostname": meta.get("hostname") or cfg.get("DISPLAY_HOST") or socket.gethostname(),
        "ftp_root": meta.get("ftp_root") or ", ".join(active_roots),
        "generated_at": datetime.datetime.fromtimestamp(now_ts).strftime("%Y-%m-%d %H:%M:%S"),
        "ts": now_ts,
        "roots": roots_summary,
        "summary": {
            "ftp_total_bytes": ftp_bytes,
            "ftp_total_files": ftp_files,
            "fs_total_bytes": fs_total,
            "fs_used_bytes": fs_used,
            "fs_free_bytes": fs_free,
            "fs_used_pct": round((fs_used / float(fs_total) * 100.0), 2) if fs_total else 0,
            "delta_1h": delta_1h,
            "delta_24h": delta_24h,
            "delta_7d": delta_7d,
            "delta_30d": delta_30d,
            "days_until_full": days_until_full,
            "user_count": std_dir_count,
            "it_account_count": it_count,
            "total_account_count": len(users_list),
            "root_count": len(roots_summary),
        },
        "series": series,
        "users": users_list,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>FTP Home Directory MRTG Monitor - __HOSTNAME__</title>
<style>
  :root {
    --bg: #0f172a;
    --panel: #1e293b;
    --border: #334155;
    --text: #f1f5f9;
    --muted: #94a3b8;
    --mrtg-green: #22c55e;
    --mrtg-green-fill: rgba(34, 197, 94, 0.22);
    --mrtg-blue: #38bdf8;
    --warn: #f59e0b;
    --crit: #ef4444;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    padding: 20px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Consolas, monospace;
    background: var(--bg);
    color: var(--text);
  }
  .header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    padding-bottom: 14px;
    margin-bottom: 20px;
    border-bottom: 1px solid var(--border);
  }
  .header h1 { margin: 0; font-size: 1.4rem; color: var(--mrtg-green); }
  .header .meta { color: var(--muted); font-size: 0.85rem; }
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(235px, 1fr));
    gap: 14px;
    margin-bottom: 22px;
  }
  .kpi-card {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 14px 16px;
  }
  .kpi-card.kpi-root {
    border-color: rgba(56, 189, 248, 0.42);
    background: linear-gradient(180deg, rgba(56, 189, 248, 0.07) 0%, rgba(30, 41, 59, 0.98) 100%);
  }
  .kpi-card.kpi-total-ftp {
    border-color: rgba(34, 197, 94, 0.5);
    background: linear-gradient(180deg, rgba(34, 197, 94, 0.09) 0%, rgba(30, 41, 59, 0.98) 100%);
  }
  .kpi-card .label { font-size: 0.78rem; color: var(--muted); font-weight: 600; }
  .kpi-card .val { font-size: 1.4rem; font-weight: 700; margin-top: 6px; }
  .kpi-card .sub { font-size: 0.79rem; color: var(--muted); margin-top: 5px; line-height: 1.45; }
  .kpi-stat-rows {
    margin-top: 8px;
    padding-top: 7px;
    border-top: 1px solid rgba(148, 163, 184, 0.16);
    font-size: 0.78rem;
    display: flex;
    flex-direction: column;
    gap: 3px;
  }
  .kpi-stat-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .kpi-bar-bg {
    width: 100%;
    height: 7px;
    background: #090e1a;
    border-radius: 4px;
    overflow: hidden;
    margin-top: 7px;
  }
  .kpi-bar-fill {
    height: 100%;
    background: var(--mrtg-blue);
    transition: width 0.25s;
  }
  .pos { color: var(--warn); }
  .neg { color: var(--mrtg-green); }
  .section-title {
    font-size: 1.05rem;
    font-weight: 600;
    margin: 24px 0 12px;
    padding-left: 10px;
    border-left: 4px solid var(--mrtg-green);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
  }
  .section-hint {
    font-size: 0.78rem;
    font-weight: 400;
    color: var(--muted);
  }
  .mrtg-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(520px, 1fr));
    gap: 16px;
  }
  .mrtg-box {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 14px;
    position: relative;
  }
  .mrtg-box h3 {
    margin: 0 0 10px 0;
    font-size: 0.92rem;
    color: #e2e8f0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }
  .chart-toolbar {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .zoom-badge {
    font-size: 0.73rem;
    font-weight: 500;
    color: #fbbf24;
    background: rgba(245, 158, 11, 0.14);
    border: 1px solid rgba(245, 158, 11, 0.4);
    padding: 2px 7px;
    border-radius: 4px;
    display: none;
  }
  .zoom-reset-btn {
    display: none;
    background: #0f172a;
    color: #fbbf24;
    border: 1px solid #f59e0b;
    border-radius: 4px;
    padding: 2px 8px;
    font-size: 0.73rem;
    cursor: pointer;
  }
  .zoom-reset-btn:hover {
    background: #f59e0b;
    color: #000;
  }
  .canvas-wrap {
    position: relative;
    width: 100%;
  }
  canvas {
    width: 100%;
    height: 210px;
    background: #090e1a;
    border: 1px solid #1e293b;
    border-radius: 4px;
    display: block;
    cursor: crosshair;
    user-select: none;
  }
  .chart-tooltip {
    display: none;
    position: fixed;
    pointer-events: none;
    z-index: 9999;
    background: rgba(15, 23, 42, 0.95);
    border: 1px solid #475569;
    border-radius: 6px;
    padding: 8px 10px;
    font-size: 0.76rem;
    color: #f8fafc;
    box-shadow: 0 6px 18px rgba(0,0,0,0.55);
    line-height: 1.45;
    white-space: nowrap;
  }
  .chart-tooltip .tt-time {
    color: #fde047;
    font-weight: 700;
    margin-bottom: 4px;
    border-bottom: 1px solid #334155;
    padding-bottom: 3px;
  }
  .chart-tooltip .tt-row {
    display: flex;
    justify-content: space-between;
    gap: 14px;
  }
  .mrtg-legend {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
    margin-top: 8px;
    font-size: 0.76rem;
    color: var(--muted);
  }
  .legend-green { color: var(--mrtg-green); font-weight: 600; }
  .legend-blue { color: var(--mrtg-blue); font-weight: 600; }
  table {
    width: 100%;
    border-collapse: collapse;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    overflow: hidden;
    font-size: 0.86rem;
  }
  th, td {
    padding: 10px 12px;
    text-align: left;
    border-bottom: 1px solid var(--border);
  }
  th { background: #131c2e; color: var(--muted); font-weight: 600; cursor: pointer; }
  tr:hover { background: rgba(255, 255, 255, 0.03); }
  .bar-bg {
    width: 100px;
    height: 8px;
    background: #090e1a;
    border-radius: 4px;
    overflow: hidden;
    display: inline-block;
    vertical-align: middle;
    margin-right: 6px;
  }
  .bar-fill { height: 100%; background: var(--mrtg-green); }
  .btn {
    background: #0f172a;
    color: var(--mrtg-blue);
    border: 1px solid var(--mrtg-blue);
    border-radius: 4px;
    padding: 3px 8px;
    font-size: 0.75rem;
    cursor: pointer;
  }
  .btn:hover { background: var(--mrtg-blue); color: #000; }
  .user-link {
    color: var(--mrtg-blue);
    font-weight: 700;
    cursor: pointer;
    text-decoration: none;
    border-bottom: 1px dashed rgba(56, 189, 248, 0.5);
    padding-bottom: 1px;
  }
  .user-link:hover {
    color: #fff;
    border-bottom-color: #fff;
  }
  #userModal {
    display: none;
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.78);
    align-items: center;
    justify-content: center;
    z-index: 100;
    padding: 16px;
  }
  .modal-card {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    width: min(920px, 96vw);
    max-height: 92vh;
    overflow-y: auto;
    padding: 18px;
    display: flex;
    flex-direction: column;
    gap: 14px;
  }
  .modal-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    border-bottom: 1px solid var(--border);
    padding-bottom: 10px;
  }
  .audit-section {
    border-top: 1px solid var(--border);
    padding-top: 12px;
  }
  .audit-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 10px;
  }
  .audit-filter {
    background: #090e1a;
    border: 1px solid var(--border);
    color: var(--text);
    padding: 5px 10px;
    border-radius: 4px;
    font-size: 0.8rem;
    width: 240px;
  }
  .audit-table-wrap {
    max-height: 290px;
    overflow-y: auto;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: #090e1a;
  }
  .audit-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.8rem;
    border: none;
  }
  .audit-table th {
    position: sticky;
    top: 0;
    background: #131c2e;
    z-index: 2;
    padding: 8px 10px;
  }
  .audit-table td {
    padding: 7px 10px;
    border-bottom: 1px solid #1e293b;
    font-family: Consolas, monospace;
  }
  .act-badge {
    display: inline-block;
    padding: 2px 7px;
    border-radius: 4px;
    font-size: 0.73rem;
    font-weight: 600;
  }
  .act-login { background: rgba(56, 189, 248, 0.15); color: #38bdf8; border: 1px solid rgba(56, 189, 248, 0.35); }
  .act-upload { background: rgba(34, 197, 94, 0.15); color: #22c55e; border: 1px solid rgba(34, 197, 94, 0.35); }
  .act-download { background: rgba(168, 85, 247, 0.15); color: #c084fc; border: 1px solid rgba(168, 85, 247, 0.35); }
  .act-delete { background: rgba(245, 158, 11, 0.15); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.35); }
  .act-fail { background: rgba(239, 68, 68, 0.15); color: #f87171; border: 1px solid rgba(239, 68, 68, 0.35); }
  .cat-badge {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 0.73rem;
    font-weight: 600;
    white-space: nowrap;
  }
  .cat-it {
    background: rgba(245, 158, 11, 0.16);
    color: #fbbf24;
    border: 1px solid rgba(245, 158, 11, 0.45);
  }
  .cat-user {
    background: rgba(56, 189, 248, 0.12);
    color: #38bdf8;
    border: 1px solid rgba(56, 189, 248, 0.3);
  }
  .dir-chip {
    display: inline-block;
    background: rgba(148, 163, 184, 0.14);
    color: #cbd5e1;
    border: 1px solid rgba(148, 163, 184, 0.3);
    border-radius: 4px;
    padding: 1px 6px;
    font-size: 0.72rem;
    margin: 1px 3px 1px 0;
  }
  .it-panel {
    background: linear-gradient(180deg, rgba(245, 158, 11, 0.08) 0%, rgba(30, 41, 59, 0.95) 100%);
    border: 1px solid rgba(245, 158, 11, 0.4);
    border-radius: 8px;
    padding: 14px 16px;
    margin-bottom: 18px;
  }
  .it-panel-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 10px;
  }
  .it-panel-title {
    font-size: 0.96rem;
    font-weight: 700;
    color: #fbbf24;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .filter-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 12px;
  }
  .filter-tabs {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .filter-tab {
    background: #131c2e;
    color: var(--muted);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 5px 11px;
    font-size: 0.79rem;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.15s;
  }
  .filter-tab:hover {
    color: var(--text);
    border-color: #64748b;
  }
  .filter-tab.active {
    background: rgba(56, 189, 248, 0.16);
    color: var(--mrtg-blue);
    border-color: var(--mrtg-blue);
  }
  .filter-tab.active-it {
    background: rgba(245, 158, 11, 0.18);
    color: #fbbf24;
    border-color: #f59e0b;
  }
  tr.row-it {
    background: rgba(245, 158, 11, 0.04);
  }
  tr.row-it:hover {
    background: rgba(245, 158, 11, 0.09);
  }
</style>
</head>
<body>
<div id="chartTooltip" class="chart-tooltip"></div>

<div class="header">
  <div>
    <h1>MRTG-Style FTP Home Growth Monitor</h1>
    <div class="meta">Host: <strong>__HOSTNAME__</strong> | Path: <code>__FTP_ROOT__</code></div>
  </div>
  <div class="meta">
    Last Sample: <strong id="genTime">__GENERATED_AT__</strong> (Auto-refreshes every 5m)
  </div>
</div>

<div class="kpi-grid" id="kpiGrid"></div>

<div class="section-title">
  <span>MRTG Traffic-Style Growth Graphs (Green Area = FTP Size | Blue Line = File Count)</span>
  <span class="section-hint">💡 滑鼠移至圖表可查看詳細時間點與數值；按住左鍵拖曳可框選放大特定區間（雙擊或點選重置返回）</span>
</div>
<div class="mrtg-grid">
  <div class="mrtg-box">
    <h3>
      <span>`Daily' Graph (5 Minute Average - Last 48h)</span>
      <span class="chart-toolbar"><span id="badge-canvas-day" class="zoom-badge"></span><button id="reset-canvas-day" class="zoom-reset-btn">重置區間</button></span>
    </h3>
    <div class="canvas-wrap"><canvas id="canvas-day" width="640" height="210"></canvas></div>
    <div class="mrtg-legend" id="legend-day"></div>
  </div>
  <div class="mrtg-box">
    <h3>
      <span>`Weekly' Graph (Last 8 Days)</span>
      <span class="chart-toolbar"><span id="badge-canvas-week" class="zoom-badge"></span><button id="reset-canvas-week" class="zoom-reset-btn">重置區間</button></span>
    </h3>
    <div class="canvas-wrap"><canvas id="canvas-week" width="640" height="210"></canvas></div>
    <div class="mrtg-legend" id="legend-week"></div>
  </div>
  <div class="mrtg-box">
    <h3>
      <span>`Monthly' Graph (Last 35 Days)</span>
      <span class="chart-toolbar"><span id="badge-canvas-month" class="zoom-badge"></span><button id="reset-canvas-month" class="zoom-reset-btn">重置區間</button></span>
    </h3>
    <div class="canvas-wrap"><canvas id="canvas-month" width="640" height="210"></canvas></div>
    <div class="mrtg-legend" id="legend-month"></div>
  </div>
  <div class="mrtg-box">
    <h3>
      <span>`Yearly' Graph (Last 400 Days)</span>
      <span class="chart-toolbar"><span id="badge-canvas-year" class="zoom-badge"></span><button id="reset-canvas-year" class="zoom-reset-btn">重置區間</button></span>
    </h3>
    <div class="canvas-wrap"><canvas id="canvas-year" width="640" height="210"></canvas></div>
    <div class="mrtg-legend" id="legend-year"></div>
  </div>
</div>

<div class="section-title">
  <span>Per-User FTP Home Directory Usage & Account Classification (含 IT 專屬跨目錄帳號分類)</span>
  <span class="section-hint">💡 自動辨識「🛠️ IT 專屬跨目錄帳號 (可上傳至各 FTP 目錄)」與「📁 一般 FTP 專屬目錄帳號」；點擊帳號可檢視趨勢與跨目錄上傳明細</span>
</div>

<div id="itAccountsPanel" class="it-panel" style="display:none"></div>

<div class="filter-bar">
  <div class="filter-tabs" id="categoryTabs"></div>
  <div>
    <input type="text" id="userFilterInput" class="audit-filter" style="width:320px" placeholder="🔍 搜尋帳號、分類 (IT/一般)、目錄或 IP..." oninput="renderUsers()">
  </div>
</div>

<table id="userTable">
  <thead>
    <tr>
      <th onclick="sortUsers('username')">FTP Account / Directory ⇅</th>
      <th onclick="sortUsers('category')">帳號分類 (Category) ⇅</th>
      <th onclick="sortUsers('bytes')">Current Size / Scope ⇅</th>
      <th onclick="sortUsers('pct_of_ftp')">Share of FTP ⇅</th>
      <th onclick="sortUsers('files')">File / Action Count ⇅</th>
      <th onclick="sortUsers('delta_24h')">24h Growth ⇅</th>
      <th onclick="sortUsers('delta_7d')">7d Growth ⇅</th>
      <th onclick="sortUsers('delta_30d')">30d Growth ⇅</th>
      <th onclick="sortUsers('last_ts')">Last Login / IP ⇅</th>
      <th>Trend & Audit Log</th>
    </tr>
  </thead>
  <tbody id="userTbody"></tbody>
</table>

<div id="userModal" onclick="if(event.target===this)this.style.display='none'">
  <div class="modal-card">
    <div class="modal-header">
      <div>
        <strong id="modalTitle" style="font-size:1.05rem;color:var(--mrtg-green)">User Growth Trend & ProFTPD Audit Log</strong>
        <div id="modalSub" style="font-size:0.78rem;color:var(--muted);margin-top:3px"></div>
      </div>
      <div class="chart-toolbar">
        <span id="badge-canvas-user" class="zoom-badge"></span>
        <button id="reset-canvas-user" class="zoom-reset-btn">重置區間</button>
        <button class="btn" onclick="document.getElementById('userModal').style.display='none'">Close ✕</button>
      </div>
    </div>
    <div id="modalChartSection">
      <div class="canvas-wrap"><canvas id="canvas-user" width="860" height="220"></canvas></div>
      <div class="mrtg-legend" id="legend-user"></div>
    </div>
    <div class="audit-section">
      <div class="audit-header">
        <strong style="font-size:0.92rem;color:#e2e8f0">📋 ProFTPD 登入紀錄與檔案操作明細 (Login / Actor Account / IP / Action / Target Directory)</strong>
        <input type="text" id="auditFilterInput" class="audit-filter" placeholder="🔍 篩選操作帳號、目標目錄、IP 或檔名..." oninput="filterUserEvents()">
      </div>
      <div class="audit-table-wrap">
        <table class="audit-table">
          <thead>
            <tr>
              <th style="width:160px">時間 (Time)</th>
              <th style="width:165px">操作帳號 (Actor)</th>
              <th style="width:135px">來源 IP (Client IP)</th>
              <th style="width:130px">動作 (Action)</th>
              <th>目標目錄與檔案路徑明細 (Target Dir & File Detail)</th>
            </tr>
          </thead>
          <tbody id="userEventsTbody"></tbody>
        </table>
      </div>
    </div>
  </div>
</div>

<script>
const DATA = __JSON_PAYLOAD__;

function fmtBytes(b, signed = false) {
  if (!b) return "0 B";
  const sign = b < 0 ? "-" : (signed ? "+" : "");
  const v = Math.abs(b);
  const units = ["B", "KB", "MB", "GB", "TB"];
  const i = Math.min(units.length - 1, Math.floor(Math.log(v) / Math.log(1024)));
  return sign + (v / Math.pow(1024, i)).toFixed(i === 0 ? 0 : 2) + " " + units[i];
}

function fmtNum(n) {
  return Number(n || 0).toLocaleString();
}

function deltaClass(v) {
  if (v > 1024 * 1024) return "pos";
  if (v < -1024 * 1024) return "neg";
  return "";
}

function fmtFullTime(ts) {
  const d = new Date(ts * 1000);
  const pad = n => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function fmtShortRange(ts1, ts2) {
  const d1 = new Date(ts1 * 1000), d2 = new Date(ts2 * 1000);
  const pad = n => String(n).padStart(2, "0");
  const s1 = `${pad(d1.getMonth()+1)}/${pad(d1.getDate())} ${pad(d1.getHours())}:${pad(d1.getMinutes())}`;
  const s2 = `${pad(d2.getMonth()+1)}/${pad(d2.getDate())} ${pad(d2.getHours())}:${pad(d2.getMinutes())}`;
  return `${s1} ~ ${s2}`;
}

function renderKPIs() {
  const s = DATA.summary;
  const roots = (DATA.roots && DATA.roots.length) ? DATA.roots : [
    {
      index: 1,
      label: "HOME 目錄",
      path: DATA.ftp_root || "/home",
      fs_total_bytes: s.fs_total_bytes,
      fs_used_bytes: s.fs_used_bytes,
      fs_free_bytes: s.fs_free_bytes,
      fs_used_pct: s.fs_used_pct,
      ftp_bytes: s.ftp_total_bytes,
      ftp_files: s.ftp_total_files,
      dir_count: s.user_count
    }
  ];
  const est = s.days_until_full !== null ? `${s.days_until_full} days` : "Stable / N/A";
  const itCnt = s.it_account_count || DATA.users.filter(u => u.is_it).length;

  // 1. Per-HOME root directory capacity cards first (HOME 目錄 1, HOME 目錄 2, ...)
  const rootCardsHtml = roots.map(r => {
    const pct = Number(r.fs_used_pct || 0);
    const barColor = pct >= 90 ? "var(--crit)" : (pct >= 80 ? "var(--warn)" : "var(--mrtg-blue)");
    return `
      <div class="kpi-card kpi-root">
        <div class="label">📂 ${escapeHtml(r.label)} (<code>${escapeHtml(r.path)}</code>)</div>
        <div class="val" style="color:${barColor}">${escapeHtml(fmtBytes(r.fs_used_bytes))} <span style="font-size:0.95rem;color:var(--muted)">(${pct}%)</span></div>
        <div class="kpi-bar-bg"><div class="kpi-bar-fill" style="width:${Math.min(100, pct)}%;background:${barColor}"></div></div>
        <div class="kpi-stat-rows">
          <div class="kpi-stat-row"><span>總空間 (Total):</span><strong style="color:#f8fafc">${escapeHtml(fmtBytes(r.fs_total_bytes))}</strong></div>
          <div class="kpi-stat-row"><span>已使用 (Used):</span><strong style="color:#fbbf24">${escapeHtml(fmtBytes(r.fs_used_bytes))} (${pct}%)</strong></div>
          <div class="kpi-stat-row"><span>剩餘空間 (Free):</span><strong style="color:var(--mrtg-green)">${escapeHtml(fmtBytes(r.fs_free_bytes))}</strong></div>
          <div class="kpi-stat-row"><span>該區 FTP 目錄佔用:</span><span style="color:#38bdf8">${escapeHtml(fmtBytes(r.ftp_bytes))} (${r.dir_count} 目錄)</span></div>
        </div>
      </div>
    `;
  }).join("");

  // 2. Total FTP Home Directory usage card right after the individual HOME directory cards
  const totalFtpCardHtml = `
    <div class="kpi-card kpi-total-ftp">
      <div class="label" style="color:var(--mrtg-green)">📊 整個 FTP HOME 目錄總使用量 (Total FTP Size)</div>
      <div class="val" style="color:var(--mrtg-green)">${escapeHtml(fmtBytes(s.ftp_total_bytes))}</div>
      <div class="kpi-bar-bg"><div class="kpi-bar-fill" style="width:${Math.min(100, s.fs_used_pct)}%;background:var(--mrtg-green)"></div></div>
      <div class="kpi-stat-rows">
        <div class="kpi-stat-row"><span>FTP 總檔案 / 目錄數:</span><strong style="color:#f8fafc">${escapeHtml(fmtNum(s.ftp_total_files))} 檔 / ${s.user_count} 目錄</strong></div>
        <div class="kpi-stat-row"><span>全 HOME 區總空間:</span><strong style="color:#cbd5e1">${escapeHtml(fmtBytes(s.fs_total_bytes))} (${roots.length} 掛載區)</strong></div>
        <div class="kpi-stat-row"><span>全區總已用 / 總剩餘:</span><span>${escapeHtml(fmtBytes(s.fs_used_bytes))} (${s.fs_used_pct}%) / <strong style="color:var(--mrtg-green)">剩 ${escapeHtml(fmtBytes(s.fs_free_bytes))}</strong></span></div>
        <div class="kpi-stat-row"><span>預估磁碟滿載天數:</span><strong style="color:#38bdf8">${escapeHtml(est)}</strong></div>
      </div>
    </div>
  `;

  // 3. Growth & Account classification cards
  const extraCardsHtml = `
    <div class="kpi-card">
      <div class="label">📈 FTP 容量成長趨勢 (24h / 7d / 30d Growth)</div>
      <div class="val ${escapeHtml(deltaClass(s.delta_24h))}">${escapeHtml(fmtBytes(s.delta_24h, true))} <span style="font-size:0.85rem;color:var(--muted)">(24h)</span></div>
      <div class="kpi-stat-rows">
        <div class="kpi-stat-row"><span>近 1 小時變化 (1h):</span><strong>${escapeHtml(fmtBytes(s.delta_1h, true))}</strong></div>
        <div class="kpi-stat-row"><span>近 7 天成長 (7d):</span><strong class="${escapeHtml(deltaClass(s.delta_7d))}">${escapeHtml(fmtBytes(s.delta_7d, true))}</strong></div>
        <div class="kpi-stat-row"><span>近 30 天成長 (30d):</span><strong class="${escapeHtml(deltaClass(s.delta_30d))}">${escapeHtml(fmtBytes(s.delta_30d, true))}</strong></div>
      </div>
    </div>
    <div class="kpi-card">
      <div class="label">🛠️ 帳號分類統計 (Account Classification)</div>
      <div class="val">${s.user_count} 目錄 / <span style="color:#fbbf24">${itCnt} IT</span></div>
      <div class="kpi-stat-rows">
        <div class="kpi-stat-row"><span>📁 一般 FTP 專屬目錄:</span><strong>${s.user_count} 個</strong></div>
        <div class="kpi-stat-row"><span>🛠️ IT 專屬跨目錄帳號:</span><strong style="color:#fbbf24">${itCnt} 個 (可跨目錄上傳)</strong></div>
        <div class="kpi-stat-row"><span>📂 監控 HOME 根目錄數:</span><strong>${roots.length} 個</strong></div>
      </div>
    </div>
  `;

  document.getElementById("kpiGrid").innerHTML = rootCardsHtml + totalFtpCardHtml + extraCardsHtml;
}

const CHART_STATE = {};
const tooltipEl = document.getElementById("chartTooltip");

function initMRTGChart(canvasId, legendId, allPoints) {
  const canvas = document.getElementById(canvasId);
  const badgeEl = document.getElementById("badge-" + canvasId);
  const resetBtn = document.getElementById("reset-" + canvasId);

  CHART_STATE[canvasId] = {
    canvasId,
    legendId,
    allPoints: allPoints || [],
    viewPoints: allPoints || [],
    isZoomed: false,
    hoverIdx: null,
    isDragging: false,
    dragStartX: null,
    dragCurX: null,
    padL: 68, padR: 64, padT: 16, padB: 26
  };

  if (resetBtn) {
    resetBtn.onclick = () => resetChartZoom(canvasId);
  }
  if (badgeEl) badgeEl.style.display = "none";
  if (resetBtn) resetBtn.style.display = "none";

  if (!canvas.dataset.boundInteractive) {
    canvas.dataset.boundInteractive = "1";

    const getCanvasX = (evt) => {
      const rect = canvas.getBoundingClientRect();
      return ((evt.clientX - rect.left) / rect.width) * canvas.width;
    };

    const findNearestIdx = (st, cx) => {
      const pts = st.viewPoints;
      if (!pts || pts.length === 0) return null;
      const plotW = canvas.width - st.padL - st.padR;
      const tMin = pts[0][0], tMax = Math.max(pts[pts.length - 1][0], tMin + 60);
      const ratio = Math.max(0, Math.min(1, (cx - st.padL) / plotW));
      const targetTs = tMin + ratio * (tMax - tMin);
      let bestIdx = 0, bestDiff = Infinity;
      for (let i = 0; i < pts.length; i++) {
        const diff = Math.abs(pts[i][0] - targetTs);
        if (diff < bestDiff) { bestDiff = diff; bestIdx = i; }
      }
      return bestIdx;
    };

    canvas.addEventListener("mousedown", (evt) => {
      if (evt.button !== 0) return;
      const st = CHART_STATE[canvasId];
      if (!st || !st.viewPoints.length) return;
      const cx = getCanvasX(evt);
      const plotMin = st.padL, plotMax = canvas.width - st.padR;
      if (cx < plotMin || cx > plotMax) return;
      st.isDragging = true;
      st.dragStartX = cx;
      st.dragCurX = cx;
    });

    canvas.addEventListener("mousemove", (evt) => {
      const st = CHART_STATE[canvasId];
      if (!st || !st.viewPoints.length) return;
      const cx = getCanvasX(evt);
      const plotMin = st.padL, plotMax = canvas.width - st.padR;
      const clampedX = Math.max(plotMin, Math.min(plotMax, cx));

      if (st.isDragging) {
        st.dragCurX = clampedX;
      }
      st.hoverIdx = findNearestIdx(st, clampedX);
      renderChartState(canvasId);
      updateTooltip(evt, st);
    });

    window.addEventListener("mouseup", () => {
      const st = CHART_STATE[canvasId];
      if (!st || !st.isDragging) return;
      st.isDragging = false;
      const x1 = Math.min(st.dragStartX, st.dragCurX);
      const x2 = Math.max(st.dragStartX, st.dragCurX);
      st.dragStartX = null;
      st.dragCurX = null;

      if (x2 - x1 >= 12 && st.viewPoints.length > 2) {
        const idx1 = findNearestIdx(st, x1);
        const idx2 = findNearestIdx(st, x2);
        if (idx1 !== null && idx2 !== null && idx2 > idx1) {
          st.viewPoints = st.viewPoints.slice(idx1, idx2 + 1);
          st.isZoomed = true;
          st.hoverIdx = null;
          const bEl = document.getElementById("badge-" + canvasId);
          const rBtn = document.getElementById("reset-" + canvasId);
          if (bEl) {
            bEl.textContent = "區間: " + fmtShortRange(st.viewPoints[0][0], st.viewPoints[st.viewPoints.length - 1][0]);
            bEl.style.display = "inline-block";
          }
          if (rBtn) rBtn.style.display = "inline-block";
        }
      }
      renderChartState(canvasId);
    });

    canvas.addEventListener("mouseleave", () => {
      const st = CHART_STATE[canvasId];
      if (!st) return;
      st.hoverIdx = null;
      tooltipEl.style.display = "none";
      renderChartState(canvasId);
    });

    canvas.addEventListener("dblclick", () => {
      resetChartZoom(canvasId);
    });
  }

  renderChartState(canvasId);
}

function resetChartZoom(canvasId) {
  const st = CHART_STATE[canvasId];
  if (!st) return;
  st.viewPoints = st.allPoints;
  st.isZoomed = false;
  st.hoverIdx = null;
  const bEl = document.getElementById("badge-" + canvasId);
  const rBtn = document.getElementById("reset-" + canvasId);
  if (bEl) bEl.style.display = "none";
  if (rBtn) rBtn.style.display = "none";
  renderChartState(canvasId);
}

function updateTooltip(evt, st) {
  const pts = st.viewPoints;
  if (!pts || !pts.length || st.hoverIdx === null) {
    tooltipEl.style.display = "none";
    return;
  }
  if (st.isDragging && Math.abs(st.dragCurX - st.dragStartX) >= 12) {
    const plotW = document.getElementById(st.canvasId).width - st.padL - st.padR;
    const tMin = pts[0][0], tMax = Math.max(pts[pts.length - 1][0], tMin + 60);
    const x1 = Math.min(st.dragStartX, st.dragCurX), x2 = Math.max(st.dragStartX, st.dragCurX);
    const ts1 = tMin + ((x1 - st.padL) / plotW) * (tMax - tMin);
    const ts2 = tMin + ((x2 - st.padL) / plotW) * (tMax - tMin);
    document.getElementById("chartTooltip").innerHTML = `<div class="tt-time">🔍 框選放大區間</div><div>${escapeHtml(fmtFullTime(ts1))}<br>至 ${escapeHtml(fmtFullTime(ts2))}</div>`;
  } else {
    const p = pts[st.hoverIdx];
    const prev = st.hoverIdx > 0 ? pts[st.hoverIdx - 1] : null;
    const deltaB = prev ? (p[1] - prev[1]) : 0;
    tooltipEl.innerHTML = `
      <div class="tt-time">🕒 ${escapeHtml(fmtFullTime(p[0]))}</div>
      <div class="tt-row"><span class="legend-green">■ 容量 (Size):</span><strong>${escapeHtml(fmtBytes(p[1]))}</strong></div>
      <div class="tt-row"><span class="legend-blue">━ 檔案數 (Files):</span><strong>${escapeHtml(fmtNum(p[2]))}</strong></div>
      <div class="tt-row"><span style="color:#94a3b8">Δ 較前一取樣:</span><span>${escapeHtml(fmtBytes(deltaB, true))}</span></div>
    `;
  }
  tooltipEl.style.display = "block";
  const pad = 14;
  let left = evt.clientX + pad;
  let top = evt.clientY + pad;
  const ttRect = tooltipEl.getBoundingClientRect();
  if (left + ttRect.width > window.innerWidth - 10) left = evt.clientX - ttRect.width - pad;
  if (top + ttRect.height > window.innerHeight - 10) top = evt.clientY - ttRect.height - pad;
  tooltipEl.style.left = left + "px";
  tooltipEl.style.top = top + "px";
}

function renderChartState(canvasId) {
  const st = CHART_STATE[canvasId];
  if (!st) return;
  const canvas = document.getElementById(canvasId);
  const ctx = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  ctx.clearRect(0, 0, W, H);
  const { padL, padR, padT, padB, viewPoints: points, legendId } = st;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  if (!points || points.length === 0) {
    ctx.fillStyle = "#94a3b8";
    ctx.fillText("Waiting for data samples...", W / 2 - 60, H / 2);
    return;
  }

  const bytesArr = points.map(p => p[1]), filesArr = points.map(p => p[2]);
  const minB = Math.min(...bytesArr), maxB = Math.max(...bytesArr, 1024);
  const avgB = bytesArr.reduce((a, b) => a + b, 0) / bytesArr.length, curB = bytesArr[bytesArr.length - 1];
  const minF = Math.min(...filesArr), maxF = Math.max(...filesArr, 1);
  const avgF = Math.round(filesArr.reduce((a, b) => a + b, 0) / filesArr.length), curF = filesArr[filesArr.length - 1];

  const baseB = st.isZoomed ? Math.max(0, minB - (maxB - minB) * 0.15) : 0;
  const spanB = Math.max(1024, maxB - baseB);
  const baseF = st.isZoomed ? Math.max(0, Math.floor(minF - (maxF - minF) * 0.15)) : 0;
  const spanF = Math.max(1, maxF - baseF);

  ctx.strokeStyle = "#1e293b";
  ctx.lineWidth = 1;
  ctx.font = "11px Consolas, monospace";
  for (let i = 0; i <= 4; i++) {
    const y = padT + (plotH * i / 4);
    ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(padL + plotW, y); ctx.stroke();
    ctx.fillStyle = "#22c55e"; ctx.textAlign = "right"; ctx.fillText(fmtBytes(baseB + spanB * (1 - i / 4)), padL - 6, y + 4);
    ctx.fillStyle = "#38bdf8"; ctx.textAlign = "left"; ctx.fillText(fmtNum(Math.round(baseF + spanF * (1 - i / 4))), padL + plotW + 6, y + 4);
  }

  const tMin = points[0][0], tMax = Math.max(points[points.length - 1][0], tMin + 60);
  const xOf = ts => padL + ((ts - tMin) / (tMax - tMin)) * plotW;
  const yOfB = b => padT + plotH - ((b - baseB) / spanB) * plotH;
  const yOfF = f => padT + plotH - ((f - baseF) / spanF) * plotH;

  ctx.beginPath();
  ctx.moveTo(xOf(points[0][0]), padT + plotH);
  points.forEach(p => ctx.lineTo(xOf(p[0]), yOfB(p[1])));
  ctx.lineTo(xOf(points[points.length - 1][0]), padT + plotH);
  ctx.closePath();
  ctx.fillStyle = "rgba(34, 197, 94, 0.25)";
  ctx.fill();

  ctx.beginPath();
  points.forEach((p, idx) => idx === 0 ? ctx.moveTo(xOf(p[0]), yOfB(p[1])) : ctx.lineTo(xOf(p[0]), yOfB(p[1])));
  ctx.strokeStyle = "#22c55e";
  ctx.lineWidth = 2;
  ctx.stroke();

  ctx.beginPath();
  points.forEach((p, idx) => idx === 0 ? ctx.moveTo(xOf(p[0]), yOfF(p[2])) : ctx.lineTo(xOf(p[0]), yOfF(p[2])));
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 1.6;
  ctx.stroke();

  if (st.isDragging && st.dragStartX !== null && st.dragCurX !== null) {
    const rx = Math.min(st.dragStartX, st.dragCurX);
    const rw = Math.abs(st.dragCurX - st.dragStartX);
    ctx.fillStyle = "rgba(250, 204, 21, 0.18)";
    ctx.fillRect(rx, padT, rw, plotH);
    ctx.strokeStyle = "#facc15";
    ctx.lineWidth = 1.2;
    ctx.strokeRect(rx, padT, rw, plotH);
  }

  if (st.hoverIdx !== null && points[st.hoverIdx]) {
    const hp = points[st.hoverIdx];
    const hx = xOf(hp[0]), hyB = yOfB(hp[1]), hyF = yOfF(hp[2]);
    ctx.save();
    ctx.setLineDash([4, 4]);
    ctx.strokeStyle = "rgba(248, 250, 252, 0.55)";
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(hx, padT); ctx.lineTo(hx, padT + plotH); ctx.stroke();
    ctx.restore();

    ctx.fillStyle = "#22c55e";
    ctx.beginPath(); ctx.arc(hx, hyB, 4, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#090e1a"; ctx.lineWidth = 1.5; ctx.stroke();

    ctx.fillStyle = "#38bdf8";
    ctx.beginPath(); ctx.arc(hx, hyF, 3.5, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#090e1a"; ctx.lineWidth = 1.5; ctx.stroke();
  }

  ctx.fillStyle = "#94a3b8";
  ctx.textAlign = "center";
  const ticks = 4;
  for (let i = 0; i <= ticks; i++) {
    const ts = tMin + ((tMax - tMin) * i / ticks);
    const d = new Date(ts * 1000);
    const pad = n => String(n).padStart(2, "0");
    const span = tMax - tMin;
    const label = span <= 172800
      ? `${pad(d.getMonth() + 1)}/${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
      : `${d.getMonth() + 1}/${d.getDate()} ${pad(d.getHours())}:00`;
    ctx.fillText(label, padL + (plotW * i / ticks), H - 7);
  }

  const rangeDeltaB = points[points.length - 1][1] - points[0][1];
  document.getElementById(legendId).innerHTML = `
    <div><span class="legend-green">■ Size</span> Max: ${fmtBytes(maxB)} | Avg: ${fmtBytes(avgB)} | Cur: ${fmtBytes(curB)} (${fmtBytes(rangeDeltaB, true)})</div>
    <div><span class="legend-blue">━ Files</span> Max: ${fmtNum(maxF)} | Avg: ${fmtNum(avgF)} | Cur: ${fmtNum(curF)}</div>
  `;
}

function actionBadgeClass(act) {
  if (!act) return "act-login";
  if (act.indexOf("失敗") !== -1 || act.indexOf("FAIL") !== -1) return "act-fail";
  if (act.indexOf("上傳") !== -1 || act.indexOf("UPLOAD") !== -1 || act.indexOf("STOR") !== -1 || act.indexOf("APPE") !== -1) return "act-upload";
  if (act.indexOf("下載") !== -1 || act.indexOf("DOWNLOAD") !== -1 || act.indexOf("RETR") !== -1) return "act-download";
  if (act.indexOf("刪") !== -1 || act.indexOf("DELE") !== -1 || act.indexOf("RMD") !== -1) return "act-delete";
  return "act-login";
}

function escapeHtml(s) {
  return String(s || "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function fmtEventTime(e) {
  // Prefer the epoch timestamp so event times use the same (browser) timezone as the charts
  if (e && e.ts) {
    const d = new Date(e.ts * 1000);
    const pad = n => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
  }
  return (e && e.time) || "-";
}

let USER_SORT = { key: "bytes", desc: true };
let CURRENT_CAT_FILTER = "all";

function sortUsers(key) {
  if (USER_SORT.key === key) {
    USER_SORT.desc = !USER_SORT.desc;
  } else {
    USER_SORT = { key: key, desc: key !== "username" && key !== "category" };
  }
  renderUsers();
}

function setCategoryFilter(cat) {
  CURRENT_CAT_FILTER = cat;
  renderCategoryTabs();
  renderUsers();
}

function renderCategoryTabs() {
  const tabWrap = document.getElementById("categoryTabs");
  if (!tabWrap) return;
  const allCnt = DATA.users.length;
  const itCnt = DATA.users.filter(u => u.is_it).length;
  const stdCnt = DATA.users.filter(u => !u.is_it).length;

  const tabs = [
    { id: "all", label: `全部帳號與目錄 (${allCnt})`, isIt: false },
    { id: "it", label: `🛠️ IT 專屬帳號 / 跨目錄權限 (${itCnt})`, isIt: true },
    { id: "user", label: `📁 一般 FTP 專屬目錄 (${stdCnt})`, isIt: false }
  ];

  const roots = Array.from(new Set(DATA.users.filter(u => u.has_own_dir && u.home_root).map(u => u.home_root)));
  if (roots.length > 1) {
    roots.forEach(r => {
      const rCnt = DATA.users.filter(u => u.home_root === r && u.has_own_dir).length;
      tabs.push({ id: "root:" + r, label: `📂 ${r} (${rCnt})`, isIt: false });
    });
  }

  tabWrap.innerHTML = tabs.map(t => {
    const activeCls = CURRENT_CAT_FILTER === t.id ? (t.isIt ? "active-it" : "active") : "";
    return `<button class="filter-tab ${activeCls}" onclick="setCategoryFilter('${escapeHtml(t.id)}')">${escapeHtml(t.label)}</button>`;
  }).join("");
}

function renderITAccountsPanel() {
  const panel = document.getElementById("itAccountsPanel");
  if (!panel) return;
  const itRows = DATA.users.map((u, idx) => ({ u, idx })).filter(r => r.u.is_it);
  if (!itRows.length) {
    panel.style.display = "none";
    return;
  }
  panel.style.display = "block";
  const rowsHtml = itRows.map(({ u, idx }) => {
    const evCount = (u.events && u.events.length) ? u.events.length : 0;
    const lastTxt = u.last_ts ? fmtEventTime({ ts: u.last_ts }) : (u.last_time || "-");
    const tDirs = (u.target_dirs && u.target_dirs.length)
      ? u.target_dirs.map(d => `<span class="dir-chip">📁 ${escapeHtml(d)}</span>`).join("")
      : `<span style="color:#94a3b8;font-size:0.76rem">可存取全部 FTP 目錄 (${escapeHtml(u.home_root || DATA.ftp_root)})</span>`;
    const scopeInfo = u.has_own_dir
      ? `專屬目錄: <code>${escapeHtml(u.home_root)}/${escapeHtml(u.username)}</code> (${fmtBytes(u.bytes)})`
      : `全域根目錄: <code>${escapeHtml(u.home_root || DATA.ftp_root)}</code> (跨目錄共用)`;
    return `
      <tr>
        <td>
          <a class="user-link" style="color:#fbbf24;border-bottom-color:rgba(251,191,36,0.5)" onclick="showUserChart(${idx})">🛠️ ${escapeHtml(u.username)}</a>
        </td>
        <td><span class="cat-badge cat-it">🛠️ IT 專屬 (跨目錄上傳)</span></td>
        <td style="font-size:0.79rem;color:#e2e8f0">
          <div>${scopeInfo}</div>
          <div style="color:#94a3b8;font-size:0.73rem;margin-top:2px">依據: ${escapeHtml(u.it_reason || "具備跨目錄存取與上傳權限")}</div>
        </td>
        <td>${tDirs}</td>
        <td>
          ${lastTxt !== "-" ? `<div style="font-size:0.78rem;color:#e2e8f0">${escapeHtml(lastTxt)}</div><div style="font-size:0.73rem;color:var(--mrtg-blue)">IP: ${escapeHtml(u.last_ip || "-")}</div>` : `<span style="color:var(--muted)">-</span>`}
        </td>
        <td>
          <button class="btn" style="color:#fbbf24;border-color:#f59e0b" onclick="showUserChart(${idx})">📋 跨目錄操作紀錄 (${evCount})</button>
        </td>
      </tr>
    `;
  }).join("");

  panel.innerHTML = `
    <div class="it-panel-header">
      <div class="it-panel-title">🛠️ IT 專屬跨目錄帳號分類 (可上傳至各 FTP 目錄 — 共 ${itRows.length} 個帳號)</div>
      <div style="font-size:0.76rem;color:#cbd5e1">自動偵測來源：Home 目錄設為 FTP 根目錄、ProFTPD 跨目錄上傳紀錄、POSIX ACL、多群組權限或 config.env (IT_USERS)</div>
    </div>
    <table style="border-color:rgba(245,158,11,0.35)">
      <thead>
        <tr>
          <th style="width:170px">IT 專屬帳號</th>
          <th style="width:160px">權限分類</th>
          <th>存取範圍與分類依據 (Scope & Basis)</th>
          <th>近期已上傳 / 存取之目標 FTP 目錄</th>
          <th style="width:175px">最近登入 / IP</th>
          <th style="width:170px">稽核明細</th>
        </tr>
      </thead>
      <tbody>${rowsHtml}</tbody>
    </table>
  `;
}

function renderUsers() {
  const tbody = document.getElementById("userTbody");
  const fEl = document.getElementById("userFilterInput");
  const q = fEl ? fEl.value.trim().toLowerCase() : "";
  const rows = DATA.users
    .map((u, idx) => ({ u, idx }))
    .filter(({ u }) => {
      if (CURRENT_CAT_FILTER === "it" && !u.is_it) return false;
      if (CURRENT_CAT_FILTER === "user" && u.is_it) return false;
      if (CURRENT_CAT_FILTER.indexOf("root:") === 0) {
        const targetRoot = CURRENT_CAT_FILTER.slice(5);
        if (u.home_root !== targetRoot) return false;
      }
      if (!q) return true;
      const catText = u.is_it ? "it 專屬 跨目錄" : "一般 目錄 user";
      const tDirsText = (u.target_dirs || []).join(" ").toLowerCase();
      return (
        u.username.toLowerCase().includes(q) ||
        String(u.last_ip || "").toLowerCase().includes(q) ||
        String(u.home_root || "").toLowerCase().includes(q) ||
        catText.includes(q) ||
        tDirsText.includes(q)
      );
    });
  rows.sort((a, b) => {
    const k = USER_SORT.key;
    const va = a.u[k] === undefined ? 0 : a.u[k], vb = b.u[k] === undefined ? 0 : b.u[k];
    let c = (typeof va === "string") ? va.localeCompare(vb) : (va - vb);
    return USER_SORT.desc ? -c : c;
  });
  const hasMultiRoots = (DATA.ftp_root || "").indexOf(",") !== -1;
  tbody.innerHTML = rows.map(({ u, idx }) => {
    const evCount = (u.events && u.events.length) ? u.events.length : 0;
    const lastTxt = u.last_ts ? fmtEventTime({ ts: u.last_ts }) : u.last_time;
    const lastInfo = (lastTxt && lastTxt !== "-")
      ? `<div style="font-size:0.78rem;color:#e2e8f0">${escapeHtml(lastTxt)}</div><div style="font-size:0.73rem;color:var(--mrtg-blue)">IP: ${escapeHtml(u.last_ip)}</div>`
      : `<span style="color:var(--muted);font-size:0.78rem">-</span>`;
    const rootTag = ((hasMultiRoots || !u.has_own_dir) && u.home_root)
      ? `<span style="font-size:0.72rem;color:var(--muted);margin-left:6px">[${escapeHtml(u.home_root)}]</span>`
      : "";
    const icon = u.is_it ? "🛠️" : "👤";
    const catBadge = u.is_it
      ? `<span class="cat-badge cat-it" title="${escapeHtml(u.it_reason || '可上傳至每個 FTP 目錄')}">🛠️ IT 專屬 (跨目錄)</span>`
      : `<span class="cat-badge cat-user">📁 一般 FTP 目錄</span>`;
    const sizeCell = u.has_own_dir
      ? fmtBytes(u.bytes)
      : `<span style="color:#fbbf24;font-size:0.78rem">跨目錄共用 (${escapeHtml(u.home_root || DATA.ftp_root)})</span>`;
    const shareCell = u.has_own_dir
      ? `<div class="bar-bg"><div class="bar-fill" style="width:${Math.min(100, u.pct_of_ftp)}%"></div></div>${u.pct_of_ftp}%`
      : `<span style="color:var(--muted);font-size:0.76rem">全域權限 (${(u.target_dirs && u.target_dirs.length) ? ('已存取 ' + u.target_dirs.length + ' 目錄') : '可存取全目錄'})</span>`;
    const filesCell = u.has_own_dir
      ? fmtNum(u.files)
      : `<span style="color:#cbd5e1;font-size:0.78rem">${fmtNum(u.files)} 次檔案操作</span>`;
    const d24Cell = u.has_own_dir ? fmtBytes(u.delta_24h, true) : "-";
    const d7Cell = u.has_own_dir ? fmtBytes(u.delta_7d, true) : "-";
    const d30Cell = u.has_own_dir ? fmtBytes(u.delta_30d, true) : "-";

    return `
    <tr class="${u.is_it ? 'row-it' : ''}">
      <td><a class="user-link" style="${u.is_it ? 'color:#fbbf24;border-bottom-color:rgba(251,191,36,0.5)' : ''}" onclick="showUserChart(${idx})" title="點擊檢視 ${escapeHtml(u.username)} 的趨勢圖與 ProFTPD 登入/動作紀錄">${icon} ${escapeHtml(u.username)}</a>${rootTag}</td>
      <td>${catBadge}</td>
      <td>${sizeCell}</td>
      <td>${shareCell}</td>
      <td>${filesCell}</td>
      <td class="${u.has_own_dir ? deltaClass(u.delta_24h) : ''}">${d24Cell}</td>
      <td class="${u.has_own_dir ? deltaClass(u.delta_7d) : ''}">${d7Cell}</td>
      <td class="${u.has_own_dir ? deltaClass(u.delta_30d) : ''}">${d30Cell}</td>
      <td>${lastInfo}</td>
      <td><button class="btn" onclick="showUserChart(${idx})">📊 圖表與紀錄 (${evCount})</button></td>
    </tr>
  `;
  }).join("");
}

let CURRENT_MODAL_USER = null;

function renderUserEventsTable(u, filterText = "") {
  const tbody = document.getElementById("userEventsTbody");
  const events = (u && u.events) ? u.events : [];
  const q = filterText.trim().toLowerCase();
  const filtered = q
    ? events.filter(e =>
        fmtEventTime(e).toLowerCase().includes(q) ||
        (e.actor && e.actor.toLowerCase().includes(q)) ||
        (e.target_dir && e.target_dir.toLowerCase().includes(q)) ||
        (e.ip && e.ip.toLowerCase().includes(q)) ||
        (e.action && e.action.toLowerCase().includes(q)) ||
        (e.detail && e.detail.toLowerCase().includes(q))
      )
    : events;

  if (!filtered.length) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align:center;color:var(--muted);padding:18px">尚無符合的 ProFTPD 登入或檔案操作紀錄（請確認 AWS 主機上的 ProFTPD Log 路徑設定於 config.env 的 PROFTPD_LOG_PATHS）</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered.map(e => {
    const actorName = e.actor || u.username;
    const isItActor = e.is_it_actor || u.is_it || (actorName !== u.username);
    const actorHtml = isItActor
      ? `<strong style="color:#fbbf24">🛠️ ${escapeHtml(actorName)}</strong> <span class="cat-badge cat-it" style="padding:1px 5px;font-size:0.68rem">IT 專屬</span>`
      : `<strong>${escapeHtml(actorName)}</strong>`;
    const targetChip = (e.target_dir && e.target_dir !== actorName)
      ? `<span class="dir-chip" style="color:#38bdf8;border-color:rgba(56,189,248,0.35)">📁 目錄: ${escapeHtml(e.target_dir)}</span> `
      : "";
    const detailText = e.clean_detail || e.detail;
    return `
    <tr>
      <td style="color:#fde047">${escapeHtml(fmtEventTime(e))}</td>
      <td>${actorHtml}</td>
      <td style="color:#38bdf8">${escapeHtml(e.ip)}</td>
      <td><span class="act-badge ${actionBadgeClass(e.action)}">${escapeHtml(e.action)}</span></td>
      <td style="color:#cbd5e1;word-break:break-all">${targetChip}${escapeHtml(detailText)}</td>
    </tr>
  `;
  }).join("");
}

function filterUserEvents() {
  if (!CURRENT_MODAL_USER) return;
  const q = document.getElementById("auditFilterInput").value || "";
  renderUserEventsTable(CURRENT_MODAL_USER, q);
}

function showUserChart(idx) {
  const u = DATA.users[idx];
  CURRENT_MODAL_USER = u;
  const rootPrefix = u.home_root || DATA.ftp_root;
  const roleTag = u.is_it ? " [🛠️ IT 專屬跨目錄帳號]" : " [📁 一般 FTP 目錄]";
  document.getElementById("modalTitle").textContent = u.has_own_dir
    ? `帳號詳情與 ProFTPD 紀錄: ${rootPrefix}/${u.username}${roleTag}`
    : `IT 專屬跨目錄帳號稽核紀錄: ${u.username} (存取範圍: ${rootPrefix})${roleTag}`;
  const sizeDesc = u.has_own_dir
    ? `目前容量: ${fmtBytes(u.bytes)} (${fmtNum(u.files)} 檔案)`
    : `權限依據: ${u.it_reason || '可上傳至每個 FTP 目錄'} | 已存取目標目錄: ${(u.target_dirs && u.target_dirs.length) ? u.target_dirs.join(', ') : '全部目錄'}`;
  document.getElementById("modalSub").textContent = `${sizeDesc} | 最近活動: ${u.last_ts ? fmtEventTime({ ts: u.last_ts }) : (u.last_time || '-')} (IP: ${u.last_ip || '-'})`;
  document.getElementById("auditFilterInput").value = "";
  const chartSec = document.getElementById("modalChartSection");
  if (chartSec) {
    chartSec.style.display = (u.has_own_dir && u.series && u.series.length) ? "block" : "none";
  }
  document.getElementById("userModal").style.display = "flex";
  if (u.has_own_dir && u.series && u.series.length) {
    initMRTGChart("canvas-user", "legend-user", u.series);
  }
  renderUserEventsTable(u, "");
}

renderKPIs();
initMRTGChart("canvas-day", "legend-day", DATA.series.day);
initMRTGChart("canvas-week", "legend-week", DATA.series.week);
initMRTGChart("canvas-month", "legend-month", DATA.series.month);
initMRTGChart("canvas-year", "legend-year", DATA.series.year);
renderITAccountsPanel();
renderCategoryTabs();
renderUsers();

// Auto-refresh every 5 minutes, but postpone while the user is viewing a modal,
// dragging a selection, typing a search, or has a zoomed chart.
setInterval(() => {
  const modalOpen = document.getElementById("userModal").style.display === "flex";
  const busy = Object.values(CHART_STATE).some(s => s.isDragging || s.isZoomed);
  const typing = (document.getElementById("userFilterInput").value || "").length > 0;
  if (!modalOpen && !busy && !typing) location.reload();
}, 300000);
</script>
</body>
</html>
"""


def _atomic_write_text(path, text):
    tmp = path + ".tmp"
    if not isinstance(text, text_type):
        text = text.decode("utf-8", errors="replace")
    with io.open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    _atomic_replace(tmp, path)


def write_dashboard(payload, html_dir, db_path="", bundle_tar="", cfg=None):
    cfg = cfg or {}
    include_json = cfg.get("BUNDLE_INCLUDE_DATA_JSON", "false").lower() == "true"
    include_db = cfg.get("BUNDLE_INCLUDE_DB", "false").lower() == "true"

    _makedirs(html_dir)
    json_path = os.path.join(html_dir, "data.json")
    html_path = os.path.join(html_dir, "index.html")
    bundle_db = os.path.join(html_dir, "ftp_growth.db")

    compact_json = json.dumps(payload, separators=(",", ":"))
    if not isinstance(compact_json, text_type):
        compact_json = compact_json.decode("utf-8", errors="replace")
    if include_json:
        _atomic_write_text(json_path, compact_json)
    elif os.path.isfile(json_path):
        try:
            os.remove(json_path)
        except OSError:
            pass

    safe_json = compact_json.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    html = (
        HTML_TEMPLATE.replace("__HOSTNAME__", _html_escape(payload.get("hostname", "ftp-server")))
        .replace("__FTP_ROOT__", _html_escape(payload.get("ftp_root", "/home")))
        .replace("__GENERATED_AT__", _html_escape(payload.get("generated_at", "")))
        .replace("__JSON_PAYLOAD__", safe_json)
    )
    _atomic_write_text(html_path, html)

    if include_db and db_path and os.path.isfile(db_path):
        if os.path.abspath(db_path) != os.path.abspath(bundle_db):
            tmp_db = bundle_db + ".tmp"
            if os.path.exists(tmp_db):
                os.remove(tmp_db)
            src_conn = sqlite3.connect(db_path)
            try:
                if hasattr(src_conn, "backup"):
                    dst_conn = sqlite3.connect(tmp_db)
                    src_conn.backup(dst_conn)
                    dst_conn.close()
                else:
                    try:
                        src_conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                    except sqlite3.Error:
                        pass
                    shutil.copy2(db_path, tmp_db)
            finally:
                src_conn.close()
            _atomic_replace(tmp_db, bundle_db)
    elif not include_db and os.path.isfile(bundle_db) and (not db_path or os.path.abspath(db_path) != os.path.abspath(bundle_db)):
        try:
            os.remove(bundle_db)
        except OSError:
            pass

    if bundle_tar:
        _makedirs(os.path.dirname(os.path.abspath(bundle_tar)))
        tmp_tar = bundle_tar + ".tmp"
        tar_files = ["index.html"]
        if include_json:
            tar_files.append("data.json")
        if include_db:
            tar_files.append("ftp_growth.db")
        try:
            tf = tarfile.open(tmp_tar, "w:gz", compresslevel=9)
        except TypeError:
            tf = tarfile.open(tmp_tar, "w:gz")
        try:
            for fname in tar_files:
                fpath = os.path.join(html_dir, fname)
                if os.path.isfile(fpath):
                    tf.add(fpath, arcname=fname)
        finally:
            tf.close()
        _atomic_replace(tmp_tar, bundle_tar)

    return html_path


def seed_demo_data(conn, cfg):
    """Seeds 35 days of realistic synthetic data so you can preview MRTG graphs immediately."""
    now_ts = int(time.time())
    users = ["client_alpha", "vendor_edifact", "erp_daily_sync", "logistics_csv", "backup_drop"]
    cfg_roots = _parse_ftp_roots(cfg.get("FTP_ROOT", "/home"))
    demo_roots = cfg_roots if len(cfg_roots) > 1 else ["/home", "/data/ftp_home"]
    cfg["FTP_ROOT"] = ", ".join(demo_roots)

    root1_total = 200 * (1024 ** 3)
    root2_total = 300 * (1024 ** 3)
    fs_total = root1_total + root2_total
    base_other = 45 * (1024 ** 3)

    user_roots_map = {}
    for idx, u in enumerate(users):
        r_path = demo_roots[0] if idx < 3 else demo_roots[min(1, len(demo_roots) - 1)]
        user_roots_map[u] = r_path
        conn.execute(
            "INSERT OR REPLACE INTO meta (key, val) VALUES (?, ?)",
            ("user_root:{0}".format(u), r_path),
        )

    sys_rows = []
    usr_rows = []
    steps = 35 * 48
    start_ts = now_ts - (35 * 86400)
    user_state = dict((u, [2 * (1024 ** 3) * (i + 1), 1200 * (i + 1)]) for i, u in enumerate(users))

    for s in range(steps + 1):
        ts = start_ts + s * 1800
        tot_b = 0
        tot_f = 0
        for idx, u in enumerate(users):
            burst = (25 * 1024 * 1024) if (s % (18 + idx * 5) == 0) else (1 * 1024 * 1024 * (idx + 1))
            user_state[u][0] += burst
            user_state[u][1] += (3 + idx)
            tot_b += user_state[u][0]
            tot_f += user_state[u][1]
            if s > steps - (7 * 48) or s % 12 == 0:
                usr_rows.append((ts, u, user_state[u][0], user_state[u][1]))
        used = min(fs_total - (1024 ** 3), base_other + tot_b)
        sys_rows.append((ts, tot_b, tot_f, fs_total, used, fs_total - used))

    conn.executemany(
        "INSERT OR REPLACE INTO system_samples VALUES (?, ?, ?, ?, ?, ?)",
        sys_rows,
    )
    conn.executemany(
        "INSERT OR REPLACE INTO user_samples VALUES (?, ?, ?, ?)",
        usr_rows,
    )

    r1_ftp_b = sum(user_state[u][0] for u in users if user_roots_map[u] == demo_roots[0])
    r1_ftp_f = sum(user_state[u][1] for u in users if user_roots_map[u] == demo_roots[0])
    r1_dirs = len([u for u in users if user_roots_map[u] == demo_roots[0]])
    r1_used = min(root1_total - (1024 ** 3), (20 * (1024 ** 3)) + r1_ftp_b)

    demo_root_stats = [
        {
            "path": demo_roots[0],
            "fs_total_bytes": root1_total,
            "fs_used_bytes": r1_used,
            "fs_free_bytes": root1_total - r1_used,
            "fs_used_pct": round((r1_used / float(root1_total) * 100.0), 2),
            "ftp_bytes": r1_ftp_b,
            "ftp_files": r1_ftp_f,
            "dir_count": r1_dirs,
        }
    ]
    if len(demo_roots) > 1:
        r2_ftp_b = sum(user_state[u][0] for u in users if user_roots_map[u] == demo_roots[1])
        r2_ftp_f = sum(user_state[u][1] for u in users if user_roots_map[u] == demo_roots[1])
        r2_dirs = len([u for u in users if user_roots_map[u] == demo_roots[1]])
        r2_used = min(root2_total - (1024 ** 3), (25 * (1024 ** 3)) + r2_ftp_b)
        demo_root_stats.append(
            {
                "path": demo_roots[1],
                "fs_total_bytes": root2_total,
                "fs_used_bytes": r2_used,
                "fs_free_bytes": root2_total - r2_used,
                "fs_used_pct": round((r2_used / float(root2_total) * 100.0), 2),
                "ftp_bytes": r2_ftp_b,
                "ftp_files": r2_ftp_f,
                "dir_count": r2_dirs,
            }
        )
    conn.execute("INSERT OR REPLACE INTO meta (key, val) VALUES ('ftp_root', ?)", (", ".join(demo_roots),))
    conn.execute("INSERT OR REPLACE INTO meta (key, val) VALUES ('root_stats_json', ?)", (json.dumps(demo_root_stats),))

    demo_ips = ["203.0.113.42", "198.51.100.18", "10.24.8.105", "172.16.40.12", "54.238.112.9"]
    demo_actions = [
        ("登入成功 (LOGIN)", "ProFTPD Auth OK"),
        ("上傳 (UPLOAD)", "{r}/{u}/incoming/batch_{n}.zip (26,214,400 B)"),
        ("上傳 (STOR)", "{r}/{u}/daily/report_{n}.csv (1,485,760 B)"),
        ("下載 (DOWNLOAD)", "{r}/{u}/outbound/invoice_{n}.xml (512,340 B)"),
        ("刪除 (DELE)", "{r}/{u}/tmp/staging_{n}.tmp"),
        ("登入失敗 (FAILED)", "ProFTPD Auth Failed"),
    ]
    event_rows = []
    for idx, u in enumerate(users):
        u_root = user_roots_map[u]
        for k in range(25):
            ev_ts = now_ts - (k * 3200) - (idx * 450)
            ev_dt = datetime.datetime.fromtimestamp(ev_ts).strftime("%Y-%m-%d %H:%M:%S")
            ip = demo_ips[(idx + k) % len(demo_ips)]
            act_tpl, det_tpl = demo_actions[(k + idx) % len(demo_actions)]
            if "失敗" in act_tpl and k % 7 != 0:
                act_tpl, det_tpl = demo_actions[1]
            detail = det_tpl.format(r=u_root, u=u, n=1000 + k)
            event_rows.append((ev_ts, ev_dt, u, ip, act_tpl, detail))

    # Seed IT cross-directory dedicated accounts (can upload to every FTP directory)
    it_demo_accounts = [
        ("it_admin", "Home 目錄為 FTP 根目錄 ({0})，可上傳至每個 FTP 目錄".format(", ".join(demo_roots)), "10.24.8.10"),
        ("mis_deploy", "ProFTPD DefaultRoot 跨目錄豁免群組 (!it_group)，可跨目錄上傳", "10.24.8.25"),
    ]
    for it_user, it_reason, it_ip in it_demo_accounts:
        conn.execute(
            "INSERT OR REPLACE INTO meta (key, val) VALUES (?, ?)",
            ("it_account:{0}".format(it_user), it_reason),
        )
        for idx, target_u in enumerate(users):
            t_root = user_roots_map[target_u]
            ev_ts = now_ts - (idx * 1800) - (600 if it_user == "it_admin" else 1500)
            ev_dt = datetime.datetime.fromtimestamp(ev_ts).strftime("%Y-%m-%d %H:%M:%S")
            login_ts = ev_ts - 25
            login_dt = datetime.datetime.fromtimestamp(login_ts).strftime("%Y-%m-%d %H:%M:%S")
            event_rows.append((login_ts, login_dt, it_user, it_ip, "登入成功 (LOGIN)", "ProFTPD Auth OK"))
            fpath = "{0}/{1}/it_release/patch_{2}_{3}.tar.gz (15,728,640 B)".format(t_root, target_u, it_user, 200 + idx)
            event_rows.append(
                (ev_ts, ev_dt, target_u, it_ip, "上傳 (UPLOAD)", "[帳號: {0}] {1}".format(it_user, fpath))
            )
            event_rows.append(
                (ev_ts, ev_dt, it_user, it_ip, "上傳 (UPLOAD)", "[目標目錄: {0}] {1}".format(target_u, fpath))
            )

    conn.executemany(
        "INSERT OR REPLACE INTO user_events (ts, event_time, username, ip, action, detail) VALUES (?, ?, ?, ?, ?, ?)",
        event_rows,
    )
    conn.commit()


def print_cli_status(payload):
    if not payload:
        _safe_print("No samples collected yet.")
        return
    s = payload["summary"]
    roots = payload.get("roots") or []
    gb = float(1024 ** 3)
    mb = float(1024 ** 2)
    it_users = [u for u in payload["users"] if u.get("is_it")]
    _safe_print("=" * 78)
    _safe_print(" FTP Home Growth Monitor - {0} ({1})".format(payload["hostname"], payload["ftp_root"]))
    _safe_print(" Last Sample : {0}".format(payload["generated_at"]))
    _safe_print("=" * 78)
    for idx, r in enumerate(roots, 1):
        root_label = "HOME {0}".format(idx) if len(roots) > 1 else "HOME"
        _safe_print(" [{0}: {1}] Total: {2:.2f} GB | Used: {3:.2f} GB ({4}%) | Free: {5:.2f} GB | FTP: {6:.2f} GB ({7} dirs)".format(
            root_label,
            r.get("path", "/home"),
            r.get("fs_total_bytes", 0) / gb,
            r.get("fs_used_bytes", 0) / gb,
            r.get("fs_used_pct", 0),
            r.get("fs_free_bytes", 0) / gb,
            r.get("ftp_bytes", 0) / gb,
            r.get("dir_count", 0),
        ))
    _safe_print("-" * 78)
    _safe_print(" Total FTP Size : {0:.2f} GB ({1} files across {2} FTP dirs | {3} IT accounts)".format(
        s["ftp_total_bytes"] / gb,
        _fmt_int_commas(s["ftp_total_files"]),
        s["user_count"],
        len(it_users),
    ))
    _safe_print(" All Disks Sum  : {0}% used ({1:.2f} GB used / {2:.2f} GB free / {3:.2f} GB total)".format(
        s["fs_used_pct"], s["fs_used_bytes"] / gb, s["fs_free_bytes"] / gb, s["fs_total_bytes"] / gb
    ))
    _safe_print(" Growth (1h)    : {0:+.2f} MB".format(s["delta_1h"] / mb))
    _safe_print(" Growth (24h)   : {0:+.2f} MB ({1:+.2f} GB)".format(s["delta_24h"] / mb, s["delta_24h"] / gb))
    _safe_print(" Growth (7d)    : {0:+.2f} GB".format(s["delta_7d"] / gb))
    _safe_print(" Growth (30d)   : {0:+.2f} GB".format(s["delta_30d"] / gb))
    est = "{0} days".format(s["days_until_full"]) if s["days_until_full"] is not None else "Stable"
    _safe_print(" Est. Disk Full : {0}".format(est))
    if it_users:
        _safe_print("-" * 78)
        _safe_print(" [IT Cross-Directory Accounts (Can Upload to All FTP Directories)]")
        for iu in it_users:
            tdirs = ", ".join(iu.get("target_dirs") or []) or "All FTP Dirs"
            _safe_print("  * {0:<18} | Scope: {1} | Accessed: {2} | Last IP: {3}".format(
                iu["username"], iu.get("home_root", "/home"), tdirs, iu.get("last_ip", "-")
            ))
    _safe_print("-" * 78)
    _safe_print(" {0:<20} {1:<8} {2:>10} {3:>7} {4:>9} {5:>10} {6:>9}".format(
        "ACCOUNT / DIR", "CATEGORY", "SIZE (GB)", "SHARE", "FILES", "24H (MB)", "7D (GB)"
    ))
    _safe_print("-" * 78)
    for u in payload["users"][:18]:
        cat_str = "[IT]" if u.get("is_it") else "[DIR]"
        if u.get("has_own_dir", True):
            _safe_print(
                " {0:<20} {1:<8} {2:>10.2f} {3:>6.1f}% {4:>9} {5:>+10.1f} {6:>+9.2f}".format(
                    u["username"],
                    cat_str,
                    u["bytes"] / gb,
                    u["pct_of_ftp"],
                    _fmt_int_commas(u["files"]),
                    u["delta_24h"] / mb,
                    u["delta_7d"] / gb,
                )
            )
        else:
            _safe_print(
                " {0:<20} {1:<8} {2:>10} {3:>7} {4:>9} {5:>10} {6:>9}".format(
                    u["username"],
                    cat_str,
                    "GLOBAL",
                    "ALL",
                    "{0} ops".format(_fmt_int_commas(u["files"])),
                    "-",
                    "-",
                )
            )
    _safe_print("=" * 78)


def main():
    parser = optparse.OptionParser(description="MRTG-Style FTP Home Directory Growth Monitor (Python 2.6/2.7/3.x)")
    parser.add_option("-c", "--config", dest="config", default="/etc/ftp-home-monitor/config.env", help="Path to config.env")
    parser.add_option("--db", dest="db", help="Override SQLite DB path")
    parser.add_option("--html-dir", dest="html_dir", help="Override bundle/HTML output directory")
    parser.add_option("--bundle-tar", dest="bundle_tar", help="Override output .tar.gz bundle file path")
    parser.add_option("--ftp-root", dest="ftp_root", help="Override FTP_ROOT directory to scan")
    parser.add_option("--status", dest="status", action="store_true", default=False, help="Print current CLI status table without scanning")
    parser.add_option("--render-only", dest="render_only", action="store_true", default=False, help="Render HTML dashboard from existing SQLite DB")
    parser.add_option("--collect-only", dest="collect_only", action="store_true", default=False, help="Only scan FTP_ROOT and store sample in SQLite DB")
    parser.add_option("--demo", dest="demo", action="store_true", default=False, help="Seed 35 days of demo data and generate HTML dashboard")
    parser.add_option("--serve", dest="serve", type="int", metavar="PORT", help="Start a lightweight HTTP server on PORT")
    args, _ = parser.parse_args()

    cfg = load_env_config(args.config)
    if args.db:
        cfg["DB_PATH"] = args.db
    if args.html_dir:
        cfg["HTML_DIR"] = args.html_dir
    if args.bundle_tar is not None:
        cfg["BUNDLE_TAR"] = args.bundle_tar
    if args.ftp_root:
        cfg["FTP_ROOT"] = args.ftp_root

    _makedirs(os.path.dirname(os.path.abspath(cfg["DB_PATH"])))
    needs_lock = not (args.status or args.render_only)
    _lock = _acquire_run_lock(cfg["DB_PATH"]) if needs_lock else True
    if _lock is None:
        sys.stderr.write("[SKIP] Another ftp_home_monitor run is still in progress; skipping this cycle.\n")
        return 0

    conn = init_db(cfg["DB_PATH"])

    if args.demo:
        seed_demo_data(conn, cfg)
        payload = build_dashboard_payload(conn, cfg)
        write_dashboard(payload, cfg["HTML_DIR"], cfg["DB_PATH"], cfg.get("BUNDLE_TAR", ""), cfg)
        print_cli_status(payload)
        _safe_print("[OK] Demo bundle generated at: {0} (tar: {1})".format(cfg["HTML_DIR"], cfg.get("BUNDLE_TAR")))
    elif args.status:
        payload = build_dashboard_payload(conn, cfg)
        print_cli_status(payload)
    elif args.render_only:
        payload = build_dashboard_payload(conn, cfg)
        if not payload:
            _safe_print("[WARN] No data found in SQLite database.")
            return 1
        html_file = write_dashboard(payload, cfg["HTML_DIR"], cfg["DB_PATH"], "", cfg)
        print_cli_status(payload)
        _safe_print("[OK] Rendered on-prem MRTG dashboard from DB: {0}".format(html_file))
    elif args.collect_only:
        sample = collect_sample(conn, cfg)
        payload = build_dashboard_payload(conn, cfg)
        delta_24h = payload["summary"]["delta_24h"] if payload else 0
        publish_cloudwatch(cfg, sample, delta_24h)
        check_and_send_alerts(cfg, sample, delta_24h)
        _safe_print("[OK] Collected sample into SQLite only (no HTML/tar): db={0}".format(cfg["DB_PATH"]))
    else:
        sample = collect_sample(conn, cfg)
        payload = build_dashboard_payload(conn, cfg)
        write_dashboard(payload, cfg["HTML_DIR"], cfg["DB_PATH"], cfg.get("BUNDLE_TAR", ""), cfg)
        delta_24h = payload["summary"]["delta_24h"]
        publish_cloudwatch(cfg, sample, delta_24h)
        check_and_send_alerts(cfg, sample, delta_24h)
        _safe_print("[OK] Collected sample ({0} dirs) & packaged bundle: dir={1} | tar={2}".format(
            len(sample["users"]), cfg["HTML_DIR"], cfg.get("BUNDLE_TAR")
        ))

    if args.serve:
        try:
            from http.server import HTTPServer, SimpleHTTPRequestHandler
        except ImportError:
            from BaseHTTPServer import HTTPServer
            from SimpleHTTPServer import SimpleHTTPRequestHandler

        os.chdir(cfg["HTML_DIR"])
        _safe_print("Serving MRTG dashboard at http://127.0.0.1:{0} (Ctrl+C to stop)".format(args.serve))
        httpd = HTTPServer(("127.0.0.1", args.serve), SimpleHTTPRequestHandler)
        try:
            httpd.serve_forever()
        finally:
            httpd.server_close()

    return 0


def _acquire_run_lock(db_path):
    """Prevents overlapping cron runs (a slow scan must not collide with the next 5-minute run)."""
    try:
        import fcntl
    except ImportError:
        return True
    lock_path = os.path.join(os.path.dirname(os.path.abspath(db_path)), ".ftp_home_monitor.lock")
    fh = open(lock_path, "w")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (OSError, IOError):
        fh.close()
        return None
    return fh


if __name__ == "__main__":
    sys.exit(main())

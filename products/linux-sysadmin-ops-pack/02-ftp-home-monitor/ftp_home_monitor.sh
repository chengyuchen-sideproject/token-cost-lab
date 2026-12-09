#!/usr/bin/env bash
# ==============================================================================
# Project:      FTP Home Directory MRTG-Style Growth Monitor (Pure Bash Edition)
# File:         ftp_home_monitor.sh
# Description:  Zero-Python, zero-dependency Bash + AWK collector & HTML generator
#               for AWS EC2 FTP servers.
#               - Scans FTP home directories using standard coreutils (du/find/df)
#               - Stores historical time-series in flat TSV files (RRD-style compaction)
#               - Renders a self-contained MRTG-style HTML dashboard + data.json
#               - Packages everything into a folder AND a single .tar.gz bundle
#                 ready for On-Premises AlmaLinux 8.10 to pull & display.
# ==============================================================================
set -euo pipefail
export LC_ALL=C

CONF_FILE="/etc/ftp-home-monitor/config.env"
STATUS_ONLY=0
DEMO_MODE=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        -c|--config) CONF_FILE="$2"; shift 2 ;;
        --status)    STATUS_ONLY=1; shift ;;
        --demo)      DEMO_MODE=1; shift ;;
        --ftp-root)  CLI_FTP_ROOT="$2"; shift 2 ;;
        --html-dir)  CLI_HTML_DIR="$2"; shift 2 ;;
        --bundle-tar) CLI_BUNDLE_TAR="$2"; shift 2 ;;
        --data-dir)  CLI_DATA_DIR="$2"; shift 2 ;;
        *) shift ;;
    esac
done

# --- Default Configuration ---
FTP_ROOT="/home"
EXCLUDE_DIRS="lost+found,ec2-user,ubuntu,centos,admin,Rocky"
DATA_DIR="/var/lib/ftp-home-monitor"
HTML_DIR="/var/lib/ftp-home-monitor/bundle"
BUNDLE_TAR="/var/lib/ftp-home-monitor/ftp-monitor-bundle.tar.gz"
RAW_RETENTION_DAYS=35
DISK_USAGE_WARN_PCT=80
DISK_USAGE_CRIT_PCT=90
DAILY_GROWTH_WARN_MB=10240
ENABLE_CLOUDWATCH="false"
CLOUDWATCH_NAMESPACE="Custom/FTPHomeMonitor"
AWS_REGION="ap-northeast-1"
ALERT_WEBHOOK_URL=""

if [[ -f "$CONF_FILE" ]]; then
    # shellcheck disable=SC1090
    . "$CONF_FILE"
fi

# Derive DATA_DIR if only DB_PATH was set in older config.env
if [[ -n "${DB_PATH:-}" && "$DATA_DIR" == "/var/lib/ftp-home-monitor" ]]; then
    DATA_DIR="$(dirname "$DB_PATH")"
fi

[[ -n "${CLI_FTP_ROOT:-}" ]]   && FTP_ROOT="$CLI_FTP_ROOT"
[[ -n "${CLI_HTML_DIR:-}" ]]   && HTML_DIR="$CLI_HTML_DIR"
[[ -n "${CLI_BUNDLE_TAR:-}" ]] && BUNDLE_TAR="$CLI_BUNDLE_TAR"
[[ -n "${CLI_DATA_DIR:-}" ]]   && DATA_DIR="$CLI_DATA_DIR"

SYS_TSV="${DATA_DIR}/system_samples.tsv"
USR_TSV="${DATA_DIR}/user_samples.tsv"
HOSTNAME_VAL="$(hostname -f 2>/dev/null || hostname)"
NOW_TS="$(date +%s)"
NOW_STR="$(date '+%Y-%m-%d %H:%M:%S')"

mkdir -p "$DATA_DIR" "$HTML_DIR"
touch "$SYS_TSV" "$USR_TSV"

# ==============================================================================
# 1. Seed Demo Data (--demo)
# ==============================================================================
seed_demo_data() {
    echo ">>> Seeding 35 days of realistic MRTG demo data (Pure AWK)..."
    awk -v now="$NOW_TS" '
    BEGIN {
        OFS="\t"
        split("client_alpha,vendor_edifact,erp_daily_sync,logistics_csv,backup_drop", users, ",")
        for (i=1; i<=5; i++) {
            ub[i] = 2 * 1073741824 * i
            uf[i] = 1200 * i
        }
        fs_total = 500 * 1073741824
        base_other = 45 * 1073741824
        steps = 35 * 48
        start_ts = now - (35 * 86400)
        for (s=0; s<=steps; s++) {
            ts = start_ts + s * 1800
            tot_b = 0; tot_f = 0
            for (i=1; i<=5; i++) {
                burst = (s % (18 + i*5) == 0) ? (25 * 1048576) : (1 * 1048576 * i)
                ub[i] += burst
                uf[i] += (2 + i)
                tot_b += ub[i]
                tot_f += uf[i]
                if (s > steps - (8 * 48) || s % 12 == 0) {
                    print ts, users[i], ub[i], uf[i] > "'"$USR_TSV"'"
                }
            }
            used = base_other + tot_b
            if (used > fs_total) used = fs_total
            free = fs_total - used
            print ts, tot_b, tot_f, fs_total, used, free > "'"$SYS_TSV"'"
        }
    }'
}

# ==============================================================================
# 2. Collect Live Sample from FTP_ROOT (Pure Bash + du/find/df)
# ==============================================================================
collect_sample() {
    if [[ ! -d "$FTP_ROOT" ]]; then
        echo "[ERROR] FTP_ROOT directory does not exist: $FTP_ROOT" >&2
        exit 1
    fi

    # Build exclusion map
    declare -A EXCLUDE_MAP=()
    IFS=',' read -r -a ex_arr <<< "$EXCLUDE_DIRS"
    for item in "${ex_arr[@]}"; do
        item="${item#"${item%%[![:space:]]*}"}"
        item="${item%"${item##*[![:space:]]}"}"
        [[ -n "$item" ]] && EXCLUDE_MAP["$item"]=1
    done

    local ftp_total_bytes=0
    local ftp_total_files=0
    local dir_count=0
    local tmp_usr
    tmp_usr="$(mktemp "${DATA_DIR}/usr_sample.XXXXXX")"

    shopt -s nullglob
    for d in "$FTP_ROOT"/*; do
        [[ -d "$d" && ! -L "$d" ]] || continue
        local uname
        uname="$(basename "$d")"
        [[ "$uname" == .* ]] && continue
        [[ -n "${EXCLUDE_MAP[$uname]:-}" ]] && continue

        # Fast size in bytes (du -sb on GNU coreutils, fallback to du -sk * 1024)
        local u_bytes=0
        if u_bytes="$(du -sb "$d" 2>/dev/null | awk '{print $1}')"; [[ -z "$u_bytes" ]]; then
            u_bytes="$(du -sk "$d" 2>/dev/null | awk '{print $1 * 1024}')"
        fi
        u_bytes="${u_bytes:-0}"

        # Fast file count
        local u_files=0
        u_files="$(find "$d" -type f 2>/dev/null | wc -l | awk '{print $1}')"
        u_files="${u_files:-0}"

        printf '%s\t%s\t%s\t%s\n' "$NOW_TS" "$uname" "$u_bytes" "$u_files" >> "$tmp_usr"
        ftp_total_bytes=$((ftp_total_bytes + u_bytes))
        ftp_total_files=$((ftp_total_files + u_files))
        dir_count=$((dir_count + 1))
    done
    shopt -u nullglob

    cat "$tmp_usr" >> "$USR_TSV"
    rm -f "$tmp_usr"

    # Filesystem capacity via df -Pk (POSIX 1K blocks, works on all Linux)
    read -r fs_total_bytes fs_used_bytes fs_free_bytes < <(
        df -Pk "$FTP_ROOT" | awk 'NR==2 {printf "%.0f %.0f %.0f\n", $2*1024, $3*1024, $4*1024}'
    )

    printf '%s\t%s\t%s\t%s\t%s\t%s\n' \
        "$NOW_TS" "$ftp_total_bytes" "$ftp_total_files" \
        "$fs_total_bytes" "$fs_used_bytes" "$fs_free_bytes" >> "$SYS_TSV"

    # RRD-Style Compaction: keep all 5-min samples for RAW_RETENTION_DAYS (35d),
    # and keep 1 daily rollup sample for up to 400 days.
    local cutoff_raw=$((NOW_TS - RAW_RETENTION_DAYS * 86400))
    local cutoff_max=$((NOW_TS - 400 * 86400))

    awk -F'\t' -v craw="$cutoff_raw" -v cmax="$cutoff_max" '
        $1 < cmax { next }
        $1 < craw {
            day = int($1 / 86400)
            if (day == prev_day) next
            prev_day = day
        }
        { print $0 }
    ' "$SYS_TSV" > "${SYS_TSV}.tmp" && mv -f "${SYS_TSV}.tmp" "$SYS_TSV"

    awk -F'\t' -v craw="$cutoff_raw" -v cmax="$cutoff_max" '
        $1 < cmax { next }
        $1 < craw {
            day = int($1 / 86400)
            key = $2 "_" day
            if (seen[key]++) next
        }
        { print $0 }
    ' "$USR_TSV" > "${USR_TSV}.tmp" && mv -f "${USR_TSV}.tmp" "$USR_TSV"
}

# ==============================================================================
# 3. Generate JSON Payload & CLI Status Summary via AWK
# ==============================================================================
generate_json_and_summary() {
    local json_out="$1"
    local txt_out="$2"

    awk -F'\t' \
        -v host="$HOSTNAME_VAL" \
        -v ftproot="$FTP_ROOT" \
        -v gen_at="$NOW_STR" \
        -v json_file="$json_out" \
        -v txt_file="$txt_out" '
    function find_sys_delta(target_ts, cur_b,   i, ref_b) {
        ref_b = sys_b[1]
        for (i = sys_n; i >= 1; i--) {
            if (sys_ts[i] <= target_ts) {
                ref_b = sys_b[i]
                break
            }
        }
        return cur_b - ref_b
    }
    function find_usr_delta(u, target_ts, cur_b,   k, n, i, ref_b) {
        n = u_cnt[u]
        if (n <= 0) return 0
        ref_b = u_b[u, 1]
        for (i = n; i >= 1; i--) {
            if (u_ts[u, i] <= target_ts) {
                ref_b = u_b[u, i]
                break
            }
        }
        return cur_b - ref_b
    }
    function emit_sys_series(min_ts, max_pts,   i, m, step, out, first, idx) {
        m = 0
        for (i = 1; i <= sys_n; i++) {
            if (sys_ts[i] >= min_ts) {
                m++
                tmp_idx[m] = i
            }
        }
        if (m == 0) return "[]"
        step = int(m / max_pts)
        if (step < 1) step = 1
        out = "["
        first = 1
        for (i = 1; i <= m; i += step) {
            idx = tmp_idx[i]
            if (!first) out = out ","
            out = out sprintf("[%d,%.0f,%d,%.0f]", sys_ts[idx], sys_b[idx], sys_f[idx], sys_used[idx])
            first = 0
        }
        if ((m - 1) % step != 0) {
            idx = tmp_idx[m]
            out = out sprintf(",[%d,%.0f,%d,%.0f]", sys_ts[idx], sys_b[idx], sys_f[idx], sys_used[idx])
        }
        return out "]"
    }
    function emit_usr_series(u, min_ts, max_pts,   n, i, m, step, out, first, idx) {
        n = u_cnt[u]
        m = 0
        for (i = 1; i <= n; i++) {
            if (u_ts[u, i] >= min_ts) {
                m++
                utmp[m] = i
            }
        }
        if (m == 0) return "[]"
        step = int(m / max_pts)
        if (step < 1) step = 1
        out = "["
        first = 1
        for (i = 1; i <= m; i += step) {
            idx = utmp[i]
            if (!first) out = out ","
            out = out sprintf("[%d,%.0f,%d]", u_ts[u, idx], u_b[u, idx], u_f[u, idx])
            first = 0
        }
        if ((m - 1) % step != 0) {
            idx = utmp[m]
            out = out sprintf(",[%d,%.0f,%d]", u_ts[u, idx], u_b[u, idx], u_f[u, idx])
        }
        return out "]"
    }
    FNR == NR {
        if (NF >= 6) {
            sys_n++
            sys_ts[sys_n]   = $1 + 0
            sys_b[sys_n]    = $2 + 0
            sys_f[sys_n]    = $3 + 0
            sys_tot[sys_n]  = $4 + 0
            sys_used[sys_n] = $5 + 0
            sys_free[sys_n] = $6 + 0
        }
        next
    }
    {
        if (NF >= 4) {
            u = $2
            if (!(u in u_seen)) {
                u_seen[u] = 1
                u_list[++u_num] = u
            }
            n = ++u_cnt[u]
            u_ts[u, n] = $1 + 0
            u_b[u, n]  = $3 + 0
            u_f[u, n]  = $4 + 0
        }
    }
    END {
        if (sys_n == 0) {
            print "No samples collected yet." > txt_file
            print "{}" > json_file
            exit 0
        }
        now_ts  = sys_ts[sys_n]
        cur_b   = sys_b[sys_n]
        cur_f   = sys_f[sys_n]
        fs_tot  = sys_tot[sys_n]
        fs_used = sys_used[sys_n]
        fs_free = sys_free[sys_n]
        fs_pct  = (fs_tot > 0) ? (fs_used / fs_tot * 100.0) : 0.0

        d1h  = find_sys_delta(now_ts - 3600, cur_b)
        d24h = find_sys_delta(now_ts - 86400, cur_b)
        d7d  = find_sys_delta(now_ts - 7*86400, cur_b)
        d30d = find_sys_delta(now_ts - 30*86400, cur_b)

        daily_rate = (d7d > 0 && (d7d / 7.0) > d24h) ? (d7d / 7.0) : d24h
        if (daily_rate > 10485760) {
            days_full_json = sprintf("%.1f", fs_free / daily_rate)
            days_full_txt  = sprintf("%.1f days", fs_free / daily_rate)
        } else {
            days_full_json = "null"
            days_full_txt  = "Stable"
        }

        # Collect active users from latest timestamp and sort descending by bytes
        act_n = 0
        for (i = 1; i <= u_num; i++) {
            u = u_list[i]
            n = u_cnt[u]
            if (u_ts[u, n] == now_ts) {
                act_n++
                act_u[act_n] = u
                act_b[act_n] = u_b[u, n]
                act_f[act_n] = u_f[u, n]
            }
        }
        for (i = 1; i <= act_n; i++) {
            for (j = i + 1; j <= act_n; j++) {
                if (act_b[j] > act_b[i]) {
                    tu = act_u[i]; act_u[i] = act_u[j]; act_u[j] = tu
                    tb = act_b[i]; act_b[i] = act_b[j]; act_b[j] = tb
                    tf = act_f[i]; act_f[i] = act_f[j]; act_f[j] = tf
                }
            }
        }

        # 1. Write CLI Status Table
        gb = 1073741824.0
        mb = 1048576.0
        printf "==============================================================================\n" > txt_file
        printf " FTP Home Growth Monitor (Pure Bash) - %s (%s)\n", host, ftproot > txt_file
        printf " Last Sample : %s\n", gen_at > txt_file
        printf "==============================================================================\n" > txt_file
        printf " Total FTP Size : %.2f GB (%d files across %d users)\n", cur_b/gb, cur_f, act_n > txt_file
        printf " Disk Usage     : %.2f%% used (%.2f GB free / %.2f GB total)\n", fs_pct, fs_free/gb, fs_tot/gb > txt_file
        printf " Growth (1h)    : %+.2f MB\n", d1h/mb > txt_file
        printf " Growth (24h)   : %+.2f MB (%+.2f GB)\n", d24h/mb, d24h/gb > txt_file
        printf " Growth (7d)    : %+.2f GB\n", d7d/gb > txt_file
        printf " Growth (30d)   : %+.2f GB\n", d30d/gb > txt_file
        printf " Est. Disk Full : %s\n", days_full_txt > txt_file
        printf "------------------------------------------------------------------------------\n" > txt_file
        printf " %-24s %11s %8s %10s %11s %10s\n", "USERNAME", "SIZE (GB)", "SHARE", "FILES", "24H (MB)", "7D (GB)" > txt_file
        printf "------------------------------------------------------------------------------\n" > txt_file
        for (i = 1; i <= act_n && i <= 20; i++) {
            u = act_u[i]
            ub = act_b[i]
            uf = act_f[i]
            pct = (cur_b > 0) ? (ub / cur_b * 100.0) : 0.0
            ud24 = find_usr_delta(u, now_ts - 86400, ub)
            ud7  = find_usr_delta(u, now_ts - 7*86400, ub)
            printf " %-24s %11.2f %7.1f%% %10d %+11.1f %+10.2f\n", u, ub/gb, pct, uf, ud24/mb, ud7/gb > txt_file
        }
        printf "==============================================================================\n" > txt_file

        # 2. Write JSON Payload
        printf "{\n" > json_file
        printf "  \"hostname\": \"%s\",\n", host > json_file
        printf "  \"ftp_root\": \"%s\",\n", ftproot > json_file
        printf "  \"generated_at\": \"%s\",\n", gen_at > json_file
        printf "  \"ts\": %d,\n", now_ts > json_file
        printf "  \"summary\": {\n" > json_file
        printf "    \"ftp_total_bytes\": %.0f,\n", cur_b > json_file
        printf "    \"ftp_total_files\": %d,\n", cur_f > json_file
        printf "    \"fs_total_bytes\": %.0f,\n", fs_tot > json_file
        printf "    \"fs_used_bytes\": %.0f,\n", fs_used > json_file
        printf "    \"fs_free_bytes\": %.0f,\n", fs_free > json_file
        printf "    \"fs_used_pct\": %.2f,\n", fs_pct > json_file
        printf "    \"delta_1h\": %.0f,\n", d1h > json_file
        printf "    \"delta_24h\": %.0f,\n", d24h > json_file
        printf "    \"delta_7d\": %.0f,\n", d7d > json_file
        printf "    \"delta_30d\": %.0f,\n", d30d > json_file
        printf "    \"days_until_full\": %s,\n", days_full_json > json_file
        printf "    \"user_count\": %d\n", act_n > json_file
        printf "  },\n" > json_file
        printf "  \"series\": {\n" > json_file
        printf "    \"day\": %s,\n",   emit_sys_series(now_ts - 48*3600, 300) > json_file
        printf "    \"week\": %s,\n",  emit_sys_series(now_ts - 8*86400, 300) > json_file
        printf "    \"month\": %s,\n", emit_sys_series(now_ts - 35*86400, 300) > json_file
        printf "    \"year\": %s\n",   emit_sys_series(now_ts - 400*86400, 300) > json_file
        printf "  },\n" > json_file
        printf "  \"users\": [\n" > json_file
        for (i = 1; i <= act_n; i++) {
            u = act_u[i]
            ub = act_b[i]
            uf = act_f[i]
            pct = (cur_b > 0) ? (ub / cur_b * 100.0) : 0.0
            ud24 = find_usr_delta(u, now_ts - 86400, ub)
            ud7  = find_usr_delta(u, now_ts - 7*86400, ub)
            ud30 = find_usr_delta(u, now_ts - 30*86400, ub)
            user_ser = (i <= 20) ? emit_usr_series(u, now_ts - 35*86400, 180) : "[]"
            comma = (i < act_n) ? "," : ""
            printf "    {\"username\":\"%s\",\"bytes\":%.0f,\"files\":%d,\"pct_of_ftp\":%.2f,\"delta_24h\":%.0f,\"delta_7d\":%.0f,\"delta_30d\":%.0f,\"series\":%s}%s\n", \
                u, ub, uf, pct, ud24, ud7, ud30, user_ser, comma > json_file
        }
        printf "  ]\n" > json_file
        printf "}\n" > json_file
    }' "$SYS_TSV" "$USR_TSV"
}

# ==============================================================================
# 4. Write Self-Contained MRTG HTML Dashboard & Package .tar.gz Bundle
# ==============================================================================
write_html_and_bundle() {
    local json_file="${HTML_DIR}/data.json"
    local html_file="${HTML_DIR}/index.html"

    cat > "${html_file}.head" <<EOF
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta http-equiv="refresh" content="300">
<title>FTP Home Directory MRTG Monitor - ${HOSTNAME_VAL}</title>
<style>
  :root {
    --bg: #0f172a; --panel: #1e293b; --border: #334155; --text: #f1f5f9;
    --muted: #94a3b8; --mrtg-green: #22c55e; --mrtg-blue: #38bdf8;
    --warn: #f59e0b; --crit: #ef4444;
  }
  * { box-sizing: border-box; }
  body { margin: 0; padding: 20px; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Consolas, monospace; background: var(--bg); color: var(--text); }
  .header { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; padding-bottom: 14px; margin-bottom: 20px; border-bottom: 1px solid var(--border); }
  .header h1 { margin: 0; font-size: 1.4rem; color: var(--mrtg-green); }
  .header .meta { color: var(--muted); font-size: 0.85rem; }
  .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 22px; }
  .kpi-card { background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 14px 16px; }
  .kpi-card .label { font-size: 0.78rem; color: var(--muted); text-transform: uppercase; }
  .kpi-card .val { font-size: 1.45rem; font-weight: 700; margin-top: 6px; }
  .kpi-card .sub { font-size: 0.8rem; color: var(--muted); margin-top: 4px; }
  .pos { color: var(--warn); }
  .neg { color: var(--mrtg-green); }
  .section-title { font-size: 1.05rem; font-weight: 600; margin: 24px 0 12px; padding-left: 10px; border-left: 4px solid var(--mrtg-green); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
  .section-hint { font-size: 0.78rem; font-weight: 400; color: var(--muted); }
  .mrtg-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(520px, 1fr)); gap: 16px; }
  .mrtg-box { background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 14px; position: relative; }
  .mrtg-box h3 { margin: 0 0 10px 0; font-size: 0.92rem; color: #e2e8f0; display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
  .chart-toolbar { display: flex; align-items: center; gap: 6px; }
  .zoom-badge { font-size: 0.73rem; font-weight: 500; color: #fbbf24; background: rgba(245, 158, 11, 0.14); border: 1px solid rgba(245, 158, 11, 0.4); padding: 2px 7px; border-radius: 4px; display: none; }
  .zoom-reset-btn { display: none; background: #0f172a; color: #fbbf24; border: 1px solid #f59e0b; border-radius: 4px; padding: 2px 8px; font-size: 0.73rem; cursor: pointer; }
  .zoom-reset-btn:hover { background: #f59e0b; color: #000; }
  .canvas-wrap { position: relative; width: 100%; }
  canvas { width: 100%; height: 210px; background: #090e1a; border: 1px solid #1e293b; border-radius: 4px; display: block; cursor: crosshair; user-select: none; }
  .chart-tooltip {
    display: none; position: fixed; pointer-events: none; z-index: 9999;
    background: rgba(15, 23, 42, 0.95); border: 1px solid #475569; border-radius: 6px;
    padding: 8px 10px; font-size: 0.76rem; color: #f8fafc; box-shadow: 0 6px 18px rgba(0,0,0,0.55);
    line-height: 1.45; white-space: nowrap;
  }
  .chart-tooltip .tt-time { color: #fde047; font-weight: 700; margin-bottom: 4px; border-bottom: 1px solid #334155; padding-bottom: 3px; }
  .chart-tooltip .tt-row { display: flex; justify-content: space-between; gap: 14px; }
  .mrtg-legend { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin-top: 8px; font-size: 0.76rem; color: var(--muted); }
  .legend-green { color: var(--mrtg-green); font-weight: 600; }
  .legend-blue { color: var(--mrtg-blue); font-weight: 600; }
  table { width: 100%; border-collapse: collapse; background: var(--panel); border: 1px solid var(--border); border-radius: 8px; overflow: hidden; font-size: 0.86rem; }
  th, td { padding: 10px 12px; text-align: left; border-bottom: 1px solid var(--border); }
  th { background: #131c2e; color: var(--muted); font-weight: 600; }
  tr:hover { background: rgba(255, 255, 255, 0.03); }
  .bar-bg { width: 100px; height: 8px; background: #090e1a; border-radius: 4px; overflow: hidden; display: inline-block; vertical-align: middle; margin-right: 6px; }
  .bar-fill { height: 100%; background: var(--mrtg-green); }
  .btn { background: #0f172a; color: var(--mrtg-blue); border: 1px solid var(--mrtg-blue); border-radius: 4px; padding: 3px 8px; font-size: 0.75rem; cursor: pointer; }
  .btn:hover { background: var(--mrtg-blue); color: #000; }
  #userModal { display: none; position: fixed; inset: 0; background: rgba(0, 0, 0, 0.75); align-items: center; justify-content: center; z-index: 100; }
  .modal-card { background: var(--panel); border: 1px solid var(--border); border-radius: 8px; width: min(780px, 95vw); padding: 18px; }
  .modal-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; gap: 8px; flex-wrap: wrap; }
</style>
</head>
<body>
<div id="chartTooltip" class="chart-tooltip"></div>
<div class="header">
  <div>
    <h1>MRTG-Style FTP Home Growth Monitor</h1>
    <div class="meta">Host: <strong>${HOSTNAME_VAL}</strong> | Path: <code>${FTP_ROOT}</code></div>
  </div>
  <div class="meta">Last Sample: <strong>${NOW_STR}</strong> (Auto-refreshes every 5m)</div>
</div>
<div class="kpi-grid" id="kpiGrid"></div>
<div class="section-title">
  <span>MRTG Traffic-Style Growth Graphs (Green Area = FTP Size | Blue Line = File Count)</span>
  <span class="section-hint">💡 滑鼠移至圖表可查看詳細時間點與數值；按住左鍵拖曳可框選放大特定區間（雙擊或點選重置返回）</span>
</div>
<div class="mrtg-grid">
  <div class="mrtg-box">
    <h3>
      <span>'Daily' Graph (5 Minute Average - Last 48h)</span>
      <span class="chart-toolbar"><span id="badge-canvas-day" class="zoom-badge"></span><button id="reset-canvas-day" class="zoom-reset-btn">重置區間</button></span>
    </h3>
    <div class="canvas-wrap"><canvas id="canvas-day" width="640" height="210"></canvas></div>
    <div class="mrtg-legend" id="legend-day"></div>
  </div>
  <div class="mrtg-box">
    <h3>
      <span>'Weekly' Graph (Last 8 Days)</span>
      <span class="chart-toolbar"><span id="badge-canvas-week" class="zoom-badge"></span><button id="reset-canvas-week" class="zoom-reset-btn">重置區間</button></span>
    </h3>
    <div class="canvas-wrap"><canvas id="canvas-week" width="640" height="210"></canvas></div>
    <div class="mrtg-legend" id="legend-week"></div>
  </div>
  <div class="mrtg-box">
    <h3>
      <span>'Monthly' Graph (Last 35 Days)</span>
      <span class="chart-toolbar"><span id="badge-canvas-month" class="zoom-badge"></span><button id="reset-canvas-month" class="zoom-reset-btn">重置區間</button></span>
    </h3>
    <div class="canvas-wrap"><canvas id="canvas-month" width="640" height="210"></canvas></div>
    <div class="mrtg-legend" id="legend-month"></div>
  </div>
  <div class="mrtg-box">
    <h3>
      <span>'Yearly' Graph (Last 400 Days)</span>
      <span class="chart-toolbar"><span id="badge-canvas-year" class="zoom-badge"></span><button id="reset-canvas-year" class="zoom-reset-btn">重置區間</button></span>
    </h3>
    <div class="canvas-wrap"><canvas id="canvas-year" width="640" height="210"></canvas></div>
    <div class="mrtg-legend" id="legend-year"></div>
  </div>
</div>
<div class="section-title">Per-User FTP Home Directory Usage & Growth Breakdown</div>
<table>
  <thead>
    <tr><th>FTP User Directory</th><th>Current Size</th><th>Share of FTP</th><th>File Count</th><th>24h Growth</th><th>7d Growth</th><th>30d Growth</th><th>Trend</th></tr>
  </thead>
  <tbody id="userTbody"></tbody>
</table>
<div id="userModal" onclick="if(event.target===this)this.style.display='none'">
  <div class="modal-card">
    <div class="modal-header">
      <strong id="modalTitle">User Growth Trend</strong>
      <div class="chart-toolbar">
        <span id="badge-canvas-user" class="zoom-badge"></span>
        <button id="reset-canvas-user" class="zoom-reset-btn">重置區間</button>
        <button class="btn" onclick="document.getElementById('userModal').style.display='none'">Close</button>
      </div>
    </div>
    <div class="canvas-wrap"><canvas id="canvas-user" width="720" height="240"></canvas></div>
    <div class="mrtg-legend" id="legend-user"></div>
  </div>
</div>
<script>
const DATA =
EOF

    cat > "${html_file}.tail" <<'EOF'
;
function fmtBytes(b, signed = false) {
  if (!b) return "0 B";
  const sign = b < 0 ? "-" : (signed ? "+" : "");
  const v = Math.abs(b);
  const units = ["B", "KB", "MB", "GB", "TB"];
  const i = Math.min(units.length - 1, Math.floor(Math.log(v) / Math.log(1024)));
  return sign + (v / Math.pow(1024, i)).toFixed(i === 0 ? 0 : 2) + " " + units[i];
}
function fmtNum(n) { return Number(n || 0).toLocaleString(); }
function deltaClass(v) { return v > 1048576 ? "pos" : (v < -1048576 ? "neg" : ""); }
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
  const est = s.days_until_full !== null ? `${s.days_until_full} days` : "Stable / N/A";
  const cards = [
    { label: "Total FTP Home Size", val: fmtBytes(s.ftp_total_bytes), sub: `${fmtNum(s.ftp_total_files)} files across ${s.user_count} dirs` },
    { label: "24-Hour Growth", val: fmtBytes(s.delta_24h, true), sub: `1h delta: ${fmtBytes(s.delta_1h, true)}`, cls: deltaClass(s.delta_24h) },
    { label: "7-Day / 30-Day Growth", val: fmtBytes(s.delta_7d, true), sub: `30d delta: ${fmtBytes(s.delta_30d, true)}`, cls: deltaClass(s.delta_7d) },
    { label: "Disk Partition Usage", val: `${s.fs_used_pct}%`, sub: `${fmtBytes(s.fs_free_bytes)} free of ${fmtBytes(s.fs_total_bytes)}` },
    { label: "Est. Time Until Disk Full", val: est, sub: "Based on current 24h/7d growth rate" }
  ];
  document.getElementById("kpiGrid").innerHTML = cards.map(c => `<div class="kpi-card"><div class="label">${c.label}</div><div class="val ${c.cls||''}">${c.val}</div><div class="sub">${c.sub}</div></div>`).join("");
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

    window.addEventListener("mouseup", (evt) => {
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
    tooltipEl.innerHTML = `<div class="tt-time">🔍 框選放大區間</div><div>${fmtFullTime(ts1)}<br>至 ${fmtFullTime(ts2)}</div>`;
  } else {
    const p = pts[st.hoverIdx];
    const prev = st.hoverIdx > 0 ? pts[st.hoverIdx - 1] : null;
    const deltaB = prev ? (p[1] - prev[1]) : 0;
    tooltipEl.innerHTML = `
      <div class="tt-time">🕒 ${fmtFullTime(p[0])}</div>
      <div class="tt-row"><span class="legend-green">■ 容量 (Size):</span><strong>${fmtBytes(p[1])}</strong></div>
      <div class="tt-row"><span class="legend-blue">━ 檔案數 (Files):</span><strong>${fmtNum(p[2])}</strong></div>
      <div class="tt-row"><span style="color:#94a3b8">Δ 較前一取樣:</span><span>${fmtBytes(deltaB, true)}</span></div>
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
    ctx.fillStyle = "#94a3b8"; ctx.fillText("Waiting for data samples...", W / 2 - 60, H / 2); return;
  }
  const bytesArr = points.map(p => p[1]), filesArr = points.map(p => p[2]);
  const minB = Math.min(...bytesArr), maxB = Math.max(...bytesArr, 1024);
  const avgB = bytesArr.reduce((a, b) => a + b, 0) / bytesArr.length, curB = bytesArr[bytesArr.length - 1];
  const minF = Math.min(...filesArr), maxF = Math.max(...filesArr, 1);
  const avgF = Math.round(filesArr.reduce((a, b) => a + b, 0) / filesArr.length), curF = filesArr[filesArr.length - 1];

  // When zoomed in, use dynamic Y-axis baseline so variations in the selected interval stand out clearly
  const baseB = st.isZoomed ? Math.max(0, minB - (maxB - minB) * 0.15) : 0;
  const spanB = Math.max(1024, maxB - baseB);
  const baseF = st.isZoomed ? Math.max(0, Math.floor(minF - (maxF - minF) * 0.15)) : 0;
  const spanF = Math.max(1, maxF - baseF);

  ctx.strokeStyle = "#1e293b"; ctx.lineWidth = 1; ctx.font = "11px Consolas, monospace";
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

  ctx.beginPath(); ctx.moveTo(xOf(points[0][0]), padT + plotH);
  points.forEach(p => ctx.lineTo(xOf(p[0]), yOfB(p[1])));
  ctx.lineTo(xOf(points[points.length - 1][0]), padT + plotH); ctx.closePath();
  ctx.fillStyle = "rgba(34, 197, 94, 0.25)"; ctx.fill();

  ctx.beginPath();
  points.forEach((p, idx) => idx === 0 ? ctx.moveTo(xOf(p[0]), yOfB(p[1])) : ctx.lineTo(xOf(p[0]), yOfB(p[1])));
  ctx.strokeStyle = "#22c55e"; ctx.lineWidth = 2; ctx.stroke();

  ctx.beginPath();
  points.forEach((p, idx) => idx === 0 ? ctx.moveTo(xOf(p[0]), yOfF(p[2])) : ctx.lineTo(xOf(p[0]), yOfF(p[2])));
  ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 1.6; ctx.stroke();

  // Draw drag selection overlay
  if (st.isDragging && st.dragStartX !== null && st.dragCurX !== null) {
    const rx = Math.min(st.dragStartX, st.dragCurX);
    const rw = Math.abs(st.dragCurX - st.dragStartX);
    ctx.fillStyle = "rgba(250, 204, 21, 0.18)";
    ctx.fillRect(rx, padT, rw, plotH);
    ctx.strokeStyle = "#facc15";
    ctx.lineWidth = 1.2;
    ctx.strokeRect(rx, padT, rw, plotH);
  }

  // Draw hover crosshair & highlight dots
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

  ctx.fillStyle = "#94a3b8"; ctx.textAlign = "center";
  const ticks = 4;
  for (let i = 0; i <= ticks; i++) {
    const ts = tMin + ((tMax - tMin) * i / ticks), d = new Date(ts * 1000);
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
    <div><span class="legend-blue">━ Files</span> Max: ${fmtNum(maxF)} | Avg: ${fmtNum(avgF)} | Cur: ${fmtNum(curF)}</div>`;
}

function renderUsers() {
  document.getElementById("userTbody").innerHTML = DATA.users.map((u, idx) => `
    <tr>
      <td><strong>${u.username}</strong></td>
      <td>${fmtBytes(u.bytes)}</td>
      <td><div class="bar-bg"><div class="bar-fill" style="width:${Math.min(100, u.pct_of_ftp)}%"></div></div>${u.pct_of_ftp}%</td>
      <td>${fmtNum(u.files)}</td>
      <td class="${deltaClass(u.delta_24h)}">${fmtBytes(u.delta_24h, true)}</td>
      <td class="${deltaClass(u.delta_7d)}">${fmtBytes(u.delta_7d, true)}</td>
      <td class="${deltaClass(u.delta_30d)}">${fmtBytes(u.delta_30d, true)}</td>
      <td>${u.series && u.series.length > 0 ? `<button class="btn" onclick="showUserChart(${idx})">MRTG Graph</button>` : '-'}</td>
    </tr>`).join("");
}

function showUserChart(idx) {
  const u = DATA.users[idx];
  document.getElementById("modalTitle").textContent = `FTP Directory Trend: ${DATA.ftp_root}/${u.username}`;
  document.getElementById("userModal").style.display = "flex";
  initMRTGChart("canvas-user", "legend-user", u.series);
}

renderKPIs();
initMRTGChart("canvas-day", "legend-day", DATA.series.day);
initMRTGChart("canvas-week", "legend-week", DATA.series.week);
initMRTGChart("canvas-month", "legend-month", DATA.series.month);
initMRTGChart("canvas-year", "legend-year", DATA.series.year);
renderUsers();
</script>
</body>
</html>
EOF

    cat "${html_file}.head" "$json_file" "${html_file}.tail" > "${html_file}.tmp"
    mv -f "${html_file}.tmp" "$html_file"
    rm -f "${html_file}.head" "${html_file}.tail"

    # Copy TSV history files into the bundle folder so the bundle has full raw history too
    cp -f "$SYS_TSV" "${HTML_DIR}/system_samples.tsv"
    cp -f "$USR_TSV" "${HTML_DIR}/user_samples.tsv"

    # Package atomic .tar.gz bundle for On-Prem AlmaLinux 8.10 to pull
    if [[ -n "$BUNDLE_TAR" ]]; then
        mkdir -p "$(dirname "$BUNDLE_TAR")"
        tar -czf "${BUNDLE_TAR}.tmp" -C "$HTML_DIR" index.html data.json system_samples.tsv user_samples.tsv
        mv -f "${BUNDLE_TAR}.tmp" "$BUNDLE_TAR"
    fi
}

# ==============================================================================
# 5. Optional CloudWatch & Webhook Alerts (Pure Bash + curl / aws-cli)
# ==============================================================================
send_alerts_and_cloudwatch() {
    local last_line
    last_line="$(tail -n 1 "$SYS_TSV" 2>/dev/null || true)"
    [[ -z "$last_line" ]] && return 0

    local ts ftp_b ftp_f fs_tot fs_used fs_free
    read -r ts ftp_b ftp_f fs_tot fs_used fs_free <<< "$last_line"
    local fs_pct=0
    if [[ "$fs_tot" -gt 0 ]]; then
        fs_pct=$(( fs_used * 100 / fs_tot ))
    fi

    # Optional CloudWatch via aws-cli
    if [[ "${ENABLE_CLOUDWATCH,,}" == "true" ]] && command -v aws >/dev/null 2>&1; then
        aws cloudwatch put-metric-data \
            --region "$AWS_REGION" \
            --namespace "$CLOUDWATCH_NAMESPACE" \
            --metric-name "FTPTotalBytes" --value "$ftp_b" --unit Bytes \
            --dimensions "Host=${HOSTNAME_VAL}" >/dev/null 2>&1 || true
        aws cloudwatch put-metric-data \
            --region "$AWS_REGION" \
            --namespace "$CLOUDWATCH_NAMESPACE" \
            --metric-name "DiskUsagePercent" --value "$fs_pct" --unit Percent \
            --dimensions "Host=${HOSTNAME_VAL}" >/dev/null 2>&1 || true
    fi

    # Optional Webhook Alert via curl
    if [[ -n "$ALERT_WEBHOOK_URL" ]] && command -v curl >/dev/null 2>&1; then
        local alert_msg=""
        if [[ "$fs_pct" -ge "$DISK_USAGE_CRIT_PCT" ]]; then
            alert_msg="[CRITICAL] (${HOSTNAME_VAL}) FTP disk usage is at ${fs_pct}% (>= ${DISK_USAGE_CRIT_PCT}%)"
        elif [[ "$fs_pct" -ge "$DISK_USAGE_WARN_PCT" ]]; then
            alert_msg="[WARNING] (${HOSTNAME_VAL}) FTP disk usage is at ${fs_pct}% (>= ${DISK_USAGE_WARN_PCT}%)"
        fi
        # Check 24h growth against DAILY_GROWTH_WARN_MB
        local warn_bytes=$(( DAILY_GROWTH_WARN_MB * 1048576 ))
        local d24_bytes
        d24_bytes="$(awk -F'\t' -v target="$((ts - 86400))" -v cur="$ftp_b" '
            BEGIN { ref = cur }
            { if ($1 <= target) ref = $2 }
            END { printf "%.0f", cur - ref }
        ' "$SYS_TSV")"
        if [[ "${d24_bytes:-0}" -ge "$warn_bytes" ]]; then
            alert_msg="${alert_msg} [WARNING] 24h FTP growth exceeded ${DAILY_GROWTH_WARN_MB} MB"
        fi
        if [[ -n "$alert_msg" ]]; then
            curl -sS -X POST -H "Content-Type: application/json" \
                -d "{\"text\":\"${alert_msg}\",\"content\":\"${alert_msg}\"}" \
                "$ALERT_WEBHOOK_URL" >/dev/null 2>&1 || true
        fi
    fi
}

# ==============================================================================
# Main Execution Flow
# ==============================================================================
TXT_SUMMARY="$(mktemp "${DATA_DIR}/status.XXXXXX")"
trap 'rm -f "$TXT_SUMMARY"' EXIT

if [[ "$DEMO_MODE" -eq 1 ]]; then
    seed_demo_data
    generate_json_and_summary "${HTML_DIR}/data.json" "$TXT_SUMMARY"
    write_html_and_bundle
    cat "$TXT_SUMMARY"
    echo "[OK] Demo bundle generated (Pure Bash): dir=${HTML_DIR} | tar=${BUNDLE_TAR}"
elif [[ "$STATUS_ONLY" -eq 1 ]]; then
    generate_json_and_summary "${HTML_DIR}/data.json" "$TXT_SUMMARY"
    cat "$TXT_SUMMARY"
else
    collect_sample
    generate_json_and_summary "${HTML_DIR}/data.json" "$TXT_SUMMARY"
    write_html_and_bundle
    send_alerts_and_cloudwatch
    echo "[OK] (${NOW_STR}) Collected sample & packaged bundle (Pure Bash): dir=${HTML_DIR} | tar=${BUNDLE_TAR}"
fi

#!/usr/bin/env bash
# ==============================================================================
# Project       : FreeIPA Quick Manager & Best Practice Auditor
# File          : freeipa_manager.sh
# Version       : 2.0.0
# Compatibility : RHEL / CentOS / Rocky / AlmaLinux / Oracle Linux 7, 8, 9
#                 (FreeIPA 4.6.x on EL7, 4.9.x on EL8, 4.10+ on EL9)
# Usage         : sudo ./freeipa_manager.sh             (interactive menu)
#                 sudo ./freeipa_manager.sh --help      (CLI / cron mode)
# Notes         : Pure English / ASCII output to avoid encoding issues.
#                 Requires bash >= 4.2 (EL7 default).
# ==============================================================================

set -u
umask 077

SCRIPT_VERSION="2.0.0"
SCRIPT_PATH="$(readlink -f "$0" 2>/dev/null || echo "$0")"
SCRIPT_NAME="$(basename "$SCRIPT_PATH")"

# ------------------------------------------------------------------------------
# Defaults (override in /etc/freeipa_manager.conf, root-owned, not group/world writable)
# ------------------------------------------------------------------------------
CONF_FILE="${FREEIPA_MANAGER_CONF:-/etc/freeipa_manager.conf}"
BACKUP_BASE_DIR="/var/lib/ipa/backup"
EXPORT_DIR="/root/ipa-backup-export"
RETENTION_DAYS=14
MIN_FREE_MB=2048
CERT_WARN_DAYS=30
BACKUP_MAX_AGE_DAYS=7
FULL_BACKUP_MAX_AGE_DAYS=30
LOG_FILE="/var/log/freeipa_manager.log"
REPORT_DIR="/var/log/freeipa_manager"
LOCK_FILE="/var/run/freeipa_manager.lock"
CRON_FILE="/etc/cron.d/freeipa_manager_backup"
KRB_PRINCIPAL="admin"

# ------------------------------------------------------------------------------
# Runtime state
# ------------------------------------------------------------------------------
NONINTERACTIVE=0
ASSUME_YES=0
USE_COLOR=1
TMP_DIR=""
LOCK_HELD=0
REPORT_FILE=""
BACKUP_MODE=""
ACTIONS=()
BACKUPS=()

OS_ID="unknown"
OS_MAJOR="0"
OS_PRETTY="Unknown Linux"
PKG_MGR="yum"
FQDN=""
IPA_INSTALLED=0
IPA_VERSION="Not Installed"
IPA_REALM=""
IPA_DOMAIN=""
IPA_BASEDN=""
DS_INSTANCE=""
DSE_FILE=""
LDAPI_URI=""
LDAP_OK=0
HAS_CA=0
HAS_KRA=0
HAS_DNS=0
DNS_UNIT="named"

A_PASS=0
A_WARN=0
A_FAIL=0
RECS=()

RED='' GREEN='' YELLOW='' BLUE='' CYAN='' BOLD='' NC=''

# ==============================================================================
# Generic helpers
# ==============================================================================
setup_colors() {
    if [[ "$USE_COLOR" -eq 1 && -t 1 && -z "${NO_COLOR:-}" ]]; then
        RED=$'\033[0;31m'; GREEN=$'\033[0;32m'; YELLOW=$'\033[1;33m'
        BLUE=$'\033[0;34m'; CYAN=$'\033[0;36m'; BOLD=$'\033[1m'; NC=$'\033[0m'
    else
        RED=''; GREEN=''; YELLOW=''; BLUE=''; CYAN=''; BOLD=''; NC=''
    fi
}

log_msg() {
    local level="$1"; shift
    printf '[%s] [%s] [%s] %s\n' "$(date '+%F %T')" "$level" "${SUDO_USER:-${USER:-root}}" "$*" \
        >> "$LOG_FILE" 2>/dev/null || true
}

print_ok()   { printf ' [ %sPASS%s ] %s\n' "$GREEN"  "$NC" "$1"; }
print_warn() { printf ' [ %sWARN%s ] %s\n' "$YELLOW" "$NC" "$1"; }
print_fail() { printf ' [ %sFAIL%s ] %s\n' "$RED"    "$NC" "$1"; }
print_info() { printf ' [ %sINFO%s ] %s\n' "$CYAN"   "$NC" "$1"; }

print_section() {
    printf '\n%s>>> %s%s\n' "$BLUE" "$1" "$NC"
    printf '%s------------------------------------------------------------------------------%s\n' "$BLUE" "$NC"
}

indent() { sed 's/^/   /'; }
strip_ansi() { sed -r 's/\x1B\[[0-9;]*[A-Za-z]//g; s/\x1B[()][A-Z0-9]//g'; }
is_int() { [[ "${1:-}" =~ ^-?[0-9]+$ ]]; }
trim_all() { local v="${1:-}"; printf '%s' "${v//[[:space:]]/}"; }

confirm() {
    [[ "$ASSUME_YES" -eq 1 ]] && return 0
    [[ "$NONINTERACTIVE" -eq 1 ]] && return 1
    local ans=""
    read -r -p "$1 [y/N]: " ans || return 1
    [[ "$ans" =~ ^[Yy]([Ee][Ss])?$ ]]
}

pause_prompt() {
    [[ "$NONINTERACTIVE" -eq 1 ]] && return 0
    echo ""
    read -r -p "Press [Enter] to return to the menu..." _ || true
}

ensure_tmp() {
    if [[ -z "$TMP_DIR" || ! -d "$TMP_DIR" ]]; then
        TMP_DIR="$(mktemp -d /tmp/freeipa_manager.XXXXXX)"
    fi
}

acquire_lock() {
    if pgrep -f '/usr/sbin/ipa-(backup|restore)' >/dev/null 2>&1; then
        print_fail "An ipa-backup / ipa-restore process is already running."
        return 1
    fi
    command -v flock >/dev/null 2>&1 || return 0
    exec 9>"$LOCK_FILE" || return 0
    if ! flock -n 9; then
        print_fail "Another backup/restore/purge operation holds the lock ($LOCK_FILE)."
        exec 9>&-
        return 1
    fi
    LOCK_HELD=1
}

release_lock() {
    if [[ "$LOCK_HELD" -eq 1 ]]; then
        flock -u 9 2>/dev/null || true
        exec 9>&-
        LOCK_HELD=0
    fi
}

cleanup() {
    release_lock
    [[ -n "$TMP_DIR" && -d "$TMP_DIR" ]] && rm -rf "$TMP_DIR"
    return 0
}
trap cleanup EXIT
trap 'echo ""; exit 130' INT TERM

check_root() {
    if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
        echo "[ERROR] This script must be run as root (or via sudo)." >&2
        exit 1
    fi
}

load_config() {
    [[ -f "$CONF_FILE" ]] || return 0
    local owner perm
    owner="$(stat -c '%u' "$CONF_FILE" 2>/dev/null)"
    perm="$(stat -c '%a' "$CONF_FILE" 2>/dev/null)"
    if [[ "$owner" != "0" ]] || (( (8#${perm:-777} & 8#022) != 0 )); then
        echo "[WARN] Ignoring $CONF_FILE (must be owned by root and not group/world writable)." >&2
        return 0
    fi
    # shellcheck disable=SC1090
    . "$CONF_FILE"
}

# INI style "key = value" reader (used for /etc/ipa/default.conf and backup headers)
ini_get() {
    local file="$1" key="$2"
    [[ -r "$file" ]] || return 0
    awk -v k="$key" '
        { line=$0; p=index(line, "="); if (p == 0) next
          key=substr(line, 1, p-1); gsub(/[[:space:]]/, "", key)
          if (key == k) { val=substr(line, p+1); sub(/^[[:space:]]+/, "", val); sub(/[[:space:]]+$/, "", val); print val; exit } }' "$file"
}

hdr_get() { ini_get "$1/header" "$2"; }

# ==============================================================================
# LDAP helpers (LDAPI + root autobind = cn=Directory Manager, no password needed)
# ==============================================================================
ldap_q() {
    local base="$1" scope="$2" filter="$3"; shift 3
    ldapsearch -LLL -o ldif-wrap=no -Q -Y EXTERNAL -H "$LDAPI_URI" \
        -s "$scope" -b "$base" "$filter" "$@" 2>/dev/null
}

attr_from_ldif() {
    awk -v a="$1" 'BEGIN { a=tolower(a) }
        { p=index($0, ": "); if (p && tolower(substr($0, 1, p-1)) == a) { print substr($0, p+2); exit } }'
}

dse_attr() {
    [[ -n "$DSE_FILE" && -r "$DSE_FILE" ]] || return 0
    awk -v d="$1" -v a="$2" '
        BEGIN { d=tolower(d); a=tolower(a) }
        /^dn: / { cur=tolower(substr($0, 5)); next }
        cur == d { p=index($0, ": "); if (p == 0) next
                   if (tolower(substr($0, 1, p-1)) == a) { print substr($0, p+2); exit } }' "$DSE_FILE"
}

# Read a 389-ds attribute: live via LDAPI first, offline dse.ldif as fallback
ds_attr() {
    local dn="$1" attr="$2" val=""
    if [[ "$LDAP_OK" -eq 1 ]]; then
        val="$(ldap_q "$dn" base "(objectClass=*)" "$attr" | attr_from_ldif "$attr")"
    fi
    [[ -z "$val" ]] && val="$(dse_attr "$dn" "$attr")"
    printf '%s' "$val"
}

# Copy/paste-safe remediation command for a 389-ds attribute
ds_fix_cmd() {
    local dn="$1" attr="$2" val="$3"
    if [[ "$OS_MAJOR" -ge 8 && "$dn" == "cn=config" ]]; then
        echo "dsconf slapd-${DS_INSTANCE} config replace ${attr}=${val}"
    else
        echo "printf 'dn: ${dn}\\nchangetype: modify\\nreplace: ${attr}\\n${attr}: ${val}\\n' | ldapmodify -Q -Y EXTERNAL -H '${LDAPI_URI}'"
    fi
}

# Output: host|suffix|status for every replication agreement
get_repl_agreements() {
    [[ "$LDAP_OK" -eq 1 ]] || return 0
    ldap_q "cn=config" sub "(objectClass=nsds5ReplicationAgreement)" \
        nsDS5ReplicaHost nsDS5ReplicaRoot nsds5replicaLastUpdateStatus | awk '
        BEGIN { RS=""; FS="\n" }
        { h=""; r=""; s=""
          for (i=1; i<=NF; i++) {
              p=index($i, ": "); if (p == 0) continue
              k=tolower(substr($i, 1, p-1)); v=substr($i, p+2)
              if (k == "nsds5replicahost") h=v
              else if (k == "nsds5replicaroot") r=v
              else if (k == "nsds5replicalastupdatestatus") s=v
          }
          if (h != "") print h "|" r "|" s }'
}

repl_status_ok() {
    local re='^(Error \(0\)|0 )'
    [[ "${1:-}" =~ $re ]]
}

# ==============================================================================
# Certificate helpers (certmonger)
# ==============================================================================
cert_raw_list() {
    getcert list 2>/dev/null | awk '
        /^Request ID/ { id=$3; gsub(/[\047:]/, "", id); st=""; name="" }
        /^[[:space:]]*status:/ { st=$2 }
        /^[[:space:]]*certificate: type=/ {
            if (match($0, /nickname=\047[^\047]*\047/)) name=substr($0, RSTART+10, RLENGTH-11)
            else if (match($0, /location=\047[^\047]*\047/)) name=substr($0, RSTART+10, RLENGTH-11)
        }
        /^[[:space:]]*expires:/ { sub(/^[[:space:]]*expires:[[:space:]]*/, ""); print id "|" st "|" name "|" $0 }'
}

# Output sorted by days left: days|request_id|status|name|expires
cert_report() {
    local id st name exp e now
    now="$(date +%s)"
    while IFS='|' read -r id st name exp; do
        e="$(date -d "$exp" +%s 2>/dev/null)" || continue
        printf '%s|%s|%s|%s|%s\n' "$(( (e - now) / 86400 ))" "$id" "$st" "$name" "$exp"
    done < <(cert_raw_list) | sort -t'|' -k1,1n
}

# ==============================================================================
# Environment detection (EL7 / EL8 / EL9)
# ==============================================================================
detect_environment() {
    FQDN="$(hostname -f 2>/dev/null || hostname)"

    if [[ -f /etc/os-release ]]; then
        local osr ver
        osr="$(. /etc/os-release 2>/dev/null; printf '%s|%s|%s' "${ID:-unknown}" "${VERSION_ID:-0}" "${PRETTY_NAME:-Unknown}")"
        IFS='|' read -r OS_ID ver OS_PRETTY <<< "$osr"
        OS_MAJOR="${ver%%.*}"
    elif [[ -f /etc/redhat-release ]]; then
        OS_PRETTY="$(cat /etc/redhat-release)"
        OS_MAJOR="$(grep -oE '[0-9]+' /etc/redhat-release | head -n1)"
    fi
    is_int "$OS_MAJOR" || OS_MAJOR=0
    if [[ "$OS_MAJOR" -ge 8 ]]; then PKG_MGR="dnf"; else PKG_MGR="yum"; fi

    local p
    for p in ipa-server freeipa-server; do
        if rpm -q "$p" >/dev/null 2>&1; then
            IPA_VERSION="$(rpm -q --qf '%{VERSION}-%{RELEASE}' "$p" 2>/dev/null)"
            break
        fi
    done

    if [[ -f /etc/ipa/default.conf ]]; then
        IPA_REALM="$(ini_get /etc/ipa/default.conf realm)"
        IPA_DOMAIN="$(ini_get /etc/ipa/default.conf domain)"
        IPA_BASEDN="$(ini_get /etc/ipa/default.conf basedn)"
        [[ -z "$IPA_BASEDN" && -n "$IPA_DOMAIN" ]] && IPA_BASEDN="dc=${IPA_DOMAIN//./,dc=}"
        [[ -n "$IPA_REALM" ]] && DS_INSTANCE="${IPA_REALM//./-}"
    fi
    if [[ -z "$DS_INSTANCE" && -d /etc/dirsrv ]]; then
        local first_inst
        first_inst="$(find /etc/dirsrv -maxdepth 1 -type d -name 'slapd-*' 2>/dev/null | head -n1)"
        [[ -n "$first_inst" ]] && DS_INSTANCE="${first_inst##*/slapd-}"
    fi

    if [[ -n "$DS_INSTANCE" ]]; then
        DSE_FILE="/etc/dirsrv/slapd-${DS_INSTANCE}/dse.ldif"
        LDAPI_URI="ldapi://%2Fvar%2Frun%2Fslapd-${DS_INSTANCE}.socket"
    fi

    if command -v ipactl >/dev/null 2>&1 && [[ -n "$DS_INSTANCE" && -d "/etc/dirsrv/slapd-${DS_INSTANCE}" ]]; then
        IPA_INSTALLED=1
    fi

    LDAP_OK=0
    if [[ -n "$DS_INSTANCE" ]] && command -v ldapsearch >/dev/null 2>&1 \
        && [[ -S "/var/run/slapd-${DS_INSTANCE}.socket" ]]; then
        if ldap_q "" base "(objectClass=*)" namingContexts | grep -qi '^namingContexts'; then
            LDAP_OK=1
        fi
    fi

    [[ -d /var/lib/pki/pki-tomcat/ca  || -d /etc/pki/pki-tomcat/ca  ]] && HAS_CA=1
    [[ -d /var/lib/pki/pki-tomcat/kra || -d /etc/pki/pki-tomcat/kra ]] && HAS_KRA=1
    grep -Eqs '(dyndb|dynamic-db)[[:space:]]+"ipa"' /etc/named.conf && HAS_DNS=1
    if systemctl cat named-pkcs11.service >/dev/null 2>&1; then DNS_UNIT="named-pkcs11"; else DNS_UNIT="named"; fi
}

check_kerberos_ticket() { klist -s 2>/dev/null; }
krb_principal() { klist 2>/dev/null | awk -F': ' '/Default principal/ {print $2; exit}'; }

ensure_kerberos_ticket() {
    if check_kerberos_ticket; then
        print_ok "Active Kerberos ticket: $(krb_principal)"
        confirm "Refresh / switch the ticket anyway?" || return 0
    fi
    local princ=""
    read -r -p "Kerberos principal [${KRB_PRINCIPAL}]: " princ || return 1
    princ="${princ:-$KRB_PRINCIPAL}"
    if kinit "$princ" && check_kerberos_ticket; then
        print_ok "Kerberos ticket acquired for $(krb_principal)."
        log_msg "INFO" "Kerberos ticket acquired for ${princ}"
    else
        print_fail "Failed to obtain Kerberos ticket for ${princ}."
        return 1
    fi
}

roles_string() {
    local r="DS"
    [[ "$HAS_CA"  -eq 1 ]] && r="$r, CA"
    [[ "$HAS_KRA" -eq 1 ]] && r="$r, KRA"
    [[ "$HAS_DNS" -eq 1 ]] && r="$r, DNS"
    printf '%s' "$r"
}

print_banner() {
    [[ "$NONINTERACTIVE" -eq 0 ]] && { clear 2>/dev/null || true; }
    printf '%s==============================================================================%s\n' "$CYAN" "$NC"
    printf '%s           FreeIPA Server Manager & Best Practice Auditor v%s%s\n' "$BOLD" "$SCRIPT_VERSION" "$NC"
    printf '%s==============================================================================%s\n' "$CYAN" "$NC"
    printf ' Hostname : %s%s%s\n' "$BOLD" "$FQDN" "$NC"
    printf ' OS       : %s%s (EL%s)%s\n' "$BOLD" "$OS_PRETTY" "$OS_MAJOR" "$NC"
    printf ' IPA      : %s%s%s\n' "$BOLD" "$IPA_VERSION" "$NC"
    if [[ "$IPA_INSTALLED" -eq 1 ]]; then
        printf ' Realm    : %s%s%s  (dirsrv@%s, roles: %s)\n' "$BOLD" "$IPA_REALM" "$NC" "$DS_INSTANCE" "$(roles_string)"
    else
        printf ' %sWARNING: FreeIPA server installation not detected on this host.%s\n' "$YELLOW" "$NC"
    fi
    printf '%s==============================================================================%s\n' "$CYAN" "$NC"
}

require_ipa() {
    if [[ "$IPA_INSTALLED" -ne 1 ]]; then
        print_fail "FreeIPA server is not installed/configured on this host."
        return 1
    fi
}

# ==============================================================================
# MODULE 1: Status Dashboard
# ==============================================================================
status_core() {
    local issues=0
    require_ipa || return 2

    print_section "1. Core FreeIPA Services (ipactl status)"
    local out rc
    out="$(ipactl status 2>&1)"; rc=$?
    printf '%s\n' "$out" | indent
    if [[ $rc -eq 0 ]]; then
        print_ok "All FreeIPA services are RUNNING."
    else
        print_fail "One or more FreeIPA services are not running (rc=$rc)."
        issues=$((issues + 1))
    fi

    print_section "2. Time Synchronization & Supporting Services"
    if systemctl is-active --quiet chronyd 2>/dev/null; then
        print_ok "chronyd is active."
        chronyc tracking 2>/dev/null | grep -E "Reference ID|Stratum|System time|Leap status" | indent
    elif systemctl is-active --quiet ntpd 2>/dev/null; then
        print_ok "ntpd is active (EL7 legacy)."
    else
        print_fail "No active time sync service (chronyd/ntpd). Kerberos requires < 5 min skew."
        issues=$((issues + 1))
    fi
    local svc
    for svc in sssd certmonger; do
        if systemctl is-active --quiet "$svc" 2>/dev/null; then
            print_ok "$svc is active."
        else
            print_fail "$svc is NOT active."
            issues=$((issues + 1))
        fi
    done
    if systemctl is-active --quiet firewalld 2>/dev/null; then
        print_info "firewalld is active. Services: $(firewall-cmd --list-services 2>/dev/null)"
    else
        print_info "firewalld is not active."
    fi

    print_section "3. Listening Ports"
    local listen ports=(80 443 389 636 88 464)
    [[ "$HAS_CA"  -eq 1 ]] && ports+=(8080 8443)
    [[ "$HAS_DNS" -eq 1 ]] && ports+=(53)
    if command -v ss >/dev/null 2>&1; then
        listen="$(ss -tulnH 2>/dev/null || ss -tuln 2>/dev/null)"
    else
        listen="$(netstat -tuln 2>/dev/null)"
    fi
    local pt
    for pt in "${ports[@]}"; do
        if printf '%s\n' "$listen" | grep -qE "[:.]${pt}[[:space:]]"; then
            print_ok "Port ${pt} is listening."
        else
            print_warn "Port ${pt} is NOT listening."
            issues=$((issues + 1))
        fi
    done

    print_section "4. Certificates (certmonger) - soonest expiring first"
    if command -v getcert >/dev/null 2>&1; then
        local days id st name exp total=0 bad=0
        printf '   %-6s %-16s %-22s %-28s %s\n' "DAYS" "REQUEST_ID" "STATUS" "CERTIFICATE" "EXPIRES"
        while IFS='|' read -r days id st name exp; do
            total=$((total + 1))
            [[ "$st" != "MONITORING" ]] && bad=$((bad + 1))
            if [[ "$total" -le 12 ]]; then
                printf '   %-6s %-16s %-22s %-28s %s\n' "$days" "$id" "$st" "${name:0:28}" "$exp"
            fi
        done < <(cert_report)
        print_info "Tracked certificates: $total (showing up to 12)."
        if [[ "$bad" -gt 0 ]]; then
            print_warn "$bad certificate(s) are not in MONITORING state."
            issues=$((issues + 1))
        else
            print_ok "All tracked certificates are in MONITORING state."
        fi
    else
        print_warn "certmonger (getcert) not found."
    fi

    print_section "5. Replication Agreements (live via LDAPI)"
    if [[ "$LDAP_OK" -eq 1 ]]; then
        local agmts h r s
        agmts="$(get_repl_agreements)"
        if [[ -z "$agmts" ]]; then
            print_info "No replication agreements found (standalone server)."
        else
            while IFS='|' read -r h r s; do
                if repl_status_ok "$s"; then
                    print_ok "-> ${h} [${r}] ${s}"
                else
                    print_warn "-> ${h} [${r}] ${s:-no status}"
                    issues=$((issues + 1))
                fi
            done <<< "$agmts"
        fi
    else
        print_info "LDAPI not available; skipped live replication query."
    fi

    print_section "6. Topology & Server Roles (IPA API)"
    if check_kerberos_ticket; then
        ipa config-show 2>/dev/null | grep -Ei "IPA masters|CA servers|CA renewal master|DNS servers|KRA servers" | indent
        ipa topologysegment-find domain 2>/dev/null | grep -E "Segment name|Left node|Right node|Connectivity|Number of entries" | indent
        if [[ "$HAS_CA" -eq 1 ]]; then
            echo "   --- CA suffix segments ---"
            ipa topologysegment-find ca 2>/dev/null | grep -E "Segment name|Number of entries" | indent
        fi
        if [[ "$HAS_CA" -eq 1 ]] && command -v ipa-crlgen-manage >/dev/null 2>&1; then
            ipa-crlgen-manage status 2>/dev/null | indent
        fi
    else
        print_info "No Kerberos ticket. Use menu option 6 (kinit) for topology / role details."
    fi

    print_section "7. ipa-healthcheck"
    if command -v ipa-healthcheck >/dev/null 2>&1; then
        local hc
        hc="$(ipa-healthcheck --failures-only --output-type human 2>&1)"
        if [[ -z "$hc" ]] || printf '%s' "$hc" | grep -qi "No issues found"; then
            print_ok "ipa-healthcheck reported no warnings or errors."
        else
            print_warn "ipa-healthcheck findings:"
            printf '%s\n' "$hc" | indent
            issues=$((issues + 1))
        fi
    else
        print_info "ipa-healthcheck not installed (install: ${PKG_MGR} install -y ipa-healthcheck, EL8/EL9)."
    fi

    echo ""
    if [[ "$issues" -eq 0 ]]; then print_ok "Status summary: no issues detected."
    else print_warn "Status summary: ${issues} issue(s) detected."; fi
    [[ "$issues" -eq 0 ]]
}

# ==============================================================================
# MODULE 2: Backup Management
# ==============================================================================
list_backups() {
    BACKUPS=()
    [[ -d "$BACKUP_BASE_DIR" ]] || return 0
    mapfile -t BACKUPS < <(find "$BACKUP_BASE_DIR" -maxdepth 1 -mindepth 1 -type d -name 'ipa-*' \
        -printf '%T@ %p\n' 2>/dev/null | sort -nr | cut -d' ' -f2-)
}

print_backup_table() {
    local idx=1 d now
    now="$(date +%s)"
    printf '  %-4s %-32s %-5s %-26s %-10s %-7s %s\n' "NO." "NAME" "TYPE" "HOST" "IPA_VER" "SIZE" "AGE"
    for d in "${BACKUPS[@]}"; do
        printf '  [%2d] %-32s %-5s %-26s %-10s %-7s %sd\n' "$idx" "$(basename "$d")" \
            "$(hdr_get "$d" type)" "$(hdr_get "$d" host | cut -c1-26)" "$(hdr_get "$d" ipa_version)" \
            "$(du -sh "$d" 2>/dev/null | awk '{print $1}')" "$(( (now - $(stat -c %Y "$d")) / 86400 ))"
        idx=$((idx + 1))
    done
}

select_backup() {
    # Sets SELECTED_BACKUP; returns 1 on cancel/invalid
    SELECTED_BACKUP=""
    list_backups
    if [[ "${#BACKUPS[@]}" -eq 0 ]]; then
        print_warn "No backups found in ${BACKUP_BASE_DIR}."
        return 1
    fi
    print_backup_table
    local n=""
    echo ""
    read -r -p "Select backup number [1-${#BACKUPS[@]}, 0=cancel]: " n || return 1
    if ! is_int "$n" || [[ "$n" -lt 1 || "$n" -gt "${#BACKUPS[@]}" ]]; then
        return 1
    fi
    SELECTED_BACKUP="${BACKUPS[$((n - 1))]}"
}

do_backup() {
    local mode="$1"
    local -a cmd
    case "$mode" in
        full)         cmd=(ipa-backup) ;;
        full-logs)    cmd=(ipa-backup --logs) ;;
        data-online)  cmd=(ipa-backup --data --online) ;;
        data-offline) cmd=(ipa-backup --data) ;;
        *) print_fail "Unknown backup mode '${mode}' (use: full|full-logs|data-online|data-offline)."; return 2 ;;
    esac

    print_section "FreeIPA Backup (${mode})"
    require_ipa || return 2
    command -v ipa-backup >/dev/null 2>&1 || { print_fail "ipa-backup not found."; return 2; }

    mkdir -p "$BACKUP_BASE_DIR" 2>/dev/null
    local free_mb db_mb need_mb
    free_mb="$(df -Pm "$BACKUP_BASE_DIR" | awk 'NR==2 {print $4}')"
    db_mb="$(du -sm "/var/lib/dirsrv/slapd-${DS_INSTANCE}" 2>/dev/null | awk '{print $1}')"
    is_int "$db_mb" || db_mb=0
    need_mb=$(( db_mb * 2 > MIN_FREE_MB ? db_mb * 2 : MIN_FREE_MB ))
    print_info "Free space in ${BACKUP_BASE_DIR}: ${free_mb} MB (389-ds data: ${db_mb} MB, required: ${need_mb} MB)."
    if is_int "$free_mb" && [[ "$free_mb" -lt "$need_mb" ]]; then
        print_warn "Insufficient free space for a safe backup."
        if [[ "$NONINTERACTIVE" -eq 1 ]]; then
            log_msg "ERROR" "Backup ${mode} aborted: low disk space (${free_mb} MB)."
            return 1
        fi
        confirm "Continue anyway?" || return 1
    fi

    if [[ "$mode" == "full" || "$mode" == "full-logs" || "$mode" == "data-offline" ]]; then
        print_warn "This backup mode temporarily STOPS FreeIPA services (directory/auth outage)."
        if ! confirm "Proceed?"; then
            [[ "$NONINTERACTIVE" -eq 1 ]] && print_fail "Offline backup requires --yes in CLI mode."
            return 1
        fi
    fi

    acquire_lock || return 1
    local start rc
    start="$(date +%s)"
    print_info "Running: ${cmd[*]}"
    log_msg "INFO" "Backup started: ${cmd[*]}"
    "${cmd[@]}"; rc=$?
    release_lock

    if [[ $rc -eq 0 ]]; then
        local latest
        list_backups
        latest="${BACKUPS[0]:-}"
        print_ok "Backup completed in $(( $(date +%s) - start ))s."
        if [[ -n "$latest" ]]; then
            print_info "Path: ${latest} ($(du -sh "$latest" 2>/dev/null | awk '{print $1}'))"
            [[ -f "$latest/header" ]] && indent < "$latest/header"
        fi
        log_msg "INFO" "Backup ${mode} completed: ${latest}"
    else
        print_fail "Backup failed (rc=$rc). See /var/log/ipabackup.log."
        log_msg "ERROR" "Backup ${mode} failed rc=${rc}"
    fi
    return $rc
}

export_backup() {
    print_section "Export Backup to Archive (tar.gz + SHA256, optional GPG)"
    select_backup || return 1
    local src="$SELECTED_BACKUP" name dest="" out
    name="$(basename "$src")"
    read -r -p "Destination directory [${EXPORT_DIR}]: " dest || return 1
    dest="${dest:-$EXPORT_DIR}"
    mkdir -p "$dest" || { print_fail "Cannot create ${dest}."; return 1; }
    out="${dest}/${name}.tar.gz"

    print_info "Creating ${out} ..."
    if ! tar -czf "$out" -C "$BACKUP_BASE_DIR" "$name"; then
        rm -f "$out"; print_fail "Archive creation failed."; return 1
    fi
    if command -v gpg >/dev/null 2>&1 && confirm "Encrypt the archive with GPG (AES256 symmetric, recommended off-host)?"; then
        if gpg --symmetric --cipher-algo AES256 -o "${out}.gpg" "$out"; then
            rm -f "$out"; out="${out}.gpg"
        else
            print_warn "GPG encryption failed; keeping unencrypted archive."
        fi
    fi
    ( cd "$dest" && sha256sum "$(basename "$out")" > "$(basename "$out").sha256" )
    print_ok "Archive : ${out}"
    print_ok "SHA256  : $(cut -d' ' -f1 "${out}.sha256")"
    print_info "Copy both files off-host (e.g. scp ${out}* backup-host:/srv/ipa/)."
    log_msg "INFO" "Exported ${name} to ${out}"
}

purge_old_backups() {
    print_section "Purge Backups Older Than ${RETENTION_DAYS} Days"
    list_backups
    local newest_full="" d
    local -a cand=()
    for d in ${BACKUPS[@]+"${BACKUPS[@]}"}; do
        if [[ "$(basename "$d")" == ipa-full-* ]]; then newest_full="$d"; break; fi
    done
    while IFS= read -r d; do
        [[ -z "$d" || "$d" == "$newest_full" ]] && continue
        cand+=("$d")
    done < <(find "$BACKUP_BASE_DIR" -maxdepth 1 -mindepth 1 -type d -name 'ipa-*' -mtime +"$RETENTION_DAYS" 2>/dev/null)

    if [[ "${#cand[@]}" -eq 0 ]]; then
        print_ok "Nothing to purge (newest full backup is always kept)."
        return 0
    fi
    for d in "${cand[@]}"; do print_info "Candidate: $d"; done
    confirm "Delete ${#cand[@]} backup(s)?" || return 0
    acquire_lock || return 1
    for d in "${cand[@]}"; do
        case "$d" in
            "$BACKUP_BASE_DIR"/ipa-*)
                if rm -rf -- "$d"; then print_ok "Removed $d"; log_msg "INFO" "Purged backup $d"; fi ;;
        esac
    done
    release_lock
}

install_backup_cron() {
    print_section "Automated Backup Schedule (cron)"
    if [[ -f "$CRON_FILE" ]]; then
        print_info "Current schedule (${CRON_FILE}):"
        indent < "$CRON_FILE"
        if confirm "Remove the existing schedule?"; then
            rm -f "$CRON_FILE" && print_ok "Schedule removed." && log_msg "INFO" "Backup cron removed"
            return 0
        fi
    fi
    local with_full=0
    echo " Daily online data backup (no downtime) Mon-Sat 02:00, with retention purge."
    confirm "Also run a weekly FULL backup on Sunday 03:00 (services stop for a few minutes)?" && with_full=1
    {
        echo "# Managed by ${SCRIPT_NAME} v${SCRIPT_VERSION} - edit via the script menu"
        echo "SHELL=/bin/bash"
        echo "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
        if [[ "$with_full" -eq 1 ]]; then
            echo "0 2 * * 1-6 root ${SCRIPT_PATH} --backup data-online --purge --yes --no-color >> ${LOG_FILE} 2>&1"
            echo "0 3 * * 0   root ${SCRIPT_PATH} --backup full --purge --yes --no-color >> ${LOG_FILE} 2>&1"
        else
            echo "0 2 * * *   root ${SCRIPT_PATH} --backup data-online --purge --yes --no-color >> ${LOG_FILE} 2>&1"
        fi
    } > "$CRON_FILE"
    chmod 0644 "$CRON_FILE"
    print_ok "Schedule installed: ${CRON_FILE}"
    indent < "$CRON_FILE"
    log_msg "INFO" "Backup cron installed (weekly full=${with_full})"
}

backup_menu() {
    local c=""
    while true; do
        print_banner
        print_section "Backup Management  (dir: ${BACKUP_BASE_DIR}, retention: ${RETENTION_DAYS}d)"
        echo "  1) Full backup                (ipa-backup)              - services stop"
        echo "  2) Full backup + logs         (ipa-backup --logs)       - services stop"
        echo "  3) Online data-only backup    (ipa-backup --data --online) - no downtime"
        echo "  4) Offline data-only backup   (ipa-backup --data)       - dirsrv stops"
        echo "  5) List existing backups"
        echo "  6) Export backup to archive   (tar.gz + SHA256, optional GPG)"
        echo "  7) Purge old backups          (keeps newest full backup)"
        echo "  8) Install / remove automated backup schedule (cron)"
        echo "  0) Return to main menu"
        echo ""
        read -r -p "Select an option [0-8]: " c || return
        case "$c" in
            1) do_backup full; pause_prompt ;;
            2) do_backup full-logs; pause_prompt ;;
            3) do_backup data-online; pause_prompt ;;
            4) do_backup data-offline; pause_prompt ;;
            5) list_backups
               if [[ "${#BACKUPS[@]}" -eq 0 ]]; then print_warn "No backups found."; else print_backup_table; fi
               pause_prompt ;;
            6) export_backup; pause_prompt ;;
            7) purge_old_backups; pause_prompt ;;
            8) install_backup_cron; pause_prompt ;;
            0) return ;;
            *) print_warn "Invalid selection."; sleep 1 ;;
        esac
    done
}

# ==============================================================================
# MODULE 3: Restore Management
# ==============================================================================
import_backup_archive() {
    print_section "Import External Backup Archive"
    local arc="" tarball top
    read -r -p "Path to archive (.tar.gz or .tar.gz.gpg): " arc || return 1
    [[ -f "$arc" ]] || { print_fail "File not found: ${arc}"; return 1; }

    if [[ -f "${arc}.sha256" ]]; then
        if ( cd "$(dirname "$arc")" && sha256sum -c "$(basename "$arc").sha256" ); then
            print_ok "Checksum verified."
        else
            print_fail "Checksum verification FAILED. Aborting."; return 1
        fi
    else
        print_warn "No ${arc}.sha256 found; integrity cannot be verified."
        confirm "Continue without checksum verification?" || return 1
    fi

    tarball="$arc"
    if [[ "$arc" == *.gpg ]]; then
        ensure_tmp
        tarball="${TMP_DIR}/import.tar.gz"
        gpg -o "$tarball" --decrypt "$arc" || { print_fail "GPG decryption failed."; return 1; }
    fi

    top="$(tar -tzf "$tarball" 2>/dev/null | head -n1 | cut -d/ -f1)"
    if ! [[ "$top" =~ ^ipa-(full|data)-[0-9-]+$ ]]; then
        print_fail "Archive does not look like an ipa-backup directory (top: '${top}')."; return 1
    fi
    if tar -tzf "$tarball" | grep -Evq "^${top}(/|$)" || tar -tzf "$tarball" | grep -q '\.\./'; then
        print_fail "Archive contains unexpected paths. Refusing to extract."; return 1
    fi
    if [[ -e "${BACKUP_BASE_DIR}/${top}" ]]; then
        print_warn "${BACKUP_BASE_DIR}/${top} already exists; using existing directory."
    else
        mkdir -p "$BACKUP_BASE_DIR"
        tar -xzf "$tarball" -C "$BACKUP_BASE_DIR" || { print_fail "Extraction failed."; return 1; }
        print_ok "Imported to ${BACKUP_BASE_DIR}/${top}"
        log_msg "INFO" "Imported backup archive ${arc}"
    fi
}

post_restore_tasks() {
    print_section "Post-Restore Tasks"
    print_info "Flushing SSSD cache..."
    systemctl stop sssd 2>/dev/null
    rm -f /var/lib/sss/db/* /var/lib/sss/mc/* 2>/dev/null
    systemctl start sssd 2>/dev/null && print_ok "SSSD restarted with a clean cache."
    print_info "Service status:"
    ipactl status 2>&1 | indent
    echo ""
    print_warn "Multi-master topology: re-initialize EVERY other replica from this server:"
    echo "     ipa-replica-manage re-initialize --from ${FQDN}      (run on each replica)"
    [[ "$HAS_CA" -eq 1 ]] && echo "     ipa-csreplica-manage re-initialize --from ${FQDN}    (on each CA replica)"
    echo "     Then verify with: ${SCRIPT_NAME} --status"
}

restore_menu() {
    print_banner
    print_section "Restore Management"
    require_ipa || { pause_prompt; return; }
    command -v ipa-restore >/dev/null 2>&1 || { print_fail "ipa-restore not found."; pause_prompt; return; }

    echo "  1) Restore from a local backup in ${BACKUP_BASE_DIR}"
    echo "  2) Import an external archive (.tar.gz / .gpg) and restore it"
    echo "  0) Cancel"
    local src_choice=""
    read -r -p "Choose [0-2]: " src_choice || return
    case "$src_choice" in
        1) ;;
        2) import_backup_archive || { pause_prompt; return; } ;;
        *) return ;;
    esac

    echo ""
    select_backup || { print_info "Restore cancelled."; pause_prompt; return; }
    local target="$SELECTED_BACKUP" b_type b_host b_ver mode=""
    b_type="$(hdr_get "$target" type)"
    b_host="$(hdr_get "$target" host)"
    b_ver="$(hdr_get "$target" ipa_version)"

    echo ""
    echo "Restore mode for $(basename "$target") [type: ${b_type:-unknown}]:"
    echo "  1) Full restore         (config + files + data)   - FULL backups only"
    echo "  2) Data-only, offline   (ipa-restore --data)"
    echo "  3) Data-only, online    (ipa-restore --data --online)"
    echo "  0) Cancel"
    read -r -p "Choose [0-3]: " mode || return
    local -a cmd
    case "$mode" in
        1) cmd=(ipa-restore "$target") ;;
        2) cmd=(ipa-restore --data "$target") ;;
        3) cmd=(ipa-restore --data --online "$target") ;;
        *) return ;;
    esac

    # ---- Pre-flight validation ----
    print_section "Pre-flight Validation"
    if [[ "$mode" == "1" && "${b_type^^}" == "DATA" ]]; then
        print_fail "A DATA backup cannot be used for a full restore. Choose a data-only mode."
        pause_prompt; return
    fi
    if [[ -n "$b_host" && "${b_host,,}" != "${FQDN,,}" ]]; then
        print_warn "Backup host (${b_host}) differs from this host (${FQDN})."
        [[ "$mode" == "1" ]] && print_warn "Full restore requires the same hostname; it will likely fail."
    else
        print_ok "Backup host matches this server."
    fi
    if [[ -n "$b_ver" && "$b_ver" != "${IPA_VERSION%%-*}" ]]; then
        print_warn "Backup IPA version ${b_ver} differs from installed ${IPA_VERSION%%-*}."
        print_info "Restoring across versions is unsupported; consider installing matching packages first."
    else
        print_ok "IPA version check passed."
    fi

    echo ""
    printf '%s==============================================================================%s\n' "$RED" "$NC"
    printf '%s%s                        CRITICAL RESTORE WARNING%s\n' "$BOLD" "$RED" "$NC"
    printf '%s==============================================================================%s\n' "$RED" "$NC"
    echo " - All current FreeIPA data on this server will be overwritten."
    echo " - Other replicas must be re-initialized from this server afterwards."
    echo " - Command: ${cmd[*]}"
    printf '%s==============================================================================%s\n' "$RED" "$NC"

    if confirm "Create a safety online data backup of the CURRENT state first (recommended)?"; then
        if ! do_backup data-online; then
            confirm "Safety backup failed. Continue with restore anyway?" || { pause_prompt; return; }
        fi
    fi

    local word=""
    read -r -p "Type 'RESTORE' (all caps) to proceed: " word || return
    if [[ "$word" != "RESTORE" ]]; then
        print_info "Restore cancelled."; pause_prompt; return
    fi

    acquire_lock || { pause_prompt; return; }
    log_msg "WARN" "Restore started: ${cmd[*]}"
    local rc
    "${cmd[@]}"; rc=$?
    release_lock
    if [[ $rc -eq 0 ]]; then
        print_ok "Restore completed."
        log_msg "INFO" "Restore completed: ${target}"
        post_restore_tasks
    else
        print_fail "Restore failed (rc=$rc). See /var/log/iparestore.log."
        log_msg "ERROR" "Restore failed rc=${rc}: ${target}"
    fi
    pause_prompt
}

# ==============================================================================
# MODULE 4: Best Practice Audit
# ==============================================================================
aud_pass()   { print_ok "$1";   A_PASS=$((A_PASS + 1)); }
aud_warn()   { print_warn "$1"; A_WARN=$((A_WARN + 1)); [[ $# -ge 2 ]] && RECS+=("$2"); return 0; }
aud_fail()   { print_fail "$1"; A_FAIL=$((A_FAIL + 1)); [[ $# -ge 2 ]] && RECS+=("$2"); return 0; }
aud_advise() { print_info "$1"; [[ $# -ge 2 ]] && RECS+=("$2"); return 0; }

audit_platform() {
    print_section "A. Platform, Lifecycle & OS Baseline"

    case "$OS_MAJOR" in
        7) aud_warn "EL7 reached end of maintenance (2024-06-30); FreeIPA 4.6 no longer receives fixes." \
             "[Lifecycle] Migrate to EL9: add an EL8/EL9 replica (with --setup-ca), move CA renewal/CRL roles, then decommission EL7 servers." ;;
        8|9) aud_pass "EL${OS_MAJOR} is a supported platform." ;;
        *) aud_warn "Unrecognized OS major version (${OS_MAJOR}); checks may be inaccurate." ;;
    esac

    local mem swap
    mem="$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)"
    swap="$(awk '/SwapTotal/ {print int($2/1024)}' /proc/meminfo)"
    if [[ "$mem" -ge 3800 ]]; then
        aud_pass "RAM: ${mem} MB (>= 4 GB)."
    elif [[ "$mem" -ge 1900 ]]; then
        aud_warn "RAM: ${mem} MB (4 GB+ recommended with CA/DNS)." \
            "[Hardware] Increase RAM to >= 4 GB (8 GB for large directories or CA/KRA)."
    else
        aud_fail "RAM: ${mem} MB (below 2 GB minimum)." \
            "[Hardware] CRITICAL: Increase RAM to >= 4 GB to avoid OOM kills of dirsrv/pki-tomcatd."
    fi
    if [[ "$swap" -ge 1024 ]]; then
        aud_pass "Swap: ${swap} MB."
    else
        aud_warn "Swap: ${swap} MB (>= 2 GB recommended)." \
            "[OS/Swap] Add swap: dd if=/dev/zero of=/swapfile bs=1M count=2048 && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile && echo '/swapfile none swap defaults 0 0' >> /etc/fstab"
    fi

    local pth use avail
    for pth in /var/lib/dirsrv /var/lib/ipa /var/log "$BACKUP_BASE_DIR"; do
        [[ -d "$pth" ]] || continue
        use="$(df -Pm "$pth" | awk 'NR==2 {gsub(/%/, "", $5); print $5}')"
        avail="$(df -Pm "$pth" | awk 'NR==2 {print $4}')"
        if [[ "$use" -lt 80 ]]; then
            aud_pass "Filesystem ${pth}: ${use}% used (${avail} MB free)."
        elif [[ "$use" -lt 90 ]]; then
            aud_warn "Filesystem ${pth}: ${use}% used." "[Storage] Expand or clean the filesystem holding ${pth} (${use}% used)."
        else
            aud_fail "Filesystem ${pth}: ${use}% used!" "[Storage] URGENT: Free space for ${pth}; a full disk can corrupt the LDAP database."
        fi
    done

    if command -v getenforce >/dev/null 2>&1; then
        local se; se="$(getenforce 2>/dev/null)"
        if [[ "$se" == "Enforcing" ]]; then
            aud_pass "SELinux: Enforcing."
        else
            aud_warn "SELinux: ${se}." "[Security/SELinux] Set SELINUX=enforcing in /etc/selinux/config, run 'touch /.autorelabel' if it was disabled, then reboot."
        fi
    fi

    if [[ -r /proc/sys/kernel/random/entropy_avail ]]; then
        local ent; ent="$(cat /proc/sys/kernel/random/entropy_avail)"
        if [[ "$ent" -ge 256 ]]; then
            aud_pass "Kernel entropy: ${ent}."
        else
            aud_warn "Kernel entropy low: ${ent}." "[OS/Entropy] ${PKG_MGR} install -y rng-tools && systemctl enable --now rngd"
        fi
    fi

    local short; short="$(hostname -s 2>/dev/null)"
    if grep -E '^[[:space:]]*(127\.[0-9.]+|::1)[[:space:]]' /etc/hosts 2>/dev/null | grep -qwiE "${FQDN//./\\.}|${short}"; then
        aud_fail "/etc/hosts maps ${FQDN} to a loopback address." \
            "[Network/Hosts] Remove ${FQDN}/${short} from the 127.x / ::1 lines in /etc/hosts; map them to the static LAN IP."
    else
        aud_pass "/etc/hosts: hostname not mapped to loopback."
    fi

    if systemctl is-active --quiet chronyd 2>/dev/null && command -v chronyc >/dev/null 2>&1; then
        local tr leap off
        tr="$(chronyc tracking 2>/dev/null)"
        leap="$(awk -F': ' '/Leap status/ {print $2}' <<< "$tr")"
        off="$(awk '/System time/ {print $4}' <<< "$tr")"
        if [[ "$leap" == "Normal" ]]; then
            if awk -v o="${off:-0}" 'BEGIN { exit !(o + 0 < 1) }'; then
                aud_pass "Time synchronized (offset ${off}s)."
            else
                aud_warn "Time offset ${off}s (> 1s)." "[Time] Check NTP sources: chronyc sources -v ; force step: chronyc makestep"
            fi
        else
            aud_fail "chronyd not synchronized (Leap status: ${leap})." \
                "[Time] Fix NTP: chronyc sources -v ; verify 'server/pool' lines in /etc/chrony.conf and UDP/123 reachability."
        fi
    elif systemctl is-active --quiet ntpd 2>/dev/null; then
        aud_pass "Time sync: ntpd active (EL7)."
    else
        aud_fail "No time synchronization service active." "[Time] ${PKG_MGR} install -y chrony && systemctl enable --now chronyd"
    fi
}

audit_network() {
    print_section "B. Network, DNS & Firewall"

    local ip rname
    ip="$(getent ahostsv4 "$FQDN" 2>/dev/null | awk 'NR==1 {print $1}')"
    if [[ -z "$ip" ]]; then
        aud_fail "FQDN ${FQDN} does not resolve." "[DNS] Create an A record for ${FQDN} (ipa dnsrecord-add ${IPA_DOMAIN} <host> --a-rec=<ip>)."
    elif [[ "$ip" == 127.* ]]; then
        aud_fail "FQDN ${FQDN} resolves to loopback ${ip}."
    else
        aud_pass "FQDN ${FQDN} resolves to ${ip}."
        rname="$(getent hosts "$ip" 2>/dev/null | awk '{print $2; exit}')"
        if [[ "${rname,,}" == "${FQDN,,}" ]]; then
            aud_pass "Reverse lookup of ${ip} matches."
        else
            aud_warn "Reverse lookup of ${ip} returns '${rname:-none}'." \
                "[DNS] Add a PTR record for ${ip} -> ${FQDN} (ipa dnsrecord-add <reverse-zone> <octet> --ptr-rec=${FQDN}.)."
        fi
    fi

    if command -v dig >/dev/null 2>&1 && [[ -n "$IPA_DOMAIN" ]]; then
        local srv missing=""
        for srv in _ldap._tcp _kerberos._udp _kerberos._tcp _kpasswd._udp; do
            [[ -z "$(dig +short +time=2 +tries=1 SRV "${srv}.${IPA_DOMAIN}" 2>/dev/null)" ]] && missing="${missing} ${srv}"
        done
        if [[ -z "$missing" ]]; then
            aud_pass "IPA SRV records present in DNS."
        else
            aud_warn "Missing SRV records:${missing}." \
                "[DNS] Show required records: ipa dns-update-system-records --dry-run (apply with 'ipa dns-update-system-records' when IPA DNS is used, otherwise add them to external DNS)."
        fi
    else
        print_info "dig not installed or domain unknown; SRV record check skipped (${PKG_MGR} install -y bind-utils)."
    fi

    if systemctl is-active --quiet firewalld 2>/dev/null; then
        local svcs need="" s
        svcs=" $(firewall-cmd --list-services 2>/dev/null) "
        if [[ "$svcs" != *" freeipa-4 "* && ! ( "$svcs" == *" freeipa-ldap "* && "$svcs" == *" freeipa-ldaps "* ) ]]; then
            for s in http https kerberos kpasswd ldap ldaps; do
                [[ "$svcs" != *" $s "* ]] && need="${need} ${s}"
            done
        fi
        [[ "$HAS_DNS" -eq 1 && "$svcs" != *" dns "* ]] && need="${need} dns"
        if [[ -z "$need" ]]; then
            aud_pass "firewalld allows required IPA services."
        else
            local add="freeipa-ldap,freeipa-ldaps"
            [[ "$HAS_DNS" -eq 1 ]] && add="${add},dns"
            aud_warn "firewalld may be missing services:${need}." \
                "[Firewall] firewall-cmd --permanent --add-service={${add}} && firewall-cmd --reload"
        fi
    else
        aud_advise "firewalld is not active (ensure an equivalent host/network firewall is in place)."
    fi
}

audit_dirsrv() {
    print_section "C. 389 Directory Server Tuning & Replication Health"
    if [[ -z "$DS_INSTANCE" ]]; then
        aud_warn "389-ds instance not detected; skipping."
        return
    fi
    [[ "$LDAP_OK" -eq 1 ]] && print_info "Reading live cn=config via LDAPI." || print_info "LDAPI unavailable; using offline ${DSE_FILE}."

    local pid nofile maxdesc
    pid="$(systemctl show -p MainPID "dirsrv@${DS_INSTANCE}.service" 2>/dev/null | cut -d= -f2)"
    nofile=""
    if is_int "$pid" && [[ "$pid" -gt 0 && -r "/proc/${pid}/limits" ]]; then
        nofile="$(awk '/Max open files/ {print $4}' "/proc/${pid}/limits")"
    fi
    maxdesc="$(trim_all "$(ds_attr cn=config nsslapd-maxdescriptors)")"
    if is_int "$nofile" && [[ "$nofile" -ge 16384 ]]; then
        aud_pass "dirsrv open-files limit: ${nofile} (nsslapd-maxdescriptors: ${maxdesc:-default})."
    elif is_int "$nofile"; then
        aud_warn "dirsrv open-files limit: ${nofile} (>= 16384 recommended)." \
            "[389-ds/FD] mkdir -p /etc/systemd/system/dirsrv@.service.d && printf '[Service]\\nLimitNOFILE=16384\\n' > /etc/systemd/system/dirsrv@.service.d/limits.conf && systemctl daemon-reload && systemctl restart dirsrv@${DS_INSTANCE}
     then: $(ds_fix_cmd cn=config nsslapd-maxdescriptors 16384)"
    else
        print_info "dirsrv is not running; open-files check skipped."
    fi

    local idle
    idle="$(trim_all "$(ds_attr cn=config nsslapd-idletimeout)")"
    if is_int "$idle" && [[ "$idle" -gt 0 && "$idle" -le 3600 ]]; then
        aud_pass "nsslapd-idletimeout: ${idle}s."
    else
        aud_warn "nsslapd-idletimeout: ${idle:-0} (0 = idle clients never disconnected)." \
            "[389-ds/Connections] $(ds_fix_cmd cn=config nsslapd-idletimeout 300)"
    fi

    local autosz
    autosz="$(trim_all "$(ds_attr 'cn=config,cn=ldbm database,cn=plugins,cn=config' nsslapd-cache-autosize)")"
    if is_int "$autosz" && [[ "$autosz" -gt 0 ]]; then
        aud_pass "DB/entry cache auto-sizing: ${autosz}% of RAM."
    else
        if [[ "$OS_MAJOR" -ge 8 ]]; then
            aud_advise "Cache auto-sizing disabled (manual cache sizes in use). Verify cache hit ratio." \
                "[389-ds/Cache] Review: dsconf slapd-${DS_INSTANCE} monitor dbmon ; to enable auto-sizing: dsconf slapd-${DS_INSTANCE} backend config set --cache-autosize=25 && systemctl restart dirsrv@${DS_INSTANCE}"
        else
            aud_advise "Cache auto-sizing disabled (manual cache sizes in use)." \
                "[389-ds/Cache] $(ds_fix_cmd 'cn=config,cn=ldbm database,cn=plugins,cn=config' nsslapd-cache-autosize 25) && systemctl restart dirsrv@${DS_INSTANCE}"
        fi
    fi

    local agmts h r s bad=0 total=0
    agmts="$(get_repl_agreements)"
    if [[ "$LDAP_OK" -ne 1 ]]; then
        print_info "Replication agreement check skipped (LDAPI unavailable)."
    elif [[ -z "$agmts" ]]; then
        aud_advise "No replication agreements: this server is a single point of failure." \
            "[HA] Add at least one replica: ipa-replica-install --setup-ca (on a new enrolled host)."
    else
        while IFS='|' read -r h r s; do
            total=$((total + 1))
            if ! repl_status_ok "$s"; then
                bad=$((bad + 1))
                aud_warn "Replication to ${h} [${r}]: ${s:-no status}"
            fi
        done <<< "$agmts"
        if [[ "$bad" -eq 0 ]]; then
            aud_pass "All ${total} replication agreement(s) healthy."
        else
            RECS+=("[Replication] Inspect: ipa-replica-manage list -v ${FQDN} ; if a replica is out of sync, run on that replica: ipa-replica-manage re-initialize --from <healthy-master> (CA suffix: ipa-csreplica-manage re-initialize --from <healthy-master>)")
        fi
    fi

    if [[ "$LDAP_OK" -eq 1 && -n "$IPA_BASEDN" ]]; then
        local conf
        conf="$(ldap_q "$IPA_BASEDN" sub '(&(nsds5ReplConflict=*)(|(objectClass=ldapsubentry)(objectClass=*)))' 1.1 | grep -c '^dn:')"
        if [[ "${conf:-0}" -eq 0 ]]; then
            aud_pass "No replication conflict entries."
        else
            aud_warn "${conf} replication conflict entr(ies) found." \
                "[Replication] List: ldapsearch -Q -Y EXTERNAL -H '${LDAPI_URI}' -b '${IPA_BASEDN}' '(&(nsds5ReplConflict=*)(|(objectClass=ldapsubentry)(objectClass=*)))' nsds5ReplConflict ; resolve each entry (rename or delete) per Red Hat 'Solving common replication problems'."
        fi
    fi
}

audit_security() {
    print_section "D. Security, Certificates & Crypto"

    if command -v getcert >/dev/null 2>&1; then
        local days id st name exp total=0 issues=0
        while IFS='|' read -r days id st name exp; do
            total=$((total + 1))
            if [[ "$days" -lt 0 ]]; then
                aud_fail "Certificate ${name} (ID ${id}) EXPIRED on ${exp}."; issues=$((issues + 1))
            elif [[ "$days" -lt "$CERT_WARN_DAYS" ]]; then
                aud_warn "Certificate ${name} (ID ${id}) expires in ${days} days."; issues=$((issues + 1))
            fi
            if [[ "$st" != "MONITORING" ]]; then
                aud_warn "Certificate ${name} (ID ${id}) state: ${st}."; issues=$((issues + 1))
            fi
        done < <(cert_report)
        if [[ "$issues" -eq 0 ]]; then
            aud_pass "All ${total} tracked certificates valid > ${CERT_WARN_DAYS} days and MONITORING."
        else
            RECS+=("[Certificates] Renew: getcert resubmit -i <REQUEST_ID> ; check CA reachability: getcert list -i <ID> ; if already expired, see 'ipa-cert-fix' (EL8/EL9, IPA 4.8+).")
        fi
    fi

    local tlsmin
    tlsmin="$(trim_all "$(ds_attr 'cn=encryption,cn=config' sslVersionMin)")"
    if [[ -z "$tlsmin" || "$tlsmin" =~ TLS1\.[23] ]]; then
        aud_pass "389-ds minimum TLS: ${tlsmin:-crypto-policy default}."
    else
        if [[ "$OS_MAJOR" -ge 8 ]]; then
            aud_warn "389-ds minimum TLS: ${tlsmin}." \
                "[Security/TLS] dsconf slapd-${DS_INSTANCE} security set --tls-protocol-min=TLS1.2 && systemctl restart dirsrv@${DS_INSTANCE}"
        else
            aud_warn "389-ds minimum TLS: ${tlsmin}." \
                "[Security/TLS] $(ds_fix_cmd 'cn=encryption,cn=config' sslVersionMin TLS1.2) && systemctl restart dirsrv@${DS_INSTANCE}"
        fi
    fi

    local anon
    anon="$(trim_all "$(ds_attr cn=config nsslapd-allow-anonymous-access)")"
    if [[ "${anon,,}" == "rootdse" || "${anon,,}" == "off" ]]; then
        aud_pass "Anonymous LDAP access restricted (${anon})."
    else
        aud_advise "Anonymous LDAP access: ${anon:-on}." \
            "[Security/LDAP] Restrict anonymous binds (test legacy clients first): $(ds_fix_cmd cn=config nsslapd-allow-anonymous-access rootdse)"
    fi

    local ssf
    ssf="$(trim_all "$(ds_attr cn=config nsslapd-minssf)")"
    if is_int "$ssf" && [[ "$ssf" -ge 56 ]]; then
        aud_pass "nsslapd-minssf=${ssf} (encrypted LDAP enforced)."
    else
        aud_advise "nsslapd-minssf=${ssf:-0} (unencrypted simple binds allowed)." \
            "[Security/LDAP] After confirming all clients use LDAPS/StartTLS/GSSAPI: $(ds_fix_cmd cn=config nsslapd-minssf 56)"
    fi

    if [[ "$OS_MAJOR" -ge 8 ]] && command -v update-crypto-policies >/dev/null 2>&1; then
        local pol; pol="$(update-crypto-policies --show 2>/dev/null)"
        if [[ "$pol" == LEGACY* ]]; then
            aud_warn "Crypto policy: ${pol}." "[Security/Crypto] Use DEFAULT (or DEFAULT:SHA1 on EL9 only while EL7 replicas exist): update-crypto-policies --set DEFAULT"
        else
            aud_pass "Crypto policy: ${pol}."
        fi
    fi

    if check_kerberos_ticket; then
        local pw maxfail minlen
        pw="$(ipa pwpolicy-show 2>/dev/null)"
        maxfail="$(trim_all "$(awk -F': ' '/Max failures/ {print $2}' <<< "$pw")")"
        minlen="$(trim_all "$(awk -F': ' '/Min length/ {print $2}' <<< "$pw")")"
        if is_int "$maxfail" && [[ "$maxfail" -gt 0 && "$maxfail" -le 10 ]]; then
            aud_pass "Password lockout after ${maxfail} failures."
        else
            aud_warn "Password lockout: ${maxfail:-not set}." "[Security/Password] ipa pwpolicy-mod --maxfail=6 --failinterval=60 --lockouttime=600"
        fi
        if is_int "$minlen" && [[ "$minlen" -ge 12 ]]; then
            aud_pass "Password minimum length: ${minlen}."
        else
            aud_warn "Password minimum length: ${minlen:-not set} (12+ recommended)." "[Security/Password] ipa pwpolicy-mod --minlength=12 --minclasses=3"
        fi
    else
        print_info "Password policy checks skipped (no Kerberos ticket)."
    fi
}

audit_dr() {
    print_section "E. Backup, Disaster Recovery & High Availability"

    list_backups
    local now newest="" newest_full="" d age
    now="$(date +%s)"
    for d in ${BACKUPS[@]+"${BACKUPS[@]}"}; do
        [[ -z "$newest" ]] && newest="$d"
        if [[ -z "$newest_full" && "$(basename "$d")" == ipa-full-* ]]; then newest_full="$d"; fi
    done
    if [[ -z "$newest" ]]; then
        aud_fail "No FreeIPA backups found in ${BACKUP_BASE_DIR}." "[Backup] Run a full backup now and install the schedule (menu 2 -> 1 and 2 -> 8)."
    else
        age=$(( (now - $(stat -c %Y "$newest")) / 86400 ))
        if [[ "$age" -le "$BACKUP_MAX_AGE_DAYS" ]]; then
            aud_pass "Newest backup is ${age} day(s) old: $(basename "$newest")."
        else
            aud_warn "Newest backup is ${age} days old." "[Backup] Take a fresh backup and verify the cron schedule (menu 2 -> 8)."
        fi
        if [[ -z "$newest_full" ]]; then
            aud_warn "No FULL backup exists (data-only backups cannot rebuild a server)." "[Backup] Run: ipa-backup (full) during a maintenance window."
        else
            age=$(( (now - $(stat -c %Y "$newest_full")) / 86400 ))
            if [[ "$age" -le "$FULL_BACKUP_MAX_AGE_DAYS" ]]; then
                aud_pass "Newest FULL backup is ${age} day(s) old."
            else
                aud_warn "Newest FULL backup is ${age} days old." "[Backup] Schedule a weekly/monthly full backup (menu 2 -> 8)."
            fi
        fi
        if [[ "$(df -P "$BACKUP_BASE_DIR" | awk 'NR==2 {print $1}')" == "$(df -P /var/lib/dirsrv | awk 'NR==2 {print $1}')" ]]; then
            aud_advise "Backups are stored on the same filesystem as the directory data." \
                "[Backup] Copy backups off-host regularly (menu 2 -> 6 exports tar.gz + SHA256 + optional GPG)."
        fi
    fi

    if [[ -f "$CRON_FILE" ]] || grep -rqsE 'ipa-backup|--backup' /etc/cron.d /etc/crontab /var/spool/cron 2>/dev/null; then
        aud_pass "Automated backup schedule detected."
    else
        aud_warn "No automated backup schedule found." "[Backup] Install schedule: menu 2 -> 8 (or: ${SCRIPT_PATH} --backup data-online --purge --yes via cron)."
    fi

    if check_kerberos_ticket; then
        local cfg masters cas renew
        cfg="$(ipa config-show 2>/dev/null)"
        masters="$(awk -F': ' '/IPA masters:/ {print $2}' <<< "$cfg")"
        cas="$(awk -F': ' '/IPA CA servers:/ {print $2}' <<< "$cfg")"
        renew="$(awk -F': ' '/IPA CA renewal master:/ {print $2}' <<< "$cfg")"
        local mcount=0 ccount=0
        [[ -n "$masters" ]] && mcount=$(( $(tr -cd ',' <<< "$masters" | wc -c) + 1 ))
        [[ -n "$cas" ]] && ccount=$(( $(tr -cd ',' <<< "$cas" | wc -c) + 1 ))
        if [[ "$mcount" -ge 2 ]]; then
            aud_pass "IPA servers in topology: ${mcount}."
        elif [[ "$mcount" -eq 1 ]]; then
            aud_warn "Only one IPA server in topology (single point of failure)." "[HA] Deploy at least 2 (ideally 3+) servers: ipa-replica-install --setup-ca"
        fi
        if [[ "$HAS_CA" -eq 1 || "$ccount" -gt 0 ]]; then
            if [[ "$ccount" -ge 2 ]]; then
                aud_pass "CA servers: ${ccount}."
            else
                aud_warn "Only ${ccount} CA server(s); losing it means losing the CA." "[HA/CA] Install CA on a replica: ipa-ca-install (on an existing replica)."
            fi
            if [[ -n "$renew" ]]; then
                aud_pass "CA renewal master: ${renew}."
            else
                aud_fail "No CA renewal master configured." "[CA] Set one: ipa config-mod --ca-renewal-master-server=<ca-server-fqdn>"
            fi
        fi
    else
        print_info "Topology/role checks skipped (no Kerberos ticket)."
    fi
}

audit_core() {
    A_PASS=0; A_WARN=0; A_FAIL=0; RECS=()
    printf '%sFreeIPA Best Practice Audit - %s - %s (EL%s, IPA %s)%s\n' \
        "$BOLD" "$(date '+%F %T')" "$FQDN" "$OS_MAJOR" "$IPA_VERSION" "$NC"
    require_ipa || return 2
    check_kerberos_ticket || print_info "Tip: run 'kinit admin' first to enable password-policy and topology checks."

    audit_platform
    audit_network
    audit_dirsrv
    audit_security
    audit_dr

    print_section "Summary"
    local total=$((A_PASS + A_WARN + A_FAIL)) score=0
    [[ "$total" -gt 0 ]] && score=$(( A_PASS * 100 / total ))
    printf ' %sPASS: %d%s | %sWARN: %d%s | %sFAIL: %d%s | Score: %d%%\n\n' \
        "$GREEN" "$A_PASS" "$NC" "$YELLOW" "$A_WARN" "$NC" "$RED" "$A_FAIL" "$NC" "$score"

    if [[ "${#RECS[@]}" -eq 0 ]]; then
        printf '%sNo recommendations. Environment follows all checked best practices.%s\n' "$GREEN" "$NC"
    else
        printf '%sRecommended actions (copy/paste ready):%s\n' "$BOLD" "$NC"
        echo "------------------------------------------------------------------------------"
        local i=1 rec
        for rec in "${RECS[@]}"; do
            printf '%s%d.%s %s\n\n' "$BOLD" "$i" "$NC" "$rec"
            i=$((i + 1))
        done
    fi

    if [[ "$A_FAIL" -gt 0 ]]; then return 2; fi
    if [[ "$A_WARN" -gt 0 ]]; then return 1; fi
    return 0
}

run_audit_with_report() {
    local report="${REPORT_FILE:-${REPORT_DIR}/audit-$(hostname -s)-$(date +%Y%m%d-%H%M%S).txt}"
    mkdir -p "$(dirname "$report")" 2>/dev/null
    ensure_tmp
    audit_core 2>&1 | tee "${TMP_DIR}/audit.out"
    local rc=${PIPESTATUS[0]}
    if strip_ansi < "${TMP_DIR}/audit.out" > "$report" 2>/dev/null; then
        echo ""
        print_info "Report saved: ${report}"
        log_msg "INFO" "Audit completed rc=${rc}, report ${report}"
    fi
    return "$rc"
}

# ==============================================================================
# MODULE 5: Service & Maintenance Tools
# ==============================================================================
show_recent_errors() {
    print_section "Errors in the Last 24 Hours"
    local since units=()
    since="$(date -d '24 hours ago' '+%F %T')"
    units=(-u "dirsrv@${DS_INSTANCE}" -u krb5kdc -u kadmin -u httpd -u ipa-custodia -u sssd -u certmonger)
    [[ "$HAS_CA"  -eq 1 ]] && units+=(-u "pki-tomcatd@pki-tomcat")
    [[ "$HAS_DNS" -eq 1 ]] && units+=(-u "$DNS_UNIT")
    journalctl --no-pager -p err --since "$since" "${units[@]}" 2>/dev/null | tail -n 40 | indent
    local errlog="/var/log/dirsrv/slapd-${DS_INSTANCE}/errors"
    if [[ -r "$errlog" ]]; then
        echo ""
        print_info "Last error-level lines in ${errlog}:"
        grep -E 'ERR|CRIT|EMERG|ALERT' "$errlog" 2>/dev/null | tail -n 15 | indent
    fi
}

restart_component() {
    local -a units=("dirsrv@${DS_INSTANCE}" krb5kdc kadmin httpd ipa-custodia sssd certmonger)
    [[ "$HAS_CA"  -eq 1 ]] && units+=("pki-tomcatd@pki-tomcat")
    [[ "$HAS_DNS" -eq 1 ]] && units+=("$DNS_UNIT" ipa-dnskeysyncd)
    local i=1 u n=""
    for u in "${units[@]}"; do
        printf '  %2d) %-28s [%s]\n' "$i" "$u" "$(systemctl is-active "$u" 2>/dev/null)"
        i=$((i + 1))
    done
    read -r -p "Component to restart [1-${#units[@]}, 0=cancel]: " n || return
    is_int "$n" && [[ "$n" -ge 1 && "$n" -le "${#units[@]}" ]] || return
    u="${units[$((n - 1))]}"
    confirm "Restart ${u}?" || return
    if systemctl restart "$u"; then print_ok "${u} restarted."; else print_fail "Failed to restart ${u}."; fi
    log_msg "INFO" "Restarted ${u}"
}

force_cert_renewal() {
    print_section "Force Certificate Renewal (getcert resubmit)"
    local days id st name exp
    printf '   %-6s %-16s %-22s %s\n' "DAYS" "REQUEST_ID" "STATUS" "CERTIFICATE"
    while IFS='|' read -r days id st name exp; do
        printf '   %-6s %-16s %-22s %s\n' "$days" "$id" "$st" "$name"
    done < <(cert_report)
    local rid=""
    read -r -p "Request ID to renew (empty = cancel): " rid || return
    [[ -z "$rid" ]] && return
    confirm "Resubmit certificate request ${rid}?" || return
    if getcert resubmit -i "$rid"; then
        print_ok "Resubmitted. Track with: getcert list -i ${rid}"
        log_msg "INFO" "getcert resubmit -i ${rid}"
    else
        print_fail "Resubmit failed."
    fi
}

maintenance_menu() {
    local c=""
    while true; do
        print_banner
        print_section "Service & Maintenance Tools"
        echo "  1) Restart all IPA services (ipactl restart)"
        echo "  2) Restart a single component"
        echo "  3) Flush SSSD cache (stop sssd, clear cache, start sssd)"
        echo "  4) Show errors from the last 24 hours"
        echo "  5) Force certificate renewal (getcert resubmit)"
        echo "  0) Return to main menu"
        echo ""
        read -r -p "Select an option [0-5]: " c || return
        case "$c" in
            1) if confirm "Restart ALL IPA services (short outage)?"; then
                   ipactl restart; log_msg "INFO" "ipactl restart rc=$?"
               fi; pause_prompt ;;
            2) restart_component; pause_prompt ;;
            3) if confirm "Flush SSSD cache?"; then
                   systemctl stop sssd; rm -f /var/lib/sss/db/* /var/lib/sss/mc/*
                   systemctl start sssd && print_ok "SSSD cache flushed."
                   log_msg "INFO" "SSSD cache flushed"
               fi; pause_prompt ;;
            4) show_recent_errors; pause_prompt ;;
            5) force_cert_renewal; pause_prompt ;;
            0) return ;;
            *) print_warn "Invalid selection."; sleep 1 ;;
        esac
    done
}

# ==============================================================================
# MODULE 6: Version Reference
# ==============================================================================
show_version_guide() {
    print_banner
    print_section "FreeIPA Cross-OS Reference (OS7 / OS8 / OS9)"
    cat << 'EOF'
  OS7 (RHEL/CentOS 7) - FreeIPA 4.6.x            [END OF MAINTENANCE 2024-06-30]
    - yum, python2, ntpd or chronyd, legacy 389-ds 1.3 (ldapmodify for tuning)
    - Do NOT join EL9 replicas directly to EL7 (SHA-1 / crypto policy issues).
    - Path: EL7 -> add EL8 replica -> move CA renewal & CRL master -> retire EL7 -> EL9.

  OS8 (RHEL/Rocky/Alma 8) - FreeIPA 4.9.x
    - dnf, module 'idm:DL1' (dnf module enable idm:DL1), chronyd only
    - 389-ds 1.4: dsconf / dsctl tooling, ipa-healthcheck, ipa-cert-fix

  OS9 (RHEL/Rocky/Alma 9) - FreeIPA 4.10+ / 4.11+ / 4.12+
    - dnf, standard AppStream packages (no module), OpenSSL 3
    - SHA-1 disabled in DEFAULT crypto policy (DEFAULT:SHA1 only during migration)
    - SID generation / PAC checks enforced (run 'ipa config-mod --enable-sid
      --add-sids' on deployments upgraded from older versions)

  CLI / cron usage of this script:
    freeipa_manager.sh --status
    freeipa_manager.sh --audit [--report /path/report.txt]   (exit 0/1/2 = ok/warn/fail)
    freeipa_manager.sh --backup data-online --purge --yes
EOF
    pause_prompt
}

# ==============================================================================
# CLI & Main Menu
# ==============================================================================
usage() {
    cat << EOF
${SCRIPT_NAME} v${SCRIPT_VERSION} - FreeIPA manager & best practice auditor (EL7/EL8/EL9)

Usage:
  ${SCRIPT_NAME}                          Interactive menu
  ${SCRIPT_NAME} [options]                Non-interactive (cron / monitoring)

Options:
  -s, --status              Show server status (exit 0 = healthy, 1 = issues)
  -a, --audit               Run best practice audit (exit 0 = pass, 1 = warn, 2 = fail)
  -r, --report FILE         Audit report path (default: ${REPORT_DIR}/audit-<host>-<ts>.txt)
  -b, --backup MODE         Backup: full | full-logs | data-online | data-offline
  -p, --purge               Purge backups older than RETENTION_DAYS (${RETENTION_DAYS})
  -y, --yes                 Assume yes (required for offline backups in CLI mode)
      --no-color            Disable colors
  -V, --version             Show version
  -h, --help                Show this help

Config file: ${CONF_FILE} (bash syntax, e.g. RETENTION_DAYS=30)
EOF
}

parse_args() {
    while [[ $# -gt 0 ]]; do
        case "$1" in
            -s|--status) ACTIONS+=("status") ;;
            -a|--audit)  ACTIONS+=("audit") ;;
            -r|--report) [[ $# -ge 2 ]] || { echo "Missing value for $1" >&2; exit 2; }; REPORT_FILE="$2"; shift ;;
            -b|--backup) [[ $# -ge 2 ]] || { echo "Missing value for $1" >&2; exit 2; }; BACKUP_MODE="$2"; ACTIONS+=("backup"); shift ;;
            -p|--purge)  ACTIONS+=("purge") ;;
            -y|--yes)    ASSUME_YES=1 ;;
            --no-color)  USE_COLOR=0 ;;
            -V|--version) echo "${SCRIPT_NAME} ${SCRIPT_VERSION}"; exit 0 ;;
            -h|--help)   usage; exit 0 ;;
            *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
        esac
        shift
    done
    [[ "${#ACTIONS[@]}" -gt 0 ]] && NONINTERACTIVE=1
    return 0
}

run_cli() {
    local rc=0 r=0 a
    for a in "${ACTIONS[@]}"; do
        case "$a" in
            status) status_core; r=$? ;;
            audit)  run_audit_with_report; r=$? ;;
            backup) do_backup "$BACKUP_MODE"; r=$? ;;
            purge)  purge_old_backups; r=$? ;;
        esac
        [[ "$r" -gt "$rc" ]] && rc=$r
    done
    return "$rc"
}

main_menu() {
    local c=""
    while true; do
        print_banner
        if check_kerberos_ticket; then
            printf ' Kerberos : %sACTIVE (%s)%s\n' "$GREEN" "$(krb_principal)" "$NC"
        else
            printf ' Kerberos : %sINACTIVE%s (option 6 enables topology/policy checks)\n' "$YELLOW" "$NC"
        fi
        if [[ "$LDAP_OK" -eq 1 ]]; then
            printf ' LDAPI    : %sAVAILABLE%s (live 389-ds checks)\n' "$GREEN" "$NC"
        else
            printf ' LDAPI    : %sUNAVAILABLE%s (offline dse.ldif fallback)\n' "$YELLOW" "$NC"
        fi
        printf '%s------------------------------------------------------------------------------%s\n' "$CYAN" "$NC"
        echo "  1) Server status dashboard"
        echo "  2) Backup management"
        echo "  3) Restore management"
        echo "  4) Best practice audit & optimization advisor (saves report)"
        echo "  5) Service & maintenance tools"
        echo "  6) Acquire / refresh Kerberos ticket (kinit)"
        echo "  7) OS7 / OS8 / OS9 compatibility & migration reference"
        echo "  0) Exit"
        printf '%s------------------------------------------------------------------------------%s\n' "$CYAN" "$NC"
        read -r -p "Enter your choice [0-7]: " c || exit 0
        case "$c" in
            1) print_banner; status_core; pause_prompt ;;
            2) backup_menu ;;
            3) restore_menu ;;
            4) print_banner; run_audit_with_report; pause_prompt ;;
            5) maintenance_menu ;;
            6) ensure_kerberos_ticket; pause_prompt ;;
            7) show_version_guide ;;
            0) echo "Goodbye."; exit 0 ;;
            *) print_warn "Invalid option."; sleep 1 ;;
        esac
    done
}

main() {
    parse_args "$@"
    check_root
    load_config
    setup_colors
    detect_environment
    if [[ "${#ACTIONS[@]}" -gt 0 ]]; then
        run_cli
        exit $?
    fi
    main_menu
}

main "$@"

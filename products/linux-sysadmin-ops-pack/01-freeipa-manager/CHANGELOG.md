# Changelog

## 2.0.0 - Review & enhancement release

### Bug fixes (from v1.0.0 review)
| # | Issue in v1.0.0 | Impact | Fix |
|---|-----------------|--------|-----|
| 1 | `systemctl show --value` | Not supported by systemd 219 on **EL7** -> FD check silently skipped | `systemctl show -p MainPID ... \| cut -d= -f2` |
| 2 | Backup header parsed `ipa-version` | Real key is `ipa_version` -> version always `N/A` | Generic INI parser, correct keys |
| 3 | Indented LDIF in remediation heredocs | Leading space = LDIF continuation line -> pasted commands **broke** | Single-line `printf ... \| ldapmodify` / `dsconf` commands |
| 4 | `ipa topologysegment-find` without suffix, gated to EL8+ | Fails (suffix required); EL7 (domain level 1) also supports it | Query `domain` and `ca` suffixes on all versions |
| 5 | Full restore allowed from DATA backup | `ipa-restore` fails mid-way | Pre-flight type/host/version validation |
| 6 | Commands built as unquoted strings (`$cmd`) | Word-splitting on paths with spaces | Bash arrays (`"${cmd[@]}"`) |
| 7 | `dse.ldif` grep not DN-scoped | Could read an attribute from the wrong entry | DN-scoped awk parser + live LDAPI query first |
| 8 | `echo -e` on recommendations | Escapes inside commands were interpreted | `printf '%s'` output everywhere |
| 9 | Empty array expansion with `set -u` | Crash on bash 4.2 (**EL7**) | Guarded expansions |
| 10 | Replica count via `ipa-replica-manage list \| wc -l` | Inaccurate | `ipa config-show` (masters / CA servers / renewal master) |

### New features
- **CLI / cron mode**: `--status`, `--audit [--report FILE]`, `--backup MODE`, `--purge`, `--yes`, `--no-color`; Nagios-style exit codes (0/1/2).
- **Live 389-ds checks via LDAPI** (root autobind, no Directory Manager password): replication agreement status, replication conflict entries, live `cn=config` values.
- **Backup**: `--logs` full backup, disk-space estimate based on DB size, retention purge (always keeps newest full), cron schedule installer, GPG-encrypted export, lock file to prevent concurrent backup/restore.
- **Restore**: import external `.tar.gz` / `.gpg` archive with SHA256 + path-traversal validation, automatic safety backup before restore, SSSD cache flush and replica re-initialization guidance afterwards.
- **Audit** (new checks): EL7 end-of-maintenance, chrony offset/sync state, FQDN forward/reverse DNS, IPA SRV records, firewalld services, replication health & conflicts, `nsslapd-minssf`, password min length, FULL backup age, same-disk backup warning, backup schedule, CA server count, CA renewal master. Score % and plain-text report saved to `/var/log/freeipa_manager/`.
- **Maintenance menu**: restart all / single component, flush SSSD cache, last-24h error viewer, forced certificate renewal.
- **Config file** `/etc/freeipa_manager.conf` (only loaded when root-owned and not group/world writable).

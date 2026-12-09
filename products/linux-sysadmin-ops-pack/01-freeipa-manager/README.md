# FreeIPA Quick Manager & Best Practice Auditor

Menu-driven (and cron-friendly) Bash tool to monitor, back up, restore, maintain and audit FreeIPA servers on **RHEL / CentOS / Rocky / AlmaLinux / Oracle Linux 7, 8 and 9**. All output is plain English/ASCII to avoid encoding problems.

| OS  | FreeIPA | Notes |
|-----|---------|-------|
| EL7 | 4.6.x   | yum, ntpd/chronyd, `ldapmodify` remediation, end-of-maintenance warning |
| EL8 | 4.9.x   | dnf, `dsconf`, `ipa-healthcheck`, `ipa-cert-fix` |
| EL9 | 4.10+   | dnf, `dsconf`, crypto-policy checks, SID/PAC notes |

## Menu
1. **Status dashboard** - ipactl, time sync, sssd/certmonger, ports, certificates (soonest expiry first), live replication agreements, topology/roles, ipa-healthcheck
2. **Backup** - full / full+logs / online data / offline data, list, export (tar.gz + SHA256 + optional GPG), retention purge, cron schedule installer
3. **Restore** - local or imported archive, pre-flight validation, safety backup, SSSD flush, replica re-init guidance
4. **Best practice audit** - platform, network/DNS/firewall, 389-ds tuning & replication, security/certs/crypto, backup/DR/HA; score + copy/paste fixes; report saved to `/var/log/freeipa_manager/`
5. **Maintenance** - restart all/one component, flush SSSD cache, last-24h errors, force cert renewal
6. **Kerberos ticket** (`kinit`) - enables topology and password-policy checks
7. **OS7/8/9 reference**

## Usage
```bash
sed -i 's/\r$//' freeipa_manager.sh      # only if copied from Windows
chmod +x freeipa_manager.sh
sudo ./freeipa_manager.sh                # interactive

# CLI / cron / monitoring
sudo ./freeipa_manager.sh --status                       # exit 0 healthy / 1 issues
sudo ./freeipa_manager.sh --audit --report /tmp/a.txt    # exit 0 pass / 1 warn / 2 fail
sudo ./freeipa_manager.sh --backup data-online --purge --yes
```

## Optional config `/etc/freeipa_manager.conf`
Must be owned by root and not group/world writable.
```bash
BACKUP_BASE_DIR=/var/lib/ipa/backup
EXPORT_DIR=/root/ipa-backup-export
RETENTION_DAYS=14
CERT_WARN_DAYS=30
KRB_PRINCIPAL=admin
```

See [CHANGELOG.md](CHANGELOG.md) for the v2.0.0 review findings.

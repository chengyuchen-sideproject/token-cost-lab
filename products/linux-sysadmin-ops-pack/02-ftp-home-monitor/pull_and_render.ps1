<#
.SYNOPSIS
    On-Premises Pull Script (Windows PowerShell)
    Periodically pulls the SQLite database from the AWS FTP server over SSH/SCP
    and renders the MRTG HTML dashboard locally on your Windows machine.

.EXAMPLE
    .\pull_and_render.ps1 -AwsHost "ec2-user@54.238.xx.xx" -SshKey "C:\keys\aws-ftp.pem" -OpenBrowser
#>
param(
    [string]$AwsHost = "ec2-user@YOUR_AWS_EC2_IP",
    [string]$SshKey = "",
    [int]$SshPort = 22,
    [string]$RemoteDbPath = "/var/lib/ftp-home-monitor/ftp_growth.db",
    [string]$LocalDataDir = "$PSScriptRoot\onprem_data",
    [string]$LocalHtmlDir = "$PSScriptRoot\onprem_dashboard",
    [switch]$OpenBrowser
)

$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $LocalDataDir | Out-Null
New-Item -ItemType Directory -Force -Path $LocalHtmlDir | Out-Null

$LocalDbPath = Join-Path $LocalDataDir "ftp_growth.db"
$RemoteTmpSnap = "/tmp/ftp_growth_snap.db"

$SshArgs = @("-p", "$SshPort", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new")
$ScpArgs = @("-P", "$SshPort", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new")
if ($SshKey -ne "") {
    $SshArgs += @("-i", $SshKey)
    $ScpArgs += @("-i", $SshKey)
}

Write-Host ">>> [1/3] Creating safe consistent SQLite snapshot on AWS ($AwsHost)..." -ForegroundColor Cyan
# Use sqlite3 .backup or safe copy on remote host so WAL transactions are cleanly merged
$RemoteCmd = "if command -v sqlite3 >/dev/null 2>&1; then sqlite3 '$RemoteDbPath' '.backup $RemoteTmpSnap'; else cp -f '$RemoteDbPath' '$RemoteTmpSnap'; fi"
& ssh @SshArgs $AwsHost $RemoteCmd
if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to connect to AWS host $AwsHost via SSH."
}

Write-Host ">>> [2/3] Pulling database snapshot to On-Prem ($LocalDbPath)..." -ForegroundColor Cyan
& scp @ScpArgs "${AwsHost}:${RemoteTmpSnap}" $LocalDbPath
& ssh @SshArgs $AwsHost "rm -f $RemoteTmpSnap"

Write-Host ">>> [3/3] Rendering MRTG HTML dashboard locally..." -ForegroundColor Cyan
& python "$PSScriptRoot\ftp_home_monitor.py" --render-only --db $LocalDbPath --html-dir $LocalHtmlDir

$IndexHtml = Join-Path $LocalHtmlDir "index.html"
Write-Host "`n[OK] On-Prem Dashboard Ready: $IndexHtml" -ForegroundColor Green

if ($OpenBrowser) {
    Start-Process $IndexHtml
}

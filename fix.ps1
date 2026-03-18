# WinSec-Agent Fix Script v2.1
# All enable/disable actions for every security feature

param(
    [switch]$EnableFirewall,
    [switch]$DisableFirewall,
    [switch]$EnableDefender,
    [switch]$DisableDefender,
    [switch]$EnableSMBv1,
    [switch]$DisableSMBv1,
    [switch]$EnableRDP,
    [switch]$DisableRDP,
    [switch]$SecureRDP,
    [switch]$EnableGuest,
    [switch]$DisableGuest,
    [switch]$EnableUAC,
    [switch]$DisableUAC,
    [switch]$RestrictUSB,
    [switch]$UnrestrictUSB,
    [switch]$EnableBitLocker,
    [switch]$DisableBitLocker,
    [switch]$InstallUpdates,
    [switch]$ApplyAll,
    [switch]$TestMode
)

Write-Host "===============================================" -ForegroundColor Cyan
Write-Host "   WinSec-Agent Fix Tool v2.1" -ForegroundColor Cyan
Write-Host "===============================================" -ForegroundColor Cyan

if (!([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Host "ERROR: Administrator privileges required!" -ForegroundColor Red
    exit 1
}

if ($TestMode) { Write-Host "TEST MODE - no changes will be made" -ForegroundColor Yellow }

$applied = @()
$failed  = @()

function Do-Fix {
    param($Name, [scriptblock]$Action, $SuccessMsg)
    if ($TestMode) { Write-Host "  [TEST] Would apply: $Name" -ForegroundColor Yellow; return }
    try {
        & $Action
        $script:applied += "$Name - $SuccessMsg"
        Write-Host "  OK  $Name" -ForegroundColor Green
    } catch {
        $script:failed += "$Name - $($_.Exception.Message)"
        Write-Host "  FAIL $Name - $($_.Exception.Message)" -ForegroundColor Red
    }
}

# ── FIREWALL ──────────────────────────────────────────────────────────────
if ($EnableFirewall -or $ApplyAll) {
    Write-Host "[Firewall] Enabling..." -ForegroundColor Cyan
    Do-Fix "Firewall Enable" {
        Set-NetFirewallProfile -Profile Domain,Public,Private -Enabled True
    } "Enabled on all profiles"
}

if ($DisableFirewall) {
    Write-Host "[Firewall] Disabling (NOT RECOMMENDED)..." -ForegroundColor Yellow
    Do-Fix "Firewall Disable" {
        Set-NetFirewallProfile -Profile Domain,Public,Private -Enabled False
    } "Disabled"
}

# ── DEFENDER ──────────────────────────────────────────────────────────────
if ($EnableDefender -or $ApplyAll) {
    Write-Host "[Defender] Enabling..." -ForegroundColor Cyan
    Do-Fix "Defender Enable" {
        Set-MpPreference -DisableRealtimeMonitoring $false
        Set-MpPreference -DisableBehaviorMonitoring $false
        Set-MpPreference -DisableIOAVProtection $false
        Set-MpPreference -DisableScriptScanning $false
        Start-Service -Name WinDefend -ErrorAction SilentlyContinue
    } "Real-time protection enabled"
}

if ($DisableDefender) {
    Write-Host "[Defender] Disabling (DANGEROUS)..." -ForegroundColor Red
    Do-Fix "Defender Disable" {
        Set-MpPreference -DisableRealtimeMonitoring $true
    } "Disabled - system is now unprotected"
}

# ── SMBv1 ─────────────────────────────────────────────────────────────────
if ($DisableSMBv1 -or $ApplyAll) {
    Write-Host "[SMBv1] Disabling..." -ForegroundColor Cyan
    Do-Fix "SMBv1 Disable" {
        Disable-WindowsOptionalFeature -Online -FeatureName SMB1Protocol -NoRestart -ErrorAction SilentlyContinue
        Set-SmbServerConfiguration -EnableSMB1Protocol $false -Force -ErrorAction SilentlyContinue
    } "Disabled (reboot may be required)"
}

if ($EnableSMBv1) {
    Write-Host "[SMBv1] Enabling (DANGEROUS)..." -ForegroundColor Red
    Do-Fix "SMBv1 Enable" {
        Enable-WindowsOptionalFeature -Online -FeatureName SMB1Protocol -NoRestart -ErrorAction SilentlyContinue
        Set-SmbServerConfiguration -EnableSMB1Protocol $true -Force -ErrorAction SilentlyContinue
    } "Enabled - WARNING: security risk"
}

# ── RDP ───────────────────────────────────────────────────────────────────
if ($EnableRDP) {
    Write-Host "[RDP] Enabling..." -ForegroundColor Cyan
    Do-Fix "RDP Enable" {
        Set-ItemProperty -Path 'HKLM:\System\CurrentControlSet\Control\Terminal Server' -Name fDenyTSConnections -Value 0
        Enable-NetFirewallRule -DisplayGroup "Remote Desktop" -ErrorAction SilentlyContinue
    } "Remote Desktop enabled"
}

if ($DisableRDP -or $ApplyAll) {
    Write-Host "[RDP] Disabling..." -ForegroundColor Cyan
    Do-Fix "RDP Disable" {
        Set-ItemProperty -Path 'HKLM:\System\CurrentControlSet\Control\Terminal Server' -Name fDenyTSConnections -Value 1
        Disable-NetFirewallRule -DisplayGroup "Remote Desktop" -ErrorAction SilentlyContinue
    } "Remote Desktop disabled"
}

if ($SecureRDP -or $ApplyAll) {
    Write-Host "[RDP] Applying security settings..." -ForegroundColor Cyan
    Do-Fix "RDP Secure" {
        Set-ItemProperty -Path 'HKLM:\System\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp' -Name UserAuthentication -Value 1
        Set-ItemProperty -Path 'HKLM:\System\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp' -Name MinEncryptionLevel -Value 3
    } "NLA enabled, high encryption set"
}

# ── GUEST ACCOUNT ─────────────────────────────────────────────────────────
if ($DisableGuest -or $ApplyAll) {
    Write-Host "[Guest] Disabling..." -ForegroundColor Cyan
    Do-Fix "Guest Disable" {
        Disable-LocalUser -Name "Guest" -ErrorAction SilentlyContinue
    } "Guest account disabled"
}

if ($EnableGuest) {
    Write-Host "[Guest] Enabling (NOT RECOMMENDED)..." -ForegroundColor Yellow
    Do-Fix "Guest Enable" {
        Enable-LocalUser -Name "Guest" -ErrorAction SilentlyContinue
    } "Guest account enabled"
}

# ── UAC ───────────────────────────────────────────────────────────────────
if ($EnableUAC -or $ApplyAll) {
    Write-Host "[UAC] Enabling..." -ForegroundColor Cyan
    Do-Fix "UAC Enable" {
        Set-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System" -Name EnableLUA -Value 1
        Set-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System" -Name ConsentPromptBehaviorAdmin -Value 5
    } "UAC enabled at maximum security"
}

if ($DisableUAC) {
    Write-Host "[UAC] Disabling (NOT RECOMMENDED)..." -ForegroundColor Yellow
    Do-Fix "UAC Disable" {
        Set-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System" -Name EnableLUA -Value 0
    } "UAC disabled"
}

# ── USB ───────────────────────────────────────────────────────────────────
if ($RestrictUSB) {
    Write-Host "[USB] Restricting storage..." -ForegroundColor Cyan
    Do-Fix "USB Restrict" {
        Set-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Services\USBSTOR" -Name Start -Value 4
    } "USB storage restricted"
}

if ($UnrestrictUSB) {
    Write-Host "[USB] Unrestricting storage..." -ForegroundColor Cyan
    Do-Fix "USB Unrestrict" {
        Set-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Services\USBSTOR" -Name Start -Value 3
    } "USB storage unrestricted"
}

# ── BITLOCKER ─────────────────────────────────────────────────────────────
if ($EnableBitLocker) {
    Write-Host "[BitLocker] Enabling..." -ForegroundColor Cyan
    Do-Fix "BitLocker Enable" {
        $vol = Get-BitLockerVolume -MountPoint $env:SystemDrive -ErrorAction SilentlyContinue
        if ($vol -and $vol.ProtectionStatus -ne "On") {
            Enable-BitLocker -MountPoint $env:SystemDrive -EncryptionMethod Aes256 -UsedSpaceOnly -TpmProtector -ErrorAction Stop
        }
    } "BitLocker enabled on system drive"
}

if ($DisableBitLocker) {
    Write-Host "[BitLocker] Disabling..." -ForegroundColor Yellow
    Do-Fix "BitLocker Disable" {
        Disable-BitLocker -MountPoint $env:SystemDrive -ErrorAction Stop
    } "BitLocker disabled"
}

# ── UPDATES ───────────────────────────────────────────────────────────────
if ($InstallUpdates -or $ApplyAll) {
    Write-Host "[Updates] Triggering Windows Update..." -ForegroundColor Cyan
    Do-Fix "Windows Update" {
        $svc = Get-Service -Name wuauserv -ErrorAction SilentlyContinue
        if ($svc -and $svc.Status -ne "Running") { Start-Service wuauserv }
        (New-Object -ComObject Microsoft.Update.AutoUpdate).DetectNow()
    } "Update check triggered"
}

# ── SUMMARY ───────────────────────────────────────────────────────────────
Write-Host ""
Write-Host "===============================================" -ForegroundColor Cyan
Write-Host "  Applied: $($applied.Count)   Failed: $($failed.Count)" -ForegroundColor $(if($failed.Count -gt 0){"Yellow"}else{"Green"})
foreach ($a in $applied) { Write-Host "  + $a" -ForegroundColor Green }
foreach ($f in $failed)  { Write-Host "  x $f" -ForegroundColor Red }
Write-Host "===============================================" -ForegroundColor Cyan
exit $(if($failed.Count -gt 0){1}else{0})

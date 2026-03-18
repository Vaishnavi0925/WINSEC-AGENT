# WinSec-Agent Security Scanner v2.1 - FIXED
# Writes results to: <script folder>\scan_results.json

param(
    [string]$OutputPath = "scan_results.json"
)

Write-Host "===============================================" -ForegroundColor Cyan
Write-Host "   WinSec-Agent Scanner v2.1" -ForegroundColor Cyan
Write-Host "===============================================" -ForegroundColor Cyan
Write-Host ""

$results = @{
    timestamp  = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    hostname   = $env:COMPUTERNAME
    os_version = (Get-WmiObject -Class Win32_OperatingSystem).Caption
    scan_type  = "enhanced"
    checks     = @{}
}

function Add-Check {
    param($Key, $Status, $Details, $Risk, $Recommendation)
    $results.checks[$Key] = @{
        status         = $Status
        details        = $Details
        risk           = $Risk
        recommendation = $Recommendation
        timestamp      = Get-Date -Format "HH:mm:ss"
    }
}

# 1. FIREWALL
Write-Host "[1/15] Firewall..." -ForegroundColor Cyan
try {
    $fp = Get-NetFirewallProfile
    $de = ($fp | Where-Object {$_.Name -eq "Domain"}).Enabled
    $pr = ($fp | Where-Object {$_.Name -eq "Private"}).Enabled
    $pu = ($fp | Where-Object {$_.Name -eq "Public"}).Enabled
    $all = $de -and $pr -and $pu
    Add-Check "firewall" `
        $(if($all){"enabled"}else{"disabled"}) `
        @{domain=$de; private=$pr; public=$pu} `
        $(if($all){"low"}else{"critical"}) `
        $(if($all){"Firewall is enabled on all profiles"}else{"Enable Windows Firewall on all profiles immediately"})
} catch {
    Add-Check "firewall" "error" $_.Exception.Message "unknown" "Check firewall service"
}

# 2. DEFENDER
Write-Host "[2/15] Defender..." -ForegroundColor Cyan
try {
    $d = Get-MpComputerStatus
    $on = $d.RealTimeProtectionEnabled -and $d.AntivirusEnabled
    Add-Check "defender" `
        $(if($on){"enabled"}else{"disabled"}) `
        @{realtime=$d.RealTimeProtectionEnabled; av=$d.AntivirusEnabled; sigAge=$d.AntivirusSignatureAge} `
        $(if($on){"low"}else{"critical"}) `
        $(if($on){"Windows Defender real-time protection is active"}else{"Enable Windows Defender immediately - system is unprotected"})
} catch {
    Add-Check "defender" "error" $_.Exception.Message "unknown" "Check Windows Defender service"
}

# 3. SMBv1
Write-Host "[3/15] SMBv1..." -ForegroundColor Cyan
try {
    $s = Get-WindowsOptionalFeature -Online -FeatureName SMB1Protocol -ErrorAction SilentlyContinue
    $en = $s.State -eq "Enabled"
    Add-Check "smbv1" `
        $(if($en){"enabled"}else{"disabled"}) `
        @{enabled=$en; state=$s.State} `
        $(if($en){"critical"}else{"low"}) `
        $(if($en){"Disable SMBv1 immediately - vulnerable to WannaCry ransomware"}else{"SMBv1 is disabled - good"})
} catch {
    Add-Check "smbv1" "error" $_.Exception.Message "unknown" "Check SMB configuration"
}

# 4. RDP
Write-Host "[4/15] RDP..." -ForegroundColor Cyan
try {
    $rdpOn  = (Get-ItemProperty 'HKLM:\System\CurrentControlSet\Control\Terminal Server' -Name fDenyTSConnections).fDenyTSConnections -eq 0
    $nla    = (Get-ItemProperty 'HKLM:\System\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp' -Name UserAuthentication).UserAuthentication -eq 1
    $port   = (Get-ItemProperty 'HKLM:\System\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp' -Name PortNumber).PortNumber
    $enc    = (Get-ItemProperty 'HKLM:\System\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp' -Name MinEncryptionLevel).MinEncryptionLevel
    Add-Check "rdp" `
        $(if($rdpOn){"enabled"}else{"disabled"}) `
        @{enabled=$rdpOn; nla=$nla; port=$port; encryption=$enc} `
        $(if($rdpOn -and !$nla){"high"}elseif($rdpOn){"medium"}else{"low"}) `
        $(if($rdpOn -and !$nla){"RDP is on but NLA is disabled - enable Network Level Authentication"}elseif($rdpOn){"RDP is enabled - ensure NLA and strong passwords are used"}else{"RDP is disabled - good if not needed"})
} catch {
    Add-Check "rdp" "error" $_.Exception.Message "unknown" "Check Terminal Services"
}

# 5. USERS
Write-Host "[5/15] Users..." -ForegroundColor Cyan
try {
    $users   = Get-LocalUser
    $admins  = Get-LocalGroupMember -Group "Administrators"
    $guestOn = (Get-LocalUser -Name "Guest" -ErrorAction SilentlyContinue).Enabled
    $noPass  = ($users | Where-Object {$_.Enabled -and !$_.PasswordRequired}).Count
    $issues  = $guestOn -or ($admins.Count -gt 3) -or ($noPass -gt 0)
    Add-Check "users" `
        $(if($issues){"review"}else{"secure"}) `
        @{total=$users.Count; admins=$admins.Count; guestEnabled=$guestOn; noPasswordRequired=$noPass} `
        $(if($guestOn){"high"}elseif($issues){"medium"}else{"low"}) `
        $(if($guestOn){"Guest account is enabled - disable it immediately"}elseif($issues){"Review user accounts - too many admins or weak password policies"}else{"User accounts look secure"})
} catch {
    Add-Check "users" "error" $_.Exception.Message "unknown" "Check user accounts"
}

# 6. STARTUP
Write-Host "[6/15] Startup..." -ForegroundColor Cyan
try {
    $items = Get-CimInstance Win32_StartupCommand | Select-Object Name, Command, Location
    $keywords = @("temp","appdata\local","programdata",".vbs",".bat","powershell.exe -","cmd.exe /c","\\users\\public")
    $susp = @($items | Where-Object { $cmd = $_.Command; $keywords | Where-Object {$cmd -like "*$_*"} })
    Add-Check "startup" `
        $(if($susp.Count -gt 0){"review"}else{"secure"}) `
        @{total=$items.Count; suspiciousCount=$susp.Count} `
        $(if($susp.Count -gt 3){"high"}elseif($susp.Count -gt 0){"medium"}else{"low"}) `
        $(if($susp.Count -gt 0){"$($susp.Count) suspicious startup item(s) found - review them"}else{"Startup programs look normal"})
} catch {
    Add-Check "startup" "error" $_.Exception.Message "unknown" "Check startup programs"
}

# 7. SCHEDULED TASKS
Write-Host "[7/15] Scheduled Tasks..." -ForegroundColor Cyan
try {
    $tasks = @(Get-ScheduledTask | Where-Object {$_.State -ne "Disabled"})
    $susp  = @($tasks | Where-Object {
        $_.TaskPath -notlike "\Microsoft\*" -and
        $_.Author -notlike "Microsoft*" -and
        ($_.Actions.Execute -like "*powershell*" -or $_.Actions.Execute -like "*cmd*" -or $_.Actions.Execute -like "*wscript*")
    })
    Add-Check "scheduled_tasks" `
        $(if($susp.Count -gt 0){"review"}else{"secure"}) `
        @{total=$tasks.Count; suspiciousCount=$susp.Count} `
        $(if($susp.Count -gt 5){"high"}elseif($susp.Count -gt 0){"medium"}else{"low"}) `
        $(if($susp.Count -gt 0){"$($susp.Count) non-Microsoft task(s) using scripts found - review for malware"}else{"Scheduled tasks look normal"})
} catch {
    Add-Check "scheduled_tasks" "error" $_.Exception.Message "unknown" "Check Task Scheduler"
}

# 8. SERVICES
Write-Host "[8/15] Services..." -ForegroundColor Cyan
try {
    $critical = @("WinDefend","wscsvc","MpsSvc","EventLog","wuauserv")
    $missing  = @($critical | Where-Object {
        $s = Get-Service -Name $_ -ErrorAction SilentlyContinue
        !$s -or $s.Status -ne "Running"
    })
    Add-Check "services" `
        $(if($missing.Count -eq 0){"secure"}else{"vulnerable"}) `
        @{criticalNotRunning=$missing; allCriticalRunning=($missing.Count -eq 0)} `
        $(if($missing.Count -eq 0){"low"}else{"high"}) `
        $(if($missing.Count -eq 0){"All critical security services are running"}else{"Critical services not running: $($missing -join ', ')"})
} catch {
    Add-Check "services" "error" $_.Exception.Message "unknown" "Check services"
}

# 9. USB POLICY
Write-Host "[9/15] USB Policy..." -ForegroundColor Cyan
try {
    $usbStart = (Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\USBSTOR" -Name Start -ErrorAction SilentlyContinue).Start
    $disabled = $usbStart -eq 4
    Add-Check "usb_policy" `
        $(if($disabled){"restricted"}else{"unrestricted"}) `
        @{usbStorageDisabled=$disabled; startValue=$usbStart} `
        $(if($disabled){"low"}else{"medium"}) `
        $(if($disabled){"USB storage is restricted"}else{"USB storage is unrestricted - consider blocking to prevent data theft"})
} catch {
    Add-Check "usb_policy" "error" $_.Exception.Message "unknown" "Check USB policy"
}

# 10. SOFTWARE AUDIT
Write-Host "[10/15] Software..." -ForegroundColor Cyan
try {
    $sw = @(Get-ItemProperty "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*" -ErrorAction SilentlyContinue |
        Where-Object {$_.DisplayName} | Select-Object DisplayName, DisplayVersion | Sort-Object DisplayName | Select-Object -First 30)
    Add-Check "software_audit" `
        "info" `
        @{installedCount=$sw.Count; sample=($sw | ForEach-Object {"$($_.DisplayName) $($_.DisplayVersion)"})} `
        "info" `
        "Keep all software updated with latest security patches"
} catch {
    Add-Check "software_audit" "error" $_.Exception.Message "unknown" "Check installed software"
}

# 11. UPDATES
Write-Host "[11/15] Updates..." -ForegroundColor Cyan
try {
    $hotfixes    = @(Get-HotFix | Sort-Object InstalledOn -Descending)
    $last        = $hotfixes | Select-Object -First 1
    $daysSince   = if($last.InstalledOn){((Get-Date) - [datetime]$last.InstalledOn).Days}else{999}
    $pending     = 0
    $critPending = 0
    try {
        $sess   = New-Object -ComObject Microsoft.Update.Session
        $search = $sess.CreateUpdateSearcher()
        $res    = $search.Search("IsInstalled=0 and Type='Software'")
        $pending     = $res.Updates.Count
        $critPending = ($res.Updates | Where-Object {$_.MsrcSeverity -eq "Critical"}).Count
    } catch {}
    Add-Check "updates" `
        $(if($pending -eq 0){"updated"}else{"pending"}) `
        @{pendingUpdates=$pending; criticalPending=$critPending; daysSinceLastUpdate=$daysSince} `
        $(if($critPending -gt 0 -or $daysSince -gt 30){"high"}elseif($pending -gt 0){"medium"}else{"low"}) `
        $(if($critPending -gt 0){"$critPending critical update(s) pending - install immediately"}elseif($pending -gt 0){"$pending update(s) pending - install soon"}else{"Windows is up to date"})
} catch {
    Add-Check "updates" "error" $_.Exception.Message "unknown" "Check Windows Update"
}

# 12. UAC
Write-Host "[12/15] UAC..." -ForegroundColor Cyan
try {
    $enabled = (Get-ItemProperty "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System" -Name EnableLUA).EnableLUA -eq 1
    $level   = (Get-ItemProperty "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System" -Name ConsentPromptBehaviorAdmin).ConsentPromptBehaviorAdmin
    Add-Check "uac" `
        $(if($enabled){"enabled"}else{"disabled"}) `
        @{enabled=$enabled; level=$level} `
        $(if($enabled){"low"}else{"high"}) `
        $(if($enabled){"UAC is enabled - protecting against unauthorised changes"}else{"UAC is disabled - enable it to protect your system"})
} catch {
    Add-Check "uac" "error" $_.Exception.Message "unknown" "Check UAC settings"
}

# 13. BITLOCKER
Write-Host "[13/15] BitLocker..." -ForegroundColor Cyan
try {
    $vol = Get-BitLockerVolume -ErrorAction SilentlyContinue | Where-Object {$_.VolumeType -eq "OperatingSystem"}
    if ($vol) {
        $on = $vol.ProtectionStatus -eq "On"
        Add-Check "bitlocker" `
            $(if($on){"enabled"}else{"disabled"}) `
            @{protected=$on; method=$vol.EncryptionMethod; status=$vol.VolumeStatus} `
            $(if($on){"low"}else{"medium"}) `
            $(if($on){"BitLocker is encrypting your drive"}else{"BitLocker is off - enable it to protect data if device is stolen"})
    } else {
        Add-Check "bitlocker" "not_available" "BitLocker volume not found" "info" "BitLocker requires Windows Pro or Enterprise edition"
    }
} catch {
    Add-Check "bitlocker" "not_available" "BitLocker not available" "info" "BitLocker requires Windows Pro or Enterprise edition"
}

# 14. NETWORK SHARES
Write-Host "[14/15] Network Shares..." -ForegroundColor Cyan
try {
    $shares = @(Get-SmbShare -ErrorAction SilentlyContinue | Where-Object {$_.Name -notmatch '^\w+\$$'})
    Add-Check "network_shares" `
        $(if($shares.Count -gt 0){"review"}else{"secure"}) `
        @{count=$shares.Count; names=($shares.Name -join ", ")} `
        $(if($shares.Count -gt 3){"medium"}else{"low"}) `
        $(if($shares.Count -gt 0){"$($shares.Count) open share(s) found - review permissions: $($shares.Name -join ', ')"}else{"No open network shares found"})
} catch {
    Add-Check "network_shares" "error" $_.Exception.Message "unknown" "Check network shares"
}

# 15. SYSTEM INFO
Write-Host "[15/15] System Info..." -ForegroundColor Cyan
try {
    $os = Get-WmiObject Win32_OperatingSystem
    $cs = Get-WmiObject Win32_ComputerSystem
    Add-Check "system_info" `
        "info" `
        @{os=$os.Caption; version=$os.Version; arch=$os.OSArchitecture; ramGB=[math]::Round($cs.TotalPhysicalMemory/1GB,1); domain=$cs.Domain} `
        "info" `
        "System information collected for audit"
} catch {
    Add-Check "system_info" "error" $_.Exception.Message "unknown" "Check system info"
}

# ── Score ──────────────────────────────────────────────────────────────────
$secureKeys  = @("firewall","defender","smbv1","rdp","uac","bitlocker","updates","usb_policy","services","users","startup","scheduled_tasks","network_shares")
$secureCount = ($secureKeys | Where-Object {
    $results.checks[$_].status -in @("enabled","secure","updated","restricted","disabled")
}).Count
$totalScore  = $secureKeys.Count
$score       = [math]::Round(($secureCount / $totalScore) * 100)

# For smbv1 specifically: disabled = good (score should count it as secure when disabled)
# Already handled above since "disabled" is in the secure list for score

$critRisks = ($results.checks.Values | Where-Object {$_.risk -eq "critical"}).Count
$highRisks = ($results.checks.Values | Where-Object {$_.risk -eq "high"}).Count
$medRisks  = ($results.checks.Values | Where-Object {$_.risk -eq "medium"}).Count
$lowRisks  = ($results.checks.Values | Where-Object {$_.risk -eq "low"}).Count
$vulnCount = ($results.checks.Values | Where-Object {$_.status -in @("disabled","vulnerable","pending","review")}).Count

$results.summary = @{
    total_checks    = $totalScore
    enabled_checks  = $secureCount
    vulnerable_checks = $vulnCount
    security_score  = $score
    critical_risks  = $critRisks
    high_risks      = $highRisks
    medium_risks    = $medRisks
    low_risks       = $lowRisks
}

# ── Write JSON (no BOM) ────────────────────────────────────────────────────
$outFile = Join-Path $PSScriptRoot "scan_results.json"
try {
    $json = $results | ConvertTo-Json -Depth 8
    [System.IO.File]::WriteAllText($outFile, $json, (New-Object System.Text.UTF8Encoding($false)))
    Write-Host ""
    Write-Host "Results saved: $outFile" -ForegroundColor Green
} catch {
    Write-Host "ERROR saving results: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "===============================================" -ForegroundColor Cyan
Write-Host "  SCAN COMPLETE  |  Score: $score%" -ForegroundColor Green
Write-Host "  Critical: $critRisks  High: $highRisks  Medium: $medRisks" -ForegroundColor Yellow
Write-Host "===============================================" -ForegroundColor Cyan
exit 0
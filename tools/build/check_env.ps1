<#
.SYNOPSIS
Check local MSFS 2020 / MSFS 2024 Community folders and MSFS SDK availability.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"

function Get-SimInstallInfo {
    param(
        [string]$SimName,
        [string]$Edition,
        [string]$UserCfgPath
    )
    $exists = Test-Path $UserCfgPath
    $packagesPath = $null
    $communityPath = $null
    $communityExists = $false

    if ($exists) {
        $match = Select-String -Path $UserCfgPath -Pattern '^\s*InstalledPackagesPath\s+"([^"]+)"' | Select-Object -First 1
        if ($match) {
            $packagesPath = $match.Matches[0].Groups[1].Value
            $communityPath = Join-Path $packagesPath "Community"
            $communityExists = Test-Path $communityPath
        }
    }

    [PSCustomObject]@{
        Simulator       = $SimName
        Edition         = $Edition
        UserCfgFound    = $exists
        CommunityPath   = $communityPath
        CommunityExists = $communityExists
    }
}

$simConfigs = @(
    (Get-SimInstallInfo -SimName "MSFS 2020" -Edition "Steam"    -UserCfgPath (Join-Path $env:APPDATA "Microsoft Flight Simulator\UserCfg.opt")),
    (Get-SimInstallInfo -SimName "MSFS 2020" -Edition "MS Store" -UserCfgPath (Join-Path $env:LOCALAPPDATA "Packages\Microsoft.FlightSimulator_8wekyb3d8bbwe\LocalCache\UserCfg.opt")),
    (Get-SimInstallInfo -SimName "MSFS 2024" -Edition "Steam"    -UserCfgPath (Join-Path $env:APPDATA "Microsoft Flight Simulator 2024\UserCfg.opt")),
    (Get-SimInstallInfo -SimName "MSFS 2024" -Edition "MS Store" -UserCfgPath (Join-Path $env:LOCALAPPDATA "Packages\Microsoft.Limitless_8wekyb3d8bbwe\LocalCache\UserCfg.opt"))
)

Write-Host "=== MSFS Installations ===" -ForegroundColor Cyan
$simConfigs | Format-Table -AutoSize

$sdkCandidates = @(
    $(if ($env:MSFS_SDK) { Join-Path $env:MSFS_SDK "Tools\bin\fspackagetool.exe" }),
    "C:\MSFS SDK\Tools\bin\fspackagetool.exe",
    "C:\MSFS 2024 SDK\Tools\bin\fspackagetool.exe"
) | Where-Object { $_ }

$foundSdk = $sdkCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1

Write-Host "=== MSFS SDK ===" -ForegroundColor Cyan
if ($foundSdk) {
    Write-Host "FOUND: $foundSdk" -ForegroundColor Green
} else {
    Write-Host "NOT FOUND: fspackagetool.exe was not found in MSFS_SDK, C:\MSFS SDK, or C:\MSFS 2024 SDK." -ForegroundColor Yellow
    Write-Host "To install MSFS 2020 SDK:"
    Write-Host "  1. Launch MSFS 2020 -> Options -> General Options -> Developers -> Developer Mode: ON"
    Write-Host "  2. In the top DevMode bar: Help -> SDK Installer -> Core"
    Write-Host "  3. Install to C:\MSFS SDK (or set MSFS_SDK env var to your install folder)."
}

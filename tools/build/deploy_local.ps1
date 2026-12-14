<#
.SYNOPSIS
Deploy or link the built dinidu-scenery-srilanka package into local MSFS 2020 / 2024 Community folders.
#>
[CmdletBinding()]
param(
    [ValidateSet("2020", "2024", "Both")]
    [string]$Sim = "2020",
    [ValidateSet("Link", "Copy")]
    [string]$Mode = "Link",
    [string]$CommunityDir = "",
    [switch]$Uninstall
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$PackageName = "dinidu-scenery-srilanka"
$SourcePkg = Join-Path $RepoRoot "msfs-project\Packages\$PackageName"

function Resolve-CommunityFolders {
    param([string]$TargetSim)
    $paths = @()
    $map = @{
        "2020" = @(
            (Join-Path $env:APPDATA "Microsoft Flight Simulator\UserCfg.opt"),
            (Join-Path $env:LOCALAPPDATA "Packages\Microsoft.FlightSimulator_8wekyb3d8bbwe\LocalCache\UserCfg.opt")
        )
        "2024" = @(
            (Join-Path $env:APPDATA "Microsoft Flight Simulator 2024\UserCfg.opt"),
            (Join-Path $env:LOCALAPPDATA "Packages\Microsoft.Limitless_8wekyb3d8bbwe\LocalCache\UserCfg.opt")
        )
    }

    $keys = if ($TargetSim -eq "Both") { @("2020", "2024") } else { @($TargetSim) }
    foreach ($k in $keys) {
        foreach ($cfg in $map[$k]) {
            if (Test-Path $cfg) {
                $match = Select-String -Path $cfg -Pattern '^\s*InstalledPackagesPath\s+"([^"]+)"' | Select-Object -First 1
                if ($match) {
                    $comm = Join-Path $match.Matches[0].Groups[1].Value "Community"
                    if (Test-Path $comm) {
                        $paths += $comm
                    }
                }
            }
        }
    }
    return ($paths | Select-Object -Unique)
}

$targets = if ($CommunityDir) { @($CommunityDir) } else { Resolve-CommunityFolders -TargetSim $Sim }
if (-not $targets -or $targets.Count -eq 0) {
    throw "No Community folder found for Sim=$Sim. Pass -CommunityDir explicitly."
}

foreach ($comm in $targets) {
    $dest = Join-Path $comm $PackageName
    if (Test-Path $dest) {
        $item = Get-Item $dest -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            cmd /c rmdir "`"$dest`"" | Out-Null
        } else {
            Remove-Item -Path $dest -Recurse -Force
        }
        Write-Host "Removed existing package at $dest" -ForegroundColor Yellow
    }

    if ($Uninstall) {
        continue
    }

    if (-not (Test-Path $SourcePkg)) {
        throw "Built package not found at $SourcePkg. Run tools/build/build_package.ps1 first."
    }

    if ($Mode -eq "Link") {
        cmd /c mklink /J "`"$dest`"" "`"$SourcePkg`"" | Out-Null
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to create directory junction at $dest"
        }
        Write-Host "Linked $dest -> $SourcePkg" -ForegroundColor Green
    } else {
        Copy-Item -Path $SourcePkg -Destination $dest -Recurse -Force
        Write-Host "Copied $SourcePkg -> $dest" -ForegroundColor Green
    }
}

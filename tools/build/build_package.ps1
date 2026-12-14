<#
.SYNOPSIS
Build the unified Sri Lanka MSFS scenery package using fspackagetool.exe.
#>
[CmdletBinding()]
param(
    [string]$SdkPath = "",
    [switch]$ForceRebuild
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$ProjectXml = Join-Path $RepoRoot "msfs-project\dinidu-scenery-srilanka.xml"
$OutputPkgDir = Join-Path $RepoRoot "msfs-project\Packages\dinidu-scenery-srilanka"

$candidates = @()
if ($SdkPath) {
    if ($SdkPath -like "*.exe") {
        $candidates += $SdkPath
    } else {
        $candidates += (Join-Path $SdkPath "Tools\bin\fspackagetool.exe")
    }
}
if ($env:MSFS_SDK) {
    $candidates += (Join-Path $env:MSFS_SDK "Tools\bin\fspackagetool.exe")
}
$candidates += "C:\MSFS SDK\Tools\bin\fspackagetool.exe"
$candidates += "C:\MSFS 2024 SDK\Tools\bin\fspackagetool.exe"

$tool = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $tool) {
    throw "fspackagetool.exe not found. Run tools/build/check_env.ps1 for installation instructions or pass -SdkPath."
}

$argsList = @("`"$ProjectXml`"", "-outputdir", "`"$(Join-Path $RepoRoot 'msfs-project')`"", "-nopause")
if ($ForceRebuild) {
    $argsList += "-rebuild"
}

Write-Host "Building $ProjectXml using $tool ..." -ForegroundColor Cyan
& $tool @argsList
if ($LASTEXITCODE -ne 0) {
    throw "fspackagetool.exe exited with code $LASTEXITCODE"
}

$manifest = Join-Path $OutputPkgDir "manifest.json"
$layout = Join-Path $OutputPkgDir "layout.json"
if (-not (Test-Path $manifest) -or -not (Test-Path $layout)) {
    throw "Build finished but manifest.json or layout.json missing in $OutputPkgDir"
}

Write-Host "Build succeeded: $OutputPkgDir" -ForegroundColor Green

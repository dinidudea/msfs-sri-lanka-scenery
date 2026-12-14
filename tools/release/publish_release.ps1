<#
.SYNOPSIS
Package and publish a public GitHub Release (zip + release-manifest.json) for dinidudea/msfs-sri-lanka-scenery.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$Version,
    [string]$Notes = "Sri Lanka Detailed Scenery release"
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$cleanVersion = $Version.TrimStart("v")
$tag = "v$cleanVersion"

python (Join-Path $RepoRoot "tools\release\package_release.py") --version $cleanVersion --changelog $Notes
if ($LASTEXITCODE -ne 0) {
    throw "package_release.py failed."
}

$zipPath = Join-Path $RepoRoot "dist\dinidu-scenery-srilanka-v$cleanVersion.zip"
$manifestPath = Join-Path $RepoRoot "dist\release-manifest.json"

gh release create $tag $zipPath $manifestPath --title "Sri Lanka Scenery $tag" --notes $Notes
if ($LASTEXITCODE -ne 0) {
    throw "gh release create failed."
}

Write-Host "Published release $tag" -ForegroundColor Green

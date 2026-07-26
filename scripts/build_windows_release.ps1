param(
    [Parameter()]
    [ValidateNotNullOrEmpty()]
    [string]$Version = "dev"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$safeVersion = $Version -replace "[^A-Za-z0-9._-]", "-"
$appName = "Image-Processing-Assistant"
$packageDirectory = Join-Path $repoRoot "dist\$appName"
$archivePath = Join-Path $repoRoot "dist\$appName-$safeVersion-windows-x64.zip"
$checksumPath = "$archivePath.sha256"

Push-Location $repoRoot
try {
    & python -m PyInstaller `
        --noconfirm `
        --clean `
        --windowed `
        --onedir `
        --name $appName `
        --paths $repoRoot `
        app/main.py

    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller failed with exit code $LASTEXITCODE."
    }
    if (-not (Test-Path -LiteralPath (Join-Path $packageDirectory "$appName.exe"))) {
        throw "Expected executable was not created."
    }

    Copy-Item -LiteralPath "LICENSE" -Destination (Join-Path $packageDirectory "LICENSE.txt")
    Copy-Item -LiteralPath "README.md" -Destination (Join-Path $packageDirectory "README.md")
    Copy-Item -LiteralPath "THIRD_PARTY_NOTICES.md" -Destination (Join-Path $packageDirectory "THIRD_PARTY_NOTICES.md")

    $licenseDirectory = Join-Path $packageDirectory "licenses"
    & python scripts/copy_third_party_licenses.py $licenseDirectory
    if ($LASTEXITCODE -ne 0) {
        throw "Unable to collect installed third-party license files."
    }

    Invoke-WebRequest `
        -Uri "https://www.gnu.org/licenses/lgpl-3.0.txt" `
        -OutFile (Join-Path $licenseDirectory "LGPL-3.0.txt")
    Invoke-WebRequest `
        -Uri "https://www.gnu.org/licenses/gpl-3.0.txt" `
        -OutFile (Join-Path $licenseDirectory "GPL-3.0.txt")

    $dependencyList = & python -c @'
from importlib.metadata import PackageNotFoundError, version
import platform

names = [
    "scientific-image-editor",
    "PySide6",
    "PySide6-Addons",
    "PySide6-Essentials",
    "shiboken6",
    "Pillow",
    "numpy",
    "tifffile",
    "PyInstaller",
]
print(f"Python=={platform.python_version()}")
for name in names:
    try:
        print(f"{name}=={version(name)}")
    except PackageNotFoundError:
        pass
'@
    if ($LASTEXITCODE -ne 0) {
        throw "Unable to collect dependency versions."
    }
    $dependencyList | Set-Content -LiteralPath (Join-Path $packageDirectory "DEPENDENCIES.txt") -Encoding utf8

    Compress-Archive -LiteralPath $packageDirectory -DestinationPath $archivePath -CompressionLevel Optimal -Force

    $checksum = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash.ToLowerInvariant()
    "$checksum  $(Split-Path -Leaf $archivePath)" |
        Set-Content -LiteralPath $checksumPath -Encoding ascii

    Write-Output "Created $archivePath"
    Write-Output "Created $checksumPath"
}
finally {
    Pop-Location
}

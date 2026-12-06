$ErrorActionPreference = "Stop"

$Version = "v1.0.0"
$BaseUrl = "https://github.com/inboost-dev/inboost-longrun/releases/download/$Version"
$ArchiveName = "inboost-longrun-community-windows-x86_64.zip"
$InstallDir = Join-Path $env:LOCALAPPDATA "inboost-longrun\bin"
$TempDir = Join-Path ([System.IO.Path]::GetTempPath()) ("inboost-longrun-" + [System.Guid]::NewGuid().ToString("N"))

try {
    New-Item -ItemType Directory -Force -Path $TempDir | Out-Null
    $ArchivePath = Join-Path $TempDir $ArchiveName
    $SumsPath = Join-Path $TempDir "SHA256SUMS"

    Write-Host "Downloading InBoost LongRun $Version ($ArchiveName)..."
    Invoke-WebRequest -UseBasicParsing -Uri "$BaseUrl/$ArchiveName" -OutFile $ArchivePath
    Invoke-WebRequest -UseBasicParsing -Uri "$BaseUrl/SHA256SUMS" -OutFile $SumsPath

    $ExpectedLine = Get-Content $SumsPath | Where-Object { $_ -match ("\s+" + [regex]::Escape($ArchiveName) + "$") } | Select-Object -First 1
    if (-not $ExpectedLine) {
        throw "Could not find $ArchiveName in SHA256SUMS."
    }
    $ExpectedHash = ($ExpectedLine -split "\s+")[0].ToLowerInvariant()
    $ActualHash = (Get-FileHash -Path $ArchivePath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($ActualHash -ne $ExpectedHash) {
        throw "SHA256 verification failed! Expected $ExpectedHash, got $ActualHash."
    }
    Write-Host "SHA256 verified: $ActualHash"

    $ExtractDir = Join-Path $TempDir "extract"
    Expand-Archive -Path $ArchivePath -DestinationPath $ExtractDir -Force

    New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
    Copy-Item -Path (Join-Path $ExtractDir "inboost-longrun.exe") -Destination (Join-Path $InstallDir "inboost-longrun.exe") -Force

    $UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $PathEntries = @()
    if ($UserPath) {
        $PathEntries = $UserPath -split ";" | Where-Object { $_ -ne "" }
    }
    if ($PathEntries -notcontains $InstallDir) {
        $NewPath = (($PathEntries + $InstallDir) -join ";")
        [Environment]::SetEnvironmentVariable("Path", $NewPath, "User")
        $env:Path = "$env:Path;$InstallDir"
        Write-Host "Added $InstallDir to User PATH."
    }

    Write-Host "Installed to $(Join-Path $InstallDir 'inboost-longrun.exe')"
    & (Join-Path $InstallDir "inboost-longrun.exe") version
}
finally {
    if (Test-Path $TempDir) {
        Remove-Item -Recurse -Force $TempDir
    }
}

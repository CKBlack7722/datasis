param(
  [switch]$SkipDependencyInstall,
  [string]$CertificateThumbprint = $env:DATASIS_SIGNING_THUMBPRINT,
  [string]$TimestampUrl = $env:DATASIS_TIMESTAMP_URL
)

$ErrorActionPreference = "Stop"
$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectDir

$Version = (Get-Content -LiteralPath (Join-Path $ProjectDir "VERSION") -Raw -Encoding UTF8).Trim()
if ($Version -notmatch '^\d+\.\d+\.\d+([-.][0-9A-Za-z.]+)?$') {
  throw "Invalid VERSION value: $Version"
}

$BuildVenv = Join-Path $ProjectDir ".venv-build"
$PythonExe = Join-Path $BuildVenv "Scripts\python.exe"
if (-not (Test-Path -LiteralPath $PythonExe)) {
  $PyLauncher = Get-Command py -ErrorAction SilentlyContinue
  if ($PyLauncher) {
    & py -3.12 -m venv $BuildVenv
  }
  else {
    $SystemPython = Get-Command python -ErrorAction Stop
    & $SystemPython.Source -m venv $BuildVenv
  }
}

$PythonVersion = & $PythonExe -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ($PythonVersion.Trim() -ne "3.12") {
  throw "The release environment must use Python 3.12. Found: $PythonVersion"
}

if (-not $SkipDependencyInstall) {
  & $PythonExe -m pip install --upgrade pip
  if ($LASTEXITCODE -ne 0) {
    throw "Unable to update pip in the release environment."
  }
  & $PythonExe -m pip install -r (Join-Path $ProjectDir "requirements-lock.txt")
  if ($LASTEXITCODE -ne 0) {
    throw "Unable to install the locked release dependencies."
  }
}

& $PythonExe -m ruff check datasis_app.py datasis_checker.py datasis_entry.py datasis_runtime.py run_checks.py generate_sample_error_files.py tests
if ($LASTEXITCODE -ne 0) {
  throw "Lint failed. The release build has been stopped."
}

& $PythonExe -m unittest discover -s tests -p "test_*.py" -v
if ($LASTEXITCODE -ne 0) {
  throw "Tests failed. The release build has been stopped."
}

& $PythonExe -m PyInstaller --clean --noconfirm (Join-Path $ProjectDir "datasis.spec")
if ($LASTEXITCODE -ne 0) {
  throw "PyInstaller failed to build the release."
}

$DistDir = Join-Path $ProjectDir "dist\Datasis"
$ReleaseRoot = Join-Path $ProjectDir "release"
$ReleaseDir = Join-Path $ReleaseRoot "Datasis-$Version-win64"
if (-not (Test-Path -LiteralPath $DistDir -PathType Container)) {
  throw "PyInstaller output was not found: $DistDir"
}

$FullReleaseRoot = [System.IO.Path]::GetFullPath($ReleaseRoot).TrimEnd('\') + '\'
$FullReleaseDir = [System.IO.Path]::GetFullPath($ReleaseDir)
if (-not $FullReleaseDir.StartsWith($FullReleaseRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "Refusing to clean a path outside the release root."
}
if (Test-Path -LiteralPath $ReleaseDir) {
  Remove-Item -LiteralPath $ReleaseDir -Recurse -Force
}
New-Item -ItemType Directory -Path $ReleaseDir -Force | Out-Null
Get-ChildItem -LiteralPath $DistDir -Force | Copy-Item -Destination $ReleaseDir -Recurse -Force

$ReleaseFiles = @(
  "VERSION",
  "PORTABLE_README.txt",
  "Start-Datasis.ps1",
  "Start-Datasis.cmd",
  "datasis-cli.cmd"
)
foreach ($File in $ReleaseFiles) {
  Copy-Item -LiteralPath (Join-Path $ProjectDir $File) -Destination $ReleaseDir -Force
}

$Executables = @(
  (Join-Path $ReleaseDir "Datasis.exe"),
  (Join-Path $ReleaseDir "datasis-cli.exe")
)
if ($CertificateThumbprint) {
  if (-not $TimestampUrl) {
    throw "Signing requires DATASIS_TIMESTAMP_URL or -TimestampUrl."
  }
  $SignTool = Get-Command signtool.exe -ErrorAction Stop
  foreach ($Executable in $Executables) {
    & $SignTool.Source sign /sha1 $CertificateThumbprint /fd SHA256 /tr $TimestampUrl /td SHA256 $Executable
    if ($LASTEXITCODE -ne 0) {
      throw "Signing failed: $Executable"
    }
    & $SignTool.Source verify /pa /v $Executable
    if ($LASTEXITCODE -ne 0) {
      throw "Signature verification failed: $Executable"
    }
  }
}
else {
  Write-Warning "This build is unsigned. Windows may show a SmartScreen warning for downloads or NAS execution."
}

$HashLines = foreach ($Executable in $Executables) {
  $Hash = Get-FileHash -LiteralPath $Executable -Algorithm SHA256
  "{0}  {1}" -f $Hash.Hash.ToLowerInvariant(), (Split-Path -Leaf $Executable)
}
$HashLines | Set-Content -LiteralPath (Join-Path $ReleaseDir "SHA256SUMS.txt") -Encoding ASCII

$ZipPath = Join-Path $ReleaseRoot "Datasis-$Version-win64.zip"
if (Test-Path -LiteralPath $ZipPath) {
  Remove-Item -LiteralPath $ZipPath -Force
}
Compress-Archive -LiteralPath $ReleaseDir -DestinationPath $ZipPath -CompressionLevel Optimal
Write-Host "Release candidate created: $ZipPath" -ForegroundColor Green

param(
  [ValidateSet("Gui", "Cli", "CacheOnly")]
  [string]$Mode = "Gui",
  [Parameter(ValueFromRemainingArguments = $true)]
  [string[]]$CliArguments
)

$ErrorActionPreference = "Stop"

function Assert-PathInsideRoot {
  param([string]$Path, [string]$Root)

  $fullPath = [System.IO.Path]::GetFullPath($Path)
  $fullRoot = [System.IO.Path]::GetFullPath($Root).TrimEnd('\') + '\'
  if (-not $fullPath.StartsWith($fullRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Refusing to modify a path outside the Datasis cache root: $fullPath"
  }
}

$source = (Resolve-Path -LiteralPath $PSScriptRoot).Path
$versionFile = Join-Path $source "VERSION"
if (-not (Test-Path -LiteralPath $versionFile -PathType Leaf)) {
  throw "The release folder does not contain VERSION."
}

$version = (Get-Content -LiteralPath $versionFile -Raw -Encoding UTF8).Trim()
if ($version -notmatch '^\d+\.\d+\.\d+([-.][0-9A-Za-z.]+)?$') {
  throw "Invalid VERSION value: $version"
}

$localAppData = if ($env:LOCALAPPDATA) {
  $env:LOCALAPPDATA
}
else {
  [Environment]::GetFolderPath("LocalApplicationData")
}
$cacheRoot = Join-Path $localAppData "Datasis\app"
$target = Join-Path $cacheRoot $version
$readyFile = Join-Path $target ".ready"

if (-not (Test-Path -LiteralPath $readyFile -PathType Leaf)) {
  New-Item -ItemType Directory -Path $cacheRoot -Force | Out-Null
  $stagingRoot = Join-Path $localAppData "Datasis\staging"
  New-Item -ItemType Directory -Path $stagingRoot -Force | Out-Null
  $staging = Join-Path $stagingRoot ("{0}-{1}" -f $version, [guid]::NewGuid().ToString("N"))
  Assert-PathInsideRoot -Path $staging -Root $stagingRoot
  New-Item -ItemType Directory -Path $staging | Out-Null

  try {
    Get-ChildItem -LiteralPath $source -Force | Copy-Item -Destination $staging -Recurse -Force
    New-Item -ItemType File -Path (Join-Path $staging ".ready") -Force | Out-Null

    if (Test-Path -LiteralPath $readyFile -PathType Leaf) {
      Assert-PathInsideRoot -Path $staging -Root $stagingRoot
      Remove-Item -LiteralPath $staging -Recurse -Force
    }
    elseif (Test-Path -LiteralPath $target) {
      Assert-PathInsideRoot -Path $target -Root $cacheRoot
      Remove-Item -LiteralPath $target -Recurse -Force
      Move-Item -LiteralPath $staging -Destination $target
    }
    else {
      Move-Item -LiteralPath $staging -Destination $target
    }
  }
  finally {
    if (Test-Path -LiteralPath $staging) {
      Assert-PathInsideRoot -Path $staging -Root $stagingRoot
      Remove-Item -LiteralPath $staging -Recurse -Force
    }
  }
}

if ($Mode -eq "CacheOnly") {
  Write-Output $target
  exit 0
}

if ($Mode -eq "Cli") {
  $cliPath = Join-Path $target "datasis-cli.exe"
  if (-not (Test-Path -LiteralPath $cliPath -PathType Leaf)) {
    throw "The local cache does not contain datasis-cli.exe."
  }
  & $cliPath @CliArguments
  exit $LASTEXITCODE
}

$appPath = Join-Path $target "Datasis.exe"
if (-not (Test-Path -LiteralPath $appPath -PathType Leaf)) {
  throw "The local cache does not contain Datasis.exe."
}
Start-Process -FilePath $appPath -WorkingDirectory $target

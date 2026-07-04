$ErrorActionPreference = "Stop"
$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectDir

$CandidatePythons = @(
    (Join-Path $ProjectDir ".venv\Scripts\python.exe"),
    (Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe")
)

foreach ($PythonExe in $CandidatePythons) {
    if (Test-Path -LiteralPath $PythonExe) {
        & $PythonExe (Join-Path $ProjectDir "datasis_app.py")
        exit $LASTEXITCODE
    }
}

$PyLauncher = Get-Command py -ErrorAction SilentlyContinue
if ($PyLauncher) {
    & py -3 (Join-Path $ProjectDir "datasis_app.py")
    exit $LASTEXITCODE
}

$PythonCommand = Get-Command python -ErrorAction SilentlyContinue
if ($PythonCommand) {
    & python (Join-Path $ProjectDir "datasis_app.py")
    exit $LASTEXITCODE
}

Write-Host "找不到 Python。請先安裝 Python 3.10 以上，或在本資料夾建立 .venv。" -ForegroundColor Yellow
Write-Host "建議指令：py -3 -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt" -ForegroundColor Yellow
Read-Host "按 Enter 結束"

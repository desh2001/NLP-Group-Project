param(
    [string]$Video = "storage/train.mp4",
    [string]$Whisper = "small",
    [int]$WaitMinutes = 0
)
$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\..\backend"
$env:HF_HOME = "$PWD\storage\hf"
$env:HF_HUB_OFFLINE = "1"
$env:REAL_VIDEO = (Resolve-Path -LiteralPath $Video).Path
$env:WHISPER = $Whisper
$python = "$PWD\.venv\Scripts\python.exe"
$deadline = (Get-Date).AddMinutes($WaitMinutes)
$weights = "$env:HF_HOME\hub\models--facebook--nllb-200-distilled-600M\snapshots\*\pytorch_model.bin"
while (!(Test-Path $weights) -or !(Test-Path ".venv\Lib\site-packages\torch\__init__.py") -or !(Test-Path ".venv\Scripts\pytest.exe")) {
    if ((Get-Date) -ge $deadline) {
        throw "Missing PyTorch, pytest or NLLB weights. Complete uv sync and app.cli install as described in README."
    }
    Start-Sleep -Seconds 30
}
$log = "$PWD\storage\verification-$(Get-Date -Format yyyyMMddHHmmss).log"
& $python -m pytest -q -k real_video --tb=short | Tee-Object -FilePath $log
if ($LASTEXITCODE -ne 0) { throw "Real media check failed. See $log" }
& $python -m app.cli generate --input $env:REAL_VIDEO --whisper $Whisper --output "$log.si.srt" --device cpu | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { throw "Generation failed. See $log" }
Write-Output "Check $log.si.srt against the original media."

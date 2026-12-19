$ErrorActionPreference = 'Stop'
$raw = Join-Path $PSScriptRoot 'raw'
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$scriptPath = 'reports/audits/week6/geometry149_final_closure_20261219/MEASURE_FINAL_BACKENDS.py'
$python = (Resolve-Path '.venv/Scripts/python.exe').Path

$ov = (Resolve-Path 'runs/benchmarks/week6_sprint/sprint_20261129_cbb0ad36/blocker_unlock_20261129_cbb0ad36/export_deps').Path
$env:PYTHONPATH = "$($pwd.Path);D:/FireWatch_Audit/v10_4_trt_target;$ov"
$argsForBenchmark = @('-B',$scriptPath,'fp16','--artifacts','D:/FireWatch_Audit/v10_4_engines','--output',"$raw/fp16_v12_1")
@{head=(git rev-parse HEAD); args=$argsForBenchmark} | ConvertTo-Json -Depth 5 | Set-Content "$raw/FP16_V12_1.command.json" -Encoding utf8
$ErrorActionPreference = 'Continue'
& $python @argsForBenchmark *> "$raw/FP16_V12_1.log"
$code=$LASTEXITCODE
$code | Set-Content "$raw/FP16_V12_1.exit"
exit $code

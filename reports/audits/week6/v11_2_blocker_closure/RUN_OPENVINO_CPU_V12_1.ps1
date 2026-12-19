$ErrorActionPreference = 'Stop'
$raw = Join-Path $PSScriptRoot 'raw'
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$scriptPath = 'reports/audits/week6/geometry149_final_closure_20261219/MEASURE_FINAL_BACKENDS.py'
$python = (Resolve-Path '.venv/Scripts/python.exe').Path

$probe = @'
import json, psutil, statistics, time

def measures():
    result = {}
    for process in psutil.process_iter(["name", "cpu_times"]):
        if process.info["cpu_times"] is not None and process.pid != 0:
            result[process.pid] = (process.info["name"], sum(process.info["cpu_times"][:2]))
    return result

before, start = measures(), time.monotonic()
samples = [psutil.cpu_percent(4) for _ in range(4)]
seconds = time.monotonic() - start
top = [(round(100 * max(t-before[pid][1], 0) / (seconds * psutil.cpu_count()), 2), name, pid)
       for pid, (name, t) in measures().items() if pid in before]
print(json.dumps(dict(samples=samples, median=statistics.median(samples), max=max(samples),
                      available_ram_mib=round(psutil.virtual_memory().available / 2**20),
                      top=sorted(top, reverse=True)[:10])))
'@
$reading = $probe | & $python -B -
if ($LASTEXITCODE -ne 0 -or !$reading) {
    126 | Set-Content "$raw/CPU_V12_1.exit"
    exit 126
}
$reading | Set-Content "$raw/CPU_V12_1_PREFLIGHT.json" -Encoding utf8
$state = $reading | ConvertFrom-Json
if ($state.median -gt 30 -or $state.max -gt 45) {
    'Preflight high or unstable background CPU, no idle-host benchmark executed.' | Set-Content "$raw/CPU_V12_1.log"
    125 | Set-Content "$raw/CPU_V12_1.exit"
    exit 125
}
$ov = (Resolve-Path 'runs/benchmarks/week6_sprint/sprint_20261129_cbb0ad36/blocker_unlock_20261129_cbb0ad36/export_deps').Path
$ovAppData = Join-Path $env:TEMP 'ov_localappdata'
New-Item -ItemType Directory -Force -Path $ovAppData | Out-Null
$env:LOCALAPPDATA = $ovAppData
$env:CUDA_VISIBLE_DEVICES = '-1'
$env:PYTHONPATH = "$($pwd.Path);D:/FireWatch_Audit/v10_4_trt_target;$ov"
$argsForBenchmark = @('-B',$scriptPath,'cpu','--artifacts','D:/FireWatch_Audit/v10_4_engines','--output',"$raw/cpu_v12_1")
@{head=(git rev-parse HEAD); args=$argsForBenchmark; cuda_visible_devices=$env:CUDA_VISIBLE_DEVICES; preflight=$state} | ConvertTo-Json -Depth 5 | Set-Content "$raw/CPU_V12_1.command.json" -Encoding utf8
$ErrorActionPreference = 'Continue'
& $python @argsForBenchmark *> "$raw/CPU_V12_1.log"
$code=$LASTEXITCODE
$code | Set-Content "$raw/CPU_V12_1.exit"
exit $code

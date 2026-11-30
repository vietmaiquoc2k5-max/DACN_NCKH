$ErrorActionPreference = "Stop"

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$pythonPath = Join-Path $projectRoot ".venv\Scripts\python.exe"
$requirementsPath = Join-Path $projectRoot "requirements-build.txt"
$specPath = Join-Path $projectRoot "packaging\FireWatch.spec"
$distPath = Join-Path $projectRoot "dist"
$workPath = Join-Path $projectRoot "build"
$outputPath = Join-Path $distPath "FireWatch"

$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
$env:FIREWATCH_BUILD_ROOT = $projectRoot

if (-not (Test-Path -LiteralPath $pythonPath -PathType Leaf)) {
    throw "Project Python was not found at $pythonPath. Create the .venv and install requirements.txt first."
}
if (Test-Path -LiteralPath $outputPath) {
    throw "Refusing to overwrite an existing build at $outputPath. Move it aside before rebuilding."
}

& $pythonPath -m pip install --disable-pip-version-check --no-input --quiet -r $requirementsPath
if ($LASTEXITCODE -ne 0) {
    throw "Could not install the pinned PyInstaller build dependencies."
}

& $pythonPath -m PyInstaller --noconfirm --clean --distpath $distPath --workpath $workPath $specPath
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed. See the build log above."
}

$exePath = Join-Path $outputPath "FireWatch.exe"
if (-not (Test-Path -LiteralPath $exePath -PathType Leaf)) {
    throw "PyInstaller completed without producing $exePath."
}
Write-Host "FireWatch build created at: $exePath"

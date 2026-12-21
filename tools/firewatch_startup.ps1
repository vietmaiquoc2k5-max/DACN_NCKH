# Optional, per-user Windows shortcut. No changes unless -Enable or -Disable is supplied.
[CmdletBinding()]
param([switch]$Enable, [switch]$Disable)

$ErrorActionPreference = 'Stop'
if ($Enable -and $Disable) { throw 'Choose only one option.' }
$root = Split-Path -Parent $PSScriptRoot
$launcher = Join-Path $root 'chay_giao_dien_web.bat'
$startup = [Environment]::GetFolderPath('Startup')
if (-not $startup) { throw 'Windows Startup folder unavailable.' }
$path = Join-Path $startup 'FireWatch Dashboard.lnk'
$exists = Test-Path -LiteralPath $path
if (-not ($Enable -or $Disable)) {
    [PSCustomObject]@{ Shortcut = $path; Installed = $exists }
    return
}
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut($path)
if ($exists -and ($link.TargetPath -ne $launcher -or $link.Arguments)) {
    throw 'A different shortcut already exists. No changes made.'
}
if ($Enable) {
    if (-not (Test-Path -LiteralPath $launcher -PathType Leaf)) { throw 'Launcher missing.' }
    $link.TargetPath = $launcher
    $link.WorkingDirectory = $root
    $link.Description = 'FireWatch local dashboard'
    $link.Save()
} elseif ($exists) {
    Remove-Item -LiteralPath $path
}


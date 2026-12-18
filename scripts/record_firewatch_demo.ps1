param(
    [Parameter(Mandatory)][ValidateNotNullOrEmpty()][string]$WindowTitle,
    [Parameter(Mandatory)][ValidateNotNullOrEmpty()][string]$Output,
    [ValidateRange(180,300)][int]$Seconds = 240,
    [switch]$ApprovedWindow
)
$ErrorActionPreference = 'Stop'
if (-not $ApprovedWindow) { throw 'Review and approve the sanitized window before capture.' }
if ([IO.Path]::GetExtension($Output) -ne '.mp4' -or (Test-Path -LiteralPath $Output)) {
    throw 'Choose a new private MP4 path.'
}
Get-Command ffmpeg,ffprobe | Out-Null
& ffmpeg -nostdin -n -f gdigrab -framerate 20 -i "title=$WindowTitle" -t $Seconds -an -vf "pad=ceil(iw/2)*2:ceil(ih/2)*2" -c:v libx264 -pix_fmt yuv420p -movflags +faststart $Output
if ($LASTEXITCODE -ne 0) { throw 'Capture failed.' }
$raw = & ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 $Output
if ($LASTEXITCODE -ne 0) { throw 'Probe failed.' }
$duration = [double]::Parse($raw, [Globalization.CultureInfo]::InvariantCulture)
if (-not ($duration -ge 180 -and $duration -le 300)) { throw 'Duration outside the 3-5 minute requirement.' }
[pscustomobject]@{Seconds=$duration; SHA256=(Get-FileHash -LiteralPath $Output).Hash; Publication='PENDING_REVIEW'}

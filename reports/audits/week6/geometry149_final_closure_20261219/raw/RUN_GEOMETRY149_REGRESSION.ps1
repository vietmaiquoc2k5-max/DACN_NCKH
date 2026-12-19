param([string]$Run = 'TECH_BLOCKERS')
$root = 'D:/DACN_NCKH'
$raw = "$root/reports/audits/week6/geometry149_final_closure_20261219/raw"
$work = "$root/.tools/v106-browser-workspace"
$deadline = (Get-Date).AddMinutes(25)
$ready = if ($Run -eq 'TECH_V7_RETRY') { "$raw/VERIFY_WEEK6_STATUS.exit" } else { "$raw/BENCH_fp16.end" }
while (!(Test-Path -LiteralPath $ready) -and (Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 10
}
if (!(Test-Path -LiteralPath $ready)) { exit 124 }
$fixture = (New-Item -Path "$root/.tools/geometry149-$Run-fixtures" -ItemType Directory -ErrorAction Stop).FullName
Set-Location -LiteralPath $work
$env:PYTHONPATH = "$work;$root/.tools/v105-browser-deps"
$env:GT_STUDIO_CONFIG = $null
$env:GT_STUDIO_PRIVATE_DIR = $null
$env:GT_DFIRE_GEOMETRY_ASSIST = $null
$env:GT_STUDIO_BROWSER_ARTIFACTS = $null
$env:GT_STUDIO_BROWSER = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
$env:GT_DFIRE_BROWSER = $env:GT_STUDIO_BROWSER
$env:TEMP = $fixture
$env:TMP = $fixture
$argsForPytest = @('-B', '-m', 'pytest', '--noconftest', '-p', 'no:cacheprovider', '-v', '-ra', '--tb=long', "--basetemp=$fixture/pytest")
if ($Run -ne 'TECH_V7_RETRY') {
    $argsForPytest += @(
    'tests/test_dfire_v9_2_review.py::TestDFireReview::test_browser_manual_confirm_next_and_restore_position',
    'tests/test_dfire_v9_2_review.py::TestDFireReview::test_commit_visible_when_next_image_cannot_open_and_refresh_does_not_submit',
    'tests/test_dfire_v9_2_review.py::TestDFireReview::test_coordinate_choice_rerun_requires_attestation_for_current_form',
    'tests/test_gt_studio_v61_browser.py::TestStudioBrowserV61::test_legacy_repository_prompts_restart_then_recovers_same_draft',
    'tests/test_gt_studio_v61_browser.py::TestStudioBrowserV61::test_seek_mark_draft_restart_and_reviewer_isolation')
}
$argsForPytest += 'tests/test_week6_v7_browser.py::TestV7PairAccessBrowser::test_reviewer_cannot_export_competing_locked_payload'
$argsForPytest | ConvertTo-Json | Set-Content "$raw/$Run.command.json" -Encoding utf8
git rev-parse HEAD | Set-Content "$raw/$Run.source_baseline"
Get-FileHash -LiteralPath @('tests/test_dfire_v9_2_review.py', 'tests/test_gt_studio_v61_browser.py', 'tests/test_week6_v7_browser.py') | ConvertTo-Json | Set-Content "$raw/$Run.source.json" -Encoding utf8
(Get-Item -LiteralPath $env:GT_STUDIO_BROWSER).VersionInfo.ProductVersion | Set-Content "$raw/$Run.browser"
(Get-Date).ToUniversalTime().ToString('o') | Set-Content "$raw/$Run.start"
& "$root/.venv/Scripts/python.exe" @argsForPytest *> "$raw/$Run.log"
$result = $LASTEXITCODE
$result | Set-Content "$raw/$Run.exit"
(Get-Date).ToUniversalTime().ToString('o') | Set-Content "$raw/$Run.end"
exit $result

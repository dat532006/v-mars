<#
.SYNOPSIS
  Reviewer verification script for the Plan32GB "5 viec" PR.

.DESCRIPTION
  Re-checks, from the repo itself, every factual claim the PR makes. Nothing here
  reads a report and believes it: each check recomputes the number from the
  committed artifact, or from a real command exit code.

  A check that PASSES means "the claim in the PR matches the repo".
  Some checks PASS by confirming something is still BROKEN (E4) - that is on
  purpose. The point is that the PR description is honest, not that everything
  works.

  This script never uploads anything, never touches the network, and never
  writes to the repo.

.PARAMETER SkipTests
  Skip the full pytest run (~2 minutes). Lint and artifact checks still run.

.EXAMPLE
  .\.venv\Scripts\... -- run from the repo root:
  powershell -ExecutionPolicy Bypass -File scripts\review_plan32gb_5tasks.ps1
  powershell -ExecutionPolicy Bypass -File scripts\review_plan32gb_5tasks.ps1 -SkipTests
#>
[CmdletBinding()]
param(
    [switch]$SkipTests
)

$ErrorActionPreference = 'Continue'
$env:PYTHONUTF8 = '1'

$script:Results = New-Object System.Collections.ArrayList

function Add-Result {
    param(
        [string]$Id,
        [string]$Name,
        [bool]$Ok,
        [string]$Detail
    )
    $null = $script:Results.Add([pscustomobject]@{
        Id     = $Id
        Check  = $Name
        Result = $(if ($Ok) { 'PASS' } else { 'FAIL' })
        Detail = $Detail
    })
    $color = $(if ($Ok) { 'Green' } else { 'Red' })
    $tag = $(if ($Ok) { 'PASS' } else { 'FAIL' })
    Write-Host ("  [{0}] {1} {2} - {3}" -f $tag, $Id, $Name, $Detail) -ForegroundColor $color
}

function Get-Sha256 {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return $null }
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLower()
}

function Read-RankedCsv {
    param([string]$Path)
    return Import-Csv -LiteralPath $Path
}

# ---------------------------------------------------------------- preconditions
if (-not (Test-Path '.git')) {
    Write-Host 'Run this from the repository root.' -ForegroundColor Red
    exit 2
}
$py = '.\.venv\Scripts\python.exe'
$ruff = '.\.venv\Scripts\ruff.exe'
foreach ($exe in @($py, $ruff)) {
    if (-not (Test-Path $exe)) {
        Write-Host ("Missing {0}. Create the venv first." -f $exe) -ForegroundColor Red
        exit 2
    }
}

Write-Host ''
Write-Host '=== A. Repo state ===' -ForegroundColor Cyan

$branch = (git branch --show-current)
$head = (git rev-parse --short HEAD)
Write-Host ("  branch={0} head={1}" -f $branch, $head)

git diff --check origin/develop...HEAD | Out-Null
Add-Result 'A1' 'no whitespace errors vs develop' ($LASTEXITCODE -eq 0) ("git diff --check exit {0}" -f $LASTEXITCODE)

$changed = (git diff --name-only origin/develop...HEAD)
$frontendTouched = @($changed | Where-Object { $_ -like 'frontend/*' }).Count
Add-Result 'A2' 'frontend untouched (so no frontend gate is claimed)' ($frontendTouched -eq 0) `
    ("{0} file(s) changed, {1} under frontend/" -f @($changed).Count, $frontendTouched)

Write-Host ''
Write-Host '=== B. Lint / format ===' -ForegroundColor Cyan

& $ruff check backend/ scripts/ pipelines/ tests/ | Out-Null
Add-Result 'B1' 'ruff check' ($LASTEXITCODE -eq 0) ("exit {0}" -f $LASTEXITCODE)

& $ruff format --check backend/ scripts/ tests/ | Out-Null
Add-Result 'B2' 'ruff format --check (the gate that broke CI before)' ($LASTEXITCODE -eq 0) ("exit {0}" -f $LASTEXITCODE)

Write-Host ''
Write-Host '=== C. Tests ===' -ForegroundColor Cyan

& $py -m pytest tests/test_aic_trake_pipeline.py -q | Out-Null
Add-Result 'C1' 'TRAKE pipeline tests' ($LASTEXITCODE -eq 0) ("exit {0}" -f $LASTEXITCODE)

if ($SkipTests) {
    Write-Host '  [SKIP] C2 full pytest (-SkipTests given)' -ForegroundColor Yellow
} else {
    $t0 = Get-Date
    & $py -m pytest -q | Out-Null
    $rc = $LASTEXITCODE
    $secs = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
    Add-Result 'C2' 'full pytest suite' ($rc -eq 0) ("exit {0} in {1}s" -f $rc, $secs)
}

Write-Host ''
Write-Host '=== D. Evidence integrity (every committed artifact) ===' -ForegroundColor Cyan

$manifest = 'runs/EVIDENCE_SHA256.txt'
$okCount = 0; $badCount = 0; $missCount = 0; $bad = @()
foreach ($line in (Get-Content -LiteralPath $manifest -Encoding UTF8)) {
    if ($line -notmatch '^[0-9a-f]{64} \*') { continue }
    $expected = $line.Substring(0, 64)
    $path = $line.Substring(66)
    if (-not (Test-Path -LiteralPath $path)) { $missCount++; $bad += "MISSING $path"; continue }
    $actual = Get-Sha256 $path
    if ($actual -eq $expected) { $okCount++ } else { $badCount++; $bad += "MISMATCH $path" }
}
Add-Result 'D1' 'sha256 of every evidence file (working tree)' (($badCount -eq 0) -and ($missCount -eq 0)) `
    ("{0} ok, {1} mismatched, {2} missing" -f $okCount, $badCount, $missCount)
if ($bad.Count -gt 0) { $bad | ForEach-Object { Write-Host ("      {0}" -f $_) -ForegroundColor Red } }

# D2 is not a duplicate of D1. D1 hashes what is on YOUR disk; D2 hashes what git
# actually stored. They diverge when a path is missing from .gitattributes: git
# normalises CRLF->LF into the blob, so the evidence a reviewer downloads is not
# the evidence that was hashed. That is a real failure this PR hit on CI - see
# the .gitattributes block for Plan32GB. D2 is the platform-independent check and
# is exactly what the "AIC Evidence Tree Integrity" job runs.
$blobOk = 0; $blobBad = 0; $blobMiss = 0; $blobErr = @()
$sha = [System.Security.Cryptography.SHA256]::Create()
foreach ($line in (Get-Content -LiteralPath $manifest -Encoding UTF8)) {
    if ($line -notmatch '^[0-9a-f]{64} \*') { continue }
    $expected = $line.Substring(0, 64)
    $path = $line.Substring(66)
    $tmp = [System.IO.Path]::GetTempFileName()
    cmd /c "git cat-file blob HEAD:`"$path`" > `"$tmp`"" 2>$null
    if ($LASTEXITCODE -ne 0) { $blobMiss++; $blobErr += "NOT IN HEAD $path"; Remove-Item $tmp -Force; continue }
    $bytes = [System.IO.File]::ReadAllBytes($tmp)
    Remove-Item $tmp -Force
    $actual = ([BitConverter]::ToString($sha.ComputeHash($bytes)) -replace '-', '').ToLower()
    if ($actual -eq $expected) { $blobOk++ } else { $blobBad++; $blobErr += "BLOB MISMATCH $path" }
}
Add-Result 'D2' 'sha256 of what git STORED (catches CRLF normalisation)' (($blobBad -eq 0) -and ($blobMiss -eq 0)) `
    ("{0} ok, {1} mismatched, {2} not in HEAD" -f $blobOk, $blobBad, $blobMiss)
if ($blobErr.Count -gt 0) { $blobErr | Select-Object -First 10 | ForEach-Object { Write-Host ("      {0}" -f $_) -ForegroundColor Red } }

Write-Host ''
Write-Host '=== E. TRAKE claims (Viec 3) ===' -ForegroundColor Cyan

$hBase = Get-Sha256 'runs/trake_so400m.csv'
$hRegr = Get-Sha256 'runs/trake_regress.csv'
$hS200 = Get-Sha256 'runs/trake_so400m_s200.csv'

Add-Result 'E1' 'new code at default flags == old code, byte for byte' ($hRegr -eq $hBase) `
    ("regress {0} vs baseline {1}" -f $hRegr.Substring(0, 8), $hBase.Substring(0, 8))

Add-Result 'E2' '--stage1-videos 200 changes nothing (plan proposal was a no-op)' ($hS200 -eq $hBase) `
    ("s200 {0} vs baseline {1}" -f $hS200.Substring(0, 8), $hBase.Substring(0, 8))

$base = Read-RankedCsv 'runs/trake_so400m.csv'
$hedge = Read-RankedCsv 'runs/trake_hedge4.csv'
$dense = Read-RankedCsv 'runs/trake_dense.csv'
$denseR = Read-RankedCsv 'runs/trake_dense_reserve.csv'

$q04Base = @($base | Where-Object { $_.query_id -eq 'r1q04' -and $_.video_id -eq 'L26_V194' })
$q04Hedge = @($hedge | Where-Object { $_.query_id -eq 'r1q04' -and $_.video_id -eq 'L26_V194' })
$q04Slot = $(if ($q04Hedge.Count -gt 0) { ($q04Hedge | Select-Object -First 1).rank } else { 'none' })
Add-Result 'E3' 'r1q04 -> L26_V194 absent by default, present with the new flags' `
    (($q04Base.Count -eq 0) -and ($q04Hedge.Count -gt 0)) `
    ("default {0} rows; hedge4 {1} rows, first slot {2}" -f $q04Base.Count, $q04Hedge.Count, $q04Slot)

$q18Base = @($base | Where-Object { $_.query_id -eq 'r1q18' -and $_.video_id -eq 'L26_V012' })
$q18Hedge = @($hedge | Where-Object { $_.query_id -eq 'r1q18' -and $_.video_id -eq 'L26_V012' })
Add-Result 'E4' 'r1q18 -> L26_V012 STILL MISSING in both (blocker B3 is real, not hidden)' `
    (($q18Base.Count -eq 0) -and ($q18Hedge.Count -eq 0)) `
    ("default {0} rows, hedge4 {1} rows - retrieval failure, not a slot failure" -f $q18Base.Count, $q18Hedge.Count)

$denseVideos = $dense | Group-Object query_id | ForEach-Object { ($_.Group | Select-Object -ExpandProperty video_id -Unique).Count }
$denseMax = ($denseVideos | Measure-Object -Maximum).Maximum
Add-Result 'E5' '--density 3 collapses every query to ONE video (the hedge is deleted)' ($denseMax -eq 1) `
    ("max distinct videos per query = {0} over {1} queries" -f $denseMax, @($denseVideos).Count)

$denseRVideos = $denseR | Group-Object query_id | ForEach-Object { ($_.Group | Select-Object -ExpandProperty video_id -Unique).Count }
$denseRMin = ($denseRVideos | Measure-Object -Minimum).Minimum
Add-Result 'E6' 'a reserve brings the hedge back under --density 3' ($denseRMin -ge 2) `
    ("min distinct videos per query = {0}" -f $denseRMin)

# The corrected claim: slots 1-5 are unchanged, later ranks are NOT.
$sameTop5 = $true; $firstDiffs = @(); $winnerCaps = @()
foreach ($qid in ($base | Select-Object -ExpandProperty query_id -Unique)) {
    $b = @($base | Where-Object { $_.query_id -eq $qid } | Sort-Object { [int]$_.rank })
    $h = @($hedge | Where-Object { $_.query_id -eq $qid } | Sort-Object { [int]$_.rank })
    for ($i = 0; $i -lt 5; $i++) {
        if ($b[$i].video_id -ne $h[$i].video_id -or $b[$i].frame_id -ne $h[$i].frame_id) { $sameTop5 = $false }
    }
    $firstDiff = 0
    for ($i = 0; $i -lt [math]::Min($b.Count, $h.Count); $i++) {
        if ($b[$i].video_id -ne $h[$i].video_id -or $b[$i].frame_id -ne $h[$i].frame_id) { $firstDiff = $i + 1; break }
    }
    $firstDiffs += $firstDiff
    $winner = $h[0].video_id
    $winnerCaps += @($h | Where-Object { $_.video_id -eq $winner }).Count
}
Add-Result 'E7' 'slots 1-5 identical => k=1 and k=5 terms are safe' $sameTop5 `
    ("first differing slot per query: {0}" -f ($firstDiffs -join ','))
Add-Result 'E8' 'winner IS truncated (this is a trade-off, not a free upgrade)' `
    ((($winnerCaps | Measure-Object -Maximum).Maximum) -le 55) `
    ("winner row count per query with the flags: {0}" -f ($winnerCaps -join ','))

Write-Host ''
Write-Host '=== F. Baseline reproduction (Viec 2a) ===' -ForegroundColor Cyan

$scores = Get-Content -LiteralPath 'runs/repro/scores.txt' -Encoding UTF8 -Raw
Add-Result 'F1' 'production config reproduces 0.5240' ($scores -match 'Mean Final Score: 0\.5240') 'runs/repro/scores.txt'
Add-Result 'F2' 'no-chunking config reproduces 0.5040' ($scores -match 'Mean Final Score: 0\.5040') 'runs/repro/scores.txt'
Write-Host '  note: to re-derive these live you need the so400m corpus; this checks the committed eval output.' -ForegroundColor DarkGray

Write-Host ''
Write-Host '=== G. Ground truth honesty (Viec 1 / 2b) ===' -ForegroundColor Cyan

$gtLines = Get-Content -LiteralPath 'data/eval/gt_timestamps_btc_real.jsonl' -Encoding UTF8 | Where-Object { $_.Trim() -ne '' }
$kisOk = 0; $kisBad = 0; $trakeNull = 0; $trakeOther = 0
foreach ($l in $gtLines) {
    $o = $l | ConvertFrom-Json
    if ($o.type -eq 'kis') {
        $hasT = ($null -ne $o.t)
        $hasSrc = ($null -ne $o.t_source) -and ($o.t_source.Trim() -ne '')
        if ($hasT -and $hasSrc) { $kisOk++ } else { $kisBad++ }
    } elseif ($o.type -eq 'trake') {
        $allNull = $true
        foreach ($e in $o.events) { if ($null -ne $e.t) { $allNull = $false } }
        if ($allNull -and ($null -ne $o._blocker)) { $trakeNull++ } else { $trakeOther++ }
    }
}
Add-Result 'G1' 'every KIS row has a timestamp AND a provenance string' ($kisBad -eq 0) `
    ("{0} kis rows ok, {1} missing t or t_source" -f $kisOk, $kisBad)
Add-Result 'G2' 'TRAKE rows are left t=null WITH a written blocker (no guessed GT)' ($trakeOther -eq 0) `
    ("{0} trake rows null+blocker, {1} otherwise" -f $trakeNull, $trakeOther)
Write-Host ('  reality check: {0} KIS rows total - the plan asked for 20-30. Shortfall is blocker B6.' -f $kisOk) -ForegroundColor DarkGray

Write-Host ''
Write-Host '=== H. Submission safety (Viec 4) ===' -ForegroundColor Cyan

$verdict = Get-Content -LiteralPath 'runs/pack_dryrun/pack_verdict.json' -Encoding UTF8 -Raw | ConvertFrom-Json
Add-Result 'H1' 'validator accepted the pack and nothing is missing' `
    (($verdict.validator_valid -eq $true) -and (@($verdict.missing_queries).Count -eq 0)) `
    ("validator_valid={0} missing_queries={1} coverage_ok={2}" -f $verdict.validator_valid, @($verdict.missing_queries).Count, $verdict.coverage_ok)
Write-Host ('  pack_verdict.json says: debug_pack={0}, upload_ready={1}, manifest_is_official={2}' -f `
    $verdict.debug_pack, $verdict.upload_ready, $verdict.manifest_is_official) -ForegroundColor Yellow
Write-Host '  READ THIS: upload_ready=true is a FORMAT verdict only. It is not permission to upload,' -ForegroundColor Yellow
Write-Host '  and official_zip does NOT check frame provenance (see report 5.4). Nothing was uploaded.' -ForegroundColor Yellow

Write-Host ''
Write-Host '=== I. Latency artifacts (Viec 5) ===' -ForegroundColor Cyan

$cli = Get-Content -LiteralPath 'runs/latency/cli_latency.json' -Encoding UTF8 -Raw | ConvertFrom-Json
$badRc = @($cli.stages | Where-Object { $_.rc -ne 0 }).Count
Add-Result 'I1' 'every cold-CLI stage exited 0' ($badRc -eq 0) `
    ("{0} stages, total_wall_s={1}" -f @($cli.stages).Count, $cli.total_wall_s)

$pre = Get-Content -LiteralPath 'runs/latency/precompute_translate.json' -Encoding UTF8 -Raw | ConvertFrom-Json
Add-Result 'I2' 'NMT precompute measured, rc=0' ($pre.rc -eq 0) `
    ("{0} queries, {1}s total, {2}s/query" -f $pre.queries, $pre.wall_s, $pre.s_per_query)

$live = Get-Content -LiteralPath 'runs/latency/bench_livenmt/latency_live_nmt.json' -Encoding UTF8 -Raw | ConvertFrom-Json
$sources = @($live.summary.by_translation_source.PSObject.Properties.Name)
$onlyCache = (($sources.Count -eq 1) -and ($sources[0] -eq 'cache'))
Add-Result 'I3' 'the "live NMT" bench provably did NOT measure live NMT (blocker B9)' $onlyCache `
    ("translation sources seen: {0} - so its p50 is a CACHE number, do not quote it as NMT cost" -f ($sources -join ','))

# ------------------------------------------------------------------- summary
Write-Host ''
Write-Host '=== SUMMARY ===' -ForegroundColor Cyan
$script:Results | Format-Table Id, Result, Check -AutoSize

$failed = @($script:Results | Where-Object { $_.Result -eq 'FAIL' })
if ($failed.Count -eq 0) {
    Write-Host ('All {0} checks passed. The PR description matches the repo.' -f $script:Results.Count) -ForegroundColor Green
    Write-Host ''
    Write-Host 'Still NOT verified by this script - judgement calls for the reviewer:' -ForegroundColor Yellow
    Write-Host '  - B1/B2: there is no TRAKE ground truth, so no TRAKE score exists anywhere.' -ForegroundColor Yellow
    Write-Host '  - B3: r1q18 is still a real retrieval miss (E4 passes by confirming it).' -ForegroundColor Yellow
    Write-Host '  - B5: today numbers are 1.9x slower than the old runbook numbers, cause unknown.' -ForegroundColor Yellow
    Write-Host '  - B7: 4 of the GT rows started from the engine top-1, so 0.8444 is biased upward.' -ForegroundColor Yellow
    exit 0
} else {
    Write-Host ('{0} check(s) FAILED - the PR claims do not match the repo.' -f $failed.Count) -ForegroundColor Red
    exit 1
}

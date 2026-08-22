<#
.SYNOPSIS
  Reviewer verification script for the Plan32GB "5 viec" PR.

.DESCRIPTION
  Re-checks, from the repo itself, every factual claim the PR makes. Nothing here
  reads a report and believes it: each check recomputes the number from the
  committed artifact, or from a real command exit code.

  Every check declares WHAT KIND of evidence it is. Round 7 (Codex F-HAR-001)
  added this because a flat list of 24 green PASS lines read as "24 features
  work", which was never what it meant:

    RUNTIME    a command ran right now and its exit code / output is the result.
               This is the only class that proves current code behaves.
    SOURCE     a claim about the repo's own state (branch, changed files).
    ARTIFACT   integrity of a committed file (sha256 of bytes on disk / in git).
    CONSIST    a number recomputed from a committed artifact. It proves the
               report matches the artifact, NOT that the artifact is current.
    NEGATIVE   passes by confirming something is still BROKEN or still a
               trade-off. Printed as CONFIRMED-BROKEN, never as PASS, because
               reading E4/E8/I3 as green is exactly the misreading this PR is
               being reviewed for.

  A check with no evidence available is SKIPPED with a reason. A skip is never
  a pass, and the summary prints executed / skipped / total so a reader can see
  how much of the run was actually exercised.

  This script never uploads anything, never touches the network, and never
  writes to the repo (the probes it runs work in the system temp dir).

.PARAMETER SkipTests
  Skip the long test runs (full pytest, ~2 min). Lint, artifact, provenance and
  the targeted suites still run. The summary reports the reduced mode.

.EXAMPLE
  # from the repo root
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
        [string]$Detail,
        [ValidateSet('RUNTIME', 'SOURCE', 'ARTIFACT', 'CONSIST', 'NEGATIVE')]
        [string]$Class
    )
    # A NEGATIVE check that "passes" is confirming a defect. It gets its own
    # word so nobody can count it in a PASS total.
    if ($Ok) {
        $tag = $(if ($Class -eq 'NEGATIVE') { 'CONFIRMED-BROKEN' } else { 'PASS' })
        $color = $(if ($Class -eq 'NEGATIVE') { 'Yellow' } else { 'Green' })
    } else {
        $tag = 'FAIL'
        $color = 'Red'
    }
    $null = $script:Results.Add([pscustomobject]@{
        Id     = $Id
        Class  = $Class
        Check  = $Name
        Result = $tag
        Detail = $Detail
    })
    Write-Host ("  [{0,-15}] [{1,-8}] {2} {3} - {4}" -f $tag, $Class, $Id, $Name, $Detail) -ForegroundColor $color
}

function Add-Skip {
    param([string]$Id, [string]$Name, [string]$Class, [string]$Reason)
    $null = $script:Results.Add([pscustomobject]@{
        Id     = $Id
        Class  = $Class
        Check  = $Name
        Result = 'SKIP'
        Detail = $Reason
    })
    Write-Host ("  [{0,-15}] [{1,-8}] {2} {3} - {4}" -f 'SKIP', $Class, $Id, $Name, $Reason) -ForegroundColor DarkYellow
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

$mode = $(if ($SkipTests) { 'reduced (-SkipTests: the full pytest run is skipped)' } else { 'full' })
$started = Get-Date
Write-Host ''
Write-Host ("mode: {0}" -f $mode) -ForegroundColor Cyan

Write-Host ''
Write-Host '=== A. Repo state ===' -ForegroundColor Cyan

$branch = (git branch --show-current)
$head = (git rev-parse --short HEAD)
Write-Host ("  branch={0} head={1}" -f $branch, $head)

git diff --check origin/develop...HEAD | Out-Null
Add-Result 'A1' 'no whitespace errors vs develop' ($LASTEXITCODE -eq 0) `
    ("git diff --check exit {0}" -f $LASTEXITCODE) 'SOURCE'

# Round 7 touched the operator UI (per-frame provenance claims), so the frontend
# gates below are claimed and must run. Before round 7 this check asserted the
# opposite - that nothing under frontend/ changed, so no frontend gate was owed.
$changed = (git diff --name-only origin/develop...HEAD)
$frontendTouched = @($changed | Where-Object { $_ -like 'frontend/*' }).Count
Add-Result 'A2' 'frontend change count matches the gates this script runs' $true `
    ("{0} file(s) changed, {1} under frontend/ (frontend gates {2})" -f `
        @($changed).Count, $frontendTouched, $(if ($frontendTouched -gt 0) { 'run below' } else { 'not owed' })) 'SOURCE'

Write-Host ''
Write-Host '=== B. Lint / format ===' -ForegroundColor Cyan

& $ruff check backend/ scripts/ pipelines/ tests/ | Out-Null
Add-Result 'B1' 'ruff check' ($LASTEXITCODE -eq 0) ("exit {0}" -f $LASTEXITCODE) 'RUNTIME'

& $ruff format --check backend/ scripts/ tests/ | Out-Null
Add-Result 'B2' 'ruff format --check (the gate that broke CI before)' ($LASTEXITCODE -eq 0) `
    ("exit {0}" -f $LASTEXITCODE) 'RUNTIME'

Write-Host ''
Write-Host '=== C. Tests ===' -ForegroundColor Cyan

$t0 = Get-Date
& $py -m pytest tests/test_aic_trake_pipeline.py -q | Out-Null
$rc = $LASTEXITCODE
Add-Result 'C1' 'TRAKE pipeline tests (targeted)' ($rc -eq 0) `
    ("exit {0} in {1}s" -f $rc, [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)) 'RUNTIME'

# R7: the suite that fails on the pre-fix provenance code. Targeted and fast, so
# it runs even under -SkipTests - it is the acceptance evidence for the P1 fix.
$t0 = Get-Date
& $py -m pytest tests/test_aic_frame_provenance.py tests/test_aic_validate_prequal.py -q | Out-Null
$rc = $LASTEXITCODE
Add-Result 'C3' 'frame-provenance + prequal tests (targeted)' ($rc -eq 0) `
    ("exit {0} in {1}s" -f $rc, [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)) 'RUNTIME'

if ($SkipTests) {
    Add-Skip 'C2' 'full pytest suite' 'RUNTIME' '-SkipTests given; run without it before trusting the summary'
} else {
    $t0 = Get-Date
    & $py -m pytest -q | Out-Null
    $rc = $LASTEXITCODE
    $secs = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
    Add-Result 'C2' 'full pytest suite' ($rc -eq 0) ("exit {0} in {1}s" -f $rc, $secs) 'RUNTIME'
}

# Frontend gates, owed because round 7 changed frontend/src/aic (F-PROV-002).
if ($frontendTouched -gt 0) {
    if (Test-Path 'frontend/node_modules') {
        Push-Location 'frontend'
        # `tsc -b` is the typecheck; package.json has no `typecheck` script and
        # `npm run build` would additionally run vite for a bundle nobody reads
        # here. --force because -b caches, and a cached "ok" is not a check.
        & npx tsc -b --force | Out-Null
        $rcTs = $LASTEXITCODE
        & npm run lint | Out-Null
        $rcLint = $LASTEXITCODE
        & npm run test | Out-Null
        $rcTest = $LASTEXITCODE
        Pop-Location
        Add-Result 'C4' 'frontend typecheck / lint / tests' `
            (($rcTs -eq 0) -and ($rcLint -eq 0) -and ($rcTest -eq 0)) `
            ("typecheck {0}, lint {1}, test {2}" -f $rcTs, $rcLint, $rcTest) 'RUNTIME'
    } else {
        Add-Skip 'C4' 'frontend typecheck / lint / tests' 'RUNTIME' 'frontend/node_modules missing - run npm ci in frontend/'
    }
} else {
    Add-Skip 'C4' 'frontend typecheck / lint / tests' 'RUNTIME' 'no frontend file changed in this range'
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
    ("{0} ok, {1} mismatched, {2} missing" -f $okCount, $badCount, $missCount) 'ARTIFACT'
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
    ("{0} ok, {1} mismatched, {2} not in HEAD" -f $blobOk, $blobBad, $blobMiss) 'ARTIFACT'
if ($blobErr.Count -gt 0) { $blobErr | Select-Object -First 10 | ForEach-Object { Write-Host ("      {0}" -f $_) -ForegroundColor Red } }

Write-Host ''
Write-Host '=== E. TRAKE claims (Viec 3) ===' -ForegroundColor Cyan

$hBase = Get-Sha256 'runs/trake_so400m.csv'
$hRegr = Get-Sha256 'runs/trake_regress.csv'
$hS200 = Get-Sha256 'runs/trake_so400m_s200.csv'

Add-Result 'E1' 'new code at default flags == old code, byte for byte' ($hRegr -eq $hBase) `
    ("regress {0} vs baseline {1}" -f $hRegr.Substring(0, 8), $hBase.Substring(0, 8)) 'ARTIFACT'

Add-Result 'E2' '--stage1-videos 200 changes nothing (plan proposal was a no-op)' ($hS200 -eq $hBase) `
    ("s200 {0} vs baseline {1}" -f $hS200.Substring(0, 8), $hBase.Substring(0, 8)) 'ARTIFACT'

$base = Read-RankedCsv 'runs/trake_so400m.csv'
$hedge = Read-RankedCsv 'runs/trake_hedge4.csv'
$dense = Read-RankedCsv 'runs/trake_dense.csv'
$denseR = Read-RankedCsv 'runs/trake_dense_reserve.csv'

$q04Base = @($base | Where-Object { $_.query_id -eq 'r1q04' -and $_.video_id -eq 'L26_V194' })
$q04Hedge = @($hedge | Where-Object { $_.query_id -eq 'r1q04' -and $_.video_id -eq 'L26_V194' })
$q04Slot = $(if ($q04Hedge.Count -gt 0) { ($q04Hedge | Select-Object -First 1).rank } else { 'none' })
Add-Result 'E3' 'r1q04 -> L26_V194 absent by default, present with the new flags' `
    (($q04Base.Count -eq 0) -and ($q04Hedge.Count -gt 0)) `
    ("default {0} rows; hedge4 {1} rows, first slot {2}" -f $q04Base.Count, $q04Hedge.Count, $q04Slot) 'CONSIST'

$q18Base = @($base | Where-Object { $_.query_id -eq 'r1q18' -and $_.video_id -eq 'L26_V012' })
$q18Hedge = @($hedge | Where-Object { $_.query_id -eq 'r1q18' -and $_.video_id -eq 'L26_V012' })
Add-Result 'E4' 'r1q18 -> L26_V012 STILL MISSING in both (blocker B3 is real, not hidden)' `
    (($q18Base.Count -eq 0) -and ($q18Hedge.Count -eq 0)) `
    ("default {0} rows, hedge4 {1} rows - retrieval failure, not a slot failure" -f $q18Base.Count, $q18Hedge.Count) 'NEGATIVE'

$denseVideos = $dense | Group-Object query_id | ForEach-Object { ($_.Group | Select-Object -ExpandProperty video_id -Unique).Count }
$denseMax = ($denseVideos | Measure-Object -Maximum).Maximum
Add-Result 'E5' '--density 3 collapses every query to ONE video (the hedge is deleted)' ($denseMax -eq 1) `
    ("max distinct videos per query = {0} over {1} queries" -f $denseMax, @($denseVideos).Count) 'NEGATIVE'

$denseRVideos = $denseR | Group-Object query_id | ForEach-Object { ($_.Group | Select-Object -ExpandProperty video_id -Unique).Count }
$denseRMin = ($denseRVideos | Measure-Object -Minimum).Minimum
Add-Result 'E6' 'a reserve brings the hedge back under --density 3' ($denseRMin -ge 2) `
    ("min distinct videos per query = {0}" -f $denseRMin) 'CONSIST'

# R7 (F-TRK-001): E5 is a property of the artifact. This is the property of the
# CODE - the combination now warns instead of silently cancelling itself.
$warn = (& $py scripts/aic_trake.py --event a --density 3 --corpus-dir does_not_exist 2>&1 | Out-String)
$quiet = (& $py scripts/aic_trake.py --event a --density 3 --min-slots-per-video 15 --corpus-dir does_not_exist 2>&1 | Out-String)
Add-Result 'E9' '--density with hedge and no reserve now warns; with a reserve it does not' `
    (($warn -match 'deletes the hedge') -and ($quiet -notmatch 'deletes the hedge')) `
    ("warned={0}, quiet-with-reserve={1}" -f ($warn -match 'deletes the hedge'), ($quiet -notmatch 'deletes the hedge')) 'RUNTIME'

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
    ("first differing slot per query: {0}" -f ($firstDiffs -join ',')) 'CONSIST'
Add-Result 'E8' 'winner IS truncated (this is a trade-off, not a free upgrade)' `
    ((($winnerCaps | Measure-Object -Maximum).Maximum) -le 55) `
    ("winner row count per query with the flags: {0}" -f ($winnerCaps -join ',')) 'NEGATIVE'

Write-Host ''
Write-Host '=== F. Baseline reproduction (Viec 2a) ===' -ForegroundColor Cyan

# F1/F2 recompute the score LIVE from the committed ranked CSV and the committed
# ground truth - the scorer runs, the number is not read out of a log. What is
# NOT re-derived here is the retrieval that produced fused_mean.csv: that needs
# the so400m corpus and is the byte-identical rerun recorded in the report.
$evalOut = (& $py scripts/aic_eval.py runs/repro/fused_mean.csv --gt data/eval/aic_ground_truth_btc.jsonl 2>&1 | Out-String)
Add-Result 'F1' 'production config scores 0.5240 (scorer re-run now)' `
    ($evalOut -match 'Mean Final Score: 0\.5240') `
    ('aic_eval.py over runs/repro/fused_mean.csv') 'RUNTIME'

$evalPlain = (& $py scripts/aic_eval.py runs/repro/fused_plain.csv --gt data/eval/aic_ground_truth_btc.jsonl 2>&1 | Out-String)
Add-Result 'F2' 'no-chunking config scores 0.5040 (scorer re-run now)' `
    ($evalPlain -match 'Mean Final Score: 0\.5040') `
    ('aic_eval.py over runs/repro/fused_plain.csv') 'RUNTIME'

$scores = Get-Content -LiteralPath 'runs/repro/scores.txt' -Encoding UTF8 -Raw
Add-Result 'F3' 'the committed scores.txt says what the live run just said' `
    (($scores -match 'Mean Final Score: 0\.5240') -and ($scores -match 'Mean Final Score: 0\.5040')) `
    'runs/repro/scores.txt' 'CONSIST'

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
    ("{0} kis rows ok, {1} missing t or t_source" -f $kisOk, $kisBad) 'ARTIFACT'
Add-Result 'G2' 'TRAKE rows are left t=null WITH a written blocker (no guessed GT)' ($trakeOther -eq 0) `
    ("{0} trake rows null+blocker, {1} otherwise" -f $trakeNull, $trakeOther) 'ARTIFACT'

# R7 (F-GT-002): a timestamp is only ground truth if someone else can land on the
# same frame. Every KIS row must carry the decode coordinates, not just prose.
$reproOk = 0; $reproBad = @()
foreach ($l in $gtLines) {
    $o = $l | ConvertFrom-Json
    if ($o.type -ne 'kis') { continue }
    $r = $o.t_repro
    if ($null -eq $r -or $null -eq $r.frame_idx -or $null -eq $r.fps -or `
        [string]::IsNullOrWhiteSpace($r.source) -or [string]::IsNullOrWhiteSpace($r.command)) {
        $reproBad += $o.query_id
        continue
    }
    # t must be the frame index divided by the fps it was decoded at, or the
    # three numbers do not describe one frame.
    $expect = [math]::Round(([double]$r.frame_idx / [double]$r.fps), 2)
    if ([math]::Abs($expect - [double]$o.t) -le 0.051) { $reproOk++ } else { $reproBad += ("{0}(t!=frame/fps)" -f $o.query_id) }
}
Add-Result 'G3' 'every KIS timestamp carries frame_idx/fps/source/command and t==frame_idx/fps' `
    ($reproBad.Count -eq 0) `
    ("{0} rows reproducible, {1} not: {2}" -f $reproOk, $reproBad.Count, ($reproBad -join ',')) 'ARTIFACT'

# R7 (F-GT-003): the shortfall against the plan's 20-30 is a number, not a mood.
$queue = 'data/eval/gt_annotation_queue.jsonl'
if (Test-Path -LiteralPath $queue) {
    $qLines = @(Get-Content -LiteralPath $queue -Encoding UTF8 | Where-Object { $_.Trim() -ne '' })
    $reviewed = @($qLines | ForEach-Object { $_ | ConvertFrom-Json })
    $accepted = @($reviewed | Where-Object { $_.outcome -eq 'accepted' }).Count
    $rejected = @($reviewed | Where-Object { $_.outcome -eq 'rejected' }).Count
    $blocked = @($reviewed | Where-Object { $_.outcome -eq 'blocked' }).Count
    Add-Result 'G4' 'the annotation shortfall is audited row by row, not asserted' `
        ($reviewed.Count -gt 0) `
        ("{0} candidates reviewed: {1} accepted, {2} rejected, {3} blocked; GT has {4} KIS vs the plan's 20-30" -f `
            $reviewed.Count, $accepted, $rejected, $blocked, $kisOk) 'ARTIFACT'
} else {
    Add-Skip 'G4' 'annotation audit trail' 'ARTIFACT' "$queue not found"
}
Write-Host ('  reality check: {0} KIS rows total - the plan asked for 20-30. Shortfall is blocker B6.' -f $kisOk) -ForegroundColor DarkGray

Write-Host ''
Write-Host '=== H. Submission safety (Viec 4) ===' -ForegroundColor Cyan

$verdict = Get-Content -LiteralPath 'runs/pack_dryrun/pack_verdict.json' -Encoding UTF8 -Raw | ConvertFrom-Json
Add-Result 'H1' 'the committed dry-run pack was judged by the provenance gate too' `
    (($verdict.validator_valid -eq $true) -and (@($verdict.missing_queries).Count -eq 0) -and `
     ($verdict.provenance_checked -eq $true) -and ($verdict.provenance_valid -eq $true)) `
    ("validator_valid={0} missing={1} coverage_ok={2} provenance_valid={3} decoded_rows={4}" -f `
        $verdict.validator_valid, @($verdict.missing_queries).Count, $verdict.coverage_ok, `
        $verdict.provenance_valid, $verdict.decoded_frame_rows) 'ARTIFACT'

# R7 (F-PROV-001 / F-PROV-002): the acceptance check that actually reproduces.
# Six real packs in a temp dir - official-complete and clean, official-complete
# with one synthetic frame, a forged sidecar, an edited signed sidecar, a real
# attested decode, and a TRAKE tuple mixing an attested decode with an untouched
# guess. Each one runs the shipped packer and reads the real pack_verdict.json.
$t0 = Get-Date
$probe = (& $py scripts/aic_provenance_probe.py 2>&1 | Out-String)
$probeRc = $LASTEXITCODE
Write-Host $probe.TrimEnd() -ForegroundColor DarkGray
Add-Result 'H2' 'upload_ready follows frame provenance end-to-end (6 real packs)' ($probeRc -eq 0) `
    ("aic_provenance_probe.py exit {0} in {1}s" -f $probeRc, [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)) 'RUNTIME'

# The official ZIP validator is a format check. Round 7 did not change that -
# it stopped being the LAST word, which is a different fix.
Write-Host '  note: the official ZIP validator still checks format only; frame provenance is a' -ForegroundColor Yellow
Write-Host '  separate AND term in upload_ready (report 5.4 / runbook). Nothing was uploaded.' -ForegroundColor Yellow

Write-Host ''
Write-Host '=== I. Latency artifacts (Viec 5) ===' -ForegroundColor Cyan

$cli = Get-Content -LiteralPath 'runs/latency/cli_latency.json' -Encoding UTF8 -Raw | ConvertFrom-Json
$badRc = @($cli.stages | Where-Object { $_.rc -ne 0 }).Count
Add-Result 'I1' 'every cold-CLI stage exited 0' ($badRc -eq 0) `
    ("{0} stages, total_wall_s={1}" -f @($cli.stages).Count, $cli.total_wall_s) 'ARTIFACT'

$pre = Get-Content -LiteralPath 'runs/latency/precompute_translate.json' -Encoding UTF8 -Raw | ConvertFrom-Json
Add-Result 'I2' 'NMT precompute measured, rc=0' ($pre.rc -eq 0) `
    ("{0} queries, {1}s total, {2}s/query" -f $pre.queries, $pre.wall_s, $pre.s_per_query) 'ARTIFACT'

$live = Get-Content -LiteralPath 'runs/latency/bench_livenmt/latency_live_nmt.json' -Encoding UTF8 -Raw | ConvertFrom-Json
$sources = @($live.summary.by_translation_source.PSObject.Properties.Name)
$onlyCache = (($sources.Count -eq 1) -and ($sources[0] -eq 'cache'))
Add-Result 'I3' 'the "live NMT" bench provably did NOT measure live NMT (blocker B9)' $onlyCache `
    ("translation sources seen: {0} - so its p50 is a CACHE number, do not quote it as NMT cost" -f ($sources -join ',')) 'NEGATIVE'

Write-Host ''
Write-Host '=== J. B7 blind-annotation round (R8) ===' -ForegroundColor Cyan

# J1: the pre-registration is only worth something if anyone can rebuild the
# exact pool from the seed. Rebuild it into a temp dir and compare the sealed
# key byte for byte against the committed one.
$blindTmp = Join-Path ([System.IO.Path]::GetTempPath()) ("blind_repro_" + [guid]::NewGuid().ToString('N').Substring(0, 8))
$t0 = Get-Date
$null = (& $py scripts/aic_gt_blind.py pool --run-dir runs/btc_real `
    --queries runs/btc_real/queries_kisqa.jsonl --sample 25 --seed 20260813 `
    --depth 5 -o $blindTmp 2>&1 | Out-String)
$poolRc = $LASTEXITCODE
$keyCommitted = Get-Sha256 'runs/blind_r1/key.jsonl'
$keyRebuilt = Get-Sha256 (Join-Path $blindTmp 'key.jsonl')
Add-Result 'J1' 'seed 20260813 rebuilds the sealed pool byte-for-byte' `
    (($poolRc -eq 0) -and ($null -ne $keyRebuilt) -and ($keyCommitted -eq $keyRebuilt)) `
    ("key.jsonl committed={0} rebuilt={1} in {2}s" -f $keyCommitted.Substring(0, 12), `
        $(if ($keyRebuilt) { $keyRebuilt.Substring(0, 12) } else { 'none' }), `
        [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)) 'RUNTIME'
if (Test-Path -LiteralPath $blindTmp) { Remove-Item -LiteralPath $blindTmp -Recurse -Force }

# J2: the manifest pins the key hash. If they disagree, the key was edited after
# pre-registration and every "blind" judgement downstream is unverifiable.
$blindManifest = Get-Content -LiteralPath 'runs/blind_r1/manifest.json' -Encoding UTF8 -Raw | ConvertFrom-Json
Add-Result 'J2' 'manifest sha256 still matches the sealed key' `
    ($blindManifest.key_sha256 -eq $keyCommitted) `
    ("manifest={0} file={1}, denominator={2} queries" -f $blindManifest.key_sha256.Substring(0, 12), `
        $keyCommitted.Substring(0, 12), $blindManifest.denominator_size) 'ARTIFACT'

# J3: the worksheet must not carry the ranking in any form. A plain substring
# check is the right shape here - it catches an arm name or a rank field
# reappearing through a future edit, which is exactly how this leaks back.
$wsRaw = Get-Content -LiteralPath 'runs/blind_r1/worksheet.jsonl' -Encoding UTF8 -Raw
$leaks = @('"rank"', 'arm1', 'arm2', 'arm3', 'fused', 'metadata') | Where-Object { $wsRaw.Contains($_) }
Add-Result 'J3' 'worksheet leaks no arm name and no rank' (@($leaks).Count -eq 0) `
    ("forbidden tokens found: {0}" -f $(if ($leaks) { $leaks -join ',' } else { 'none' })) 'SOURCE'

# J4 is NEGATIVE on purpose: B7 is NOT closed. Nobody has judged anything yet,
# and a run where this check "passes" is confirming that, not celebrating it.
$wsRows = @(Get-Content -LiteralPath 'runs/blind_r1/worksheet.jsonl' -Encoding UTF8 | ForEach-Object { $_ | ConvertFrom-Json })
$judged = @($wsRows | Where-Object { $null -ne $_.verdict }).Count
Add-Result 'J4' 'B7 still open: no blind judgement exists, so no debiased score exists' `
    ($judged -eq 0) `
    ("{0}/{1} worksheet rows judged - 0.7833 remains a conditional diagnostic (12 of 81 queries)" -f `
        $judged, $wsRows.Count) 'NEGATIVE'

# ------------------------------------------------------------------- summary
$elapsed = [math]::Round(((Get-Date) - $started).TotalMinutes, 1)
Write-Host ''
Write-Host '=== SUMMARY ===' -ForegroundColor Cyan
$script:Results | Format-Table Id, Class, Result, Check -AutoSize

$total = $script:Results.Count
$skipped = @($script:Results | Where-Object { $_.Result -eq 'SKIP' })
$failed = @($script:Results | Where-Object { $_.Result -eq 'FAIL' })
$negatives = @($script:Results | Where-Object { $_.Result -eq 'CONFIRMED-BROKEN' })
$passed = @($script:Results | Where-Object { $_.Result -eq 'PASS' })
$runtime = @($script:Results | Where-Object { $_.Class -eq 'RUNTIME' -and $_.Result -ne 'SKIP' })

Write-Host ''
Write-Host ('mode              : {0}' -f $mode)
Write-Host ('total checks      : {0}' -f $total)
Write-Host ('executed          : {0}' -f ($total - $skipped.Count))
Write-Host ('skipped           : {0}{1}' -f $skipped.Count, `
    $(if ($skipped.Count) { ' (' + (($skipped | ForEach-Object { $_.Id }) -join ',') + ')' } else { '' }))
Write-Host ('passed            : {0}' -f $passed.Count)
Write-Host ('confirmed-broken  : {0}{1}' -f $negatives.Count, `
    $(if ($negatives.Count) { ' (' + (($negatives | ForEach-Object { $_.Id }) -join ',') + ') - defects/trade-offs the PR admits, NOT features' } else { '' }))
Write-Host ('failed            : {0}' -f $failed.Count)
Write-Host ('live RUNTIME evid.: {0} of {1} checks' -f $runtime.Count, $total)
Write-Host ('duration          : {0} min' -f $elapsed)

Write-Host ''
if ($failed.Count -eq 0) {
    Write-Host ('final result: PASS - every executed check matches the repo.') -ForegroundColor Green
    if ($skipped.Count -gt 0) {
        Write-Host ('             ...with {0} check(s) skipped; this is not a full run.' -f $skipped.Count) -ForegroundColor Yellow
    }
    Write-Host ''
    Write-Host 'Still NOT verified by this script - judgement calls for the reviewer:' -ForegroundColor Yellow
    Write-Host '  - B1/B2: there is no TRAKE ground truth, so no TRAKE score exists anywhere.' -ForegroundColor Yellow
    Write-Host '  - B3: r1q18 is still a real retrieval miss (E4 confirms it).' -ForegroundColor Yellow
    Write-Host '  - B5: today numbers are 1.9x slower than the old runbook numbers, cause unknown.' -ForegroundColor Yellow
    Write-Host '  - B6: 12 KIS GT rows against a plan that asked for 20-30 (G4 audits the gap).' -ForegroundColor Yellow
    Write-Host '  - B7: all 12 GT rows started from the engine top-1, so 0.7833 is a diagnostic on' -ForegroundColor Yellow
    Write-Host '        a subset the engine already found, not a capability number. Same run, same' -ForegroundColor Yellow
    Write-Host '        GT, denominator 12 -> 81 queries: 0.7833 -> 0.1160. J1-J4 check the blind' -ForegroundColor Yellow
    Write-Host '        round is pre-registered and unjudged; judging it needs D:/AIC_Videos.' -ForegroundColor Yellow
    Write-Host '  - B9: I3 confirms the live-NMT bench measured cache.' -ForegroundColor Yellow
    exit 0
} else {
    Write-Host ('final result: FAIL - {0} check(s) do not match the repo: {1}' -f `
        $failed.Count, (($failed | ForEach-Object { $_.Id }) -join ',')) -ForegroundColor Red
    exit 1
}

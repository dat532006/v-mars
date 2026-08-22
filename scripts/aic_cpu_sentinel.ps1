<#
.SYNOPSIS
  Lay mau CPU tung tien trinh trong luc do latency, de quy trach cho cham (B5).

.DESCRIPTION
  B5 mac ket vi mot ly do rat cu the: bench ghi lai *cau nao cham*, con anh chup
  process thi chup *sau khi bench xong*. Hai cai khong noi duoc voi nhau, nen cau
  "screensaver an CPU" mai mai la gia thuyet.

  Script nay lay mau `Get-Process` theo chu ky va ghi ra JSONL co dau thoi gian
  tuyet doi. `aic_service_bench.py` gio cung ghi `started_at` cho tung cau. Ghep
  hai file lai bang `runs/latency/b5_join.py` thi moi cau cham deu chi ra duoc
  dung tien trinh nao dang an CPU tai dung thoi diem do — hoac chung minh la
  khong co tien trinh nao, luc do phai di tim cho khac (nhiet, dien nang, disk).

  Khong phu thuoc psutil (may do khong cai).

.EXAMPLE
  # Cua so 1 — bat sentinel truoc:
  powershell -File scripts\aic_cpu_sentinel.ps1 -OutFile runs\latency\sentinel_run1.jsonl

  # Cua so 2 — chay bench nhu binh thuong; xong thi Ctrl+C sentinel.
  python scripts\aic_service_bench.py --base http://127.0.0.1:8010 ...
#>
[CmdletBinding()]
param(
    # Noi ghi mau. Moi dong la mot lan lay mau (JSONL).
    [Parameter(Mandatory = $true)][string]$OutFile,

    # Giay giua hai lan lay mau. 2s du min de thay dot nhieu keo dai vai giay,
    # va du thua de ban than sentinel khong tro thanh nguon nhieu.
    [double]$IntervalSeconds = 2.0,

    # Chi ghi tien trinh nao an them >= nguong nay (giay CPU) trong ky lay mau.
    # 0.05s/2s ~ 2.5% mot loi. Duoi muc do la nhieu do do, khong phai tin hieu.
    [double]$MinCpuDeltaSeconds = 0.05,

    # Dung tu dong sau ngan nay giay (0 = chay den khi Ctrl+C).
    [int]$MaxSeconds = 0
)

$ErrorActionPreference = 'Stop'

$dir = Split-Path -Parent $OutFile
if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }

$cores = (Get-CimInstance Win32_ComputerSystem).NumberOfLogicalProcessors
Write-Host "[sentinel] $cores logical cores; interval ${IntervalSeconds}s; -> $OutFile"
Write-Host "[sentinel] Ctrl+C de dung."

# Dong dau tien la header: ghi lai chinh may do, vi moi so latency chi co nghia
# khi biet no do tren may nao.
$header = [ordered]@{
    kind               = 'sentinel_header'
    host               = $env:COMPUTERNAME
    logical_cores      = $cores
    cpu                = (Get-CimInstance Win32_Processor | Select-Object -First 1).Name
    total_ram_gb       = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 1)
    interval_seconds   = $IntervalSeconds
    min_cpu_delta_s    = $MinCpuDeltaSeconds
    started_at         = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ss.fffZ')
}
$header | ConvertTo-Json -Compress -Depth 5 | Out-File -FilePath $OutFile -Encoding utf8

$prev = @{}
foreach ($p in Get-Process) {
    if ($null -ne $p.CPU) { $prev[$p.Id] = @{ name = $p.ProcessName; cpu = $p.CPU } }
}
$prevAt = Get-Date
$runStart = Get-Date

while ($true) {
    Start-Sleep -Seconds $IntervalSeconds

    $now = Get-Date
    $wall = ($now - $prevAt).TotalSeconds
    $cur = @{}
    $movers = New-Object System.Collections.ArrayList

    foreach ($p in Get-Process) {
        if ($null -eq $p.CPU) { continue }
        $cur[$p.Id] = @{ name = $p.ProcessName; cpu = $p.CPU }
        if (-not $prev.ContainsKey($p.Id)) { continue }
        $delta = $p.CPU - $prev[$p.Id].cpu
        if ($delta -ge $MinCpuDeltaSeconds) {
            # pscustomobject chu khong phai hashtable: trong PS 5.1,
            # Sort-Object/Measure-Object khong doc duoc khoa cua hashtable nhu
            # thuoc tinh, va se bao "property cannot be found".
            [void]$movers.Add([pscustomobject]@{
                name       = $p.ProcessName
                process_id = $p.Id
                cpu_s      = [math]::Round($delta, 2)
                # Phan tram cua MOT loi. >100 nghia la tien trinh do dang chay
                # nhieu luong — do moi la thu an mat cua bench.
                core_pct   = [math]::Round(100.0 * $delta / $wall, 1)
                ws_mb      = [math]::Round($p.WorkingSet64 / 1MB, 0)
            })
        }
    }

    $busy = 0.0
    foreach ($m in $movers) { $busy += $m.cpu_s }

    $sample = [ordered]@{
        kind          = 'sample'
        at            = $now.ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ss.fffZ')
        window_s      = [math]::Round($wall, 2)
        # Tong CPU cac tien trinh an duoc, quy ra phan tram toan may. Day la con
        # so de doi chieu voi cau cham: neu cau cham trung o cua so co
        # machine_pct cao ma python khong phai thu phan lon, thi thu pham la
        # tien trinh khac.
        machine_pct   = [math]::Round(100.0 * $busy / ($wall * $cores), 1)
        top           = @($movers | Sort-Object -Property cpu_s -Descending | Select-Object -First 8)
    }
    $sample | ConvertTo-Json -Compress -Depth 5 | Out-File -FilePath $OutFile -Append -Encoding utf8

    $topName = if ($sample.top.Count -gt 0) { "$($sample.top[0].name) $($sample.top[0].core_pct)%" } else { '-' }
    Write-Host ("[sentinel] {0}  may={1,5}%  dau bang: {2}" -f $sample.at, $sample.machine_pct, $topName)

    $prev = $cur
    $prevAt = $now

    if ($MaxSeconds -gt 0 -and ((Get-Date) - $runStart).TotalSeconds -ge $MaxSeconds) {
        Write-Host "[sentinel] het $MaxSeconds giay, dung."
        break
    }
}

<#
  Phase 0 cleanup  --  EDI project
  Generated 24 Aug 2026 from a full disk survey. See DOCUMENTATION\CLEANUP_PLAN.md.

  SAFE BY DEFAULT: running this with no arguments only REPORTS. Nothing is touched.
  To actually perform it:      .\cleanup_phase0.ps1 -Execute

  RUN THIS LAST. NF-BoT-IoT-v2 raw is the input to the Phase 1 v2.1 re-sample (D1).
  Frees ~65 GB.  Archives ~200 KB of superseded documentation (moved, never deleted).
  Refuses to run if anything on the KEEP list is missing.
#>
param([switch]$Execute)

$ErrorActionPreference = 'Stop'
$ROOT = 'G:\Rajwardhan Shinde\VIT\TY\Sem 5\EDI'
$DS   = Join-Path $ROOT 'Datasets'
$P0   = Join-Path $ROOT 'DOCUMENTATION\Phase 0'
$ARC  = Join-Path $P0   '_archive'

function Size-Of($p){
  if(-not (Test-Path -LiteralPath $p)){ return 0 }
  $i = Get-Item -LiteralPath $p
  if($i.PSIsContainer){ return (Get-ChildItem -LiteralPath $p -Recurse -File -EA SilentlyContinue |
                                Measure-Object Length -Sum).Sum }
  return $i.Length
}
function GB($b){ '{0,8:N2} GB' -f ($b/1GB) }
function KB($b){ '{0,8:N0} KB' -f ($b/1KB) }

# ---------------------------------------------------------------- KEEP GUARD
# If any of these is missing, something has already gone wrong -- stop.
$KEEP = @(
  "$DS\TON_IOT[USNW]\Processed_datasets\Processed_Network_dataset",  # all 23 shards - Rule 2
  "$DS\BOT_IOT\__Dataset\5%\All features",                           # Bot-IoT 5% subset
  "$DS\IOT_23\sampled",                                              # the IoT-23 data we used
  "$DS\NF_sampled",                                                  # the NF data we used
  "$DS\NF-BoT-IoT-v2",                                               # HELD - thin source pool
  "$DS\UNSW_NB15",
  "$DS\TON_IOT[Kaggle]",
  "$P0\frozen"
)
Write-Host "`n=== KEEP LIST (verified, never touched) ===" -ForegroundColor Green
$missing = @()
foreach($k in $KEEP){
  $ok = Test-Path -LiteralPath $k
  if(-not $ok){ $missing += $k }
  $mark = if($ok){'OK  '}else{'MISS'}
  $col  = if($ok){'Green'}else{'Red'}
  Write-Host ("  [{0}] {1}  {2}" -f $mark,(GB (Size-Of $k)),(Split-Path $k -Leaf)) -ForegroundColor $col
}
if($missing.Count -gt 0){
  Write-Host "`nABORTING - expected data is missing:" -ForegroundColor Red
  $missing | ForEach-Object { Write-Host "   $_" -ForegroundColor Red }
  exit 1
}

# ---------------------------------------------------------------- DELETE LIST
$DELETE = @(
  @{ p="$DS\BOT_IOT\PCAPs";                 why='raw packet captures - never used; live capture is out of project scope' },
  @{ p="$DS\NF-CSE-CIC-IDS2018-v2";         why='raw 3.2 GB - superseded by NF_sampled\NF-CSE-CIC-IDS2018-v2.csv' },
  @{ p="$DS\NF-ToN-IoT-v2";                 why='raw 2.7 GB - superseded by NF_sampled\NF-ToN-IoT-v2.csv' },
  @{ p="$DS\NF-UNSW-NB15-v2";               why='raw 0.4 GB - superseded by NF_sampled\NF-UNSW-NB15-v2.csv' },
  @{ p="$DS\BOT_IOT\__ARGUS";               why='failed-download stubs (_Error.txt)' },
  @{ p="$DS\BOT_IOT\__PCAPs";               why='failed-download stubs (_Error.txt)' },
  @{ p="$DS\BOT_IOT\__Ground Truth";        why='failed-download stubs (_Error.txt)' },
  @{ p="$ROOT\gate1_evidence.html";         why='exact duplicate of Phase 0\evidence\gate1_evidence_v1_superseded.html' },
  # NOTE: NF-BoT-IoT-v2 raw is deliberately ABSENT from this list. It is the input to the v2.1
  #       source re-sample (Phase 1 D1). Do not add it until that re-sample is complete.
  @{ p="$ROOT\gate1_evidence_v2.html";      why='exact duplicate of Phase 0\evidence\gate1_evidence_v2.html' }
)

Write-Host "`n=== DELETE ===" -ForegroundColor Yellow
$delBytes = 0
foreach($d in $DELETE){
  if(Test-Path -LiteralPath $d.p){
    $s = Size-Of $d.p; $delBytes += $s
    Write-Host ("  {0}  {1}" -f (GB $s), (Resolve-Path -LiteralPath $d.p).Path.Replace($ROOT,'.'))
    Write-Host ("             {0}" -f $d.why) -ForegroundColor DarkGray
  } else {
    Write-Host ("  {0,11}  {1}  (already gone)" -f '-', $d.p.Replace($ROOT,'.')) -ForegroundColor DarkGray
  }
}

# IoT-23 raw captures: delete the .log files in the FOLDER ROOT ONLY.
# The sampled\ subfolder must survive - it is what every result used.
$iotRaw = @(Get-ChildItem -LiteralPath "$DS\IOT_23" -File -Filter *.log -EA SilentlyContinue)
$iotBytes = ($iotRaw | Measure-Object Length -Sum).Sum
if($null -eq $iotBytes){ $iotBytes = 0 }
$delBytes += $iotBytes
Write-Host ("  {0}  .\Datasets\IOT_23\*.log  ({1} raw captures, root only)" -f (GB $iotBytes), $iotRaw.Count)
Write-Host  "             superseded by IOT_23\sampled\ - all 22 captures, systematic sample, _sampling_manifest.csv" -ForegroundColor DarkGray

# ---------------------------------------------------------------- ARCHIVE LIST
$ARCHIVE = @(
  # superseded documents (successors in brackets)
  @{ p="$P0\05_VERDICT_AND_DECISION.md";  d='docs'; why='Option A recommendation - dead, guide chose Option B  [09]' },
  @{ p="$P0\10_GATE2_PROBE.md";           d='docs'; why='v1.0 figures, withdrawn dataset  [11]' },
  @{ p="$ROOT\gate1_findings.md";         d='docs'; why='earliest findings draft, pre-v3 numbers  [04, 08]' },
  # superseded evidence pages
  @{ p="$P0\evidence\gate1_evidence_v1_superseded.html"; d='evidence'; why='WRONG numbers - unrepresentative Bot-IoT stand-in' },
  @{ p="$P0\evidence\gate1_evidence_v2.html";            d='evidence'; why='WRONG numbers - deduplicated target bug' },
  @{ p="$P0\evidence\gate1_evidence_v3.html";            d='evidence'; why='3-pair matrix, superseded by the 50-direction matrix' },
  @{ p="$P0\evidence\transfer_matrix_6datasets.html";    d='evidence'; why='6-dataset matrix, superseded' },
  @{ p="$P0\evidence\transfer_matrix_8datasets.html";    d='evidence'; why='v1.0 data  [transfer_matrix_v2.html]' },
  @{ p="$P0\evidence\pair_diagnosis.html";               d='evidence'; why='v1.0 data  [failure_diagnosis.html]' },
  @{ p="$P0\evidence\gate2_probe.html";                  d='evidence'; why='v1.0 data  [failure_diagnosis.html]' }
)
# superseded one-off scripts + their result files
'analyze.py','analyze_fixed.py','analyze_iot23.py','analyze_real.py','baselines.py','boot.py',
'bot_fixed.py','load2.py','load_iot23.py','load_real.py','matched.py','nf39.py','twoway.py',
'unsw.py','fix_baselines.py','run_all30.py','rigour_dt_and_ci.py','full8_matrix.py',
'pair_diagnosis.py','gate2_probe.py','samenet_check.py',
'results_all30_corrected.json','results_bot_fixed.json','results_dt30.json','results_fixed.json',
'results_full8.json','results_matched.json','results_nf39.json','results_nn_probe.json',
'results_pairs.json','results_passes_ci.json','results_samenet.json','results_twoway.json',
'results_unsw.json' | ForEach-Object {
  $ARCHIVE += @{ p="$P0\scripts\$_"; d='scripts'; why='exploratory / pre-v2.0 run' }
}

Write-Host "`n=== ARCHIVE (moved to _archive\, never deleted) ===" -ForegroundColor Cyan
$arcBytes = 0; $arcCount = 0
foreach($a in $ARCHIVE){
  if(Test-Path -LiteralPath $a.p){
    $arcBytes += (Size-Of $a.p); $arcCount++
    Write-Host ("  {0,-14} {1}" -f $a.d, (Split-Path $a.p -Leaf))
  }
}
Write-Host ("  -> {0} items, {1}" -f $arcCount, (KB $arcBytes)) -ForegroundColor Cyan

# ---------------------------------------------------------------- SUMMARY
$before = (Size-Of $ROOT)
Write-Host "`n=== SUMMARY ===" -ForegroundColor White
Write-Host ("  on disk now      {0}" -f (GB $before))
Write-Host ("  to delete        {0}" -f (GB $delBytes)) -ForegroundColor Yellow
Write-Host ("  to archive       {0}   (moved, not deleted)" -f (KB $arcBytes)) -ForegroundColor Cyan
Write-Host ("  after cleanup    {0}" -f (GB ($before - $delBytes))) -ForegroundColor Green

if(-not $Execute){
  Write-Host "`n  DRY RUN - nothing was changed." -ForegroundColor Magenta
  Write-Host "  Re-run with  -Execute  to perform it.`n" -ForegroundColor Magenta
  exit 0
}

# ---------------------------------------------------------------- EXECUTE
Write-Host "`n--- EXECUTING ---" -ForegroundColor Red
New-Item -ItemType Directory -Force -Path "$ARC\docs","$ARC\evidence","$ARC\scripts" | Out-Null

foreach($a in $ARCHIVE){
  if(Test-Path -LiteralPath $a.p){
    Move-Item -LiteralPath $a.p -Destination (Join-Path $ARC $a.d) -Force
    Write-Host ("  archived  {0}" -f (Split-Path $a.p -Leaf)) -ForegroundColor Cyan
  }
}
# provenance note so nobody wonders what _archive is
@"
# _archive

Superseded Phase 0 material, moved here 24 Aug 2026 by cleanup_phase0.ps1.

NOTHING HERE IS CURRENT. Do not cite any figure from these files.

They are retained because 07_CHANGELOG.md references them as the record of numbers that were
measured, found wrong, and corrected. Deleting them would turn that audit trail into
unverifiable assertions.

docs/      superseded documents - successors are 09 and 11
evidence/  superseded result pages - current ones are failure_diagnosis.html,
           transfer_matrix_v2.html and guide_briefing.html
scripts/   exploratory and pre-v2.0 scripts - current ones are rebuild_ton23.py,
           rerun_matrix_v2.py, diagnose_failures.py, nn_recipe_test.py, samenet_check_v2.py

See DOCUMENTATION\CLEANUP_PLAN.md for the full rationale.
"@ | Set-Content -LiteralPath "$ARC\README.md" -Encoding UTF8

# rename the stale loader so nobody can import it (00_INDEX used to say "import this")
$edi = Join-Path $P0 'scripts\edi_data.py'
if(Test-Path -LiteralPath $edi){
  Move-Item -LiteralPath $edi -Destination (Join-Path $P0 'scripts\edi_data_v1_superseded.py') -Force
  Write-Host "  renamed   edi_data.py -> edi_data_v1_superseded.py" -ForegroundColor Cyan
}

foreach($d in $DELETE){
  if(Test-Path -LiteralPath $d.p){
    Remove-Item -LiteralPath $d.p -Recurse -Force
    Write-Host ("  deleted   {0}" -f $d.p.Replace($ROOT,'.')) -ForegroundColor Yellow
  }
}
foreach($f in $iotRaw){
  Remove-Item -LiteralPath $f.FullName -Force
}
Write-Host ("  deleted   .\Datasets\IOT_23\*.log ({0} files)" -f $iotRaw.Count) -ForegroundColor Yellow

# ---------------------------------------------------------------- VERIFY
Write-Host "`n=== POST-CLEANUP VERIFICATION ===" -ForegroundColor Green
$fail = $false
foreach($k in $KEEP){
  $ok = Test-Path -LiteralPath $k
  if(-not $ok){ $fail = $true }
  Write-Host ("  [{0}] {1}  {2}" -f $(if($ok){'OK  '}else{'GONE'}),(GB (Size-Of $k)),(Split-Path $k -Leaf)) `
             -ForegroundColor $(if($ok){'Green'}else{'Red'})
}
$shards = @(Get-ChildItem -LiteralPath "$DS\TON_IOT[USNW]\Processed_datasets\Processed_Network_dataset" -Filter 'Network_dataset_*.csv').Count
Write-Host ("  TON_IoT shards present: {0} / 23  {1}" -f $shards, $(if($shards -eq 23){'OK'}else{'*** RULE 2 VIOLATION ***'})) `
           -ForegroundColor $(if($shards -eq 23){'Green'}else{'Red'})
if($shards -ne 23){ $fail = $true }

$after = (Size-Of $ROOT)
Write-Host ("`n  freed {0}   ({1} -> {2})" -f (GB ($before-$after)), (GB $before), (GB $after)) -ForegroundColor Green
if($fail){ Write-Host "`n  *** VERIFICATION FAILED - tell Member A before doing anything else ***`n" -ForegroundColor Red; exit 1 }
Write-Host "  Cleanup complete and verified.`n" -ForegroundColor Green

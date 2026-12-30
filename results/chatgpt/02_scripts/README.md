# EDI rerun scripts

Use a fresh directory outside EDI and copy this script directory there first. Run the commands below in PowerShell from the original EDI directory, with the external directory assigned to $work. Only the original Python environment and input files are needed. These commands are sequential. The recorded run ran one copy on each of two logical CPUs. No command needs GPU access.

```powershell
$py = (Resolve-Path '.venv/Scripts/python.exe').Path
$env:TF_USE_LEGACY_KERAS = '1'
$env:CUDA_VISIBLE_DEVICES = '-1'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
(Get-Process -Id $PID).ProcessorAffinity = 1
function Invoke-EdiRerunStep {
    param([string]$ScriptName, [string[]]$Arguments)
    & $py -B -u (Join-Path $work $ScriptName) @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Failed $ScriptName" }
}
Invoke-EdiRerunStep 'setup.py'
Invoke-EdiRerunStep 'core.py' @('ORIGINAL')
foreach ($mode in 'REMOVED','REPAIRED') {
    Invoke-EdiRerunStep 'repair.py' @($mode)
}
foreach ($mode in 'REMOVED','REPAIRED') {
    Invoke-EdiRerunStep 'neural.py' @($mode,'full','0','3')
    Invoke-EdiRerunStep 'robust.py' @($mode)
}
Invoke-EdiRerunStep 'independent.py'
Invoke-EdiRerunStep 'summarize.py'
```

- setup.py skips the named exclusions, metadata, caches and links. core.py checks the selected Phase 3 measurements and repair.py rebuilds each of six input pools from the original external copy. The active file names stay the same. The original manifest identifies base provenance only. The changed pool counts are in rerun/changes.json.
- neural.py delegates fitting and conversion to the copied project modules, with a faster threshold calculation. robust.py invokes the existing offline test harness with the fixed grid. It retains raw detector decisions for the cross-check and records per-variant summaries and generator state. The offline records are for this isolated benchmark only.
- independent.py checks the selected tree comparison without importing the project or the other rerun scripts. summarize.py writes heads.json and 02_all_cells.csv outside EDI. It checks the independent comparison, keeps Bot-IoT outcomes fixed and reconstructs pairings by target.
- draft.py followed by polish.py renders the accompanying report from heads.json and the CSV. Its interpretation is specific to this completed run. Review it before using with different results. Training seeds alone cannot guarantee identical TensorFlow outputs.
- To resume in the same external directory, repeat the interrupted step and subsequent steps using the same inputs and seed range. An interrupted neural sweep restarts at the last incomplete parent. Never mix changed parameters or inputs with existing checkpoints. The supplied report and CSV need no changes to reproduce the run.


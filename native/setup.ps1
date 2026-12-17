# Talk kit setup and launcher (Windows). Double-click setup.bat in the kit folder; it runs this.
# First run: checks this computer, recommends how to do speech to text, installs what that needs, then opens the show.
# Later runs: skips straight to opening the show (add -Reconfigure to choose again).
param([switch]$Reconfigure)
$ErrorActionPreference = "Stop"
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$Kit = Split-Path -Parent $Here
$Venv = Join-Path $Here ".venv"
$Py = Join-Path $Venv "Scripts\python.exe"
$MachineFile = Join-Path $Here "machine.json"
Write-Host ""
Write-Host "  ===  Talk kit  ===" -ForegroundColor Cyan

function Find-Python {
    foreach ($v in "3.12", "3.11", "3.10") { try { $p = & py "-$v" -c "import sys;print(sys.executable)" 2>$null; if ($LASTEXITCODE -eq 0 -and $p) { return $p.Trim() } } catch {} }
    try { $p = & python -c "import sys;print(sys.executable if (3,10)<=sys.version_info[:2]<=(3,12) else '')" 2>$null; if ($p) { return $p.Trim() } } catch {}
    return $null
}

# ---- 1. What is this computer? ----
$gpus = @(Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue | ForEach-Object { $_.Name })
$nvidiaName = ($gpus | Where-Object { $_ -match "NVIDIA" } | Select-Object -First 1)
$hasSmi = $false; try { & nvidia-smi -L *> $null; $hasSmi = ($LASTEXITCODE -eq 0) } catch {}
$ramGb = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
$cores = (Get-CimInstance Win32_Processor | Measure-Object -Property NumberOfLogicalProcessors -Sum).Sum
Write-Host ("  Graphics: " + ($(if ($gpus) { $gpus -join " + " } else { "unknown" })))
Write-Host ("  Memory:   $ramGb GB  |  Processor threads: $cores")

$machine = $null
if ((Test-Path $MachineFile) -and (Test-Path $Py) -and -not $Reconfigure) {
    $machine = Get-Content $MachineFile -Raw | ConvertFrom-Json
    Write-Host ("  Using the setup chosen before: " + $machine.label + "   (run setup.bat reconfigure to change it)") -ForegroundColor DarkGray
}

if (-not $machine) {
    # ---- 2. Recommend an option ----
    if ($nvidiaName -and $hasSmi) { $rec = "1" } elseif ($ramGb -ge 8) { $rec = "2" } else { $rec = "3" }
    Write-Host ""
    Write-Host "  How should the presenter view turn your voice into text (for voice cues and rehearsals)?"
    Write-Host ("   1  Whisper on the NVIDIA graphics card  - fastest, free, works offline" + $(if ($nvidiaName) { "  ($nvidiaName)" } else { "  (no NVIDIA card found)" }))
    Write-Host  "   2  Whisper on the processor            - free, works offline, a little slower"
    Write-Host  "   3  Cloud only (ElevenLabs Scribe)       - smallest install, needs internet and an ElevenLabs key"
    if ($nvidiaName -and -not $hasSmi) { Write-Host "   (An NVIDIA card is present but its driver tools aren't: update the NVIDIA driver to use option 1.)" -ForegroundColor Yellow }
    $choice = Read-Host "  Choose 1, 2 or 3 (Enter = $rec, recommended for this computer)"
    if (-not $choice) { $choice = $rec }
    switch ($choice) {
        "1" { $machine = [ordered]@{ engine = "whisper"; device = "cuda"; model = "small.en"; label = "Whisper on the NVIDIA GPU (small.en)" } }
        "2" { $machine = [ordered]@{ engine = "whisper"; device = "cpu"; model = $(if ($cores -ge 8) { "base.en" } else { "tiny.en" }); label = "" }
              $machine.label = "Whisper on the processor (" + $machine.model + ")" }
        default { $machine = [ordered]@{ engine = "none"; device = "none"; model = ""; label = "Cloud speech to text (ElevenLabs Scribe)" } }
    }

    # ---- 3. Python and packages ----
    $base = Find-Python
    if (-not $base) {
        Write-Host "  Python 3.10 to 3.12 is needed and isn't installed." -ForegroundColor Yellow
        $ok = Read-Host "  Install Python 3.12 now with winget? (Y/n)"
        if ($ok -eq "" -or $ok -match "^[yY]") { winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements; $base = Find-Python }
        if (-not $base) { Write-Host "  Install Python 3.12 from python.org (tick 'Add to PATH'), then run setup.bat again." -ForegroundColor Red; Read-Host "  Press Enter to close"; exit 1 }
    }
    if (-not (Test-Path $Py)) { Write-Host "  Creating a private Python environment for the kit..."; & $base -m venv $Venv }
    & $Py -m pip install --upgrade pip --quiet --disable-pip-version-check
    $pkgs = @("numpy")
    if ($machine.engine -eq "whisper") { $pkgs += "faster-whisper" }
    if ($machine.device -eq "cuda") { $pkgs += @("nvidia-cublas-cu12", "nvidia-cudnn-cu12==9.*") }
    Write-Host ("  Installing: " + ($pkgs -join ", ") + "  (a few minutes the first time)")
    & $Py -m pip install --quiet --disable-pip-version-check @pkgs
    if ($LASTEXITCODE -ne 0) { Write-Host "  Package install failed (see above). Check the internet connection and run setup.bat again." -ForegroundColor Red; Read-Host "  Press Enter to close"; exit 1 }

    # ---- 4. Keep a copy of the speech model in the kit, so the show never needs the internet on the day ----
    if ($machine.engine -eq "whisper") {
        $dest = Join-Path $Here ("models\" + $machine.model)
        if (-not (Test-Path (Join-Path $dest "model.bin"))) {
            Write-Host ("  Downloading the speech model (" + $machine.model + ") into the kit folder...")
            & $Py -c "import sys; from faster_whisper.utils import download_model; download_model(sys.argv[1], output_dir=sys.argv[2])" $machine.model $dest
        }
    }
    [System.IO.File]::WriteAllText($MachineFile, ($machine | ConvertTo-Json))   # no BOM
    Write-Host ("  Set up: " + $machine.label) -ForegroundColor Green
}

# ---- 5. Start the server and open both windows ----
Write-Host ""
if ($nvidiaName) { Write-Host "  The show window will be drawn on the NVIDIA card ($nvidiaName)." -ForegroundColor Green }
& $Py (Join-Path $Here "server.py") --open present

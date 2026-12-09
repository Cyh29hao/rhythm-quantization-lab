param(
    [string]$GhdlExe = $env:GHDL_EXE,
    [string]$DiamondRoot = $env:DIAMOND_ROOT,
    [int]$OracleCount = 70
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    if (-not $GhdlExe) {
        $ghdlCommand = Get-Command ghdl.exe -ErrorAction SilentlyContinue
        if ($ghdlCommand) { $GhdlExe = $ghdlCommand.Source }
    }
    if (-not $GhdlExe -or -not (Test-Path -LiteralPath $GhdlExe)) {
        throw 'GHDL not found. Pass -GhdlExe or set GHDL_EXE.'
    }
    $pythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
    if (-not $pythonCommand) { throw 'python.exe not found.' }

    Write-Host '[1/5] Regenerating the 981-word EBR program ROM and 768-word scratch RAM.'
    & $pythonCommand.Source -B 'evidence/sw3-nonuniform/assemble_fitter.py'
    if ($LASTEXITCODE -ne 0) { throw 'Assembler/generator failed.' }

    Write-Host '[2/5] Running the 1,000-case Q16/floating-point reference comparison.'
    & $pythonCommand.Source -B 'evidence/sw3-nonuniform/fixed_point_reference.py'
    if ($LASTEXITCODE -ne 0) { throw 'Q16/floating-point reference comparison failed.' }

    Write-Host '[3/5] Running the generated-bytecode VM regression.'
    & $pythonCommand.Source -B 'evidence/sw3-nonuniform/test_nobp_microcode.py'
    if ($LASTEXITCODE -ne 0) { throw 'Generated-bytecode VM regression failed.' }

    Write-Host '[4/5] Running the six existing GHDL regression benches.'
    & (Join-Path $root 'sim/run_sim.ps1') -GhdlExe $GhdlExe

    Write-Host "[5/5] Running $OracleCount seeded RTL/oracle recordings, then Diamond mapping/P&R/timing/JEDEC."
    & $pythonCommand.Source -B 'evidence/sw3-nonuniform/check_rtl.py' --count $OracleCount --show-latency --ghdl $GhdlExe
    if ($LASTEXITCODE -ne 0) { throw 'Randomized GHDL/oracle comparison failed.' }

    & (Join-Path $PSScriptRoot 'build.ps1') -DiamondRoot $DiamondRoot

    $jedec = Join-Path $root 'build/impl1/lab5_impl1.jed'
    if (-not (Test-Path -LiteralPath $jedec)) { throw 'JEDEC output is missing.' }
    Write-Host ''
    Write-Host 'ALL SOFTWARE AND DIAMOND CHECKS PASSED.' -ForegroundColor Green
    Write-Host "JEDEC: $jedec"
    Write-Host 'Next: open Diamond Programmer, program this candidate copy, run Erase/Program/Verify, then listen to the board.'
    Write-Host 'The eight-LED stable baseline archive was not modified.'
} finally {
    Pop-Location
}

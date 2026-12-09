param(
    [Parameter(Mandatory = $true)][string]$ProjectRoot,
    [Parameter(Mandatory = $true)][string]$CandidateRtl,
    [Parameter(Mandatory = $true)][string]$CandidateAssembler,
    [Parameter(Mandatory = $true)][string]$CandidateSha256File,
    [string]$GhdlExe = $env:GHDL_EXE,
    [string]$DiamondRoot = $env:DIAMOND_ROOT,
    [int]$OracleCount = 70
)

$ErrorActionPreference = 'Stop'

function Require-Path([string]$Path, [string]$Description) {
    if (-not (Test-Path -LiteralPath $Path)) {
        throw "$Description not found: $Path"
    }
}

function Read-ResourceSummary([string]$MrpPath) {
    if (-not (Test-Path -LiteralPath $MrpPath)) {
        Write-Host "No mapping report found at $MrpPath"
        return $null
    }
    $mrp = Get-Content -LiteralPath $MrpPath -Raw
    $lut = [regex]::Match($mrp, 'Number of LUT4s:\s*(\d+)\s+out of\s+(\d+)')
    $ebr = [regex]::Match($mrp, 'Number of block RAMs:\s*(\d+)\s+out of\s+(\d+)')
    $reg = [regex]::Match($mrp, 'Number of registers:\s*(\d+)\s+out of\s+(\d+)')
    $slice = [regex]::Match($mrp, 'Number of SLICEs:\s*(\d+)\s+out of\s+(\d+)')
    if (-not $lut.Success -or -not $ebr.Success) {
        throw "Could not parse LUT4/EBR resource counts from $MrpPath"
    }
    $registers = $null
    $registerLimit = $null
    $slices = $null
    $sliceLimit = $null
    if ($reg.Success) {
        $registers = [int]$reg.Groups[1].Value
        $registerLimit = [int]$reg.Groups[2].Value
    }
    if ($slice.Success) {
        $slices = [int]$slice.Groups[1].Value
        $sliceLimit = [int]$slice.Groups[2].Value
    }
    return [pscustomobject]@{
        LutUsed = [int]$lut.Groups[1].Value
        LutLimit = [int]$lut.Groups[2].Value
        EbrUsed = [int]$ebr.Groups[1].Value
        EbrLimit = [int]$ebr.Groups[2].Value
        Registers = $registers
        RegisterLimit = $registerLimit
        Slices = $slices
        SliceLimit = $sliceLimit
    }
}

$ProjectRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
$CandidateRtl = (Resolve-Path -LiteralPath $CandidateRtl).Path
$CandidateAssembler = (Resolve-Path -LiteralPath $CandidateAssembler).Path
$CandidateSha256File = (Resolve-Path -LiteralPath $CandidateSha256File).Path

$required = @(
    'CANDIDATE_SHA256.txt',
    'baseline/lab5_sw3_8led_verified.zip',
    'rtl/rhythm_fit.vhd',
    'sim/run_sim.ps1',
    'tools/build.ps1',
    'tools/build.tcl',
    'evidence/sw3-nonuniform/check_rtl.py',
    'evidence/sw3-nonuniform/fixed_point_reference.py'
)
foreach ($relative in $required) {
    Require-Path (Join-Path $ProjectRoot $relative) "Candidate project component"
}

$backup = Join-Path $ProjectRoot 'rtl/rhythm_fit.pre-qr50.vhd'
if (Test-Path -LiteralPath $backup) {
    throw "QR50 backup already exists ($backup). Use a fresh extracted candidate copy; this script will not overwrite a previous experiment."
}

$hashLine = Get-Content -LiteralPath $CandidateSha256File | Where-Object { $_.Trim() } | Select-Object -First 1
$expectedHash = ([regex]::Match($hashLine, '^[0-9a-fA-F]{64}')).Value.ToLowerInvariant()
if (-not $expectedHash) {
    throw "Could not read a SHA-256 from $CandidateSha256File"
}
$actualHash = (Get-FileHash -LiteralPath $CandidateRtl -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actualHash -ne $expectedHash) {
    throw "Candidate RTL SHA-256 mismatch. Expected $expectedHash; got $actualHash"
}

if (-not $GhdlExe) {
    $ghdlCommand = Get-Command ghdl.exe -ErrorAction SilentlyContinue
    if ($ghdlCommand) { $GhdlExe = $ghdlCommand.Source }
}
if (-not $GhdlExe -or -not (Test-Path -LiteralPath $GhdlExe)) {
    throw 'GHDL not found. Pass -GhdlExe or set GHDL_EXE.'
}
$pythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
if (-not $pythonCommand) {
    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
}
if (-not $pythonCommand) { throw 'python.exe/python not found.' }

$deviceProject = Get-Content -LiteralPath (Join-Path $ProjectRoot 'build/lab5.ldf') -Raw
if ($deviceProject -notmatch 'LCMXO2-4000HC-4MG132C') {
    throw 'The project target is not LCMXO2-4000HC-4MG132C; refusing to build the wrong device.'
}

Push-Location $ProjectRoot
try {
    Write-Host '[1/5] Preserve the pre-QR50 candidate RTL and overlay the exact CI-tested source.'
    Copy-Item -LiteralPath (Join-Path $ProjectRoot 'rtl/rhythm_fit.vhd') -Destination $backup
    Copy-Item -LiteralPath $CandidateRtl -Destination (Join-Path $ProjectRoot 'rtl/rhythm_fit.vhd') -Force
    Copy-Item -LiteralPath $CandidateAssembler -Destination (Join-Path $ProjectRoot 'evidence/sw3-nonuniform/assemble_fitter_qr50.py') -Force
    Copy-Item -LiteralPath $CandidateSha256File -Destination (Join-Path $ProjectRoot 'evidence/sw3-nonuniform/qr50-rtl.sha256') -Force
    $overlayHash = (Get-FileHash -LiteralPath (Join-Path $ProjectRoot 'rtl/rhythm_fit.vhd') -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($overlayHash -ne $expectedHash) { throw 'RTL hash changed during overlay.' }

    Write-Host '[2/5] Re-run the Q16 reference comparison.'
    & $pythonCommand.Source -B 'evidence/sw3-nonuniform/fixed_point_reference.py'
    if ($LASTEXITCODE -ne 0) { throw 'Q16/floating-point reference comparison failed.' }

    Write-Host '[3/5] Run all six project GHDL regression benches.'
    & (Join-Path $ProjectRoot 'sim/run_sim.ps1') -GhdlExe $GhdlExe

    Write-Host "[4/5] Run $OracleCount seeded QR50 RTL/floating-oracle recordings."
    & $pythonCommand.Source -B 'evidence/sw3-nonuniform/check_rtl.py' --count $OracleCount --show-latency --ghdl $GhdlExe
    if ($LASTEXITCODE -ne 0) { throw 'Seeded GHDL/oracle comparison failed.' }

    Write-Host '[5/5] Run Diamond mapping, place-and-route, timing and JEDEC export.'
    $buildError = $null
    try {
        & (Join-Path $ProjectRoot 'tools/build.ps1') -DiamondRoot $DiamondRoot
    } catch {
        $buildError = $_
    }

    $mrpPath = Join-Path $ProjectRoot 'build/impl1/lab5_impl1.mrp'
    $twrPath = Join-Path $ProjectRoot 'build/impl1/lab5_impl1.twr'
    $jedecPath = Join-Path $ProjectRoot 'build/impl1/lab5_impl1.jed'
    $resources = Read-ResourceSummary $mrpPath

    if ($resources) {
        Write-Host ("Diamond resources: LUT4 {0}/{1}; EBR {2}/{3}; registers {4}/{5}; SLICE {6}/{7}" -f $resources.LutUsed, $resources.LutLimit, $resources.EbrUsed, $resources.EbrLimit, $resources.Registers, $resources.RegisterLimit, $resources.Slices, $resources.SliceLimit)
    }

    if ($buildError) {
        throw "Diamond build failed: $buildError"
    }
    if (-not $resources) { throw 'Diamond did not produce a readable mapping report.' }
    if ($resources.LutUsed -gt 4320 -or $resources.EbrUsed -gt 10) {
        throw "Resource acceptance failed: LUT4 must be <=4320 and EBR <=10."
    }
    Require-Path $twrPath 'Diamond timing report'
    if (-not (Select-String -LiteralPath $twrPath -SimpleMatch 'Timing errors: 0 (setup), 0 (hold)')) {
        throw "12 MHz timing did not pass; inspect $twrPath"
    }
    Require-Path $jedecPath 'Fresh JEDEC output'

    $jedecHash = (Get-FileHash -LiteralPath $jedecPath -Algorithm SHA256).Hash.ToLowerInvariant()
    $resultPath = Join-Path $ProjectRoot 'evidence/sw3-nonuniform/qr50-diamond-acceptance.txt'
    $result = @(
        'QR50 local Diamond acceptance record',
        "Date: $((Get-Date).ToString('o'))",
        "Device: LCMXO2-4000HC-4MG132C",
        "Candidate RTL SHA-256: $actualHash",
        "LUT4: $($resources.LutUsed)/$($resources.LutLimit)",
        "EBR: $($resources.EbrUsed)/$($resources.EbrLimit)",
        "Registers: $($resources.Registers)/$($resources.RegisterLimit)",
        "SLICE: $($resources.Slices)/$($resources.SliceLimit)",
        'Timing: 0 setup / 0 hold errors at the project 12 MHz constraint',
        "JEDEC: $jedecPath",
        "JEDEC SHA-256: $jedecHash",
        'Physical board: NOT YET TESTED; no programming was attempted.'
    )
    [System.IO.File]::WriteAllLines($resultPath, $result, [System.Text.Encoding]::UTF8)

    Write-Host ''
    Write-Host 'QR50 PASSED local GHDL, seeded RTL/oracle, Diamond resource and timing checks.' -ForegroundColor Green
    Write-Host "Candidate RTL SHA-256: $actualHash"
    Write-Host "JEDEC SHA-256: $jedecHash"
    Write-Host "Acceptance record: $resultPath"
    Write-Host 'No board programming was attempted. Keep the eight-LED baseline archive as rollback.'
} finally {
    Pop-Location
}

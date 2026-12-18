$ErrorActionPreference = 'Stop'
$work = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $work | Out-Null
Push-Location $work
try {
    Push-Location "$PSScriptRoot\dashboard"
    try {
        npm.cmd ci --no-audit --no-fund
        if ($LASTEXITCODE) { throw "npm ci failed" }
        npm.cmd run build
        if ($LASTEXITCODE) { throw "Dashboard build failed" }
    } finally { Pop-Location }
    python -m venv env
    if ($LASTEXITCODE) { throw "Python 3.12 x64 required" }
    $py = Join-Path $work 'env\Scripts\python.exe'
    Invoke-WebRequest 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip' -OutFile python.zip
    if ((Get-FileHash python.zip).Hash -ne '4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3') { throw 'Invalid Python archive' }
    & $py -m pip download --only-binary=:all: --no-deps -r "$PSScriptRoot\requirements.txt" -d wheels
    if ($LASTEXITCODE) { throw "Wheel download failed" }
    mkdir win | Out-Null
    Write-Host 'Compiling SAR.exe'
    if ($env:GITHUB_ACTIONS -eq 'true') {
        $vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
        $vs = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
        $vc = Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat'
        Copy-Item "$PSScriptRoot\launcher.c" .
        Set-Content -Encoding ascii -Path compile.cmd -Value @(
            "call `"$vc`" || exit /b 1",
            'cl /nologo /O1 /MT launcher.c user32.lib /Fe:win\SAR.exe /link /SUBSYSTEM:WINDOWS'
        )
        & .\compile.cmd
    } else {
        & $py -m pip install ziglang==0.13.0
        if ($LASTEXITCODE) { throw "Zig install failed" }
        & $py -m ziglang cc -target x86_64-windows-gnu -Os -s '-Wl,--subsystem,windows' "$PSScriptRoot\launcher.c" -o win/SAR.exe
    }
    if ($LASTEXITCODE) { throw "Compile failed" }
    Write-Host "Installing portable runtime"
    & $py "$PSScriptRoot\pack.py"
    if ($LASTEXITCODE) { throw "Packaging failed" }
    Write-Host "Checking browser and YOLO26n"
    & .\win\runtime\python.exe -c "from app import browser,Detector; print(browser()); Detector()"
    if ($LASTEXITCODE) { throw "Smoke test failed" }
    Write-Host "Compressing portable package"
    & $py -m zipfile -c "$PSScriptRoot\SAR-Windows-x64.zip" win
    if ($LASTEXITCODE) { throw "Zip failed" }
} finally { Pop-Location }

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Check {
    if ($LASTEXITCODE -ne 0) {
        throw "Build step failed."
    }
}

if (-not (Test-Path .venv)) {
    py -3 -m venv .venv
    Check
}

$python = ".\.venv\Scripts\python.exe"

& $python -m pip install -r requirements.txt pyinstaller
Check

& $python -m unittest discover -s tests -t .
Check

& $python -m PyInstaller --noconfirm --clean --noconsole --name VEYRA --icon app\assets\logo.ico `
    --version-file installer\version_info.txt `
    --add-data "app\db\schema.sql;app\db" `
    --add-data "app\assets;app\assets" `
    --collect-all winrt.windows.applicationmodel `
    main.py
Check

$test = Start-Process dist\VEYRA\VEYRA.exe -ArgumentList "--selftest" -Wait -PassThru

Get-Content selftest.log

if ($test.ExitCode -ne 0) {
    throw "The packaged app failed its self-test."
}

$iscc = @(
    "$env:ProgramFiles\Inno Setup 7\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $iscc) {
    throw "Inno Setup 6 or 7 could not be found."
}

& $iscc installer\VEYRA.iss
Check

Write-Host "Done: installer\output\VEYRA-Setup-1.0.0.exe"

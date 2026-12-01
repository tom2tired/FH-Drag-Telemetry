# Builds FH Drag Telemetry: .exe (PyInstaller), installer (Inno Setup) and portable ZIP into .\release
# Usage: right-click -> "Run with PowerShell", or:  powershell -ExecutionPolicy Bypass -File build.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$py = Join-Path $PSScriptRoot ".build-venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Host "Creating build environment (.build-venv) ..."
    py -3.14 -m venv .build-venv
    & $py -m pip install --disable-pip-version-check -q pyinstaller==6.22.3 pillow==13.0.0
}
$iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"

$version = (Select-String -Path "fh_drag_overlay.py" -Pattern '^VERSION = "(.+)"').Matches[0].Groups[1].Value
$name = "FH Drag Telemetry"
$file = "FH_Drag_Telemetry_$version"
Write-Host "Building $name $version"

# 1) self-test - never ship broken timing
& $py fh_drag_overlay.py --selftest | Select-Object -Last 1
if ($LASTEXITCODE -ne 0) { throw "Self-test failed" }

# 2) icon + Windows version resource
& $py tools\make_icon.py
$v = $version.Split(".") + @("0")
$vt = "($($v[0]), $($v[1]), $($v[2]), 0)"
@"
VSVersionInfo(
  ffi=FixedFileInfo(filevers=$vt, prodvers=$vt, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'FH Drag Telemetry'),
      StringStruct('FileDescription', '$name - drag racing timer overlay'),
      StringStruct('FileVersion', '$version'),
      StringStruct('InternalName', '$name'),
      StringStruct('LegalCopyright', 'MIT License'),
      StringStruct('OriginalFilename', '$name.exe'),
      StringStruct('ProductName', '$name'),
      StringStruct('ProductVersion', '$version')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"@ | Set-Content -Encoding utf8 build_version_info.txt

# 3) PyInstaller (one-folder build: starts faster and triggers fewer antivirus false positives than one-file)
& $py -m PyInstaller --noconfirm --clean --windowed --name $name `
    --icon assets\app.ico --version-file build_version_info.txt `
    --add-data "fh6_autos.tsv;." --add-data "assets\app.ico;assets" `
    --hidden-import overlay_ui --hidden-import win_tray `
    --exclude-module PIL --exclude-module numpy --exclude-module unittest --exclude-module pydoc `
    fh_drag_overlay.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

# 4) release folder
if (Test-Path release) { Remove-Item release -Recurse -Force }
New-Item -ItemType Directory release | Out-Null
$docs = "READ ME FIRST.txt", "README.md", "ANLEITUNG.md", "CHANGELOG.md", "LICENSE.txt", "THIRD_PARTY_NOTICES.txt"

# portable ZIP
$stage = "build\portable\$name"
if (Test-Path "build\portable") { Remove-Item "build\portable" -Recurse -Force }
New-Item -ItemType Directory $stage | Out-Null
Copy-Item "dist\$name\*" $stage -Recurse
Copy-Item $docs $stage
Compress-Archive -Path $stage -DestinationPath "release\${file}_Portable.zip"

# installer, packed into the main download ZIP together with the quick-start guide
if (Test-Path $iscc) {
    if (Test-Path "build\installer") { Remove-Item "build\installer" -Recurse -Force }
    & $iscc /Q "/DAppVersion=$version" installer.iss
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed" }
    $dl = "build\download"
    if (Test-Path $dl) { Remove-Item $dl -Recurse -Force }
    New-Item -ItemType Directory $dl | Out-Null
    Copy-Item "build\installer\${file}_Setup.exe", "READ ME FIRST.txt", "LICENSE.txt" $dl
    Compress-Archive -Path "$dl\*" -DestinationPath "release\$file.zip"
} else {
    Write-Warning "Inno Setup 6 not found - installer skipped"
}

# Nexus texts and media
Copy-Item nexus "release\nexus" -Recurse
Write-Host ""
Write-Host "Done. Files in .\release:"
Get-ChildItem release -Recurse -File | ForEach-Object { "{0,10:N0} KB  {1}" -f ($_.Length / 1KB), $_.FullName.Substring((Resolve-Path release).Path.Length + 1) }

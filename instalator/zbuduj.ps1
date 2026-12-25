# Układa pliki i buduje instalator. Uruchamia to GitHub Actions na Windowsie (.github/workflows/instalator.yml).
param([Parameter(Mandatory)][string]$Python, [switch]$Test)
$ErrorActionPreference = 'Stop'
$tu = $PSScriptRoot; $repo = Split-Path $tu; $pliki = "$tu\pliki"
function Sprawdz($co) { if ($LASTEXITCODE) { throw "$co`: kod $LASTEXITCODE" } }
Remove-Item $pliki, "$tu\wynik" -Recurse -Force -ErrorAction SilentlyContinue
New-Item $pliki -ItemType Directory | Out-Null

# aplikacja, z numerem wersji wpisanym przez git archive
git -C $repo archive --format=zip -o "$tu\app.zip" HEAD; Sprawdz 'git archive'
Expand-Archive "$tu\app.zip" "$tu\wynik\app"
Copy-Item "$tu\wynik\app\*.py", "$tu\wynik\app\wersja.txt" $pliki
$wersja = (Get-Content "$pliki\wersja.txt" -Raw).Trim()
if ($wersja -notmatch '^[0-9a-f]{40}$') { throw "Zła wersja: $wersja" }
# bez numeru aktualizator milczy; inaczej zastąpiłby wersję testową zwykłą, z main
if ($Test) { Set-Content "$pliki\wersja.txt" "test $wersja" }

# pełny Python z python.org, podpisany przez Python Software Foundation
$podpis = Get-AuthenticodeSignature "$Python\python.exe"
if ($podpis.Status -ne 'Valid' -or $podpis.SignerCertificate.Subject -notmatch 'Python Software Foundation') { throw "To nie jest Python z python.org: $($podpis.Status)" }
robocopy $Python "$pliki\python" /E /NFL /NDL /NJH /NJS /XD "$Python\Lib\test" "$Python\Lib\idlelib" "$Python\Lib\site-packages" "$Python\Scripts" "$Python\Doc" "$Python\Tools" "$Python\include" "$Python\libs" __pycache__ /XF *.pdb *_d.* NEWS.txt "python-3*.exe" | Out-Null
if ($LASTEXITCODE -ge 8) { throw 'robocopy' }
& "$pliki\python\python.exe" -c "import ssl, tkinter, venv, ensurepip, ctypes, sqlite3"; Sprawdz 'Python w paczce'
Get-ChildItem "$pliki\python" -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force

# okno
& "$pliki\python\python.exe" -B -c "import sys; sys.path.insert(0, sys.argv[1]); import skrot; open(sys.argv[2], 'wb').write(skrot.IKONA)" $repo "$tu\ikona.ico"; Sprawdz 'ikona'
Get-ChildItem "$pliki\python" -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
dotnet build "$tu\okno\Kinomat.csproj" -c Release -o "$tu\wynik\okno" "-p:Test=$([int][bool]$Test)"; Sprawdz 'dotnet build'
foreach ($f in 'Kinomat.exe', 'Kinomat.exe.config', 'Microsoft.Web.WebView2.Core.dll', 'Microsoft.Web.WebView2.WinForms.dll') { Copy-Item "$tu\wynik\okno\$f" $pliki }
Copy-Item (Get-ChildItem "$tu\wynik\okno" -Recurse -Filter WebView2Loader.dll | Where-Object { $_.FullName -notmatch 'x86|arm64' } | Select-Object -First 1).FullName $pliki

Get-ChildItem $pliki -Recurse -File | Sort-Object Length -Descending | Select-Object -First 15 | ForEach-Object { '{0,8:n1} MB  {1}' -f ($_.Length / 1MB), $_.FullName.Substring($pliki.Length) }
$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 7\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { choco install innosetup -y --no-progress; Sprawdz 'choco'; $iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" }
$opcje = @("/DWersja=$(Get-Date -Format yyyy.M.d)"); if ($Test) { $opcje += '/DTest' }
& $iscc @opcje "$tu\kinomat.iss"; Sprawdz 'iscc'
Get-ChildItem "$tu\*instalator.exe" | Select-Object Name, Length

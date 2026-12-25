; Instalator Komado: aplikacja razem z Pythonem, dla bieżącego użytkownika, bez praw administratora.
; Pliki .py leżą luzem obok Komado.exe i folderu python, bo podmienia je aktualizator w aplikacji (aktualizacja.py).
; Budowanie: .github/workflows/instalator.yml układa pliki w "pliki" i uruchamia iscc.

; iscc /DTest: osobna wersja testowa, która stoi obok zwykłej. Te same stałe są w okno\Komado.cs i okno.py.

#define Nazwa "Komado"
#ifdef Test
  #define Folder "Komado Test"
  #define Wpis "Komado (wersja testowa)"
  #define Id "KomadoTest"
  #define Autostart "KomadoTest"
  #define Protokol "komado-test"
  #define Dane "Komado Test"
  #define Port "8775"
  #define Plik "Komado-Test-instalator"
#else
  #define Folder "Komado"
  #define Wpis "Komado"
  #define Id "Komado"
  #define Autostart "StremioPicker"
  #define Protokol "komado"
  #define Dane "stremiopobieracz"
  #define Port "8765"
  #define Plik "Komado-instalator"
#endif

[Setup]
; nie zmieniać: po tym Windows poznaje, że to ta sama aplikacja
#ifdef Test
AppId={{B7D1F2A4-52C8-4E0B-8F3E-0A6C9D4E7F12}
#else
AppId={{6C0E7C1B-3F0A-4B5E-9C7B-5B1D0C2E8A41}
#endif
AppName={#Nazwa}
AppVersion={#Wersja}
AppVerName={#Nazwa}
AppPublisher=blakee200
AppPublisherURL=https://github.com/blakee200/stremiopobieracz
DefaultDirName={localappdata}\Programs\{#Folder}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
DisableWelcomePage=yes
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableFinishedPage=yes
UsePreviousAppDir=no
CloseApplications=no
WizardStyle=modern
SetupIconFile=ikona.ico
UninstallDisplayIcon={app}\Komado.exe
UninstallDisplayName={#Wpis}
OutputDir=.
OutputBaseFilename={#Plik}
Compression=lzma2/max
SolidCompression=yes

[Languages]
Name: "pl"; MessagesFile: "compiler:Languages\Polish.isl"

[Messages]
#ifdef Test
  #define Opis "To osobna wersja do sprawdzenia. Stanie obok Twojego Kinomatu i niczego w nim nie zmieni: dostanie kopię ustawień i historii."
#else
  #define Opis "Jeśli masz już Kinomat albo Komado, ustawienia, historia i kolejka zostaną."
#endif
pl.ReadyLabel1={#Nazwa} zainstaluje się razem ze wszystkim, czego potrzebuje, i otworzy we własnym oknie.
pl.ReadyLabel2a={#Opis}%n%nKliknij „Instaluj”.
pl.ReadyLabel2b={#Opis}%n%nKliknij „Instaluj”.

[InstallDelete]
; resztki po poprzedniej wersji Pythona
Type: filesandordirs; Name: "{app}\python"
#ifndef Test
; ikona z czasów, gdy aplikacja nazywała się Kinomat
Type: files; Name: "{userdesktop}\Kinomat.lnk"
#endif

[Files]
Source: "pliki\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{userprograms}\{#Nazwa}"; Filename: "{app}\Komado.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\{#Nazwa}"; Filename: "{app}\Komado.exe"; WorkingDir: "{app}"

[Registry]
; kliknięte powiadomienie otwiera okno, a nie przeglądarkę
Root: HKCU; Subkey: "Software\Classes\{#Protokol}"; ValueType: string; ValueData: "URL:{#Nazwa}"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\{#Protokol}"; ValueType: string; ValueName: "URL Protocol"; ValueData: ""
Root: HKCU; Subkey: "Software\Classes\{#Protokol}\shell\open\command"; ValueType: string; ValueData: """{app}\Komado.exe"" ""%1"""
; start z Windowsem ustawia aplikacja (skrot.py), a odinstalowanie go usuwa
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "{#Autostart}"; Flags: uninsdeletevalue dontcreatekey

[Run]
Filename: "{app}\Komado.exe"; WorkingDir: "{app}"; Flags: nowait

[UninstallDelete]
; pliki podmienione przez aktualizator i __pycache__
Type: filesandordirs; Name: "{app}"
#ifdef Test
; kopia ustawień; kopie zapasowe napisów poprawionych w wersji testowej zostają
Type: files; Name: "{localappdata}\{#Dane}\*"
Type: filesandordirs; Name: "{localappdata}\{#Dane}\okno"
Type: filesandordirs; Name: "{localappdata}\{#Dane}\notatki"
Type: filesandordirs; Name: "{localappdata}\{#Dane}\miniatury"
Type: filesandordirs; Name: "{localappdata}\{#Dane}\katalog"
Type: filesandordirs; Name: "{localappdata}\{#Dane}\plakaty"
Type: filesandordirs; Name: "{localappdata}\{#Dane}\mangi-rozpakowane"
Type: filesandordirs; Name: "{localappdata}\{#Dane}\pdfium-*"
Type: dirifempty; Name: "{localappdata}\{#Dane}"
Type: filesandordirs; Name: "{localappdata}\{#Dane}.kopia"
#endif

[Code]
function Zapytaj(Port, Metoda, Sciezka: String; var Kod: Integer; var Tresc: String): Boolean;
var
  H: Variant;
begin
  Result := False;
  try
    H := CreateOleObject('WinHttp.WinHttpRequest.5.1');
    H.SetProxy(1);      { bez serwera proxy: pytamy ten komputer }
    H.SetTimeouts(2000, 2000, 5000, 15000);
    H.Open(Metoda, 'http://127.0.0.1:' + Port + Sciezka, False);
    H.SetRequestHeader('X-Picker', '1');
    H.Send('');
    Kod := H.Status;
    Tresc := H.ResponseText;
    Result := True;
  except
  end;
end;

function Blad(Tresc: String): String;
var
  P: Integer;
begin
  Result := 'Nie udało się zamknąć działającego Komado. Wyłącz je przy zegarze albo w Ustawieniach i spróbuj ponownie.';
  P := Pos('"error": "', Tresc);
  if P > 0 then
  begin
    Result := Copy(Tresc, P + 10, Length(Tresc));
    Result := Copy(Result, 1, Pos('"}', Result) - 1);
    StringChangeEx(Result, '\"', '"', True);
  end;
end;

{ Działająca kopia trzyma port i pliki. Prosimy ją o zamknięcie, a gdy coś pobiera, odmawia i podaje powód. -> '' = zamknięta }
function Zamknij(Port: String): String;
var
  Kod, I: Integer;
  Tresc: String;
begin
  Result := '';
  if not Zapytaj(Port, 'GET', '/api/update', Kod, Tresc) then
    Exit;
  if (Kod <> 200) or (Pos('"autostart"', Tresc) = 0) then
  begin
    Result := 'Inny program zajmuje port ' + Port + ', którego używa Komado. Zamknij go i spróbuj ponownie.';
    Exit;
  end;
  if not Zapytaj(Port, 'POST', '/api/quit', Kod, Tresc) or (Kod <> 200) then
  begin
    Result := Blad(Tresc);
    Exit;
  end;
  for I := 1 to 60 do
  begin
    Sleep(500);
    if not Zapytaj(Port, 'GET', '/api/update', Kod, Tresc) then
    begin
      Sleep(2000);      { proces kończy się chwilę po zwolnieniu portu }
      Exit;
    end;
  end;
  Result := Blad('');
end;

{ Ikona w zasobniku trzyma Komado.exe }
procedure ZamknijOkno(Id, Folder: String);
var
  Kod, I: Integer;
begin
  if not CheckForMutexes(Id + '-okno') then
    Exit;
  Exec(ExpandConstant('{localappdata}\Programs\') + Folder + '\Komado.exe', '--koniec', '', SW_HIDE, ewWaitUntilTerminated, Kod);
  for I := 1 to 20 do
  begin
    Sleep(500);
    if not CheckForMutexes(Id + '-okno') then
      Exit;
  end;
end;

#ifndef Test
{ Zwykła wersja zastępuje testową. Jej dane odkładamy dla aplikacji (okno.py, przejmij_testowa), a resztę usuwa jej własny
  odinstalowujący. Ma to samo „Komado” na pulpicie, więc musi skończyć, zanim powstaną nowe ikony. }
function UsunTestowa: String;
var
  Kod, I: Integer;
  Folder, Dane, Odlozone: String;
begin
  Result := '';
  Folder := ExpandConstant('{localappdata}\Programs\Komado Test');
  if not FileExists(Folder + '\unins000.exe') then
    Exit;
  Result := Zamknij('8775');
  if Result <> '' then
    Exit;
  ZamknijOkno('KomadoTest', 'Komado Test');
  Dane := ExpandConstant('{localappdata}\Komado Test');
  Odlozone := ExpandConstant('{localappdata}\{#Dane}\z-wersji-testowej');
  ForceDirectories(ExtractFileDir(Odlozone));
  if DirExists(Dane) then
    for I := 1 to 20 do
    begin
      if RenameFile(Dane, Odlozone) then
        Break;
      Sleep(500);      { okno zwalnia swoje pliki chwilę po zamknięciu }
    end;
  if DirExists(Dane) then
    Exit;      { bez kopii danych niczego nie usuwamy: wersja testowa zostaje obok }
  Exec(Folder + '\unins000.exe', '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART', '', SW_HIDE, ewWaitUntilTerminated, Kod);
  for I := 1 to 60 do
  begin
    if not DirExists(Folder) then
      Exit;
    Sleep(500);
  end;
end;
#endif

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := Zamknij('{#Port}');
  if Result = '' then
    ZamknijOkno('{#Id}', '{#Folder}');
#ifndef Test
  if Result = '' then
    Result := UsunTestowa;
#endif
end;

function InitializeUninstall: Boolean;
var
  Powod: String;
begin
  Powod := Zamknij('{#Port}');
  Result := Powod = '';
  if Result then
    ZamknijOkno('{#Id}', '{#Folder}')
  else
    SuppressibleMsgBox(Powod, mbError, MB_OK, IDOK);
end;

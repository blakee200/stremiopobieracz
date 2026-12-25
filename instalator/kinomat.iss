; Instalator Kinomatu: aplikacja razem z Pythonem, dla bieżącego użytkownika, bez praw administratora.
; Pliki .py leżą luzem obok Kinomat.exe i folderu python, bo podmienia je aktualizator w aplikacji (aktualizacja.py).
; Budowanie: .github/workflows/instalator.yml układa pliki w "pliki" i uruchamia iscc.

; iscc /DTest: osobna wersja testowa, która stoi obok zwykłej. Te same stałe są w okno\Kinomat.cs i okno.py.

#ifdef Test
  #define Nazwa "Kinomat Test"
  #define Id "KinomatTest"
  #define Autostart "KinomatTest"
  #define Protokol "kinomat-test"
  #define Dane "Kinomat Test"
  #define Port "8775"
  #define Plik "Kinomat-Test-instalator"
#else
  #define Nazwa "Kinomat"
  #define Id "Kinomat"
  #define Autostart "StremioPicker"
  #define Protokol "kinomat"
  #define Dane "stremiopobieracz"
  #define Port "8765"
  #define Plik "Kinomat-instalator"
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
DefaultDirName={localappdata}\Programs\{#Nazwa}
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
UninstallDisplayIcon={app}\Kinomat.exe
UninstallDisplayName={#Nazwa}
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
  #define Opis "Jeśli masz już Kinomat, ustawienia, historia i kolejka zostaną."
#endif
pl.ReadyLabel1={#Nazwa} zainstaluje się razem ze wszystkim, czego potrzebuje, i otworzy we własnym oknie.
pl.ReadyLabel2a={#Opis}%n%nKliknij „Instaluj”.
pl.ReadyLabel2b={#Opis}%n%nKliknij „Instaluj”.

[InstallDelete]
; resztki po poprzedniej wersji Pythona
Type: filesandordirs; Name: "{app}\python"

[Files]
Source: "pliki\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{userprograms}\{#Nazwa}"; Filename: "{app}\Kinomat.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\{#Nazwa}"; Filename: "{app}\Kinomat.exe"; WorkingDir: "{app}"

[Registry]
; kliknięte powiadomienie otwiera okno, a nie przeglądarkę
Root: HKCU; Subkey: "Software\Classes\{#Protokol}"; ValueType: string; ValueData: "URL:{#Nazwa}"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\{#Protokol}"; ValueType: string; ValueName: "URL Protocol"; ValueData: ""
Root: HKCU; Subkey: "Software\Classes\{#Protokol}\shell\open\command"; ValueType: string; ValueData: """{app}\Kinomat.exe"" ""%1"""
; start z Windowsem ustawia aplikacja (skrot.py), a odinstalowanie go usuwa
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "{#Autostart}"; Flags: uninsdeletevalue dontcreatekey

[Run]
Filename: "{app}\Kinomat.exe"; WorkingDir: "{app}"; Flags: nowait

[UninstallDelete]
; pliki podmienione przez aktualizator i __pycache__
Type: filesandordirs; Name: "{app}"
#ifdef Test
; kopia ustawień; kopie zapasowe napisów poprawionych w wersji testowej zostają
Type: files; Name: "{localappdata}\{#Dane}\*"
Type: filesandordirs; Name: "{localappdata}\{#Dane}\okno"
Type: filesandordirs; Name: "{localappdata}\{#Dane}\notatki"
Type: filesandordirs; Name: "{localappdata}\{#Dane}\miniatury"
Type: dirifempty; Name: "{localappdata}\{#Dane}"
Type: filesandordirs; Name: "{localappdata}\{#Dane}.kopia"
#endif

[Code]
function Zapytaj(Metoda, Sciezka: String; var Kod: Integer; var Tresc: String): Boolean;
var
  H: Variant;
begin
  Result := False;
  try
    H := CreateOleObject('WinHttp.WinHttpRequest.5.1');
    H.SetProxy(1);      { bez serwera proxy: pytamy ten komputer }
    H.SetTimeouts(2000, 2000, 5000, 15000);
    H.Open(Metoda, 'http://127.0.0.1:{#Port}' + Sciezka, False);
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
  Result := 'Nie udało się zamknąć działającego Kinomatu. Wyłącz go przy zegarze albo w Ustawieniach i spróbuj ponownie.';
  P := Pos('"error": "', Tresc);
  if P > 0 then
  begin
    Result := Copy(Tresc, P + 10, Length(Tresc));
    Result := Copy(Result, 1, Pos('"}', Result) - 1);
    StringChangeEx(Result, '\"', '"', True);
  end;
end;

{ Działająca kopia trzyma port i pliki. Prosimy ją o zamknięcie, a gdy coś pobiera, odmawia i podaje powód. -> '' = zamknięta }
function Zamknij: String;
var
  Kod, I: Integer;
  Tresc: String;
begin
  Result := '';
  if not Zapytaj('GET', '/api/update', Kod, Tresc) then
    Exit;
  if (Kod <> 200) or (Pos('"autostart"', Tresc) = 0) then
  begin
    Result := 'Inny program zajmuje port {#Port}, którego używa Kinomat. Zamknij go i spróbuj ponownie.';
    Exit;
  end;
  if not Zapytaj('POST', '/api/quit', Kod, Tresc) or (Kod <> 200) then
  begin
    Result := Blad(Tresc);
    Exit;
  end;
  for I := 1 to 60 do
  begin
    Sleep(500);
    if not Zapytaj('GET', '/api/update', Kod, Tresc) then
    begin
      Sleep(2000);      { proces kończy się chwilę po zwolnieniu portu }
      Exit;
    end;
  end;
  Result := Blad('');
end;

{ Ikona w zasobniku trzyma Kinomat.exe }
procedure ZamknijOkno;
var
  Kod, I: Integer;
begin
  if not CheckForMutexes('{#Id}-okno') then
    Exit;
  Exec(ExpandConstant('{localappdata}\Programs\{#Nazwa}\Kinomat.exe'), '--koniec', '', SW_HIDE, ewWaitUntilTerminated, Kod);
  for I := 1 to 20 do
  begin
    Sleep(500);
    if not CheckForMutexes('{#Id}-okno') then
      Exit;
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := Zamknij;
  if Result = '' then
    ZamknijOkno;
end;

function InitializeUninstall: Boolean;
var
  Powod: String;
begin
  Powod := Zamknij;
  Result := Powod = '';
  if Result then
    ZamknijOkno
  else
    SuppressibleMsgBox(Powod, mbError, MB_OK, IDOK);
end;

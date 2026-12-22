# stremiopobieracz

Lokalna aplikacja na Windows i macOS (Intel oraz Apple Silicon, np. M2): wyszukujesz film lub serial, widzisz listę streamów ze swoich dodatków Stremio, klikasz jeden i pobierasz go do wybranego folderu.

## Uruchomienie

Potrzebujesz [Pythona](https://www.python.org/downloads/) 3.9 lub nowszego. Stremio na komputerze jest potrzebne tylko do torrentów bez Real-Debrid.

**Windows:** kliknij dwukrotnie `start.bat`.

**macOS:** otwórz Terminal, wpisz `bash ` (ze spacją), przeciągnij do okna plik `start.command` i naciśnij Enter. Dwukrotne kliknięcie pliku pobranego z internetu macOS zwykle blokuje. Możesz je odblokować w Ustawieniach systemowych → Prywatność i ochrona → „Otwórz mimo to”.

Aplikacja otworzy się w przeglądarce pod adresem `http://127.0.0.1:8765`. W sekcji „Dodatki” wklej link do manifestu dodatku ze Stremio. Nie zamykaj okna terminala podczas pobierania.

## Dźwięk i napisy

Kolumny „Dźwięk” i „Napisy” są rozpoznawane z opisu i nazwy pliku. „Nie podano” znaczy, że opis nic o tym nie mówi, a nie że ich brakuje. Pole „Tylko polskie” zostawia streamy, w których rozpoznano polski dźwięk lub napisy.

## Real-Debrid

Gdy pliku nie ma jeszcze w Real-Debrid, dodatek podsuwa krótki filmik zastępczy. Aplikacja go nie zapisuje, tylko sprawdza co 30 sekund (do godziny), czy prawdziwy plik jest gotowy, i wtedy zaczyna pobieranie.

## Ważne

- Link do dodatku może zawierać prywatny klucz (np. do Real-Debrid). Na Windowsie aplikacja szyfruje go kontem Windows i trzyma poza swoim folderem, w `%LOCALAPPDATA%\stremiopobieracz`. Na macOS zapisuje go w Pęku kluczy. Nie wysyłaj tego linku nikomu.
- Transmisji HLS (`.m3u8`) i linków zewnętrznych nie da się pobrać.
- Pobieraj tylko treści, do których masz prawo. Pobierając torrent, jednocześnie go udostępniasz.

# stremiopobieracz

Lokalna aplikacja na Windows: wyszukujesz film lub serial, widzisz listę streamów ze swoich dodatków Stremio, klikasz jeden i pobierasz go do wybranego folderu.

## Uruchomienie

1. Zainstaluj [Pythona](https://www.python.org/downloads/) 3.9 lub nowszego oraz Stremio na komputer.
2. Kliknij dwukrotnie `start.bat`. Aplikacja otworzy się w przeglądarce pod adresem `http://127.0.0.1:8765`.
3. W sekcji „Dodatki” wklej link do manifestu dodatku ze Stremio.

Nie zamykaj czarnego okna podczas pobierania. Torrenty pobierają się przez Stremio, które aplikacja w razie potrzeby sama uruchomi.

## Dźwięk i napisy

Kolumny „Dźwięk” i „Napisy” są rozpoznawane z opisu i nazwy pliku. „Nie podano” znaczy, że opis nic o tym nie mówi, a nie że ich brakuje. Pole „Tylko polskie” zostawia streamy, w których rozpoznano polski dźwięk lub napisy.

## Ważne

- `config.json` może zawierać prywatne klucze z adresów dodatków, dlatego jest w `.gitignore`. Nie publikuj go.
- Transmisji HLS (`.m3u8`) i linków zewnętrznych nie da się pobrać.
- Pobieraj tylko treści, do których masz prawo. Pobierając torrent, jednocześnie go udostępniasz.

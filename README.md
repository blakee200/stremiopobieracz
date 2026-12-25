![Kinomat](docs/baner.jpg)

Kinomat to aplikacja na Windows i macOS, która działa na Twoim komputerze i otwiera się w przeglądarce. Wyszukuje filmy, seriale i anime w Twoich dodatkach Stremio, pobiera je do wybranego folderu, dodaje zsynchronizowane napisy i odtwarza.

**[Pobierz (ZIP)](https://github.com/blakee200/stremiopobieracz/archive/refs/heads/main.zip)** · [Jak uruchomić](#jak-uruchomić) · [Instrukcja](docs/instrukcja.md)

![Biblioteka z dużym kadrem i rzędem „Oglądaj dalej”](docs/biblioteka.jpg)

## Co potrafi

- **[Przeglądanie](docs/instrukcja.md#przeglądanie-po-gatunkach-i-latach):** popularne tytuły w rzędach jak w Stremio, z filtrami gatunku, dekady, roku i oceny.
- **[Rekomendacje](docs/instrukcja.md#rekomendacje):** proponuje, co obejrzeć i dlaczego, a quiz wybiera film, serial albo anime z bazy, biblioteki, watchlisty, „Great Movies” Rogera Eberta i list z 4chana. Zbiera też premiery filmów, seriali, anime i mang pod Twój gust.
- **[Biblioteka](docs/instrukcja.md#biblioteka):** pobrane tytuły w rzędach według gatunków albo dekad, z filtrami, osobną sekcją anime i dużym kadrem ostatnio oglądanego tytułu.
- **[Kolekcje](docs/instrukcja.md#kolekcje-i-sagi):** rozpoznaje, że film jest częścią sagi, pokazuje wszystkie części po kolei i pobiera brakujące.
- **[Całe sezony naraz](docs/instrukcja.md#cały-sezon-albo-kilka-odcinków-naraz):** zaznaczasz odcinki, a aplikacja sama dobiera źródła w kolejności ze Stremio albo ważąc jakość, seedy i rozmiar.
- **[Napisy](docs/instrukcja.md#automatyczne-napisy):** szuka ich w ośmiu bazach, dopasowuje do dźwięku i wbudowuje w plik, a na życzenie sprawdza i naprawia napisy w całej bibliotece.
- **[Odtwarzacz](docs/instrukcja.md#odtwarzacz):** gra pliki z dysku w przeglądarce, pomija openingi i endingi, włącza następny odcinek i zapisuje obejrzane na AniList, w Jellyfinie i Stremio.
- **[Telewizor](docs/instrukcja.md#przesyłanie-na-telewizor):** przesyła film na Samsunga, Android TV i Chromecasta.
- **[Na iPada i Maca](docs/instrukcja.md#na-ipada-i-maca-bez-internetu):** przygotowuje film, odcinek albo cały sezon z polskimi napisami do oglądania bez internetu.
- **[Tryb telewizorowy](docs/instrukcja.md#tryb-telewizorowy-i-kontroler):** duża biblioteka obsługiwana z kanapy kontrolerem do gier.
- **[Nowe odcinki](docs/instrukcja.md#obserwowane-seriale):** pilnuje obserwowanych seriali i daje znać, gdy odcinek można pobrać. Przy wybranych serialach pobiera go od razu, razem z napisami. Ma zegar do najbliższych premier, kalendarz i premiery anime sezonami.
- **[Anime](docs/instrukcja.md#anime) i [watchlista](docs/instrukcja.md#watchlista-z-letterboxd):** listy z AniList i Letterboxd.
- **[Jellyfin](docs/instrukcja.md#jellyfin):** pokazuje, co już masz, i odświeża bibliotekę po pobraniu.
- **[Dostęp zdalny](docs/instrukcja.md#dostęp-zdalny-z-laptopa):** filmy z domu na laptopie, przez Tailscale.
- **[Wydajność](docs/instrukcja.md#wydajność):** pokazuje, ile trwa każdy etap przy napisach, jak płynna jest strona i jak szybko odpowiadają dodatki.

| Przeglądanie | Rekomendacje |
|---|---|
| ![Horrory z lat 20. w ekranie Szukaj](docs/przegladanie.jpg) | ![Propozycja filmu z uzasadnieniem](docs/rekomendacje.jpg) |
| **Wybór źródła** | **Cały sezon** |
| ![Lista źródeł filmu](docs/zrodla.jpg) | ![Zaznaczony sezon z dobranymi źródłami](docs/sezon.jpg) |
| **Odtwarzacz** | **Tryb telewizorowy** |
| ![Odtwarzacz z polskimi napisami](docs/odtwarzacz.jpg) | ![Biblioteka w trybie telewizorowym](docs/tv.jpg) |

## Jak uruchomić

### Windows, pierwszy raz

1. Zainstaluj Pythona: [pobierz instalator 3.14](https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.exe), otwórz go i kliknij „Install Now”.
2. [Pobierz aplikację (ZIP)](https://github.com/blakee200/stremiopobieracz/archive/refs/heads/main.zip), kliknij plik prawym przyciskiem → „Wyodrębnij wszystkie” i wybierz folder, w którym ma zostać na stałe, np. Dokumenty.
3. W tym folderze kliknij dwukrotnie `start.bat`. Jeśli Windows ostrzeże przed plikiem z internetu, wybierz „Więcej informacji” → „Uruchom mimo to”.
4. Aplikacja otworzy się w przeglądarce. W Ustawieniach, w „Dodatki”, wklej link do manifestu dodatku ze Stremio.

### Windows, na co dzień

Kliknij dwukrotnie ikonę **Kinomat** na pulpicie. Możesz też wejść w przeglądarce na `http://127.0.0.1:8765` i dodać ten adres do zakładek. Aplikacja włącza się sama razem z Windowsem i działa w tle, bez okna terminala.

### Gdy coś nie działa

- **Strona się nie otwiera:** kliknij ikonę na pulpicie, bo aplikacja mogła zostać wyłączona.
- **Nie ma ikony albo przestała działać** (np. po przeniesieniu folderu lub zmianie Pythona): uruchom raz `start.bat`. Ikony, którą usuniesz, aplikacja sama nie przywraca: wtedy używaj `start.bat` albo adresu powyżej.
- **„Brakuje Pythona”:** wróć do kroku 1.
- **Napisy się nie synchronizują:** potrzebny jest Python 3.10-3.14. Główny przycisk na python.org daje nowszego, więc użyj linku z kroku 1. Może być zainstalowany obok innego.

### macOS

1. Zainstaluj Pythona: [pobierz instalator 3.14](https://www.python.org/ftp/python/3.14.11/python-3.14.11-macos11.pkg).
2. [Pobierz aplikację (ZIP)](https://github.com/blakee200/stremiopobieracz/archive/refs/heads/main.zip) i rozpakuj ją.
3. Otwórz Terminal, wpisz `bash ` (ze spacją), przeciągnij do okna plik `start.command` i naciśnij Enter. Tak samo uruchamiasz ją na co dzień. Dwukrotne kliknięcie pliku pobranego z internetu macOS zwykle blokuje. Możesz je odblokować w Ustawieniach systemowych → Prywatność i ochrona → „Otwórz mimo to”.

Stremio na komputerze jest potrzebne tylko do torrentów bez Real-Debrid.

Wszystkie funkcje i ustawienia opisuje [instrukcja](docs/instrukcja.md).

## Ważne

- Link do dodatku może zawierać prywatny klucz (np. do Real-Debrid). Na Windowsie aplikacja szyfruje go kontem Windows i trzyma poza swoim folderem, w `%LOCALAPPDATA%\stremiopobieracz`. Na macOS zapisuje go w Pęku kluczy. Nie wysyłaj tego linku nikomu. Tak samo zapisywane są klucze i hasła do baz napisów.
- Transmisji HLS (`.m3u8`) i linków zewnętrznych nie da się pobrać.
- Pobieraj tylko treści, do których masz prawo. Pobierając torrent, jednocześnie go udostępniasz.

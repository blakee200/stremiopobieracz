<p align="center"><img src="docs/komado.webp" alt="Komado: filmy, seriale i anime na Twoim komputerze" width="100%"></p>

<p align="center">
<a href="https://github.com/blakee200/stremiopobieracz/archive/refs/heads/main.zip"><b>Pobierz</b></a>
&nbsp;&nbsp;·&nbsp;&nbsp;
<a href="#uruchomienie">Uruchomienie</a>
&nbsp;&nbsp;·&nbsp;&nbsp;
<a href="docs/instrukcja.md">Instrukcja</a>
</p>

<p align="center">Wyszukuje w Twoich dodatkach Stremio, pobiera razem z napisami i odtwarza.<br>Na Windows i macOS.</p>

<br>

<h3 align="center">Cały sezon jednym kliknięciem</h3>
<p align="center">Komado samo dobiera źródła, a polskie napisy dopasowuje do dźwięku.</p>

<p align="center"><img src="docs/serial.webp" alt="Strona serialu z sezonami i odcinkami" width="100%"></p>

<br>

<h3 align="center">Oglądaj bez przerywania</h3>
<p align="center">Pomija openingi i endingi, włącza następny odcinek i pamięta, gdzie skończyło się oglądanie.</p>

<p align="center"><img src="docs/odtwarzacz.webp" alt="Odtwarzacz z polskimi napisami" width="100%"></p>

<br>

<h3 align="center">Także z kanapy</h3>
<p align="center">Tryb telewizorowy obsłużysz kontrolerem do gier, a film prześlesz na telewizor.</p>

<p align="center"><img src="docs/tv.webp" alt="Tryb telewizorowy" width="100%"></p>

<br>

<h3 align="center">Funkcje</h3>

<div align="center">

| Odkrywaj | Pobieraj | Oglądaj |
|:--|:--|:--|
| [Gatunki i lata](docs/instrukcja.md#przeglądanie-po-gatunkach-i-latach) | [Całe sezony](docs/instrukcja.md#cały-sezon-albo-kilka-odcinków-naraz) | [Biblioteka](docs/instrukcja.md#biblioteka) |
| [Rekomendacje i quiz](docs/instrukcja.md#rekomendacje) | [Napisy z ośmiu baz](docs/instrukcja.md#automatyczne-napisy) | [Odtwarzacz](docs/instrukcja.md#odtwarzacz) |
| [Kolekcje i sagi](docs/instrukcja.md#kolekcje-i-sagi) | [Tłumaczenie anime](docs/instrukcja.md#tłumaczenie-anime-z-angielskiego) | [Przesyłanie na telewizor](docs/instrukcja.md#przesyłanie-na-telewizor) |
| [Nowe odcinki i kalendarz](docs/instrukcja.md#obserwowane-seriale) | [Sprawdzanie napisów](docs/instrukcja.md#sprawdzanie-napisów) | [Tryb telewizorowy](docs/instrukcja.md#tryb-telewizorowy-i-kontroler) |
| [Anime z AniList](docs/instrukcja.md#anime) | [Na iPada i Maca, bez internetu](docs/instrukcja.md#na-ipada-i-maca-bez-internetu) | [Dostęp zdalny](docs/instrukcja.md#dostęp-zdalny-z-laptopa) |
| [Watchlista z Letterboxd](docs/instrukcja.md#watchlista-z-letterboxd) | [Jellyfin](docs/instrukcja.md#jellyfin) | [Podsumowanie roku](docs/instrukcja.md#podsumowanie-roku) |
| [Na MacBooka](docs/instrukcja.md#komado-na-maca) | [Na telewizor Samsung](docs/instrukcja.md#komado-na-telewizor-samsung) | [Na dekoder z Android TV](docs/instrukcja.md#komado-na-dekoder-z-android-tv) |

</div>

<br>

### Uruchomienie

1. Zainstaluj [Pythona 3.14](https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.exe) przyciskiem „Install Now”.
2. [Pobierz Komado](https://github.com/blakee200/stremiopobieracz/archive/refs/heads/main.zip) i wyodrębnij ZIP do folderu, w którym ma zostać na stałe.
3. Kliknij dwukrotnie `start.bat`. W Ustawieniach, w „Dodatki”, wklej link do manifestu dodatku ze Stremio.

Potem wystarczy ikona **Komado** na pulpicie. Aplikacja startuje razem z Windowsem i działa w tle.

<details>
<summary><b>macOS</b></summary>
<br>

1. Zainstaluj [Pythona 3.14](https://www.python.org/ftp/python/3.14.11/python-3.14.11-macos11.pkg).
2. [Pobierz Komado](https://github.com/blakee200/stremiopobieracz/archive/refs/heads/main.zip) i rozpakuj ZIP.
3. Otwórz Terminal, wpisz `bash ` (ze spacją), przeciągnij do okna plik `start.command` i naciśnij Enter. Tak samo uruchamiasz aplikację na co dzień.

Dwukrotne kliknięcie pliku pobranego z internetu macOS zwykle blokuje. Możesz je odblokować w Ustawieniach systemowych → Prywatność i ochrona → „Otwórz mimo to”.

</details>

<details>
<summary><b>Gdy coś nie działa</b></summary>
<br>

- **Windows ostrzega przed plikiem z internetu:** wybierz „Więcej informacji” → „Uruchom mimo to”.
- **Strona się nie otwiera:** kliknij ikonę na pulpicie albo wejdź na `http://127.0.0.1:8765`.
- **Nie ma ikony albo przestała działać**, np. po przeniesieniu folderu lub zmianie Pythona: uruchom raz `start.bat`. Ikony, którą usuniesz, aplikacja sama nie przywraca.
- **„Brakuje Pythona”:** wróć do kroku 1.
- **Napisy się nie synchronizują:** potrzebny jest Python 3.10-3.14. Główny przycisk na python.org daje nowszego, więc użyj linku z kroku 1. Może być zainstalowany obok innego.

</details>

<details>
<summary><b>Dobrze wiedzieć</b></summary>
<br>

- Link do dodatku może zawierać prywatny klucz, np. do Real-Debrid. Nie wysyłaj go nikomu. Aplikacja szyfruje go kontem Windows i trzyma w `%LOCALAPPDATA%\stremiopobieracz`, a na macOS w Pęku kluczy. Tak samo zapisuje klucze i hasła do baz napisów.
- Stremio na komputerze jest potrzebne tylko do torrentów bez Real-Debrid.
- Transmisji HLS (`.m3u8`) i linków zewnętrznych nie da się pobrać.

</details>

<br>

<p align="center"><sub>Pobieraj tylko treści, do których masz prawo. Pobierając torrent, jednocześnie go udostępniasz.</sub></p>

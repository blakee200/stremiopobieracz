# Komado: instrukcja

[← Strona główna i uruchamianie](../README.md)

Menu z boku dzieli aplikację na siedem ekranów: Biblioteka, Seriale, Watchlista, Szukaj, Rekomendacje, Pobieranie i Ustawienia. W Ustawieniach są dodatki, napisy, odtwarzanie, telewizor, watchlista, Jellyfin, polskie opisy, dostęp zdalny, Komado na Samsunga, wydajność oraz aktualizacje. Źródła filmu otwierają się w panelu po prawej. Watchlista, Seriale, Biblioteka i Historia odświeżają się same przy każdym wejściu na ekran, najwyżej raz na pół minuty.

**Spis treści**

- [Własne okno (Windows)](#własne-okno-windows)
- [Działanie w tle i powiadomienia](#działanie-w-tle-i-powiadomienia)
- [Przeglądanie po gatunkach i latach](#przeglądanie-po-gatunkach-i-latach)
- [Cały sezon albo kilka odcinków naraz](#cały-sezon-albo-kilka-odcinków-naraz)
- [Anime](#anime)
- [Watchlista z Letterboxd](#watchlista-z-letterboxd)
- [Obserwowane seriale](#obserwowane-seriale)
- [Jellyfin](#jellyfin)
- [Biblioteka](#biblioteka)
- [Na iPada i Maca, bez internetu](#na-ipada-i-maca-bez-internetu)
- [Dostęp zdalny z laptopa](#dostęp-zdalny-z-laptopa)
- [Komado na Maca](#komado-na-maca)
- [Komado na iPada](#komado-na-ipada)
- [Miejsce na dysku](#miejsce-na-dysku)
- [Tylko oryginalny dźwięk](#tylko-oryginalny-dźwięk)
- [Przerwane pobieranie i niedziałające źródła](#przerwane-pobieranie-i-niedziałające-źródła)
- [Aktualizacje](#aktualizacje)
- [Wydajność](#wydajność)
- [Automatyczne napisy](#automatyczne-napisy)
- [Przesyłanie na telewizor](#przesyłanie-na-telewizor)
- [Komado na telewizor Samsung](#komado-na-telewizor-samsung)
- [Oglądanie na telewizorze bez komputera](#oglądanie-na-telewizorze-bez-komputera)
- [Dźwięk i napisy na liście](#dźwięk-i-napisy-na-liście)
- [Real-Debrid](#real-debrid)

## Własne okno (Windows)

Komado z instalatora ma w sobie wszystko, czego potrzebuje, i otwiera się we własnym oknie zamiast w przeglądarce. Zamknięcie okna go nie wyłącza: pobieranie i dostęp zdalny działają dalej, a kliknięcie ikony przy zegarze otwiera okno z powrotem. Pod prawym przyciskiem ikony są „Pobieranie”, „Ustawienia”, „Otwórz w przeglądarce” i „Wyłącz”.

Instalator przejmuje ustawienia, historię i kolejkę kopii z ZIP-a, a z wersji testowej postęp czytania mang i nowsze miejsca w filmach. Plik nie jest podpisany, więc Windows może ostrzec przy uruchomieniu: wybierz „Więcej informacji” → „Uruchom mimo to”. Po odinstalowaniu ustawienia zostają w `%LOCALAPPDATA%\stremiopobieracz`.

## Działanie w tle i powiadomienia

Na Windowsie możesz zamknąć kartę w każdej chwili, a pobierania dokończą się w tle. Start z Windowsem i przycisk „Wyłącz aplikację” są w Ustawieniach, w „Aplikacja i aktualizacje”. Komunikaty i błędy są w `%LOCALAPPDATA%\stremiopobieracz\dziennik.txt`. Aby działać po staremu, w oknie terminala, ustaw zmienną `PICKER_KONSOLA=1`.

Gdy film jest gotowy albo pobieranie się nie uda, Windows pokaże powiadomienie, a jego kliknięcie otworzy ekran „Pobieranie”. Odcinki jednego sezonu mają jedno wspólne powiadomienie, po ostatnim z nich. Anulowane pobrania są pomijane. Wyłączysz to w Ustawieniach, w „Aplikacja i aktualizacje”. W trybie „Nie przeszkadzać” powiadomienia trafiają od razu do centrum powiadomień.

Na macOS nie zamykaj okna terminala podczas pobierania.

Postęp (procent, prędkość, pozostały czas i etap napisów) widać na pasku na dole strony i w tytule karty. Kliknięcie paska otwiera ekran „Pobieranie” ze szczegółami. „Usuń wszystko” przy „Zakończone” czyści tylko tę listę, a pobrane pliki zostają na dysku.

## Przeglądanie po gatunkach i latach

Ekran „Szukaj” pokazuje rzędy tytułów jak w Stremio: popularne filmy i seriale, horrory, thrillery, filmy z lat 90., 80. i 70. oraz kolejne gatunki. „Zobacz wszystko” otwiera cały rząd. Po zmianie „Film” na „Serial” albo „Anime” rzędy dotyczą tego rodzaju.

Pod wyszukiwarką są filtry, które można łączyć: gatunek, dekada albo jeden rok, najniższa ocena i kolejność. Na przykład „Horror” i „Lata 70.” pokazuje same horrory z tamtych lat.

- Listy filmów i seriali pochodzą z katalogów Stremio (Cinemeta), a anime z AniList. Aplikacja pamięta je przez 6 godzin.
- Pierwsze wczytanie całej dekady trwa kilka sekund, a przy najnowszych kilkanaście, bo aplikacja zbiera wszystkie tytuły rok po roku.
- Przy serialach liczy się rok premiery pierwszego odcinka.
- „Najlepiej oceniane” pokazuje najpierw znane tytuły, żeby na górze nie było filmów ocenionych przez kilka osób. Bez wybranych lat ocena i kolejność dotyczą około tysiąca najpopularniejszych tytułów.

## Cały sezon albo kilka odcinków naraz

1. Wybierz sezon i zaznacz odcinki albo cały sezon jednym polem „Zaznacz cały sezon” nad listą (pomija odcinki, które już są na dysku lub jeszcze nie wyszły). Każdy odcinek ma kadr, datę i krótki opis. Opisy są po angielsku, a z kluczem TMDB z Ustawień po polsku, jeśli TMDB je ma.
2. Kliknij „Znajdź źródła”. Aplikacja pokaże, jakie jakości są w sezonie, dla ilu odcinków i ile zajmą, a do każdego odcinka dobierze źródło.
3. Kliknij „Pobierz zaznaczone”. Odcinki pobierają się po kolei, domyślnie 2 naraz.

### Długi sezon partiami

Gdy zaznaczysz więcej niż 5 odcinków, aplikacja domyślnie pobiera je partiami po 5: szuka źródeł dla pierwszych pięciu, pobiera je i dopiero wtedy szuka źródeł dla następnych. Dodatki nie dostają więc setki zapytań naraz, a pierwsze odcinki są szybko gotowe. Wielkość partii (od 5 do 10 albo „wszystkie naraz”) wybierasz nad listą odcinków.

- „Sprawdź źródła” pokazuje tylko pierwszą partię. Wybrana w niej jakość albo wydanie obowiązuje też w następnych. Możesz też od razu kliknąć „Pobierz partiami”.
- Reszta pobiera się sama, także po zamknięciu karty i po ponownym uruchomieniu aplikacji. Postęp jest na ekranie „Pobieranie”, gdzie możesz go wstrzymać i wznowić.
- Odcinki bez źródła są pomijane i wypisane z powodem. Na końcu można poszukać ich jeszcze raz jednym przyciskiem. O kłopotach mówi też powiadomienie Windows.
- Gdy dodatki nie odpowiadają, aplikacja ponawia pytanie po coraz dłuższej przerwie. Zatrzymuje się i podaje powód, gdy nie uda się cała partia, dwie partie z rzędu nie mają źródeł albo brakuje miejsca na dysku.

Aplikacja domyślnie dobiera źródła „jak w Stremio”: bierze pierwsze z listy dodatku, które spełnia Twoje warunki (limit jakości, seedy, „Tylko polskie”, a przy anime grupa fansubowa). Źródła zapasowe idą w tej samej kolejności. Anime ma własną kolejność, w której pierwsze są [lekkie wydania 1080p](#anime). Zamiast tego możesz wybrać ocenę „złoty środek”, „najlepszy obraz” albo „małe pliki”.

„Złoty środek” ocenia obraz (40%), seedy (30%) i rozmiar (30%). Liczba seedów powyżej 100 niczego już nie poprawia, a zbyt mały plik jak na swoją rozdzielczość traci punkty za obraz. Pliki gotowe w Real-Debrid mają pełną ocenę za seedy. To samo wydanie w wielu odcinkach dostaje niewielki bonus. „Najlepszy obraz” i „małe pliki” zmieniają te proporcje. Ten wybór, limit jakości, najmniejsza liczba seedów i „Tylko polskie” są pod jednym przyciskiem obok „Znajdź źródła” i działają wspólnie dla sezonów i watchlisty. Przycisk „Zmień” pozwala wybrać źródło odcinka ręcznie. Lista źródeł filmu lub odcinka ma tę samą kolejność co w Stremio (przy anime najpierw lekkie 1080p), a obok filtra możesz wybrać inną.

Gdy wybierzesz źródło ręcznie i klikniesz „Dopasuj resztę sezonu”, aplikacja poszuka tego samego wydania w pozostałych zaznaczonych odcinkach (albo w całym sezonie, jeśli nic więcej nie zaznaczono): najpierw tego samego torrenta, potem tej samej nazwy bez numeru i tytułu odcinka, a na końcu tej samej grupy i jakości. Wybrane ręcznie wydanie omija limit jakości i seedów. Odcinki, w których go nie ma, dostają źródło dobrane automatycznie i są oznaczone jako „inne wydanie”.

Torrentów z całym sezonem, w których dodatek nie wskazał pliku odcinka, aplikacja nie wybiera sama, bo mogłaby pobrać zły odcinek.

Przy anime aplikacja sprawdza też, czy nazwa źródła zgadza się z sezonem i odcinkiem. Plik „Tytuł - 06” bez numeru sezonu może być odcinkiem pierwszego sezonu, dlatego przy drugim nie wybiera się sam. Na liście źródeł ma dopisek „nie wiadomo, czy to ten sezon”, a plik z innym numerem „inny sezon lub odcinek”. Oba możesz pobrać ręcznie. Jeśli serwer poda plik o nazwie z innego sezonu, niż zapowiadał opis, aplikacja go nie pobierze i weźmie następne źródło.

## Anime

Na ekranie „Szukaj” wybierz „Anime” i wpisz tytuł po angielsku, po japońsku (`葬送のフリーレン`) albo w romaji (`Sousou no Frieren`). Wyniki pochodzą z bazy [AniList](https://anilist.co), bez konta i klucza. Wszystkie sezony serialu są pod jednym kafelkiem, a po wpisaniu tytułu konkretnego sezonu otwiera się od razu ten sezon.

Anime, którego nie ma w katalogu Stremio, też się pojawia. Źródła do niego mają jednak tylko dodatki, które znają numery Kitsu, np. Torrentio, a odcinki nie mają tytułów.

**Najpierw lekkie 1080p:** wydania anime w 1080p ważą od około 250 MB do ponad 1 GB za odcinek. Aplikacja wybiera i pokazuje najpierw te do 350 MB, potem do 600 MB, do 1 GB i na końcu większe. Repacki 1080p od grupy Judas do 600 MB są przed wszystkimi, a cięższe na początku swojego przedziału. W tym samym przedziale repacki są przed fansubami, a dalej decyduje kolejność z dodatku. To preferencja, a nie limit: gdy lekkiego wydania nie ma albo ma mniej niż 3 seedy, pierwsze jest większe 1080p. Pliki poniżej 150 MB nie mają pierwszeństwa, bo zwykle są zbyt mocno ściśnięte. Dla filmów anime progi są cztery razy wyższe. Inne jakości są za 1080p. Kolejność obowiązuje na liście źródeł, przy całych sezonach, partiach i autopobieraniu, dopóki wybór źródeł jest ustawiony na „jak w Stremio”.

**Grupy fansubowe i repacki:** przy anime (seriale i filmy) aplikacja pokazuje i dobiera wydania podpisane nazwą grupy w nawiasie na początku, np. `[SubsPlease] Tytuł - 05`, oraz repacki znanych grup (np. Judas, ASW, EMBER, Anime Time, DKB), które zmniejszają cudze wydania i oszczędzają miejsce. Przy doborze według oceny (np. „złoty środek”) znane grupy fansubowe dostają dodatkowe punkty. Ukryte są wydania „raw” bez tłumaczenia i pliki bez podpisu. Gdy odcinek nie ma żadnego dopuszczonego wydania, nic nie dobierze się samo. W panelu źródeł możesz wtedy zaznaczyć „Pokaż też pliki bez znanej grupy” i wybrać plik ręcznie. Aplikacja zapamięta to zaznaczenie. Listy grup są w pliku `grupy.py`.

Biblioteka rozpoznaje też pliki nazwane japońskim tytułem albo tytułem sezonu, np. `[Grupa] Shingeki no Kyojin The Final Season - 05`, i pokazuje je w odpowiednim sezonie. Gdy w katalogu Stremio brakuje opisu albo plakatu anime, uzupełnia je AniList.

**Twoja lista:** ekran Watchlista ma zakładki Oglądane, AniList i Letterboxd. W Ustawieniach, w „Watchlista”, wpisz nazwę użytkownika AniList, a w jego zakładce pojawi się anime, które oglądasz albo planujesz. Zakładka „Oglądane” pokazuje to, co masz teraz na AniList w „Watching”: ile odcinków obejrzano i który jest następny. Ten odcinek otworzysz albo pobierzesz jednym przyciskiem. Profil musi być publiczny, chyba że zalogujesz się do AniList w „Obejrzane”. Aplikacja tylko odczytuje listę i niczego w niej nie zmienia.

**Obejrzane w Jellyfinie i Stremio:** anime obejrzane poza Komado też może trafiać na AniList. W Ustawieniach, w „Obejrzane”, zaloguj się do AniList i podłącz Jellyfin lub Stremio. Aplikacja najpierw pokaże, co zapisze, a po włączeniu co kwadrans dopisuje nowe odcinki. Postępu nigdy nie cofa, a ukończonych i oglądanych od nowa pozycji nie zmienia. Pomija odcinki specjalne i seriale, w których numerów odcinków nie da się dopasować na pewno, np. część bardzo długich serii. To, co oglądasz w Komado, [zapisuje się osobno](#obejrzane-w-kinomacie).

Numery AniList i IMDb łączy lista [Fribb/anime-lists](https://github.com/Fribb/anime-lists), pobierana co kilka dni.

## Watchlista z Letterboxd

W Ustawieniach, w „Watchlista”, wklej link dodatku [Stremboxd](https://stremboxd.com/configure) z włączonym katalogiem „Watchlist”. Jeśli masz go już w Stremio: Dodatki → przy Stremboxd „Udostępnij” → skopiuj link. Link może dawać dostęp do konta Letterboxd, więc jest zapisywany w postaci zaszyfrowanej i nie wysyłaj go nikomu.

Aplikacja pokaże filmy z listy, po 10 naraz, i do każdego dobierze źródło tak samo jak przy sezonie. Nic nie pobiera się samo: kliknij „Pobierz” przy filmie albo zaznacz kilka. „Zmień” pokazuje wszystkie źródła. Nagrania z kina (CAM, TS) są pomijane przy doborze. Filmy, które masz już na dysku albo w Jellyfin, są oznaczone „✓ pobrane” lub „✓ w Jellyfin”.

## Obserwowane seriale

Kliknij „Obserwuj” na liście odcinków serialu albo w jego widoku w bibliotece. Gdy wyjdzie nowy odcinek, ekran „Seriale” pokaże go z dobranym źródłem, a liczba przy nazwie ekranu w menu powie, ile odcinków czeka. Domyślnie nic nie pobiera się samo: kliknij „Pobierz” przy odcinku albo zaznacz kilka. „Zmień” pokazuje wszystkie źródła, a „Pomiń” usuwa odcinek z listy.

**Autopobieranie wybranych seriali:** zaznacz „Pobieraj automatycznie” przy serialu na ekranie „Seriale” albo wybierz „Pobieraj nowe same” w menu „⋯” na stronie serialu. Nowy odcinek pobierze się wtedy bez klikania, razem z napisami. Pozostałe seriale dalej czekają na kliknięcie.

- Dotyczy odcinków, które wyjdą od tej pory, i premier z ostatniej doby. Starsze zaległe odcinki czekają na kliknięcie.
- Źródło jest dobierane według tych samych ustawień co na ekranie „Seriale” (kolejność, najwyższa jakość, seedy, tylko polskie).
- Aplikacja szuka źródeł co pół godziny, a po pierwszej dobie co 6 godzin. Gdy na początku są tylko wydania gorsze niż 1080p, czeka na lepsze do 3 godzin od premiery. Przy anime tak samo czeka na lekkie 1080p albo repack. Po 14 dniach bez pasującego źródła odcinek zostaje na liście do ręcznego pobrania.
- Gdy brakuje miejsca na dysku, odcinek czeka i pobiera się po jego zwolnieniu. Powód widać przy odcinku.
- Pobranie anulowane, nieudane albo usunięte po obejrzeniu nie rusza samo drugi raz.
- Komputer z aplikacją musi być włączony. Odcinki, które wyszły w międzyczasie, pobiorą się po jego uruchomieniu.

Aplikacja zaczyna od ostatniego odcinka, który już masz na dysku albo w Jellyfin. Jeśli nie masz żadnego albo brakuje Ci więcej niż 26, pokazuje tylko odcinki, które wyjdą od tej pory. Pobrany odcinek nie wraca na listę, gdy usuniesz go po obejrzeniu. Odcinki specjalne są pomijane.

**Odliczanie i kalendarz:** nad listą odcinków widać najbliższe premiery obserwowanych seriali z zegarem do każdej z nich. Zakładka „Kalendarz” pokazuje je w układzie miesiąca, a kliknięcie wpisu otwiera listę odcinków.

**Premiery anime:** trzecia zakładka to wszystkie anime z wybranego sezonu (zima, wiosna, lato, jesień), z datą i godziną pierwszego odcinka. Strzałki zmieniają sezon, a listy z prawej zostawiają tylko nowe tytuły, kolejne sezony albo filmy. „Obserwuj” działa też przed premierą. Najświeższych zapowiedzi dodatki ze źródłami mogą jeszcze nie znać, wtedy aplikacja o tym mówi.

Dni premier pochodzą z katalogu Stremio (Cinemeta), a godziny z [TVmaze](https://www.tvmaze.com), przy anime z AniList (to godzina emisji w Japonii). Wszystkie są przeliczone na Twój czas i sprawdzane co kilka godzin. Gdy godzina nie jest znana, widać sam dzień, który może się wtedy różnić o jeden od polskiej premiery. Zaraz po premierze odcinek może nie mieć jeszcze źródeł. Aplikacja szuka ich ponownie, gdy otworzysz ekran po godzinie albo klikniesz „Sprawdź teraz”.

Na Windowsie dostaniesz też powiadomienie, nawet przy zamkniętej karcie. Przychodzi, gdy odcinek ma już źródła i można go pobrać, a jego kliknięcie otwiera ekran „Seriale”. Kilka odcinków naraz ma jedno wspólne powiadomienie. Przy autopobieraniu powiadomienie przychodzi, gdy odcinek jest już pobrany. Wyłączysz je razem z pozostałymi w Ustawieniach, w „Aplikacja i aktualizacje”.

## Jellyfin

W Ustawieniach, w „Jellyfin”, wpisz adres serwera i klucz API (w Jellyfin: Kokpit → Klucze API → plus). Klucz jest zapisywany w postaci zaszyfrowanej. Potem aplikacja:

- **pokazuje, co już masz:** filmy i seriale w wyszukiwarce, odcinki na liście sezonu i filmy z watchlisty. „Zaznacz cały sezon” pomija odcinki z biblioteki, a posiadane filmy są oznaczone na watchliście. Tytuły są porównywane po numerze IMDb, a gdy Jellyfin go nie zna, po tytule i roku.
- **zapisuje pliki w folderach biblioteki:** jeśli są widoczne na tym komputerze, ustawiają się same. Nowe odcinki trafiają do folderu, w którym serial już jest.
- **odświeża bibliotekę po pobraniu:** nowy plik pojawia się po około minucie.

Gdy Jellyfin działa na innym komputerze, przy pobieraniu wybierz folder sieciowy, który on przegląda. Aplikacja zleca wtedy przejrzenie całej biblioteki.

Przy pobieraniu aplikacja sama wybiera folder: Filmy, Seriale albo Anime (także filmy anime). Serial, który masz już w innym folderze biblioteki, zostaje tam w całości. Gdy przy pobieraniu wskażesz inny folder, aplikacja zapamięta go dla tego rodzaju. Jeśli używasz Jellyfina, dodaj w nim folder Anime do biblioteki.

Nowe seriale zapisują się jako `Tytuł (rok)/Season 01/Tytuł S01E01`. Jeśli masz już folder serialu bez roku, kolejne odcinki trafią do niego.

## Biblioteka

Ekran „Biblioteka” pokazuje pobrane filmy i seriale z plakatami, opisem, oceną, obsadą oraz jakością, dźwiękiem i napisami każdego pliku. Możesz z niej obejrzeć film w przeglądarce („Oglądaj”), otworzyć plik w odtwarzaczu na komputerze, pokazać go w folderze (te przyciski są też przy ukończonych pobraniach) albo pobrać brakujące odcinki sezonu. Opisy pochodzą z katalogu Stremio (Cinemeta) i są po angielsku, chyba że włączysz polskie.

**Polskie opisy:** załóż darmowe konto na [themoviedb.org](https://www.themoviedb.org/signup), w [Ustawienia → API](https://www.themoviedb.org/settings/api) poproś o klucz do użytku osobistego i wklej go w aplikacji w Ustawieniach, w „Polskie opisy”. Klucz jest zapisywany w postaci zaszyfrowanej. Tytuły i nazwy odcinków zostają bez zmian, a gdy TMDB nie ma polskiego opisu, widać angielski. This product uses the TMDB API but is not endorsed or certified by TMDB.

**Góra Biblioteki:** duży kadr to tytuł, który był oglądany ostatnio, z przyciskiem „Wznów”. Pod nim, w „Oglądaj dalej”, są pozostałe zaczęte filmy i seriale. Kadr znika, gdy czegoś szukasz albo włączysz gatunek lub lata.

**Wszystko, Seriale, Filmy, Anime:** duże przyciski nad kadrem to główny podział. Po wyborze cała Biblioteka, razem z kadrem i „Oglądaj dalej”, pokazuje tylko ten rodzaj. Liczba przy nazwie mówi, ile masz tytułów. Kolekcje, Historia, Podsumowanie i Zrzuty są obok, pod „Więcej”.

**Strona filmu i serialu:** w tle jest kadr, a kolor strony jest z niego wzięty. Duży przycisk włącza film albo przerwany lub następny odcinek. Niżej są odcinki: kliknij zdjęcie, żeby oglądać. Po najechaniu na nie myszą (na tablecie i telefonie zawsze) widać ikony: kreski to podsumowanie tego, co było wcześniej, a strzałka w dół zabiera odcinek na iPada lub Maca. W menu „⋯” są jakość, rozmiar, dźwięk i napisy pliku oraz „Sprawdź napisy”, „Otwórz plik”, „Pokaż w folderze” i „Usuń”. Szary sezon ze strzałką nie jest jeszcze pobrany: kliknij go, żeby wybrać odcinki. Podobne menu ma cały sezon i cały serial. „Zaznacz odcinki” nad listą pozwala wybrać kilka odcinków naraz i oznaczyć je jako obejrzane albo pobrać na iPada lub Maca.

Gdy zatrzymasz mysz na plakacie albo na karcie w „Oglądaj dalej”, kafelek płynnie się rozwija: pokazuje krótki opis i przycisk „Oglądaj”. Przy serialu włącza on przerwany odcinek, a jeśli takiego nie ma, pierwszy nieobejrzany.

Pobrane tytuły są podzielone na podpisane rzędy, np. „Akcja – filmy”, „Thriller – filmy” i „Akcja – seriale”. Anime (seriale i filmy) mają własny rząd na górze i własny przycisk u góry, więc nie ma ich wśród zwykłych filmów i seriali. Tytuł z kilkoma gatunkami jest w każdym pasującym rzędzie, a „Zobacz wszystko” otwiera cały rząd. Zamiast gatunków możesz wybrać podział na dekady albo „Wszystkie razem”.

Ikona filtrów (trzy kreski u góry) otwiera panel z gatunkami i dekadami oraz liczbą tytułów. Cyfra na ikonie to liczba włączonych filtrów. Możesz je łączyć, np. „Filmy” u góry, a w panelu „Horror” i „Lata 70.”. Zmiana rodzaju u góry wyłącza filtry z panelu. Dwa gatunki naraz pokazują tytuły, które mają oba.

Biblioteka przegląda foldery, do których pobiera aplikacja, oraz te, które dodasz w menu „⋯” → „Foldery”. W tym samym menu zmienisz podział na rzędy i kolejność. Działa też z plikami, które były tam wcześniej: rozpoznaje je po nazwie, po numerze IMDb w nazwie folderu (`[imdbid-tt1375666]`) albo po pliku `.nfo`. Zna też polskie i oryginalne tytuły. Gdy nie jest pewna, pokazuje plik bez plakatu, a właściwy tytuł wskazujesz ręcznie. Tak samo poprawisz złe dopasowanie. Filmów bez roku i jakości w nazwie, np. prywatnych nagrań, sama nie wyszukuje w internecie.

Film, odcinek, sezon albo cały serial usuniesz w jego widoku. Aplikacja pyta o potwierdzenie i przenosi pliki do Kosza razem z osobnymi napisami i pustym folderem, a Jellyfin dostaje o tym informację. Z pendrive’a i dysku sieciowego pliki znikają od razu, bo nie ma tam Kosza.

Pliki na odłączonym dysku zostają w bibliotece.

### Kolekcje i sagi

Zakładka „Kolekcje” w Bibliotece zna 245 sag, np. „Gwiezdne wojny”, „Harry Potter” i „Jamesa Bonda”. Na górze są te, z których masz już jakiś film, razem z informacją, ile części brakuje.

Po wejściu w sagę widzisz wszystkie filmy w kolejności premier. Przy sagach, w których historia biegnie inaczej, możesz przełączyć listę na kolejność wydarzeń. Brakujące filmy są od razu zaznaczone: kliknij „Znajdź źródła”, a potem „Pobierz zaznaczone”. „Zaznacz bez pobocznych” w menu „⋯” pomija spin-offy, np. „Rogue One”. Zapowiedzi są na liście, ale nie da się ich zaznaczyć przed premierą. Nic nie pobiera się samo.

Jeśli film należy do sagi, zobaczysz to też przy nim, np. „Część 3 z 12: Gwiezdne wojny”: w Bibliotece, w panelu ze źródłami i nad wynikami szukania.

Sagi są rozpoznawane po numerze filmu, a nie po tytule, więc remake o tej samej nazwie do nich nie trafi. Z kluczem TMDB (Ustawienia → „Polskie opisy”) aplikacja rozpoznaje także sagi spoza swojej listy i dokłada nowe części.

### Sprawdzanie napisów

„Napisy” w menu „⋯” Biblioteki otwierają ekran, który sprawdza wszystkie filmy i odcinki, także te pobrane dawno. Najpierw szybko przegląda, jakie napisy są w plikach i obok nich, a potem porównuje je z dźwiękiem. Przy dużej bibliotece trwa to kilka godzin, ale działa w tle, możesz je zatrzymać, a wyniki są zapamiętywane, więc następnym razem sprawdzane są tylko nowe i zmienione pliki. Samo sprawdzanie niczego nie zmienia.

| Co znajduje | Co robi „Napraw zaznaczone” |
|---|---|
| Napisy przesunięte względem dźwięku | przesuwa je na miejsce i wbudowuje |
| Napisy niepasujące do filmu albo ich brak | szuka nowych w Twoich źródłach i wbudowuje tylko takie, których jest pewna |
| Napisy w osobnym pliku | wbudowuje je, a osobny plik przenosi do Kosza |
| Napisy w innych językach w środku pliku | usuwa je, ale tylko gdy film ma już dobre napisy w Twoim języku albo dźwięk w tym języku |

Filmu nie trzeba pobierać od nowa: obraz i dźwięk są kopiowane bez zmian, a plik jest podmieniany dopiero po sprawdzeniu gotowej kopii. Plik MP4 lub AVI staje się przy tym plikiem MKV, a poprzedni trafia do Kosza. Usuniętych ścieżek napisów nie da się przywrócić.

Gdy silnik nie jest pewny, plik ma opis „Nie wiem na pewno” i sam się nie zaznacza. Obejrzyj wtedy fragment i kliknij „Są dobre” albo zaznacz go, żeby poszukać innych napisów. Napisów zapisanych jako obrazki (PGS, VobSub) nie da się w ten sposób sprawdzić, więc aplikacja zostawia je bez zmian.

**Znaki wodne:** podpisy grup i tłumaczy (np. „[Mioro-Subs]”), adresy stron z napisami i reklamy znikają same. Nowe napisy są czyszczone od razu, odtwarzacz ukrywa rozpoznane podpisy, a pliki, które już masz, aplikacja przegląda w tle po jednym, od tytułów oglądanych ostatnio. Czeka, gdy coś oglądasz w Komado. Obraz, dźwięk i czasy zostają bez zmian. Na ekranie „Napisy” widać postęp, przycisk „Wstrzymaj” i listę „Co usunięto”. Napisy sprzed zmiany są w folderze danych aplikacji, w `napisy_przed_czyszczeniem`. W plikach innych niż MKV czyszczone są tylko osobne napisy obok filmu, a znaków będących częścią obrazu nie da się usunąć.

**Jeden film albo odcinek:** otwórz tytuł w Bibliotece i kliknij „Sprawdź napisy” w menu „⋯”. Aplikacja od nowa porówna napisy z dźwiękiem, także gdy plik był już sprawdzany, a wynik pokaże przy nim. Niczego przy tym nie zmienia. Gdy coś jest nie tak, obok wyniku pojawi się „Napraw” albo „Poszukaj nowych napisów”. Gdy trwa sprawdzanie całej biblioteki, wybrany plik wchodzi poza kolejką.

### Pomylone sezony

„Pomylone sezony” w menu „⋯” Biblioteki szukają odcinków anime zapisanych w złym sezonie. Aplikacja porównuje dźwięk odcinków o tym samym numerze, np. S02E06 z S01E06. Gdy to samo nagranie jest w dwóch sezonach, pokazuje oba pliki. Obejrzyj je i usuń ten, który jest w złym miejscu, a potem pobierz brakujący odcinek ze strony serialu. Nic nie znika samo, a para z kliknięciem „To nie pomyłka” już się nie pokaże.

Odcinka nie da się sprawdzić, gdy nie masz tego samego numeru z wcześniejszego sezonu. Nie znajdzie się też pomyłka, gdy pliki mają dźwięk w różnych językach.

### Odtwarzacz

„Oglądaj” włącza film albo odcinek w przeglądarce, prosto z pliku na dysku. Działa z MKV, MP4, AVI i innymi, także z dźwiękiem AC3 i DTS, którego przeglądarki nie znają. Obraz idzie bez zmian, a gdy przeglądarka nie zna jego formatu, aplikacja przekodowuje go na bieżąco (kartą graficzną, jeśli to możliwe). Niczego nie zapisuje na dysku i nie zmienia pliku. Potrzebuje ffmpeg: jeśli jeszcze go nie ma, zainstaluje go przy pierwszym filmie, co potrwa kilka minut.

- **Oglądaj dalej:** ostatnio oglądane tytuły na górze Biblioteki. Film i odcinek zaczynają się tam, gdzie przerwano, a po skończonym odcinku czeka następny.
- **Openingi i endingi:** są pomijane same, a „Cofnij” przywraca pominięty fragment. Aplikacja bierze je z rozdziałów zapisanych w pliku, a gdy ich nie ma, porównuje dźwięk z innymi odcinkami sezonu, więc potrzebne są co najmniej dwa pobrane odcinki. Wyniki pojawiają się po kilku-kilkunastu sekundach i są zapamiętywane. Jeśli po endingu jest jeszcze scena albo zapowiedź, zostanie odtworzona. Na pasku te fragmenty są fioletowe.
- **Następny odcinek** włącza się sam, jeśli jest pobrany. Gdy zaczyna się ending, w rogu pojawia się karta z jego zdjęciem i tytułem i odlicza 8 sekund. „Odtwórz teraz” włącza go od razu, a „Zostań tutaj” pozwala obejrzeć napisy końcowe. Gdy aplikacja nie zna endingu albo wyłączysz ich pomijanie, karta pokazuje się na ostatnie 15 sekund i czeka do końca odcinka, żeby nie uciąć sceny. Początek następnego odcinka wczytuje się wcześniej, więc rusza praktycznie bez przerwy.
- **Jakość** (przycisk na pasku, np. „1080p”): oryginał albo niższa, od 1080p do 360p, żeby zużyć mniej danych przy oglądaniu przez internet. Przy każdej podano, ile najwyżej zużyje na godzinę. Obraz jest przeliczany w trakcie oglądania, a plik na dysku się nie zmienia. Wybór jest pamiętany osobno w każdej przeglądarce.
- **Pasek na dole** ma ikony jak na YouTubie: po lewej są odtwarzanie, następny odcinek i głośność, a po prawej spis odcinków, napisy (podkreślone, gdy są włączone), zrzut ekranu, telewizor, ustawienia i pełny ekran. Suwak głośności wysuwa się po najechaniu na głośnik. Po najechaniu na ikonę widać jej nazwę i skrót.
- **Przesuwanie napisów:** gdy napisy się spóźniają albo wyprzedzają dźwięk, otwórz menu napisów i kliknij −1 s, −0,1 s, +0,1 s albo +1 s. Minus pokazuje je wcześniej, plus później. To samo robią klawisze G i H (z Shiftem o sekundę), także w trakcie filmu. Przesunięcie jest pamiętane osobno dla każdego filmu, odcinka i ścieżki napisów, a pliku nie zmienia. Działa też na telewizorze, który przerywa wtedy film na kilka sekund.
- **Zrzuty ekranu:** ikona aparatu albo klawisz Z zapisuje samą klatkę filmu jako plik PNG: bez paska, przycisków i napisów, w pełnej rozdzielczości pliku, także gdy oglądasz w niższej jakości. Film gra dalej. Zrzut zawsze trafia na komputer z aplikacją, także gdy oglądasz na iPadzie albo laptopie: do folderu „Zrzuty ekranu” obok folderów z filmami, w podfolderze z nazwą serii albo filmu. Inny folder wybierzesz w Ustawieniach, w „Zrzuty ekranu”.
- **Galeria zrzutów** jest w Bibliotece, w zakładce „Zrzuty”. Z każdego urządzenia możesz je tam obejrzeć, pobrać, skopiować albo usunąć. Gdy Jellyfin jest podłączony i działa na tym samym komputerze, przy pierwszym zrzucie powstaje w nim biblioteka zdjęć „Zrzuty ekranu”.
- **Godzina zakończenia** jest obok czasu filmu. Uwzględnia prędkość i fragmenty, które zostaną pominięte.
- **Odcinki:** przycisk w odtwarzaczu otwiera spis sezonu ze zdjęciami, tytułami i opisami. Pobrany odcinek włączysz kliknięciem.
- **Podsumowanie:** przycisk przy odcinkach (od drugiego), w Bibliotece i w spisie odcinków w odtwarzaczu (w trybie telewizorowym jeden, dla wybranego odcinka). Dopiero po kliknięciu powstaje kilka zdań o poprzednim odcinku albo o całym sezonie do tego miejsca. Pisze je Gemini z napisów, na tym samym kluczu co [tłumaczenie anime](#tłumaczenie-anime-z-angielskiego), ale na osobnym limicie. Dostaje tylko wcześniejsze odcinki, a gdy któryś nie jest oznaczony jako obejrzany, aplikacja najpierw zapyta. Tekst napisów obejrzanych odcinków zostaje na komputerze, więc streszczenie powstanie też po skasowaniu pliku. Gdy napisów nie ma, zostaje opis z katalogu. Gotowe streszczenia są zapamiętywane. Do Google trafia tytuł, opis i tekst napisów tych odcinków.
- **Skróty:** spacja zatrzymuje, ← → przewijają, ↑ ↓ zmieniają głośność, F włącza pełny ekran, T przesyła na telewizor, M wycisza, N włącza następny odcinek, E otwiera spis odcinków, S pomija opening lub ending, Z robi zrzut ekranu, G i H przesuwają napisy, Esc wraca.
- **Język dźwięku:** w Ustawieniach, w „Odtwarzanie”, wybierasz pierwszy i drugi język osobno dla filmów, seriali i anime. Lista pokazuje tylko języki, które są w Twojej bibliotece. Film włącza się od razu w pierwszym z nich, a gdy go nie ma, w drugim. Tak samo działa to w aplikacji na telewizor oraz przy pobieraniu na iPada lub Maca. Inny język wybrany w trakcie oglądania dotyczy tylko tego tytułu.
- **Wygląd napisów** zapisuje się na komputerze z Komado, więc jest taki sam na każdym urządzeniu, na którym otwierasz odtwarzacz. Zmienisz go w odtwarzaczu albo w Ustawieniach, w „Odtwarzanie”, z podglądem. Korzysta z niego też aplikacja na Samsunga, tylko wielkość ma własną.
- **Ustawienia** w odtwarzaczu (koło zębate): ścieżka dźwiękowa, o ile przewijają strzałki (0-5 sekund, co 0,1), wielkość, kolor, tło, czcionka i wysokość napisów, prędkość oraz wyłączniki trzech automatów powyżej.

Napisy są pokazywane jako zwykły tekst, bez ozdobnych stylów z plików ASS. Napisów zapisanych jako obrazki (PGS, VobSub) odtwarzacz nie pokazuje.

### Obejrzane w Komado

Film albo odcinek obejrzany do końca, także na telewizorze, sam oznacza się jako obejrzany w Bibliotece i na kontach połączonych w Ustawieniach, w „Obejrzane” i „Jellyfin”:

- **AniList:** tylko anime. Postęp nigdy się nie cofa, a ukończonych i oglądanych od nowa pozycji aplikacja nie zmienia.
- **Jellyfin:** jeśli ten plik jest w jego bibliotece. Przy kilku kontach najpierw wybierz swoje na ekranie Biblioteka.
- **Stremio:** tytuły z numerem IMDb. Film spoza biblioteki Stremio pojawia się w historii, ale nie jest do biblioteki dodawany.

Koniec to początek endingu albo 93% filmu. Zapis dotyczy tego, co obejrzysz od połączenia konta, a starszych pozycji aplikacja nie dopisuje. Gdy serwis nie odpowiada, zapis czeka w kolejce do 30 dni i ponawia się sam. W „Obejrzane” zobaczysz ostatnie zapisy i wyłączysz całość jednym polem.

**Ręcznie:** w Bibliotece otwórz menu „⋯” przy odcinku, sezonie, serialu albo filmie i wybierz „Oznacz jako obejrzane”. Tak samo cofniesz oznaczenie. W aplikacji na Samsunga przytrzymaj OK na odcinku albo użyj przycisku przy sezonie i filmie. Oznaczenie trafia na te same konta, a cofnięcie na wszystkie oprócz AniList, bo tam postęp nigdy się nie cofa.

### Tryb telewizorowy i kontroler

„Tryb telewizorowy” w menu z boku otwiera na pełnym ekranie dużą, czytelną z kanapy bibliotekę. Są w nim tylko pobrane filmy i seriale oraz odtwarzacz, bez szukania i pobierania. Pobierania rozpoczęte wcześniej idą dalej w tle. Zwykły widok działa jak dotąd.

Obsłużysz go kontrolerem do gier podłączonym do komputera, na którym otwarta jest strona (Xbox, PlayStation i inne, kablem albo przez Bluetooth). Naciśnięcie dowolnego przycisku w zwykłym widoku samo włącza ten tryb. Działają też strzałki, Enter i Esc na klawiaturze oraz mysz.

| Przycisk (Xbox) | W bibliotece | W filmie |
|---|---|---|
| Krzyżak, lewa gałka | wybór | ← → przewijanie (przytrzymaj, żeby przyspieszyć), ↑ ↓ przyciski na ekranie |
| A / B | otwórz / wróć | pauza / wróć |
| X / Y | | pomiń opening lub ending, włącz następny odcinek / spis odcinków |
| LB, RB | | 30 sekund w tył i w przód |
| LT, RT | przeskocz o 6 plakatów | 5 minut w tył i w przód |
| Prawa gałka | | głośność |
| Menu / View | pauza filmu na telewizorze / spis przycisków | pełny ekran / spis przycisków |

Wielkość liter i plakatów dopasowuje się do ekranu, a zmienisz ją w „Sterowanie”. Kontroler działa tylko wtedy, gdy okno przeglądarki jest na wierzchu, więc nie przeszkadza w grach. Najlepiej sprawdza się Chrome albo Edge.

### Historia oglądania

Zakładka „Historia” w Bibliotece zbiera filmy i seriale obejrzane w Jellyfinie i Stremio, także te, których nie ma na dysku. Pokazuje, które odcinki obejrzano, kiedy ostatnio i gdzie. Obejrzane filmy i odcinki są też oznaczone wśród pobranych. Stremio podłączysz w Ustawieniach, w „Obejrzane”. Lista odświeża się co kwadrans. Trafia do niej też to, co [obejrzysz w Komado](#obejrzane-w-kinomacie), gdy połączysz któreś z tych kont.

### Podsumowanie roku

Zakładka „Podsumowanie” w Bibliotece pokazuje rok w liczbach: godziny, filmy i odcinki, najdłużej oglądane seriale, gatunki, miesiące i rekordowy dzień. Przycisk „Odtwórz mój rok” puszcza to jako plansze na cały ekran. Dalej przechodzisz kliknięciem albo strzałką, a spacja wstrzymuje.

Liczy się to, co obejrzano do końca w odtwarzaczu Komado, Jellyfinie, Stremio i na AniList. Ten sam odcinek z kilku miejsc liczy się raz. Komado prowadzi własny dziennik na tym komputerze, więc obejrzane zostaje w podsumowaniu także po skasowaniu pliku.

- Stremio podaje datę tylko ostatniego odcinka serialu. Starsze odcinki liczą się, gdy na pewno obejrzano je w danym roku, czyli gdy serial dodano albo odcinek wyszedł w tym samym roku. Kolejne Komado datuje już samo.
- Odcinki oznaczone hurtem jako obejrzane nie są liczone, ale możesz je doliczyć jednym kliknięciem.

### Sprzątanie obejrzanych

Gdy Jellyfin jest połączony, biblioteka pokazuje, ile miejsca zajmują obejrzane pliki. Przycisk „Przejrzyj” otwiera ich listę: filmy i sezony (także te obejrzane w części), od największych. Nic nie znika samo: zaznaczasz, co usunąć, i potwierdzasz. Usuwanie działa tak samo jak w widoku filmu, czyli przez Kosz.

Lista pomija ulubione z Jellyfin, tytuły oglądane właśnie od nowa i pliki pobrane ponownie po obejrzeniu. „Zostaw” ukrywa pozycję na stałe, a „Pokaż je znowu” to cofa. Jeśli w Jellyfin jest kilka kont, najpierw wybierz to, na którym oglądasz. Aplikacja nie sprawdza, czy ktoś na innym koncie jest jeszcze w trakcie.

## Rekomendacje

W „Rekomendacjach” są cztery zakładki. „Propozycja” i „Quiz” mają działy Filmy, Seriale, Anime i Mangi.

- **Propozycja:** jeden tytuł z powodami, dla których warto go obejrzeć. „Zaproponuj coś innego” odkłada go na tydzień. Tytuły pochodzą z odkryć, z biblioteki, z watchlisty, z „Great Movies” Rogera Eberta albo z list z 4chana.
- **Quiz:** prosty (4 pytania) albo rozbudowany (8-9 pytań). Przy odpowiedziach, które zawężają wybór, widać, ile tytułów zostanie.
- **Listy:** tu wkleisz własną listę tytułów, każdy w osobnym wierszu, albo treść pliku CSV z eksportu Letterboxd. Sam link nie wystarczy, bo Letterboxd nie pozwala aplikacjom pobierać swoich stron.
- **Premiery:** nowe i nadchodzące filmy, seriale, anime i mangi dobrane do Twojego gustu, z powodem przy każdym tytule.

Premiery aplikacja zbiera sama co 12 godzin, gdy jest włączona. Gust poznaje z biblioteki, z polubionych na Letterboxd oraz z list anime i mangi na AniList. Szuka też nowych filmów reżyserów, których lubisz, kolejnych sezonów Twoich seriali i dalszych części znanych Ci historii. Bez klucza TMDB z „Polskich opisów” widać głównie filmy i seriale z ostatnich tygodni, a z kluczem także zapowiedzi na kolejne miesiące, polskie daty i opisy. Krzyżyk na karcie ukrywa tytuł. Mang aplikacja nie pobiera, tylko prowadzi na AniList.

„Pobierz” otwiera wybór źródła, a przy serialu listę odcinków, gdzie zaznaczysz cały sezon. Gdy plik jest już na dysku, zamiast tego jest „Oglądaj” albo „Wybierz odcinek”.

Odkrycia to baza 1260 filmów (w tym 130 polskich), 412 seriali i 497 anime oraz Twoje listy. Są w niej klasyka, nagrodzone filmy i hity, ale w kolejce propozycji filmy akcji i fantasy są rozdzielane innymi. Obejrzane tytuły odpadają.

„Great Movies Eberta” to wszystkie filmy z [listy Rogera Eberta](https://www.rogerebert.com/great-movies), według jej [spisu z 2013 roku](https://sive.rs/ebert2). Przy filmie jest link do recenzji na rogerebert.com. Samych recenzji aplikacja nie kopiuje, bo zabrania tego regulamin strony. „Dekalog” jest w dziale Seriale, a „Grobowiec świetlików” w dziale Anime.

„Z 4chana” to 187 filmów z list działu /tv/ i 234 anime z grafik polecających działu /a/. Przy tytule widać, z której listy pochodzi. Seriali z 4chana nie ma, ale taką listę możesz wkleić sam w „Listach”.

Dział „Mangi” to baza 1026 tytułów: mangi z Japonii, manhwy i webtoony z Korei oraz manhuy z Chin i Tajwanu. 273 z nich to laureaci nagród, między innymi Tezuki, Manga Taishō i Eisnera, a resztę wybrały oceny czytelników na AniList. Po połączeniu z AniList odpadają mangi zaczęte, przeczytane i porzucone, a „Dodaj do planowanych” dopisuje tytuł do Twojej listy. „Czytaj” pojawia się, gdy masz serię w zakładce „Mangi”.

Oceny i opinie z Letterboxd aplikacja bierze z dodatku Stremboxd, tego samego co watchlista. Włącz w nim „Top 500”, „Popular” i swoje listy, a trafią do odkryć. Gdy dodatek nie poda oceny, widać ocenę z IMDb. Seriale mają oceny z IMDb, a anime i mangi z AniList.

## Mangi i webtoony

W „Mangach” czytasz własne pliki: CBZ, CBR, ZIP, EPUB, PDF i foldery z obrazkami. Komado samo niczego tu nie pobiera.

- **Dodawanie:** kliknij „Dodaj plik” albo przeciągnij pliki lub cały folder na stronę. Działa to też na iPadzie i MacBooku przez [dostęp zdalny](#dostęp-zdalny-z-laptopa). Aplikacja rozpoznaje serię, tom i rozdział z nazwy. Pliki leżą w folderze „Mangi” obok folderów z filmami, każda seria w swoim podfolderze, więc możesz je tam też wrzucać ręcznie. Inny folder wybierzesz w menu „⋯”, w „Gdzie leżą mangi”.
- **Układ:** webtoony (wysokie paski) otwierają się jako ciągłe przewijanie, a mangi stronami od prawej do lewej. Na szerokim ekranie widać dwie strony obok siebie, a rozkładówki w całości. Układ, kierunek, dopasowanie i przycinanie marginesów zmienisz ikoną suwaków i aplikacja pamięta je osobno dla serii.
- **Sterowanie:** boki ekranu i przesunięcie palcem zmieniają stronę, środek pokazuje paski, a dwa palce powiększają. Na klawiaturze działają strzałki i spacja, N i P (rozdziały), B (zakładka), M (miniatury), F (pełny ekran). Pełna lista jest w ustawieniach czytnika, w „Sterowanie”. Działa też pad.
- **Postęp** zapisuje się na komputerze z aplikacją, więc na każdym urządzeniu czytasz od tego samego miejsca. Po ostatniej stronie otwiera się następny rozdział.
- **AniList:** okładki i opisy pojawiają się same, a złe dopasowanie poprawisz w menu „⋯” serii. „Synchronizuj z AniList” w menu „⋯” zapisuje przeczytane rozdziały na Twoim koncie i oznacza tutaj te przeczytane tam. Postęp na AniList nigdy się nie cofa. W zakładce „AniList” widać Twoje listy mang.
- **PDF:** przy pierwszym pliku PDF aplikacja pobiera mały dodatek (ok. 4 MB) z pypi.org. Pliki CBR i CB7 rozpakowuje program „tar” wbudowany w Windows i macOS. Książek z samym tekstem i plików z zabezpieczeniem sklepu (DRM) czytnik nie otwiera.

## Na iPada i Maca, bez internetu

Film albo odcinek możesz zabrać na iPada lub MacBooka i obejrzeć bez internetu. Komado robi z niego osobny plik MP4 z polskimi napisami, a oryginał zostaje bez zmian.

1. W Bibliotece otwórz tytuł i kliknij „Na iPada lub Maca” przy filmie albo ikonę pobierania (strzałkę w dół) przy odcinku. „Cały sezon” nad odcinkami przygotuje wszystkie pobrane odcinki sezonu.
2. Wybierz napisy i jakość, a potem kliknij „Przygotuj”. Na telefonie i iPadzie wybierasz też, czy napisy mają być na stałe w obrazie. Postęp widać na ekranie „Pobieranie”.
3. Na iPadzie albo Macu otwórz Komado przez [dostęp zdalny](#dostęp-zdalny-z-laptopa), wejdź w „Pobieranie” i kliknij „Pobierz”. Na iPadzie plik trafia do aplikacji Pliki, a na Macu do folderu Pobrane. Wygodniejsze są osobne aplikacje: [na Maca](#komado-na-maca) i [na iPada](#komado-na-ipada).

- **Cały sezon:** „Pobierz cały sezon” w „Pobieranie” pobiera odcinki po kolei, także te, które dopiero się przygotowują. Zostaw ten ekran otwarty, dopóki nie skończy. Przeglądarka może zapytać o zgodę na pobranie kilku plików albo o każdy z osobna.
- **Napisy na stałe w obrazie** (domyślnie) widać w każdym odtwarzaczu, a w anime zostają ozdobne style. Obraz jest wtedy przeliczany do H.264, najwyżej 1080p, więc trwa to dłużej.
- **Napisy do włączenia w odtwarzaczu** nie zmieniają obrazu i są gotowe szybciej, ale to odtwarzacz decyduje, czy je pokaże. Napisy zapisane jako obrazki (PGS, VobSub) da się dodać tylko na stałe.
- Ręczne przesunięcie napisów z odtwarzacza obowiązuje też tutaj.
- Gotowe pliki leżą w ukrytym folderze `.kinomat-offline` obok folderu z serialami i znikają same: dobę po pobraniu, a niepobrane po tygodniu. Plik na iPadzie albo Macu zostaje, dopóki go nie usuniesz.
- Obejrzenie pobranego pliku nie zapisuje się w historii Komado.

## Dostęp zdalny z laptopa

W Ustawieniach, w „Dostęp zdalny”, włączysz otwieranie aplikacji z innego urządzenia, np. z laptopa w bibliotece. Filmy zostają na komputerze w domu.

1. Zainstaluj [Tailscale](https://tailscale.com/download) na komputerze z aplikacją i zaloguj się.
2. W „Dostęp zdalny” kliknij „Włącz”. Za pierwszym razem Tailscale poprosi na swojej stronie o zgodę na adres HTTPS.
3. Zainstaluj Tailscale na laptopie, zaloguj się na to samo konto i otwórz adres, który pokaże aplikacja.

**Gdy łącze przerywa:** przy oglądaniu z daleka odtwarzacz wczytuje do 5 minut filmu na zapas (przy bardzo dużych plikach mniej, bo ogranicza go pamięć przeglądarki). Ile już jest, widać na jasnej części paska. Krótka przerwa w sieci nie zatrzymuje filmu, a po dłuższej rusza on sam. Jeśli film często staje, łącze jest wolniejsze niż film: wybierz niższą jakość na pasku.

Przy kłopotach odtwarzacz pokazuje kod, a szczegóły zapisuje w dzienniku aplikacji (`%LOCALAPPDATA%\stremiopobieracz\dziennik.txt`), także wtedy, gdy film sam ruszył dalej:

| Kod | Co się stało |
| --- | --- |
| P1 | Połączenie z komputerem się zerwało. |
| P2 | Połączenie jest, ale nic nie przychodzi. |
| P3 | Tailscale odpowiada, a aplikacja na komputerze nie. |
| K1 | Aplikacja nie mogła odczytać albo przeliczyć filmu. |
| K2 | Strumień filmu skończył się za wcześnie, np. plik jest ucięty. |
| K3 | Komputer przysłał uszkodzony fragment filmu. |
| B1 | Przeglądarka nie umie odtworzyć obrazu. |
| B2 | Inny błąd w przeglądarce. |

Komputer w domu musi być włączony, zalogowany i nie może się usypiać. Aplikacja nadal słucha tylko na `127.0.0.1`, a połączenia przekazuje jej Tailscale w Twojej prywatnej sieci. Wpuszcza tylko urządzenia zalogowane na to samo konto i odrzuca ruch z publicznego Tailscale Funnel. Certyfikat HTTPS sprawia, że nazwa komputera w Tailscale trafia do publicznego rejestru certyfikatów, ale sama nazwa nie daje dostępu.

Z daleka nie widać przycisków, które otwierają coś na ekranie komputera w domu: „Otwórz plik”, „Pokaż w folderze”, „Wybierz folder”, „Otwórz w Stremio” i „Wyłącz aplikację”. Folder można wpisać ręcznie. Dostęp zdalny włącza się i wyłącza tylko na komputerze w domu.

## Komado na Maca

Program na MacBooka z macOS 13 albo nowszym. Ma te same ekrany co Komado na komputerze, bo się z nim łączy: filmy, pobieranie ze źródeł i ustawienia zostają na komputerze w domu. Sam pobiera filmy na Maca i odtwarza je bez internetu.

1. Włącz na komputerze [dostęp zdalny](#dostęp-zdalny-z-laptopa), a na Macu zainstaluj Tailscale i zaloguj się na to samo konto.
2. Otwórz na Macu Terminal, wklej to polecenie i naciśnij Enter. Wkłada Komado do folderu Aplikacje i je otwiera:

   ```
   curl -fL https://github.com/blakee200/stremiopobieracz/raw/main/macos/Komado.zip -o /tmp/Komado.zip && ditto -x -k /tmp/Komado.zip /Applications && open /Applications/Komado.app
   ```

3. Komado samo poszuka komputera. Kliknij przy nim „Połącz”. Jeśli go nie znajdzie, przepisz adres z „Dostęp zdalny”.

Możesz też pobrać [Komado.zip](https://github.com/blakee200/stremiopobieracz/raw/main/macos/Komado.zip) w przeglądarce, ale program nie jest podpisany kontem Apple, więc Mac za pierwszym razem go zatrzyma. Trzeba go wtedy dopuścić w Ustawieniach systemowych, w „Prywatność i ochrona”.

- **Pobieranie na Maca:** w Bibliotece kliknij „Na tego Maca” przy filmie, odcinku albo sezonie i wybierz jakość. „Oryginalna” rusza od razu, bo Mac dostaje plik bez zmian, z napisami i dźwiękiem w środku. Mniejsze jakości komputer musi najpierw przeliczyć. Pobieranie działa także przy zamkniętym oknie. Po zerwaniu połączenia, uśpieniu albo ponownym uruchomieniu Komado dokańcza od miejsca, w którym skończyło.
- **Oglądanie bez internetu:** pobrane filmy są w zakładce „Na tym Macu” i w folderze Filmy → Komado. Po odcinku włącza się następny pobrany z tego sezonu. Oryginalne pliki odtwarza biblioteka VLC, którą program pobiera raz (ok. 55 MB) z videolan.org, dlatego grają też filmy AV1 na Macach bez sprzętowego dekodera. Spacja to pauza, strzałki przewijają i zmieniają głośność, a F włącza pełny ekran.
- **Miejsce oglądania** z filmu obejrzanego bez internetu trafia do Komado na komputerze, gdy wróci połączenie.
- **Zamknięcie okna** nie przerywa pobierania. Komado kończy ⌘Q.
- **Nowe wersje** tego programu instalują się po kliknięciu „Zainstaluj”. Ekrany aktualizują się razem z Komado na komputerze.

## Komado na iPada

Aplikacja na iPada z iPadOS 16 albo nowszym. Pobiera filmy i odcinki z Twojej biblioteki na komputerze i odtwarza je z napisami, także bez internetu. Nie ma jej w App Store, więc wgrywa się ją z komputera.

1. Pobierz [Komado.ipa](https://github.com/blakee200/stremiopobieracz/releases/download/ipad/Komado.ipa) i [Sideloadly](https://sideloadly.io). Na Windows potrzebuje on iTunes i iCloud ze strony Apple, a nie z Microsoft Store.
2. Podłącz iPada kablem, przeciągnij `Komado.ipa` do Sideloadly, wpisz swoje konto Apple i kliknij „Start”.
3. Na iPadzie włącz „Tryb programisty” (Ustawienia → Prywatność i ochrona), a potem zaufaj swojemu kontu w Ustawienia → Ogólne → VPN i zarządzanie urządzeniem.
4. Włącz na komputerze [dostęp zdalny](#dostęp-zdalny-z-laptopa), a na iPadzie Tailscale na tym samym koncie. W Komado wklej adres z „Dostęp zdalny” i kliknij „Połącz”.

- **Odnawianie:** przy darmowym koncie Apple aplikacja działa 7 dni. Potem trzeba ją wgrać jeszcze raz tak samo, na tę, która już jest. Sideloadly umie robić to sam w tle („Automatic App Refresh”), gdy komputer jest włączony, a iPad jest w tej samej sieci Wi-Fi. Filmy i miejsca oglądania zostają, o ile nie usuniesz aplikacji. Komado przypomni o tym dzień wcześniej. Bez odnowienia się nie otworzy, także bez internetu.
- **Pobieranie:** w zakładce „Z komputera” wybierz film, odcinki albo cały sezon. „Oryginalna” jakość rusza od razu, a mniejszą komputer musi najpierw przeliczyć i wtedy zostaw Komado otwarte, aż zacznie się pobierać. Potem możesz zablokować ekran. Nie zamykaj aplikacji, wyrzucając ją z listy ostatnich, bo iPadOS przerywa wtedy pobieranie do następnego otwarcia.
- **Openingi i endingi** aplikacja pomija sama, a po odcinku włącza następny pobrany. Czasy dostaje od komputera przy pobieraniu, więc działa to też bez internetu. Zanim wyjdziesz z domu, otwórz Komado na chwilę, żeby je dobrała. Gdy komputer nie zna czasu openingu, jest przycisk „1:25 do przodu”. Pomijanie i następny odcinek wyłączysz w menu z dymkiem na górze.
- **Napisy** wybierasz w tym samym menu. Zwykłe napisy (SRT) możesz tam powiększyć, a te z własnym wyglądem (ASS, częste w anime) mają wielkość ustaloną w pliku.
- **Sterowanie:** dotknięcie pokazuje przyciski, a podwójne z boku przewija o 10 sekund. Działają też przyciski na słuchawkach i klawiatura (spacja, strzałki, N, S).
- **Własne pliki:** menu „⋯” → „Dodaj z aplikacji Pliki”. Możesz też wrzucić je do folderu Komado w aplikacji Pliki. Napisy z osobnego pliku muszą nazywać się tak samo jak film.
- **Miejsce oglądania** trafia do Komado na komputerze, gdy wróci połączenie.
- **Nowa wersja:** aplikacja sama pokaże, że jest, i da link do pliku. Zainstalować się sama nie może, bo iPadOS na to nie pozwala.

Filmy odtwarza [VLCKit](https://code.videolan.org/videolan/VLCKit) na licencji LGPL 2.1.

## Miejsce na dysku

W menu z boku widać wolne miejsce na dyskach, na które pobierasz, i to, ile zostanie po całej kolejce. Przed pobraniem aplikacja pokazuje, ile miejsca zostanie, i oznacza jakości sezonu, które się nie zmieszczą. Gdy brakuje miejsca, pyta, czy pobrać tylko tyle plików, ile się zmieści. Rozmiary pochodzą z opisów źródeł, więc są przybliżone.

Wbudowanie napisów wymaga przez chwilę dodatkowego miejsca na drugą kopię pliku i aplikacja to uwzględnia. Dokładny rozmiar sprawdza jeszcze raz na początku pobierania. Gdy plik się nie zmieści, nie zaczyna go pobierać. Zwolnij wtedy miejsce i kliknij „Ponów”.

## Tylko oryginalny dźwięk

Aplikacja pobiera filmy i seriale w języku, w którym powstały, a anime po japońsku. Źródła, które według nazwy mają tylko dubbing albo lektora, nie pojawiają się na liście i nie wybierają się same. Nad listą widać, ile ich ukryto. Wydania z kilkoma językami (np. „Dual Audio”, „MULTi”, „ITA ENG”) i takie, których nazwa nic nie mówi o dźwięku, zostają.

Po pobraniu aplikacja sprawdza sam plik:

- Gdy obok oryginału jest lektor albo dubbing, usuwa go. Obraz, oryginalny dźwięk i napisy zostają bez zmian. Działa to w plikach MKV i MP4. Usuniętej ścieżki nie da się przywrócić.
- Gdy oryginału nie ma, bierze następne źródło. Jeśli nie ma już innego, plik zostaje, a przy pobraniu widać ostrzeżenie.
- Ścieżek bez podanego języka nie rusza.

Język oryginału pochodzi z TMDB (gdy masz wklejony klucz), TVmaze i Wikidata. W filmach, w których mówi się kilkoma językami (np. „Pianista”), Wikidata podaje wszystkie, więc każdy z nich liczy się jako oryginał. Klucz TMDB daje tu dokładniejszy wynik, bo podaje jeden język. Gdy żadne z nich go nie zna, aplikacja kieruje się krajem produkcji, ale wtedy tylko ukrywa źródła i niczego nie usuwa z plików.

Filmów pobranych wcześniej aplikacja nie zmienia. Jeśli mają kilka ścieżek, odtwarzacz włącza oryginalną, chyba że w Ustawieniach, w „Odtwarzanie”, wybierzesz inny język.

## Przerwane pobieranie i niedziałające źródła

Kolejka jest zapisywana na dysku. Po zamknięciu aplikacji albo restarcie komputera pobierania wznawiają się same przy następnym uruchomieniu, od miejsca przerwania (cofają się o 32 MB na wypadek uszkodzonej końcówki pliku). Linki w zapisanej kolejce są zaszyfrowane tak samo jak ustawienia.

Gdy źródło zwraca błąd, stoi w miejscu przez 3 minuty albo przez 10 minut nie jest gotowe w Real-Debrid, aplikacja przechodzi na następne najlepsze, najwyżej 5 razy. Zapasowe źródło nigdy nie ma wyższej jakości, a jeśli wybrane miało polskie napisy, zapasowe też musi je mieć. Gdy pobrana jest ponad połowa pliku, aplikacja czeka trzy razy dłużej. Bez internetu nic nie zmienia, tylko czeka na połączenie.

## Aktualizacje

Aplikacja przy uruchomieniu i potem co 5 minut sprawdza GitHuba. Gdy jest nowa wersja, na stronie pojawia się okienko z przyciskiem „Zainstaluj”, a na Windowsie także powiadomienie, nawet przy zamkniętej karcie. Bez Twojego kliknięcia nic się nie instaluje. „Później” chowa okienko do następnej wersji, a przycisk „Zaktualizuj” zostaje w menu. Podczas pobierania instalacja jest zablokowana. Jeśli wolisz, żeby nowe wersje instalowały się same, włącz „Instaluj nowe wersje bez pytania” w Ustawieniach. Poprzednia wersja zostaje w folderze `.poprzednia` i wraca automatycznie, jeśli nowa się nie uruchomi.

Repo jest publiczne, więc token nie jest potrzebny. Gdyby znów było prywatne, potrzebny będzie token. [Utwórz go](https://github.com/settings/personal-access-tokens/new) z dostępem „Only select repositories” → stremiopobieracz i uprawnieniem „Contents: Read-only”, a potem wklej w Ustawieniach, w „Aplikacja i aktualizacje”.

Aktualizuje się kopia z instalatora i z ZIP-a. Folder sklonowany przez git zostaje nietknięty.

## Wydajność

W Ustawieniach, w „Wydajność”, widać, co i jak szybko działa. Pomiary zbierają się same podczas zwykłego używania, więc zakładka zapełni się po pierwszych pobraniach. Do wyboru są ostatni dzień, 7 dni albo 30 dni.

- **Napisy:** typowy czas na plik, podział na etapy (szukanie w bazach, odczyt dźwięku, dopasowanie, wbudowanie), szybkość odczytu z dysku, skuteczność każdej bazy i lista ostatnich plików.
- **Płynność strony:** wczytanie, reakcja na kliknięcia, płynność przewijania i zacięcia, osobno dla każdego ekranu, oraz funkcje, które stronę zacinają. Zacięcia i reakcję na kliknięcia najdokładniej podają Chrome i Edge.
- **Pobieranie i źródła:** szybkość pobierania, czas odpowiedzi dodatków i stron oraz samej aplikacji.

Na górze są najważniejsze rzeczy do poprawy, gdy pomiarów jest dość, żeby coś z nich wynikało. „Kopiuj raport” kopiuje całość jako tekst bez tytułów filmów. Dane leżą tylko na Twoim komputerze, w pliku `wydajnosc.json` obok ustawień, najwyżej przez 60 dni. „Wyczyść dane” je usuwa.

## Automatyczne napisy

W Ustawieniach, w „Napisy”, zaznaczasz źródła. Są sprawdzane w tej kolejności, aż napisy będą pasować do dźwięku:

| Źródło | Co zawiera | Czego wymaga |
|---|---|---|
| AnimeSub.info | anime, polskie | niczego |
| NapiProjekt | filmy i seriale, polskie | niczego |
| Napisy24 | filmy i seriale, polskie | loginu i hasła |
| [OpenSubtitles](https://www.opensubtitles.com/consumers) | wszystkie języki | klucza API, login zwiększa limit |
| SubDL | wszystkie języki | klucza API |
| SubSource | wiele języków, także polski | klucza API |
| SubVault | seriale, głównie angielskie | niczego |
| Jimaku | anime, japońskie | klucza API |

Przy pobieraniu wybierasz:

- **Jeden plik z napisami:** pobrany plik zostaje zamieniony na MKV z tym samym obrazem i dźwiękiem, w którym są tylko te napisy. Pozostałe ścieżki napisów znikają.
- **Napisy w osobnym pliku:** film i `.srt` o tej samej nazwie.
- **Bez napisów.**

Jeśli pobrany film ma już w sobie pełne napisy w Twoim języku (także bez podpisu, bo język poznaje po treści), aplikacja najpierw sprawdza, czy zgadzają się z dźwiękiem:

- **Pasują:** zostają, a bazy napisów nie są w ogóle pytane, więc nie zużywa się dzienny limit. Napisy w innych językach znikają, a gdy ich nie ma, plik zostaje bez zmian.
- **Są przesunięte:** aplikacja je poprawia, też bez pobierania nowych.
- **Nie pasują, są niepełne albo nie ma pewności:** szuka w bazach, a powód widać przy filmie.

**Anime bez polskich napisów:** gdy nie ma ich nigdzie, a w pliku są pełne napisy i osobna ścieżka „Signs & Songs” w tym samym języku, ta druga znika, a pełne włączają się same. Jeśli „Signs & Songs” to jedyne napisy, zostają.

Polskie napisy zapisane jako obrazki (z Blu-ray albo DVD) nie wystarczają, bo odtwarzacz Komado ich nie pokaże, więc aplikacja szuka wtedy tekstowych.

Napisy z baz dopasowuje do dźwięku silnikiem [LAPSE](https://github.com/Schwponaco-org/lapse) z pakietu [AutoSubSync](https://github.com/denizsafak/AutoSubSync), który poprawia przesunięcie, inną liczbę klatek na sekundę i wycięte sceny oraz podaje, jak bardzo jest pewny wyniku. Gdy jest pewny, na tym koniec. Gdy nie jest, pozostałe dwa silniki ruszają jednocześnie: ffsubsync też słucha dźwięku, a trzeci dopasowuje polskie napisy do angielskich z filmu (tekstowych albo obrazkowych z Blu-ray; gdy ich nie ma, do innych obcych). Potem wspólny miernik (`miernik.py`) sprawdza, jak dobrze każdy wynik pokrywa się z mową i z obcymi napisami, i wybiera najlepszy. Od 7 punktów napisy pasują, obce mają do 5. Dopiero potem aplikacja próbuje kolejnych napisów z baz. Tak samo działa sprawdzanie biblioteki. Niepewnych nie wbudowuje bez pytania: zapisuje najlepsze z nich obok filmu i pisze, czy mogą nie pasować, czy raczej są do innego filmu.

**Scena przed openingiem:** w innym wydaniu odcinka opening bywa dłuższy, krótszy albo poprzedzony planszą, więc napisy dobre po openingu przed nim się rozjeżdżają. Aplikacja po dopasowaniu całego odcinka sprawdza ten początek osobno i w razie potrzeby przesuwa tylko jego. Dotyczy to anime i seriali. Najpewniej działa, gdy w pliku są angielskie napisy. Gdy jest tylko dźwięk, pomaga znajomość czasu openingu: aplikacja bierze go z rozdziałów pliku albo porównuje dźwięk z innymi pobranymi odcinkami tego sezonu, a potem dopasowuje scenę tylko do miejsca przed nim. Gdy wynik nie jest wyraźny, zostawia ją bez zmian. Odcinki sprawdzone przed tą zmianą zostaną sprawdzone jeszcze raz przy następnym sprawdzaniu biblioteki.

**Scena zaraz po openingu:** gdy napisy są z wersji telewizyjnej z dodatkową planszą, aplikacja przesuwa części odcinka osobno i dopilnowuje, żeby podział wypadł w przerwie między scenami. Jeśli w gotowym pliku dwie sceny mają napisy naraz, „Sprawdź napisy” pokazuje „Niepewne”, a „Napraw” pobiera napisy jeszcze raz.

Gdy film zostaje bez napisów, przy nim samym (w „Pobieraniu”, w Bibliotece i na ekranie „Napisy”) jest powód: które źródła sprawdzono i czy napisów tam nie ma, są, ale nie pasują, czy źródło nie odpowiedziało albo skończył się dzienny limit.

Gdy przeszkodził dzienny limit albo źródło, które nie odpowiadało, film trafia na listę „Czekają na napisy” (Biblioteka → „⋯” → „Napisy”) z godziną następnej próby. Po odnowieniu limitu aplikacja sama szuka tych napisów jeszcze raz, od najdłużej czekających, i dodaje tylko te, których jest pewna. Gdy limit znowu się skończy, reszta czeka do następnego odnowienia. Komputer nie musi być wtedy włączony, bo zaległe próby ruszają po uruchomieniu aplikacji. Źródło, które nie odpowiada, jest sprawdzane po godzinie, a potem coraz rzadziej, przez kilka dni. Filmy, do których napisów nie ma w żadnym źródle, nie trafiają na tę listę. „Spróbuj teraz” nie czeka na limit, a „Nie szukaj” zdejmuje film z listy.

### Tłumaczenie anime z angielskiego

Gdy polskich napisów do anime nie ma w żadnym źródle albo żadne nie pasują, aplikacja może je przygotować z angielskich. W Ustawieniach, w „Napisy”, zaznacz „Tłumacz anime z angielskiego” i wklej [klucz Gemini](https://aistudio.google.com/apikey). Klucz jest darmowy, z dziennym limitem.

- „Wypróbuj na przykładowym dialogu” (widoczne po zapisaniu klucza) tłumaczy krótką scenę i pokazuje ją obok oryginału, żeby można było ocenić jakość.
- Angielskie napisy bierze z pliku. Gdy są tam jako obrazki z Blu-ray (PGS), tekst odczytuje z nich najpierw Gemini, więc taki odcinek zużywa dwa zapytania zamiast jednego. Gdy nie ma ich wcale, z zaznaczonych źródeł, o ile na pewno pasują do dźwięku. Z innych języków nie tłumaczy.
- Pilnuje, żeby każde tłumaczenie stało przy swojej kwestii. „Sprawdź napisy” wykrywa też gotowe napisy, w których tekst jest o kwestię obok, choć czasy się zgadzają, i „Napraw” ustawia je bez pobierania nowych.
- Tłumaczy wiernie, bez lokalizacji: imiona, „-san”, nazwy i żarty zostają takie, jak w angielskich.
- Gdy znalazły się polskie napisy pod inną wersję odcinka (najpierw z AnimeSub.info), ich tekst jest wzorem: aplikacja ustawia go w czasach angielskich, a brakujące kwestie tłumaczy.
- Ścieżka w filmie nazywa się wtedy „Polski (tłumaczenie automatyczne)” albo „Polski (AnimeSub.info, dopasowane automatycznie)”. Angielskie napisy znikają z pliku tak samo, jak przy zwykłych.
- Gdy źródło polskich napisów ma chwilowy kłopot albo wyczerpany limit, aplikacja czeka na nie około doby, zanim zacznie tłumaczyć. Po wyczerpaniu limitu Gemini odcinek trafia na listę „Czekają na napisy”.
- Do Google wysyłany jest tytuł i tekst napisów. W darmowej wersji Google może ich używać do ulepszania swoich usług.

Film jest czytany z dysku raz. Dźwięk następnego filmu w kolejce aplikacja odczytuje, gdy poprzedni jest jeszcze dopasowywany.

Za pierwszym razem AutoSubSync instaluje się sam w folderze `.napisync` w katalogu domowym. Wymaga to Pythona 3.10-3.14 (najlepiej 3.13).

Plik `napisy.py` pochodzi z repo NapiSync. Zmiany wprowadzaj tam i kopiuj tutaj.

## Przesyłanie na telewizor

W odtwarzaczu kliknij ikonę telewizora (albo klawisz T) i wybierz urządzenie z listy. Film gra od miejsca, w którym jesteś, a strona staje się pilotem: pauza, przewijanie, głośność, dźwięk, napisy i następny odcinek. Możesz ją zamknąć i oglądać dalej, ale komputer musi pozostać włączony.

| Urządzenie | Jak | Co dostaje |
|---|---|---|
| Telewizor Samsung | DLNA | oryginalny plik z dysku; gdy dźwięk to DTS, TrueHD albo FLAC, oryginalny obraz z dźwiękiem Dolby Digital |
| Android TV, np. dekodery Play, oraz Chromecast | Google Cast | oryginalny obraz z dźwiękiem AAC, do 5.1 |

Obraz jest przeliczany (H.264, najwyżej 1080p, bez HDR) tylko wtedy, gdy urządzenie nie zna jego formatu, np. 10-bitowego H.264 z części anime. Strona wtedy o tym mówi. Napisy z dużego pliku trzeba najpierw z niego wyjąć, więc pierwszy start może potrwać do minuty. Na dekoderze przewijaj ze strony, bo jego pilot może tego nie umieć.

Komputer i telewizor muszą być w tej samej sieci domowej. Za pierwszym razem Windows zapyta, czy przepuścić Pythona przez zaporę: wybierz „Zezwalaj”. Aplikacja otwiera wtedy osobny port (8766) tylko na czas przesyłania i podaje przez niego jeden film pod losowym adresem. Gdy okienko nie wyskoczyło albo wybrano w nim „Anuluj”, kliknij „Odblokuj w zaporze” pod listą urządzeń. Dostęp dostaną tylko urządzenia z sieci domowej.

Aplikacja pyta o telewizory całą sieć, a oprócz tego sama łączy się z adresami w sieci domowej, bo zapora albo router potrafią zgubić odpowiedź. Gdy telewizora mimo to nie ma na liście, wpisz jego adres IP w „Nie widać telewizora?”. Samsung może za pierwszym razem zapytać na ekranie, czy zezwolić temu komputerowi.

## Komado na telewizor Samsung

Osobna aplikacja na telewizory Samsung z Tizenem. Pokazuje bibliotekę z komputera, odtwarza ją i pobiera pliki na telewizor. Sterujesz pilotem. Szukanie i pobieranie nowych filmów zostaje na komputerze.

### Instalacja (raz)

Telewizor i komputer muszą być w tej samej sieci domowej, a telewizor włączony.

1. Na komputerze otwórz Ustawienia → „Komado na Samsunga” i kliknij „Włącz”. Gdy pojawi się „Odblokuj w zaporze”, też to kliknij. Zostaw tę stronę otwartą, jest na niej adres komputera.
2. Na telewizorze otwórz Aplikacje, zjedź na sam dół do „Ustawienia aplikacji” (App Settings) i wpisz pilotem 12345. Jeśli pilot nie ma cyfr, użyj przycisku 123. W okienku włącz „Developer mode”, w „Host PC IP” wpisz adres komputera i zatwierdź.
3. Uruchom telewizor ponownie: przytrzymaj przycisk zasilania na pilocie, aż pokaże się logo, albo wyjmij wtyczkę na 30 sekund.
4. Na komputer pobierz [Komado.wgt](https://github.com/blakee200/stremiopobieracz/raw/main/tizen/Komado.wgt) i [Apps2Samsung](https://github.com/Apps2Samsung/Apps2Samsung/releases/latest) (na Windows plik `win-x64.zip`). To niezależny, darmowy program, który wgrywa aplikacje na telewizory Samsunga.
5. W Apps2Samsung wybierz telewizor, potem „Install a file…” i wskaż Komado.wgt. Program poprosi o zalogowanie na konto Samsung, bo telewizor przyjmuje tylko aplikacje podpisane certyfikatem z takiego konta.
6. Otwórz Komado na telewizorze. Samo znajdzie komputer i pokaże kod. Na komputerze sprawdź, czy kod jest taki sam, i kliknij „Zezwól”.

| Kłopot | Co zrobić |
|---|---|
| Apps2Samsung nie widzi telewizora | Sprawdź „Host PC IP” i jeszcze raz uruchom telewizor ponownie. |
| „Author certificate not match” | Usuń Komado z telewizora i wgraj je ponownie. |
| Windows nie pozwala otworzyć Apps2Samsung | Program nie ma podpisu wydawcy. Przy SmartScreen wybierz „Więcej informacji” → „Uruchom mimo to”. Inteligentna kontrola aplikacji (Smart App Control) blokuje go całkiem. Nie wyłączaj jej pochopnie, bo czasem nie da się jej włączyć z powrotem. |
| Komado na telewizorze nie znajduje komputera | Kliknij na komputerze „Odblokuj w zaporze” albo wpisz adres ręcznie. |

### Aktualizacje

Przy każdym uruchomieniu i co kilka minut Komado na telewizorze sprawdza nową wersję w internecie, a gdy go nie ma, na komputerze. Nową pobiera i włącza samo, ale nie przerywa filmu ani pobierania. Gdy nowa wersja się nie uruchomi, wraca poprzednia. Plik Komado.wgt trzeba wgrać ponownie tylko wtedy, gdy zmienią się uprawnienia aplikacji. Komado samo o tym powie.

### Ustawienia na telewizorze

Przycisk „Ustawienia” jest na górze ekranu.

- **Język dźwięku:** pierwszy i drugi, osobno dla filmów, seriali i anime. Wspólny z komputerem.
- **Wygląd napisów:** wielkość, kolor, tło, czcionka i odległość od dołu, z podglądem. Wartość zmienisz strzałkami ← →. Wielkość dotyczy tylko telewizora, reszta jest wspólna z komputerem. To samo znajdziesz w filmie, w „Napisy” → „Wygląd napisów”.
- **Jakość pobierania:** oryginał, 1080p, 720p, 480p albo pytanie za każdym razem. Gdy zabraknie miejsca, Komado i tak zapyta.
- **Usuwaj obejrzane odcinki:** odcinek pobrany na telewizor sam z niego znika po obejrzeniu albo ręcznym oznaczeniu, gdy tylko komputer zapisze, że go obejrzano. Pliki na komputerze i pobrane filmy zostają. Domyślnie włączone.
- **Animacje:** „automatycznie” wyłącza płynne przewijanie menu, gdy telewizor za nim nie nadąża. Możesz też wyłączyć je sam, jeśli menu reaguje z opóźnieniem. Na filmy nie ma to wpływu.

### Pilot

| Przycisk | W bibliotece | W filmie |
|---|---|---|
| Strzałki | wybór | ← → przewijanie (przytrzymaj, żeby przyspieszyć), ↑ ↓ przyciski na ekranie |
| OK | otwórz | pauza |
| OK przytrzymany | menu tytułu albo odcinka | |
| Wstecz | wróć | schowaj pasek, wróć |

Openingi i endingi pomijają się same, a po odcinku włącza się następny. Miejsce, w którym przerwiesz, jest wspólne z komputerem.

### Pobieranie, ograniczenia i bezpieczeństwo

- Serial w „Oglądaj dalej” otwiera swoją stronę, film włącza się od razu. Przytrzymaj tam OK na tytule, żeby usunąć go z tej listy (także na komputerze, pliki zostają) albo oznaczyć jako obejrzany.
- Kilka odcinków naraz: na stronie serialu wybierz „Zaznacz odcinki”, zaznacz je przyciskiem OK, a potem strzałką w górę przejdź do „Pobierz” albo „Oznacz jako obejrzane”. Pobrane możesz tak samo usunąć z telewizora. Wstecz kończy zaznaczanie. Przytrzymanie OK na odcinku otwiera menu tylko tego odcinka.
- Pobieranie trwa tylko wtedy, gdy Komado jest otwarte na telewizorze. Telewizory mają mało pamięci, więc zwykle zmieści się kilka odcinków. Ile jest wolnego i ile zajmują filmy z Komado, widać w „Pobrane” i przed pobraniem. Żeby usunąć kilka plików naraz, kliknij tam „Zaznacz” (albo przytrzymaj OK na filmie), zaznacz pliki przyciskiem OK i wybierz „Usuń zaznaczone”. Pliki na komputerze zostają. Można też podłączyć dysk USB.
- Przy endingu pojawia się karta następnego odcinka z odliczaniem, taka sama jak [w odtwarzaczu na komputerze](#odtwarzacz). OK włącza go od razu, a „Zostań tutaj” zostawia napisy końcowe. Opis następnego odcinka wczytuje się wcześniej, ale sam film telewizor otwiera dopiero po zamknięciu poprzedniego, więc na chwilę widać ekran z tytułem.
- Odinstalowanie aplikacji usuwa pliki z pamięci telewizora.
- Dźwięku DTS i TrueHD telewizor nie zna, więc komputer przelicza go w trakcie na Dolby Digital. Obraz zostaje wtedy oryginalny.
- Napisów zapisanych jako obrazki (np. PGS z Blu-ray) nie da się włączyć.
- Komado na komputerze słucha w sieci domowej na porcie 8767. Filmy dostaje tylko telewizor, na który pozwolisz, i nie może on usuwać plików z komputera. Połączenie w sieci domowej nie jest szyfrowane. Telewizor odłączysz w Ustawieniach, w „Komado na Samsunga”.
- Gdy coś nie działa, na telewizorze wybierz „Komputer” → „Wyślij dziennik na komputer”.

## Oglądanie na telewizorze bez komputera

W Ustawieniach, w „Telewizor”, wybierz pendrive albo dysk USB (sformatowany jako exFAT). Aplikacja kopiuje na niego gotowe filmy, automatycznie albo po wybraniu „Kopiuj na TV” w menu „⋯” przy gotowym pobraniu. Dźwięk DTS, TrueHD i FLAC zamienia na Dolby Digital Plus, bo telewizory Samsung go nie odtwarzają. Obraz zostaje bez zmian, a oryginał na komputerze nietknięty.

## Dźwięk i napisy na liście

Dźwięk i napisy są rozpoznawane z opisu i nazwy pliku. „Nie podano” znaczy, że opis nic o tym nie mówi, a nie że ich brakuje. Pole „Tylko polskie” zostawia streamy, w których rozpoznano polski dźwięk lub napisy.

## Real-Debrid

Gdy pliku nie ma jeszcze w Real-Debrid, dodatek podsuwa krótki filmik zastępczy. Aplikacja go nie zapisuje, tylko sprawdza co 30 sekund (do godziny), czy prawdziwy plik jest gotowy, i wtedy zaczyna pobieranie.

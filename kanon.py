"""Baza tytułów wartych obejrzenia: 1000 filmów (głównie Europa, Stany i Azja), seriale i anime. Same fakty, bez opisów i plakatów.

Zebrane 2026-12-23. Filmy to laureaci nagród i ankieta krytyków, a resztę uzupełniają wysoko oceniane i znane tytuły z Cinemeta,
z limitami na region, dekadę i reżysera, żeby nie wygrały same hity. Miejsca w ankiecie Sight and Sound podają BFI i Smithsonian Magazine:
pierwszą dwudziestkę i część dalszych tytułów, a nie całą setkę. Cannes i Wenecja: Wikipedia, Oscary: ABC7. Anime: AniList, seriale: oceny IMDb.
Część lat poprawiono ręcznie, a największe klasyki i polskie filmy (cecha „Polska”, a najważniejsze tytuły mają „Klasyka”) dopisano z osobnej listy.

Wiersz: numer|f albo s|tytuł|rok|reżyseria albo studio|gatunki|minuty|ocena (IMDb, przy anime AniList)|region|sezony|odcinki|cechy|listy
Region: E Europa, U Stany, A Azja, - reszta świata. Lista to skrót:miejsce (ss) albo skrót:rok nagrody.
Listy z 4chana to same tytuły: filmy z list /tv/ przepisanych na iCheckMovies (z dwóch dłuższych tylko początek), anime z grafik /a/
zachowanych na edison23.net. Tytuły, których nie było w bazie, są w _4CHAN_FILMY i _4CHAN_ANIME, a miejsca na listach w _4CHAN.
Filmy z „Great Movies” Rogera Eberta są w ebert.py.
"""

import ebert
import mangi_baza

LISTY = {
    "ss": ("Ankieta krytyków Sight and Sound 2022", "https://www.bfi.org.uk/news/revealed-results-2022-sight-sound-greatest-films-all-time-poll"),
    "palma": ("Złota Palma w Cannes", "https://en.wikipedia.org/wiki/Palme_d%27Or"),
    "lew": ("Złoty Lew w Wenecji", "https://en.wikipedia.org/wiki/Golden_Lion"),
    "oscar": ("Oscar za najlepszy film", "https://en.wikipedia.org/wiki/Academy_Award_for_Best_Picture"),
    "ebert": ("„Great Movies” Rogera Eberta", "https://www.rogerebert.com/great-movies"),
    "tv": ("Ulubione filmy /tv/", "https://icheckmovies.com/lists/slashtvslashs+favorite+films/haipayazoo/"),
    "tvtop": ("Top 100 filmów /tv/", "https://icheckmovies.com/lists/top+100+films+a+list+by+4chans+slashtvslash/jvct/"),
    "tvess": ("Niezbędnik /tv/", "https://icheckmovies.com/lists/slashtvslashs+essential+chart/nbatt23/"),
    "tvdziw": ("Przewodnik /tv/ po dziwnym kinie", "https://icheckmovies.com/lists/slashtvslashs+guide+to+entry+level+strange+shit/manwithpetgull/"),
    "a1": ("Zanim zapytasz /a/, co obejrzeć", "https://edison23.net/dir/ar/img/_recommend01.jpg"),
    "a2": ("Polecane przez /a/ według gatunków", "https://edison23.net/dir/ar/img/_recommend02.jpg"),
    "a3": ("Dobre filmy anime z /a/", "https://edison23.net/dir/ar/img/anime_movies.jpg"),
    "a4": ("Ukryte perełki z /a/", "https://edison23.net/dir/ar/img/hidden_gems.jpg"),
}
CZAN = {"tv", "tvtop", "tvess", "tvdziw", "a1", "a2", "a3", "a4"}         # listy z 4chana

_FILMY = """\
tt0000417|f|A Trip to the Moon|1902|Georges Méliès|Short, Adventure, Comedy|15|8.1|E|||Klasyka|
tt0006864|f|Intolerance|1916|D.W. Griffith|Drama, History|197|7.6|U|||Klasyka|
tt0010323|f|The Cabinet of Dr. Caligari|1920|Robert Wiene|Horror, Mystery, Thriller|76|8.0|E|||Klasyka|
tt0013442|f|Nosferatu|1922|F.W. Murnau|Fantasy, Horror|94|7.8|E|||Klasyka|
tt0015881|f|Greed|1924|Erich von Stroheim|Drama, Thriller, Western|140|8.0|U|||Klasyka|
tt0015324|f|Sherlock Jr.|1924|Buster Keaton|Action, Comedy, Romance|45|8.1|U|||Klasyka|
tt0015648|f|Battleship Potemkin|1925|Sergei Eisenstein|Drama, History, Thriller|75|7.9|E|||Klasyka|
tt0015864|f|The Gold Rush|1925|Charles Chaplin|Adventure, Comedy, Drama|95|8.1|U|||Klasyka|
tt0017925|f|The General|1926|Clyde Bruckman, Buster Keaton|Action, Adventure, Comedy|79|8.1|U|||Klasyka|
tt0017136|f|Metropolis|1927|Fritz Lang|Drama, Sci-Fi|148|8.2|E|||Klasyka|
tt0018455|f|Sunrise|1927|F.W. Murnau|Drama, Romance|94|8.1|U||||ss:11
tt0018578|f|Wings|1927|William A. Wellman, Harry d'Abbadie d'Arrast|Drama, Romance, War|144|7.5|U||||oscar:1927
tt0019254|f|The Passion of Joan of Arc|1928|Carl Theodor Dreyer|Biography, Drama, History|81|8.1|E|||Klasyka|
tt0019760|f|Man with a Movie Camera|1929|Dziga Vertov|Documentary|68|8.3|E||||ss:9
tt0019729|f|The Broadway Melody|1929|Harry Beaumont|Drama, Musical, Romance|101|5.5|U||||oscar:1929
tt0020629|f|All Quiet on the Western Front|1930|Lewis Milestone|Drama, War|133|8.1|U||||oscar:1930
tt0021746|f|Cimarron|1931|Wesley Ruggles|Drama, Western|123|5.8|U||||oscar:1931
tt0021749|f|City Lights|1931|Charles Chaplin|Comedy, Drama, Romance|87|8.5|U|||Klasyka|
tt0021884|f|Frankenstein|1931|James Whale|Drama, Horror, Sci-Fi|70|7.7|U|||Klasyka|
tt0022100|f|M|1931|Fritz Lang|Crime, Mystery, Thriller|110|8.3|E|||Klasyka|
tt0022913|f|Freaks|1932|Tod Browning|Drama, Horror|64|7.8|U|||Klasyka|
tt0022958|f|Grand Hotel|1932|Edmund Goulding|Drama, Romance|112|7.3|U||||oscar:1932
tt0023622|f|Trouble in Paradise|1932|Ernst Lubitsch|Comedy, Crime, Romance|83|7.9|U|||Klasyka|
tt0023876|f|Cavalcade|1933|Frank Lloyd|Drama, Romance, War|112|5.7|U||||oscar:1933
tt0023969|f|Duck Soup|1933|Leo McCarey|Comedy, Musical|68|7.7|U|||Klasyka|
tt0024216|f|King Kong|1933|Merian C. Cooper, Ernest B. Schoedsack|Adventure, Horror|100|7.9|U|||Klasyka|
tt0025316|f|It Happened One Night|1934|Frank Capra|Comedy, Romance|105|8.1|U|||Klasyka|oscar:1934
tt0024844|f|L'Atalante|1934|Jean Vigo|Adventure, Drama, Romance|88|7.7|E|||Klasyka|
tt0026138|f|Bride of Frankenstein|1935|James Whale|Drama, Horror, Sci-Fi|75|7.8|U|||Klasyka|
tt0026752|f|Mutiny on the Bounty|1935|Frank Lloyd|Adventure, Biography, Drama|132|7.6|U||||oscar:1935
tt0027977|f|Modern Times|1936|Charles Chaplin|Comedy, Drama, Romance|87|8.5|U|||Klasyka|
tt0027698|f|The Great Ziegfeld|1936|Robert Z. Leonard|Drama, Musical|185|6.6|U||||oscar:1936
tt0027752|f|The Only Son|1936|Yasujirô Ozu|Drama|87|7.7|A||||
tt0028950|f|Grand Illusion|1937|Jean Renoir|Drama, War|114|8.0|E|||Klasyka|
tt0029146|f|The Life of Emile Zola|1937|William Dieterle|Biography, Drama|116|7.1|U||||oscar:1937
tt0029843|f|The Adventures of Robin Hood|1938|Michael Curtiz, William Keighley|Action, Adventure, Romance|102|7.9|U||||
tt0030993|f|You Can't Take It with You|1938|Frank Capra|Comedy, Drama, Romance|126|7.8|U||||oscar:1938
tt0031381|f|Gone with the Wind|1939|Victor Fleming|Drama, Romance, War|238|8.2|U|||Klasyka|oscar:1939
tt0031679|f|Mr. Smith Goes to Washington|1939|Frank Capra|Comedy, Drama|130|8.1|U|||Klasyka|
tt0031971|f|Stagecoach|1939|John Ford|Adventure, Drama, Western|96|7.8|U|||Klasyka|
tt0031885|f|The Rules of the Game|1939|Jean Renoir|Comedy, Drama|110|7.9|E|||Klasyka|ss:13
tt0032156|f|The Story of the Last Chrysanthemum|1939|Kenji Mizoguchi|Drama, Romance|144|7.8|A||||
tt0032138|f|The Wizard of Oz|1939|Victor Fleming, George Cukor, Norman Taurog|Adventure, Family, Fantasy|102|8.1|U|||Klasyka|
tt0032599|f|His Girl Friday|1940|Howard Hawks|Comedy, Drama, Romance|92|7.8|U|||Klasyka|
tt0032976|f|Rebecca|1940|Alfred Hitchcock|Drama, Mystery, Romance|130|8.0|U|||Klasyka|oscar:1940
tt0032551|f|The Grapes of Wrath|1940|John Ford|Drama|129|8.1|U||||
tt0032904|f|The Philadelphia Story|1940|George Cukor|Comedy, Romance|113|7.8|U|||Klasyka|
tt0033045|f|The Shop Around the Corner|1940|Ernst Lubitsch|Comedy, Drama, Romance|99|8.0|U||||
tt0033467|f|Citizen Kane|1941|Orson Welles|Drama, Mystery|119|8.2|U|||Klasyka|ss:3
tt0033729|f|How Green Was My Valley|1941|John Ford|Drama, Family|118|7.7|U||||oscar:1941
tt0032553|f|The Great Dictator|1941|Charles Chaplin|Comedy, Drama, War|124|8.4|U|||Klasyka|
tt0033870|f|The Maltese Falcon|1941|John Huston|Crime, Drama, Film-Noir|100|7.9|U|||Klasyka|
tt0035093|f|Mrs. Miniver|1942|William Wyler|Drama, Romance, War|134|7.6|U||||oscar:1942
tt0035446|f|To Be or Not to Be|1942|Ernst Lubitsch|Comedy, Romance, War|99|8.1|U|||Klasyka|
tt0034583|f|Casablanca|1943|Michael Curtiz|Drama, Romance, War|102|8.5|U|||Klasyka|oscar:1943
tt0036775|f|Double Indemnity|1944|Billy Wilder|Crime, Drama, Film-Noir|107|8.3|U|||Klasyka|
tt0036872|f|Going My Way|1944|Leo McCarey|Comedy, Drama, Music|126|7.0|U||||oscar:1944
tt0036914|f|Torment|1944|Alf Sjöberg|Drama|95|7.5|E||||palma:1946
tt0037674|f|Children of Paradise|1945|Marcel Carné|Drama, Romance|190|8.3|E|||Klasyka|
tt0038890|f|Rome, Open City|1945|Roberto Rossellini|Drama, Thriller, War|104|8.0|E|||Klasyka|palma:1946
tt0037884|f|The Lost Weekend|1945|Billy Wilder|Drama, Film-Noir|101|7.8|U||||palma:1946 oscar:1945
tt0038733|f|A Matter of Life and Death|1946|Michael Powell, Emeric Pressburger|Drama, Fantasy, Romance|104|8.0|E|||Klasyka|
tt0038348|f|Beauty and the Beast|1946|Jean Cocteau, René Clément|Drama, Fantasy, Romance|96|7.9|E||||
tt0037558|f|Brief Encounter|1946|David Lean|Drama, Romance|86|8.0|E|||Klasyka|palma:1946
tt0038574|f|Great Expectations|1946|David Lean|Adventure, Drama, Mystery|118|7.8|E||||
tt0038787|f|Notorious|1946|Alfred Hitchcock|Drama, Film-Noir, Mystery|103|7.9|U|||Klasyka|
tt0038913|f|Shoeshine|1946|Vittorio De Sica|Drama|91|8.0|E||||
tt0036868|f|The Best Years of Our Lives|1946|William Wyler|Drama, Romance, War|171|8.1|U||||oscar:1946
tt0039192|f|Black Narcissus|1947|Michael Powell, Emeric Pressburger|Drama, Thriller|100|7.7|E|||Klasyka|
tt0039286|f|Crossfire|1947|Edward Dmytryk|Crime, Drama, Film-Noir|86|7.4|U||||palma:1947
tt0039416|f|Gentleman's Agreement|1947|Elia Kazan|Drama, Romance|118|7.2|U||||oscar:1947
tt0038650|f|It's a Wonderful Life|1947|Frank Capra|Drama, Family, Fantasy|131|8.6|U|||Klasyka|
tt0039628|f|Miracle on 34th Street|1947|George Seaton|Comedy, Drama, Family|96|7.9|U||||
tt0039651|f|Record of a Tenement Gentleman|1947|Yasujirô Ozu|Drama|72|7.7|A||||
tt0040012|f|Zakazane piosenki|1947|Leonard Buczkowski|Drama, Music, War|97|7.0|E|||Polska, Klasyka|
tt0040416|f|Hamlet|1948|Laurence Olivier|Drama|153|7.5|E||||oscar:1948
tt0040662|f|Oliver Twist|1948|David Lean|Drama|121|7.8|E||||
tt0040674|f|Ostatni etap|1948|Wanda Jakubowska|Drama|107|7.3|E|||Polska, Klasyka|
tt0040725|f|The Red Shoes|1948|Michael Powell, Emeric Pressburger|Drama, Music, Romance|133|8.1|E|||Klasyka|
tt0040897|f|The Treasure of the Sierra Madre|1948|John Huston|Adventure, Drama, Western|126|8.2|U|||Klasyka|
tt0041113|f|All the King's Men|1949|Robert Rossen|Drama, Film-Noir|109|7.4|U||||oscar:1949
tt0040522|f|Bicycle Thieves|1949|Vittorio De Sica|Drama|89|8.2|E|||Klasyka|
tt0041154|f|Late Spring|1949|Yasujiro Ozu|Comedy, Drama|108|8.2|A|||Klasyka|ss:21
tt0041634|f|Manon|1949|Henri-Georges Clouzot|Drama, Crime|100|6.9|E||||lew:1949
tt0041452|f|The Heiress|1949|William Wyler|Drama, Romance|115|8.1|U||||
tt0041959|f|The Third Man|1949|Carol Reed|Drama, Film-Noir, Mystery|105|8.1|E|||Klasyka|palma:1949
tt0042041|f|White Heat|1949|Raoul Walsh|Action, Crime, Drama|114|8.1|U||||
tt0042192|f|All About Eve|1950|Joseph L. Mankiewicz|Drama|139|8.2|U|||Klasyka|oscar:1950
tt0042625|f|Justice Is Done|1950|André Cayatte|Drama, Mystery|105|7.1|E||||lew:1950
tt0042876|f|Rashomon|1950|Akira Kurosawa|Crime, Drama, Mystery|88|8.1|A|||Klasyka|ss:41 lew:1951
tt0043014|f|Sunset Boulevard|1950|Billy Wilder|Drama, Film-Noir|110|8.4|U|||Klasyka|
tt0044008|f|A Christmas Carol|1951|Brian Desmond Hurst|Drama, Family, Fantasy|86|8.1|E||||
tt0044081|f|A Streetcar Named Desire|1951|Elia Kazan|Drama|122|7.9|U|||Klasyka|
tt0043278|f|An American in Paris|1951|Vincente Minnelli|Drama, Musical, Romance|113|7.1|U||||oscar:1951
tt0043313|f|Early Summer|1951|Yasujirô Ozu|Comedy, Drama, Romance|125|8.1|A||||
tt0043809|f|Miracle in Milan|1951|Vittorio De Sica|Comedy, Drama, Fantasy|97|7.6|E||||palma:1951
tt0043567|f|Miss Julie|1951|Alf Sjöberg|Drama, Romance|90|7.1|E||||palma:1951
tt0045251|f|Othello|1951|Orson Welles|Drama, Romance|93|7.5|U||||palma:1952
tt0044079|f|Strangers on a Train|1951|Alfred Hitchcock|Crime, Drama, Film-Noir|101|7.9|U|||Klasyka|
tt0043686|f|Forbidden Games|1952|René Clément|Drama, War|87|8.0|E||||lew:1952
tt0044706|f|High Noon|1952|Fred Zinnemann|Drama, Thriller, Western|85|7.9|U|||Klasyka|
tt0044741|f|Ikiru|1952|Akira Kurosawa|Drama|143|8.3|A|||Klasyka|
tt0045152|f|Singin' in the Rain|1952|Stanley Donen, Gene Kelly|Comedy, Musical, Romance|103|8.3|U|||Klasyka|ss:10
tt0043265|f|The African Queen|1952|John Huston|Adventure, Drama, Romance|105|7.7|U||||
tt0044672|f|The Greatest Show on Earth|1952|Cecil B. DeMille|Drama, Family, Romance|152|6.5|U||||oscar:1952
tt0045112|f|The Life of Oharu|1952|Kenji Mizoguchi|Drama|136|8.1|A||||
tt0045274|f|Umberto D.|1952|Vittorio De Sica|Drama|91|8.1|E|||Klasyka|
tt0045793|f|From Here to Eternity|1953|Fred Zinnemann|Drama, Romance, War|118|7.6|U||||oscar:1953
tt0046521|f|I Vitelloni|1953|Federico Fellini|Comedy, Drama|103|7.8|E||||
tt0046250|f|Roman Holiday|1953|William Wyler|Comedy, Drama, Romance|119|8.0|U||||
tt0046268|f|The Wages of Fear|1953|Henri-Georges Clouzot|Adventure, Drama, Thriller|148|8.1|E|||Klasyka|palma:1953
tt0046438|f|Tokyo Story|1953|Yasujiro Ozu|Drama|137|8.1|A|||Klasyka|ss:4
tt0046478|f|Ugetsu|1953|Kenji Mizoguchi|Drama, Fantasy, War|96|8.1|A|||Klasyka|
tt0046851|f|A Story from Chikamatsu|1954|Kenji Mizoguchi|Drama, Romance, Thriller|102|8.0|A||||
tt0046912|f|Dial M for Murder|1954|Alfred Hitchcock|Crime, Drama, Mystery|105|8.1|U||||
tt0045935|f|Gate of Hell|1954|Teinosuke Kinugasa|Drama, History|86|7.1|A||||palma:1954
tt0047034|f|Godzilla|1954|Ishiro Honda|Drama, Horror, Sci-Fi|96|7.6|A|||Klasyka|
tt0047528|f|La Strada|1954|Federico Fellini|Drama|115|8.0|E|||Klasyka|
tt0047296|f|On the Waterfront|1954|Elia Kazan|Crime, Drama, Thriller|108|8.1|U|||Klasyka|oscar:1954
tt0047396|f|Rear Window|1954|Alfred Hitchcock|Drama, Mystery, Thriller|113|8.4|U|||Klasyka|
tt0047029|f|Romeo and Juliet|1954|Renato Castellani|Drama, Romance|141|6.0|E||||lew:1954
tt0047445|f|Sansho the Bailiff|1954|Kenji Mizoguchi|Drama|124|8.3|A|||Klasyka|ss:75
tt0047478|f|Seven Samurai|1954|Akira Kurosawa|Action, Drama|207|8.6|A|||Klasyka|ss:20
tt0047281|f|Twenty-Four Eyes|1954|Keisuke Kinoshita|Drama|156|7.9|A||||
tt0046911|f|Diabolique|1955|Henri-Georges Clouzot|Crime, Drama, Horror|118|8.1|E|||Klasyka|
tt0048757|f|Floating Clouds|1955|Mikio Naruse|Drama, Romance|123|7.6|A||||
tt0048356|f|Marty|1955|Delbert Mann|Drama, Romance|90|7.6|U||||palma:1955 oscar:1955
tt0048452|f|Ordet|1955|Carl Theodor Dreyer|Drama|125|8.2|E|||Klasyka|lew:1955
tt0048473|f|Pather Panchali|1955|Satyajit Ray|Drama, History|125|8.2|A|||Klasyka|ss:35
tt0048500|f|Pokolenie|1955|Andrzej Wajda|War, Drama|87|7.1|E|||Polska, Klasyka|
tt0048641|f|Smiles of a Summer Night|1955|Ingmar Bergman|Comedy, Romance|109|7.7|E||||
tt0048424|f|The Night of the Hunter|1955|Charles Laughton|Crime, Drama, Thriller|93|7.9|U|||Klasyka|
tt0048956|f|Aparajito|1956|Satyajit Ray|Drama|110|8.2|A|||Klasyka|lew:1957
tt0048960|f|Around the World in 80 Days|1956|Michael Anderson, John Farrow|Adventure, Comedy, Family|182|6.7|U||||oscar:1956
tt0049233|f|Friendly Persuasion|1956|William Wyler|Drama, Family, Romance|137|7.3|U||||palma:1957
tt0048434|f|Night and Fog|1956|Alain Resnais|Documentary, Short, History|32|8.6|E|||Klasyka|
tt0048021|f|Rififi|1956|Jules Dassin|Crime, Drama, Thriller|118|8.1|E|||Klasyka|
tt0048933|f|Street of Shame|1956|Kenji Mizoguchi|Drama|87|7.8|A||||
tt0049012|f|The Burmese Harp|1956|Kon Ichikawa|Drama, Music, War|117|8.0|A||||
tt0049730|f|The Searchers|1956|John Ford|Adventure, Western|119|7.8|U|||Klasyka|ss:15
tt0049518|f|The Silent World|1956|Jacques-Yves Cousteau, Louis Malle|Documentary, Adventure|86|6.9|E||||palma:1956
tt0049833|f|The Ten Commandments|1956|Cecil B. DeMille|Adventure, Drama, Family|220|7.9|U||||
tt0050083|f|12 Angry Men|1957|Sidney Lumet|Crime, Drama|97|9.0|U|||Klasyka|
tt0049902|f|A Man Escaped|1957|Robert Bresson|Drama, Thriller, War|101|8.1|E|||Klasyka|
tt0050282|f|Człowiek na torze|1957|Andrzej Munk|Drama|81|7.6|E|||Polska, Klasyka|
tt0050585|f|Kanał|1957|Andrzej Wajda|Drama, War|96|7.9|E|||Polska, Klasyka|
tt0050783|f|Nights of Cabiria|1957|Federico Fellini|Drama|110|8.1|E|||Klasyka|
tt0050825|f|Paths of Glory|1957|Stanley Kubrick|Drama, War|88|8.4|U|||Klasyka|
tt0050212|f|The Bridge on the River Kwai|1957|David Lean|Adventure, Drama, War|162|8.1|E|||Klasyka|oscar:1957
tt0050976|f|The Seventh Seal|1957|Ingmar Bergman|Drama, Fantasy|96|8.1|E|||Klasyka|
tt0050613|f|Throne of Blood|1957|Akira Kurosawa|Drama|108|8.0|A|||Klasyka|
tt0051093|f|Tokyo Twilight|1957|Yasujiro Ozu|Drama|141|8.0|A||||
tt0050986|f|Wild Strawberries|1957|Ingmar Bergman|Drama, Romance|91|8.1|E|||Klasyka|
tt0051994|f|A Night to Remember|1958|Roy Ward Baker|Drama, History|123|7.9|E||||
tt0051378|f|Elevator to the Gallows|1958|Louis Malle|Crime, Drama, Thriller|92|7.9|E||||
tt0051720|f|Equinox Flower|1958|Yasujirô Ozu|Comedy, Drama|118|7.8|A||||
tt0050359|f|Eroica|1958|Andrzej Munk|Comedy, Drama|80|7.3|E|||Polska, Klasyka|
tt0051598|f|Ewa chce spać|1958|Tadeusz Chmielewski|Comedy|95|7.2|E|||Polska, Klasyka|
tt0051658|f|Gigi|1958|Vincente Minnelli, Charles Walters|Comedy, Musical, Romance|115|6.6|U||||oscar:1958
tt0052037|f|Ostatni dzień lata|1958|Tadeusz Konwicki|Drama, Romance|59|6.9|E|||Polska, Klasyka|
tt0052080|f|Popiół i diament|1958|Andrzej Wajda|Drama, Romance, War|103|7.7|E|||Polska, Klasyka|
tt0052083|f|Pożegnania|1958|Wojciech Has|Drama, Romance|97|7.2|E|||Polska, Klasyka|
tt0052063|f|Pętla|1958|Wojciech Has|Drama|96|7.6|E|||Polska, Klasyka|
tt0051980|f|The Ballad of Narayama|1958|Keisuke Kinoshita|Drama|98|7.8|A||||
tt0050634|f|The Cranes Are Flying|1958|Mikheil Kalatozishvili|Drama, Romance, War|97|8.3|E|||Klasyka|palma:1958
tt0051792|f|The Music Room|1958|Satyajit Ray|Drama, Music|100|7.8|A||||
tt0052311|f|Touch of Evil|1958|Orson Welles|Crime, Drama, Film-Noir|111|7.9|U|||Klasyka|
tt0052357|f|Vertigo|1958|Alfred Hitchcock|Mystery, Romance, Thriller|128|8.2|U|||Klasyka|ss:2
tt0051201|f|Witness for the Prosecution|1958|Billy Wilder|Crime, Drama, Mystery|116|8.4|U||||
tt0052036|f|Ósmy dzień tygodnia|1958|Aleksander Ford|Drama, Romance|83|7.2|E|||Polska, Klasyka|
tt0052561|f|Anatomy of a Murder|1959|Otto Preminger|Drama, Mystery|161|8.0|U||||
tt0052608|f|Baza ludzi umarłych|1959|Czesław Petelski|Drama|104|7.4|E|||Polska, Klasyka|
tt0052618|f|Ben-Hur|1959|William Wyler|Adventure, Drama|212|8.1|U||||oscar:1959
tt0053146|f|Black Orpheus|1959|Marcel Camus|Drama, Musical, Romance|100|7.4|-||||palma:1959
tt0053121|f|Fires on the Plain|1959|Kon Ichikawa|Drama, War|105|7.9|A||||
tt0053856|f|General Della Rovere|1959|Roberto Rossellini|Drama, War|132|7.7|E||||lew:1959
tt0053134|f|Good Morning|1959|Yasujiro Ozu|Comedy, Drama, Family|94|7.8|A||||
tt0053019|f|Lotna|1959|Andrzej Wajda|Drama, War|85|6.1|E|||Polska, Klasyka|
tt0053125|f|North by Northwest|1959|Alfred Hitchcock|Action, Adventure, Drama|137|8.2|U|||Klasyka|
tt0053168|f|Pickpocket|1959|Robert Bresson|Crime, Drama|75|7.5|E|||Klasyka|
tt0053176|f|Pociąg|1959|Jerzy Kawalerowicz|Drama, Mystery, Thriller|97|7.7|E|||Polska, Klasyka|
tt0053221|f|Rio Bravo|1959|Howard Hawks|Western|141|7.9|U||||
tt0053291|f|Some Like It Hot|1959|Billy Wilder|Comedy, Music, Romance|123|8.2|U|||Klasyka|
tt0053198|f|The 400 Blows|1959|François Truffaut|Crime, Drama|99|8.0|E|||Klasyka|
tt0052861|f|The Great War|1959|Mario Monicelli|Comedy, Drama, War|137|8.1|E||||lew:1959
tt0053114|f|The Human Condition I: No Greater Love|1959|Masaki Kobayashi|Drama, History, War|204|8.5|A||||
tt0053115|f|The Human Condition II: Road to Eternity|1959|Masaki Kobayashi|Drama, History, War|178|8.5|A||||
tt0052572|f|The World of Apu|1959|Satyajit Ray|Drama|107|8.4|A|||Klasyka|
tt0053472|f|Breathless|1960|Jean-Luc Godard|Crime, Drama|90|7.6|E|||Klasyka|
tt0052893|f|Hiroshima Mon Amour|1960|Alain Resnais|Drama, Romance|92|7.8|E|||Klasyka|
tt0054004|f|Krzyżacy|1960|Aleksander Ford|Adventure, Drama, History, War|166|6.9|E|||Polska, Klasyka|
tt0053619|f|L'Avventura|1960|Michelangelo Antonioni|Drama, Mystery, Romance|144|7.7|E|||Klasyka|
tt0053779|f|La Dolce Vita|1960|Federico Fellini|Comedy, Drama|174|8.0|E|||Klasyka|palma:1960
tt0053579|f|Late Autumn|1960|Yasujiro Ozu|Comedy, Drama|128|7.9|A||||
tt0054407|f|Le Trou|1960|Jacques Becker|Crime, Drama, Thriller|132|8.5|E||||
tt0054119|f|Niewinni czarodzieje|1960|Andrzej Wajda|Romance, Comedy|83|7.3|E|||Polska, Klasyka|
tt0054123|f|Nikt nie woła|1960|Kazimierz Kutz|War, Drama, Romance|86|6.6|E|||Polska, Klasyka|
tt0054215|f|Psycho|1960|Alfred Hitchcock|Drama, Horror, Mystery|109|8.5|U|||Klasyka|
tt0054189|f|Purple Noon|1960|René Clément|Crime, Drama, Thriller|118|7.7|E||||
tt0053604|f|The Apartment|1960|Billy Wilder|Comedy, Drama, Romance|126|8.3|U|||Klasyka|oscar:1960
tt0053765|f|The Goddess|1960|Satyajit Ray|Drama|99|7.7|A||||
tt0056049|f|The Naked Island|1960|Kaneto Shindo|Drama|97|8.0|A||||
tt0054144|f|When a Woman Ascends the Stairs|1960|Mikio Naruse|Drama|111|8.0|A||||
tt0054495|f|Zezowate szczęście|1960|Andrzej Munk|Comedy|108|7.4|E|||Polska, Klasyka|
tt0055031|f|Judgment at Nuremberg|1961|Stanley Kramer|Drama, History, War|191|8.3|U||||
tt0054130|f|La Notte|1961|Michelangelo Antonioni|Drama|122|7.9|E|||Klasyka|
tt0054632|f|Last Year at Marienbad|1961|Alain Resnais|Drama, Mystery, Romance|95|7.6|E|||Klasyka|lew:1961
tt0055153|f|Matka Joanna od Aniołów|1961|Jerzy Kawalerowicz|Drama, Horror, Mystery|106|7.5|E|||Polska, Klasyka|
tt0054248|f|Rocco and His Brothers|1961|Luchino Visconti|Crime, Drama, Sport|178|8.2|E|||Klasyka|
tt0054749|f|Two Women|1961|Vittorio De Sica|Drama, War|100|7.7|E||||
tt0055601|f|Viridiana|1961|Luis Buñuel|Drama|90|8.0|-|||Klasyka|palma:1961
tt0055614|f|West Side Story|1961|Jerome Robbins, Robert Wise|Crime, Drama, Musical|153|7.6|U||||oscar:1961
tt0055630|f|Yojimbo|1961|Akira Kurosawa|Action, Drama, Thriller|110|8.2|A|||Klasyka|
tt0055492|f|Świadectwo urodzenia|1961|Stanisław Różewicz|Drama, War|104|7.4|E|||Polska, Klasyka|
tt0056444|f|An Autumn Afternoon|1962|Yasujiro Ozu|Drama|113|8.0|A||||
tt0055850|f|Chushingura|1962|Hiroshi Inagaki|Action, Drama, History|207|7.6|A||||
tt0055852|f|Cleo from 5 to 7|1962|Agnès Varda|Comedy, Drama, Music|90|7.8|E|||Klasyka|ss:14
tt0056966|f|Family Diary|1962|Valerio Zurlini|Drama|108|7.2|E||||lew:1962
tt0056058|f|Harakiri|1962|Masaki Kobayashi|Drama, Mystery|135|8.6|A|||Klasyka|
tt0056111|f|Ivan's Childhood|1962|Andrei Tarkovsky, Eduard Abalov|Drama, War|95|8.0|E|||Klasyka|lew:1962
tt0055032|f|Jules and Jim|1962|François Truffaut|Drama, Romance|106|7.6|E|||Klasyka|
tt0056172|f|Lawrence of Arabia|1962|David Lean|Adventure, Biography, Drama|228|8.3|E|||Klasyka|oscar:1962
tt0056663|f|My Life to Live|1962|Jean-Luc Godard|Drama|84|7.8|E||||
tt0056291|f|Nóż w wodzie|1962|Roman Polanski|Drama, Thriller|94|7.4|E|||Polska, Klasyka|
tt0056732|f|The Exterminating Angel|1962|Luis Buñuel|Drama, Fantasy|93|7.9|-|||Klasyka|
tt0056322|f|The Given Word|1962|Anselmo Duarte|Drama|98|8.3|-||||palma:1962
tt0056217|f|The Man Who Shot Liberty Valance|1962|John Ford|Drama, Western|123|8.1|U||||
tt0056241|f|The Miracle Worker|1962|Arthur Penn|Biography, Drama|106|8.1|U||||
tt0056714|f|The Tale of Zatoichi|1962|Kenji Misumi|Action, Adventure, Drama|96|7.6|A||||
tt0056687|f|What Ever Happened to Baby Jane?|1962|Robert Aldrich|Drama, Horror, Thriller|134|8.0|U||||
tt0056801|f|8½|1963|Federico Fellini|Drama|139|8.0|E|||Klasyka|
tt0057345|f|Contempt|1963|Jean-Luc Godard|Drama, Romance|103|7.4|E|||Klasyka|
tt0057286|f|Hands Over the City|1963|Francesco Rosi|Drama|101|7.6|E||||lew:1963
tt0057565|f|High and Low|1963|Akira Kurosawa|Crime, Drama, Mystery|142|8.4|A|||Klasyka|
tt0057196|f|Jak być kochaną|1963|Wojciech Has|Drama|97|7.3|E|||Polska, Klasyka|
tt0057392|f|Ostatni kurs|1963|Jan Batory|Crime|90|6.6|E|||Polska, Klasyka|
tt0054159|f|Pasażerka|1963|Witold Lesiewicz, Andrzej Munk|Drama, War|62|7.4|E|||Polska, Klasyka|
tt0056869|f|The Birds|1963|Alfred Hitchcock|Drama, Horror, Mystery|119|7.6|U|||Klasyka|
tt0057115|f|The Great Escape|1963|John Sturges|Adventure, Drama, Thriller|173|8.2|U||||
tt0057091|f|The Leopard|1963|Luchino Visconti|Drama, History|186|7.9|E|||Klasyka|palma:1963
tt0056592|f|To Kill a Mockingbird|1963|Robert Mulligan|Crime, Drama|129|8.2|U|||Klasyka|
tt0057590|f|Tom Jones|1963|Tony Richardson|Adventure, Comedy, History|128|6.3|E||||oscar:1963
tt0058461|f|A Fistful of Dollars|1964|Sergio Leone|Drama, Western|99|7.9|E||||
tt0057935|f|Charulata|1964|Satyajit Ray|Drama, Romance|117|8.1|A||||
tt0057012|f|Dr. Strangelove or: How I Learned to Stop Worrying and Love the Bomb|1964|Stanley Kubrick|Comedy, War|95|8.3|E|||Klasyka|
tt0057829|f|Intentions of Murder|1964|Shôhei Imamura|Drama|150|7.6|A||||
tt0058279|f|Kwaidan|1964|Masaki Kobayashi|Drama, Fantasy, Horror|183|7.9|A||||
tt0058385|f|My Fair Lady|1964|George Cukor|Drama, Musical, Romance|173|7.7|U||||oscar:1964
tt0058430|f|Onibaba|1964|Kaneto Shindo|Drama, Horror, Thriller|105|7.8|A||||
tt0056327|f|Pale Flower|1964|Masahiro Shinoda|Action, Crime|96|7.7|A||||
tt0060852|f|Prawo i pięść|1964|Jerzy Hoffman, Edward Skórzewski|Drama|90|7.3|E|||Polska, Klasyka|
tt0058003|f|Red Desert|1964|Michelangelo Antonioni|Drama|117|7.4|E||||lew:1964
tt0058450|f|The Umbrellas of Cherbourg|1964|Jacques Demy|Drama, Musical, Romance|93|7.8|E||||palma:1964
tt0058652|f|Three Outlaw Samurai|1964|Hideo Gosha|Action, Drama|93|7.6|A||||
tt0058625|f|Woman in the Dunes|1964|Hiroshi Teshigahara|Drama, Thriller|147|8.4|A|||Klasyka|
tt0058349|f|Yearning|1964|Mikio Naruse|Drama, Romance|98|8.0|A||||
tt0058777|f|Zulu|1964|Cy Endfield|Drama, History, War|138|7.7|E||||
tt0059113|f|Doctor Zhivago|1965|David Lean|Drama, Romance, War|200|7.9|E||||
tt0059578|f|For a Few Dollars More|1965|Sergio Leone|Drama, Western|132|8.2|E||||
tt0058150|f|Goldfinger|1965|Guy Hamilton|Action, Adventure, Thriller|110|7.7|E||||
tt0059592|f|Pierrot le fou|1965|Jean-Luc Godard|Crime, Drama, Romance|110|7.4|E|||Klasyka|
tt0060847|f|Popioły|1965|Andrzej Wajda|War, Drama, History|234|7.1|E|||Polska, Klasyka|
tt0059646|f|Repulsion|1965|Roman Polanski|Drama, Horror, Thriller|105|7.5|E|||Klasyka|
tt0059668|f|Rysopis|1965|Jerzy Skolimowski|Drama|71|6.5|E|||Polska, Klasyka|
tt0059643|f|Rękopis znaleziony w Saragossie|1965|Wojciech Has|Adventure, Comedy, Drama|183|7.8|E|||Polska, Klasyka|
tt0059670|f|Salto|1965|Tadeusz Konwicki|Drama, Mystery, Fantasy|100|7.1|E|||Polska, Klasyka|
tt0059856|f|Sandra|1965|Luchino Visconti|Drama, Mystery|100|7.1|E||||lew:1965
tt0058642|f|Shadows of Forgotten Ancestors|1965|Sergei Parajanov|Drama, Romance|96|7.8|E||||
tt0200768|f|Sword of the Beast|1965|Hideo Gosha|Action, Drama|85|7.5|A||||
tt0059362|f|The Knack... and How to Get It|1965|Richard Lester|Comedy|85|6.3|E||||palma:1965
tt0059742|f|The Sound of Music|1965|Robert Wise|Biography, Drama, Family|174|8.1|U||||oscar:1965
tt0059817|f|Tokyo Olympiad|1965|Kon Ichikawa|Documentary, Sport|170|7.8|A||||
tt0059892|f|Walkower|1965|Jerzy Skolimowski|Drama|77|6.8|E|||Polska, Klasyka|
tt0061138|f|A Man and a Woman|1966|Claude Lelouch|Drama, Romance|102|7.5|E||||palma:1966
tt0060665|f|A Man for All Seasons|1966|Fred Zinnemann|Biography, Drama, History|120|7.7|E||||oscar:1966
tt0060107|f|Andrei Rublev|1966|Andrei Tarkovsky|Biography, Drama, History|183|8.0|E|||Klasyka|
tt0060138|f|Au hasard Balthazar|1966|Robert Bresson|Drama|96|7.7|E|||Klasyka|
tt0060150|f|Bariera|1966|Jerzy Skolimowski|Drama, Romance|77|6.8|E|||Polska, Klasyka|
tt0060758|f|Black Girl|1966|Ousmane Sembene|Drama|65|7.4|-||||ss:95
tt0060802|f|Closely Watched Trains|1966|Jirí Menzel|Comedy, Drama, Romance|93|7.6|E|||Klasyka|
tt0060474|f|Don't Look Now... We're Being Shot At!|1966|Gérard Oury|Adventure, Comedy, War|132|7.8|E||||
tt0060401|f|Faraon|1966|Jerzy Kawalerowicz|Adventure, Drama, History|151|7.3|E|||Polska, Klasyka|
tt0060827|f|Persona|1966|Ingmar Bergman|Drama, Thriller|85|8.0|E|||Klasyka|ss:18
tt0058946|f|The Battle of Algiers|1966|Gillo Pontecorvo|Drama, War|122|8.1|E|||Klasyka|ss:45 lew:1966
tt0062271|f|The Birds, the Bees and the Italians|1966|Pietro Germi|Comedy|115|7.5|E||||palma:1966
tt0060196|f|The Good, the Bad and the Ugly|1966|Sergio Leone|Adventure, Drama, Western|161|8.8|E|||Klasyka|
tt0060277|f|The Sword of Doom|1966|Kihachi Okamoto|Action, Drama, Thriller|122|7.9|A||||
tt0061184|f|Who's Afraid of Virginia Woolf?|1966|Mike Nichols|Drama|131|8.0|U||||
tt0061395|f|Belle de Jour|1967|Luis Buñuel|Drama, Romance|101|7.6|E|||Klasyka|lew:1967
tt0060176|f|Blow-Up|1967|Michelangelo Antonioni|Drama, Mystery, Thriller|111|7.4|E|||Klasyka|palma:1967
tt0061418|f|Bonnie and Clyde|1967|Arthur Penn|Action, Biography, Crime|111|7.7|U|||Klasyka|
tt0061512|f|Cool Hand Luke|1967|Stuart Rosenberg|Crime, Drama|127|8.0|U||||
tt0061811|f|In the Heat of the Night|1967|Norman Jewison|Drama, Mystery, Thriller|109|7.9|U||||oscar:1967
tt0060584|f|Kidnapping, Caucasian Style|1967|Leonid Gaidai|Adventure, Comedy, Drama|82|8.3|E||||
tt0062229|f|Le Samouraï|1967|Jean-Pierre Melville|Crime, Drama, Thriller|105|8.0|E|||Klasyka|
tt0062136|f|Playtime|1967|Jacques Tati|Comedy|115|7.8|E|||Klasyka|
tt0062228|f|Sami swoi|1967|Sylwester Checinski|Comedy|81|7.9|E|||Polska, Klasyka|
tt0061847|f|Samurai Rebellion|1967|Masaki Kobayashi|Drama|121|8.3|A||||
tt0061578|f|The Dirty Dozen|1967|Robert Aldrich|Action, Adventure, War|149|7.7|U||||
tt0061065|f|The Face of Another|1967|Hiroshi Teshigahara|Drama, Sci-Fi, Thriller|122|7.8|A||||
tt0061781|f|The Firemen's Ball|1967|Milos Forman|Comedy, Drama|73|7.4|E|||Klasyka|
tt0061722|f|The Graduate|1967|Mike Nichols|Comedy, Drama, Romance|107|8.0|U|||Klasyka|
tt0062873|f|The Young Girls of Rochefort|1967|Jacques Demy|Comedy, Drama, Musical|126|7.7|E||||
tt0062485|f|Westerplatte|1967|Stanislaw Rózewicz|Drama, War|91|7.0|E|||Polska, Klasyka|
tt0062622|f|2001: A Space Odyssey|1968|Stanley Kubrick|Adventure, Sci-Fi|149|8.3|U|||Klasyka|ss:6
tt0122136|f|Black Cat|1968|Kaneto Shindo|Drama, Fantasy, Horror|100|7.7|A||||
tt0063198|f|Death by Hanging|1968|Nagisa Ôshima|Comedy, Crime, Drama|118|7.5|A||||
tt0064570|f|Lalka|1968|Wojciech Has|Drama, Romance|152|6.9|E|||Polska, Klasyka|
tt0063385|f|Oliver!|1968|Carol Reed|Drama, Family, Musical|153|7.4|E||||oscar:1968
tt0063442|f|Planet of the Apes|1968|Franklin J. Schaffner|Adventure, Sci-Fi|112|8.0|U||||
tt0063173|f|Profound Desires of the Gods|1968|Shôhei Imamura|Drama|173|7.5|A||||
tt0063522|f|Rosemary's Baby|1968|Roman Polanski|Drama, Horror|138|8.0|U|||Klasyka|
tt0063227|f|The Lion in Winter|1968|Anthony Harvey|Biography, Drama, History|134|7.8|E||||
tt0062529|f|Żywot Mateusza|1968|Witold Leszczyński|Drama|76|7.1|E|||Polska, Klasyka|
tt0064040|f|Army of Shadows|1969|Jean-Pierre Melville|Drama, War|145|8.1|E|||Klasyka|
tt0064115|f|Butch Cassidy and the Sundance Kid|1969|George Roy Hill|Adventure, Biography, Crime|111|8.0|U|||Klasyka|
tt0064975|f|Double Suicide|1969|Masahiro Shinoda|Drama, Romance|105|7.6|A||||
tt0064276|f|Easy Rider|1969|Dennis Hopper|Adventure, Drama|96|7.2|U|||Klasyka|
tt0064068|f|Funeral Parade of Roses|1969|Toshio Matsumoto|Drama|105|7.7|A||||
tt0063850|f|If....|1969|Lindsay Anderson|Crime, Drama|112|7.4|E||||palma:1969
tt0064665|f|Midnight Cowboy|1969|John Schlesinger|Drama|113|7.8|U|||Klasyka|oscar:1969
tt0064612|f|My Night at Maud's|1969|Éric Rohmer|Comedy, Drama, Romance|110|7.8|E||||
tt0064116|f|Once Upon a Time in the West|1969|Sergio Leone|Drama, Western|166|8.5|E|||Klasyka|
tt0064785|f|Pan Wołodyjowski|1969|Jerzy Hoffman|Adventure, Drama, History|148|7.2|E|||Polska, Klasyka|
tt0064825|f|Polowanie na muchy|1969|Andrzej Wajda|Romance, Comedy|104|6.4|E|||Polska, Klasyka|
tt0065043|f|Struktura kryształu|1969|Krzysztof Zanussi|Drama|74|7.2|E|||Polska, Klasyka|
tt0065226|f|Wszystko na sprzedaż|1969|Andrzej Wajda|Drama|105|6.8|E|||Polska, Klasyka|
tt0065234|f|Z|1969|Costa-Gavras|Crime, Drama, Thriller|122|8.1|E||||
tt0068321|f|Brzezina|1970|Andrzej Wajda|Drama|99|6.9|E|||Polska, Klasyka|
tt0065889|f|Investigation of a Citizen Above Suspicion|1970|Elio Petri|Crime, Drama|111|8.0|E||||
tt0065908|f|Jak rozpętałem drugą wojnę światową|1970|Tadeusz Chmielewski|Adventure, Comedy, War|72|8.0|E|||Polska, Klasyka|
tt0064541|f|Kes|1970|Ken Loach|Drama, Family|111|7.9|E||||
tt0065948|f|Krajobraz po bitwie|1970|Andrzej Wajda|Drama, History, Romance|109|7.0|E|||Polska, Klasyka|
tt0066026|f|M*A*S*H|1970|Robert Altman|Comedy, Drama, War|116|7.3|U||||palma:1970
tt0066206|f|Patton|1970|Franklin J. Schaffner|Biography, Drama, War|172|7.9|U||||oscar:1970
tt0066289|f|Rejs|1970|Marek Piwowski|Comedy, Drama|65|7.5|E|||Polska, Klasyka|
tt0066323|f|Sól ziemi czarnej|1970|Kazimierz Kutz|Drama, War|98|7.0|E|||Polska, Klasyka|
tt0065571|f|The Conformist|1970|Bernardo Bertolucci|Drama|108|7.9|E|||Klasyka|
tt0055233|f|The Human Condition III: A Soldier's Prayer|1970|Masaki Kobayashi|Drama, History, War|190|8.8|A||||
tt0065531|f|The Red Circle|1970|Jean-Pierre Melville|Crime, Drama, Thriller|140|7.9|E||||
tt0064387|f|The Steel Edge of Revenge|1970|Hideo Gosha|Action, Adventure, Drama|124|7.6|A||||
tt0066921|f|A Clockwork Orange|1971|Stanley Kubrick|Crime, Sci-Fi|137|8.2|U|||Klasyka|
tt0165473|f|Demons|1971|Toshio Matsumoto|Drama, Horror|134|7.9|A||||
tt0067093|f|Fiddler on the Roof|1971|Norman Jewison|Drama, Family, Musical|181|8.0|U||||
tt0172577|f|Hydrozagadka|1971|Andrzej Kondratiuk|Comedy, Mystery, Sci-Fi|70|7.1|E|||Polska, Klasyka|
tt0066993|f|The Devils|1971|Ken Russell|Biography, Drama, History|112|7.8|E||||
tt0067116|f|The French Connection|1971|William Friedkin|Action, Crime, Drama|104|7.6|U||||oscar:1971
tt0067144|f|The Go-Between|1971|Joseph Losey|Drama, Romance|116|7.2|E||||palma:1971
tt0067328|f|The Last Picture Show|1971|Peter Bogdanovich|Drama, Romance|119|8.0|U||||
tt0228853|f|Throw Away Your Books, Rally in the Streets|1971|Shûji Terayama|Drama, Music|137|7.6|A||||
tt0067885|f|Trzecia część nocy|1971|Andrzej Zulawski|Drama, Horror, War|107|7.3|E|||Polska, Klasyka|
tt0067992|f|Willy Wonka & the Chocolate Factory|1971|Mel Stuart|Adventure, Comedy, Family|100|7.8|U||||
tt0068021|f|Życie rodzinne|1971|Krzysztof Zanussi|Drama|88|6.8|E|||Polska, Klasyka|
tt0068182|f|Aguirre, the Wrath of God|1972|Werner Herzog|Action, Adventure, Biography|95|7.8|E|||Klasyka|
tt0069467|f|Cries & Whispers|1972|Ingmar Bergman|Drama|95|7.9|E|||Klasyka|
tt0095012|f|Diabeł|1972|Andrzej Zulawski|Drama, Horror|125|7.0|E|||Polska, Klasyka|
tt0068816|f|Lone Wolf and Cub: Baby Cart at the River Styx|1972|Kenji Misumi|Action, Adventure, Drama|81|7.9|A||||
tt0143348|f|Lone Wolf and Cub: Baby Cart in Peril|1972|Buichi Saitô|Action, Thriller|81|7.5|A||||
tt0068817|f|Lone Wolf and Cub: Baby Cart to Hades|1972|Kenji Misumi|Action, Drama|89|7.5|A||||
tt0068815|f|Lone Wolf and Cub: Sword of Vengeance|1972|Kenji Misumi|Action, Adventure|84|7.7|A||||
tt0069078|f|Perła w koronie|1972|Kazimierz Kutz|Drama, History|111|7.3|E|||Polska, Klasyka|
tt0069281|f|Sleuth|1972|Joseph L. Mankiewicz|Mystery, Thriller|138|7.9|U||||
tt0069293|f|Solaris|1972|Andrei Tarkovsky|Adventure, Drama, Mystery|167|7.9|E|||Klasyka|
tt0068361|f|The Discreet Charm of the Bourgeoisie|1972|Luis Buñuel|Comedy, Drama, Fantasy|101|7.7|E|||Klasyka|
tt0068646|f|The Godfather|1972|Francis Ford Coppola|Crime, Drama|175|9.2|U|||Klasyka|ss:12 oscar:1972
tt0068346|f|The Mattei Affair|1972|Francesco Rosi|Biography, Drama, Mystery|116|7.6|E||||palma:1972
tt0066919|f|The Working Class Goes to Heaven|1972|Elio Petri|Drama|113|7.6|E||||palma:1972
tt0071129|f|Amarcord|1973|Federico Fellini|Comedy, Drama|123|7.8|E|||Klasyka|
tt0069762|f|Badlands|1973|Terrence Malick|Action, Crime, Drama|94|7.7|U|||Klasyka|
tt0069995|f|Don't Look Now|1973|Nicolas Roeg|Drama, Horror, Mystery|110|7.1|E|||Klasyka|
tt0070217|f|Iluminacja|1973|Krzysztof Zanussi|Drama|87|7.1|E|||Polska, Klasyka|
tt0070233|f|Ivan Vasilyevich Changes His Profession|1973|Leonid Gaidai|Adventure, Comedy, Sci-Fi|88|8.2|E||||
tt0070820|f|Journey of the Hyena|1973|Djibril Diop Mambéty|Drama|91|6.9|-||||ss:66
tt0158714|f|Lady Snowblood|1973|Toshiya Fujita|Action, Crime, Drama|97|7.6|A||||
tt0143428|f|Lone Wolf and Cub: Baby Cart in the Land of Demons|1973|Kenji Misumi|Action, Crime, Drama|89|7.5|A||||
tt0070510|f|Paper Moon|1973|Peter Bogdanovich|Comedy, Crime, Drama|102|8.1|U||||
tt0070511|f|Papillon|1973|Franklin J. Schaffner|Biography, Crime, Drama|151|8.0|U||||
tt0070557|f|Poszukiwany, poszukiwana|1973|Stanisław Bareja|Comedy|83|7.5|E|||Polska, Klasyka|
tt0070628|f|Sanatorium pod Klepsydrą|1973|Wojciech Has|Drama, Fantasy, Horror|124|7.4|E|||Polska, Klasyka|
tt0070643|f|Scarecrow|1973|Jerry Schatzberg|Drama|112|7.2|U||||palma:1973
tt0070666|f|Serpico|1973|Sidney Lumet|Biography, Crime, Drama|129|7.7|U||||
tt0069947|f|The Day of the Jackal|1973|Fred Zinnemann|Crime, Drama, Thriller|143|7.8|E||||
tt0070047|f|The Exorcist|1973|William Friedkin|Horror|122|8.1|U|||Klasyka|
tt0070180|f|The Hireling|1973|Alan Bridges|Drama|108|6.6|E||||palma:1973
tt0070040|f|The Spirit of the Beehive|1973|Víctor Erice|Drama, Fantasy|99|7.7|E|||Klasyka|
tt0070735|f|The Sting|1973|George Roy Hill|Comedy, Crime, Drama|129|8.2|U||||oscar:1973
tt0069492|f|Wesele|1973|Andrzej Wajda|Drama, Fantasy, History|102|6.9|E|||Polska, Klasyka|
tt0071141|f|Ali: Fear Eats the Soul|1974|Rainer Werner Fassbinder|Drama, Romance|93|8.0|E|||Klasyka|
tt0071315|f|Chinatown|1974|Roman Polanski|Drama, Mystery, Thriller|130|8.1|U|||Klasyka|
tt0071907|f|Nie ma mocnych|1974|Sylwester Checinski|Comedy|89|7.5|E|||Polska, Klasyka|
tt0071908|f|Nie ma róży bez ognia|1974|Stanisław Bareja|Comedy|91|7.4|E|||Polska, Klasyka|
tt0071406|f|Pastoral: To Die in the Country|1974|Shûji Terayama|Drama, Fantasy|101|7.7|A||||
tt0072021|f|Potop|1974|Jerzy Hoffman|Adventure, History, Romance|287|7.7|E|||Polska, Klasyka|
tt0071360|f|The Conversation|1974|Francis Ford Coppola|Drama, Mystery, Thriller|115|7.7|U|||Klasyka|palma:1974
tt0071562|f|The Godfather Part II|1974|Francis Ford Coppola|Crime, Drama|202|9.0|U|||Klasyka|oscar:1974
tt0071859|f|The Traveler|1974|Abbas Kiarostami|Drama|73|7.5|A||||
tt0075793|f|We All Loved Each Other So Much|1974|Ettore Scola|Comedy, Drama|125|8.0|E||||
tt0072431|f|Young Frankenstein|1974|Mel Brooks|Comedy|106|8.0|U||||
tt0072684|f|Barry Lyndon|1975|Stanley Kubrick|Adventure, Drama, War|188|8.1|U|||Klasyka|
tt0072701|f|Bilans kwartalny|1975|Krzysztof Zanussi|Drama|98|6.9|E|||Polska, Klasyka|
tt0072890|f|Dog Day Afternoon|1975|Sidney Lumet|Biography, Crime, Drama|124|8.0|U|||Klasyka|
tt0073195|f|Jaws|1975|Steven Spielberg|Adventure, Drama, Horror|124|8.1|U|||Klasyka|
tt0073198|f|Jeanne Dielman, 23, quai du Commerce, 1080 Bruxelles|1975|Chantal Akerman|Drama|202|7.5|E||||ss:1
tt0073363|f|Manila in the Claws of Light|1975|Lino Brocka|Drama, Mystery|127|7.8|A||||
tt0071853|f|Monty Python and the Holy Grail|1975|Terry Gilliam, Terry Jones|Adventure, Comedy, Fantasy|91|8.1|E|||Klasyka|
tt0072637|f|My Friends|1975|Mario Monicelli|Comedy, Drama|140|7.9|E||||
tt0073460|f|Noce i dnie|1975|Jerzy Antczak|Drama, Romance, War|245|7.4|E|||Polska, Klasyka|
tt0073486|f|One Flew Over the Cuckoo's Nest|1975|Miloš Forman|Drama|135|8.6|U|||Klasyka|oscar:1975
tt0073341|f|The Man Who Would Be King|1975|John Huston|Adventure, Drama, War|129|7.7|U||||
tt0072443|f|The Mirror|1975|Andrei Tarkovsky|Biography, Drama|107|7.9|E|||Klasyka|
tt0072446|f|Ziemia obiecana|1975|Andrzej Wajda|Drama|179|7.8|E|||Polska, Klasyka|
tt0074119|f|All the President's Men|1976|Alan J. Pakula|Drama, History, Thriller|138|7.9|U||||
tt0074220|f|Blizna|1976|Krzysztof Kieslowski|Drama|106|6.6|E|||Polska, Klasyka|
tt0074251|f|Brunet wieczorową porą|1976|Stanisław Bareja|Comedy|90|7.3|E|||Polska, Klasyka|
tt0074958|f|Network|1976|Sidney Lumet|Drama|122|8.0|U|||Klasyka|
tt0075148|f|Rocky|1976|John G. Avildsen|Drama, Sport|119|8.1|U||||oscar:1976
tt0075314|f|Taxi Driver|1976|Martin Scorsese|Crime, Drama|114|8.2|U|||Klasyka|palma:1976
tt0073179|f|The Irony of Fate, or Enjoy Your Bath!|1976|Eldar Ryazanov|Comedy, Drama, Romance|192|8.0|E||||
tt0072901|f|The Twelve Tasks of Asterix|1976|René Goscinny, Albert Uderzo|Animation, Adventure, Comedy|82|7.7|E||||
tt0076085|f|A Special Day|1977|Ettore Scola|Drama|106|8.1|E||||
tt0075686|f|Annie Hall|1977|Woody Allen|Comedy, Romance|93|7.9|U|||Klasyka|oscar:1977
tt0075730|f|Barwy ochronne|1977|Krzysztof Zanussi|Drama, Comedy|96|7.3|E|||Polska, Klasyka|
tt0075902|f|Człowiek z marmuru|1977|Andrzej Wajda|Drama|153|7.6|E|||Polska, Klasyka|
tt0074486|f|Eraserhead|1977|David Lynch|Fantasy, Horror|89|7.2|U|||Klasyka|
tt0077814|f|Kochaj albo rzuć|1977|Sylwester Chęciński|Comedy|116|7.0|E|||Polska, Klasyka|
tt0076517|f|Padre Padrone|1977|Paolo Taviani, Vittorio Taviani|Biography, Drama|114|7.2|E||||palma:1977
tt0076759|f|Star Wars: Episode IV - A New Hope|1977|George Lucas|Action, Adventure, Fantasy|121|8.6|U|||Klasyka|
tt0075824|f|That Obscure Object of Desire|1977|Luis Buñuel|Comedy, Drama, Romance|103|7.8|E||||
tt0074896|f|The Message|1977|Moustapha Akkad|Biography, Drama, History|178|8.1|A||||
tt0077711|f|Autumn Sonata|1978|Ingmar Bergman|Drama, Music|93|8.1|E|||Klasyka|
tt0078857|f|Bez znieczulenia|1978|Andrzej Wajda|Drama|131|7.3|E|||Polska, Klasyka|
tt0077350|f|Co mi zrobisz, jak mnie złapiesz|1978|Stanisław Bareja|Comedy|99|7.5|E|||Polska, Klasyka|
tt0077405|f|Days of Heaven|1978|Terrence Malick|Drama, Romance|94|7.7|U|||Klasyka|
tt0077651|f|Halloween|1978|John Carpenter|Horror, Thriller|91|7.7|U|||Klasyka|
tt0080172|f|Heroes of the East|1978|Chia-Liang Liu|Action, Comedy|101|7.5|A||||
tt0076263|f|Killer of Sheep|1978|Charles Burnett|Drama|80|7.2|U||||ss:43
tt0078310|f|Spirala|1978|Krzysztof Zanussi|Drama|83|6.6|E|||Polska, Klasyka|
tt0078243|f|The 36th Chamber of Shaolin|1978|Chia-Liang Liu|Action, Adventure, Drama|116|7.6|A||||
tt0077416|f|The Deer Hunter|1978|Michael Cimino|Drama, War|183|8.1|U|||Klasyka|oscar:1978
tt0077138|f|The Tree of Wooden Clogs|1978|Ermanno Olmi|Drama, History|187|7.8|E||||palma:1978
tt0078507|f|Wodzirej|1978|Feliks Falk|Drama|104|7.6|E|||Polska, Klasyka|
tt0080342|f|Aktorzy prowincjonalni|1979|Agnieszka Holland|Drama|108|6.7|E|||Polska, Klasyka|
tt0078748|f|Alien|1979|Ridley Scott|Sci-Fi|117|8.4|U|||Klasyka|
tt0078754|f|All That Jazz|1979|Bob Fosse|Drama, Music, Musical|123|7.8|U||||palma:1980
tt0078763|f|Amator|1979|Krzysztof Kieslowski|Comedy, Drama, Romance|112|7.8|E|||Polska, Klasyka|
tt0078788|f|Apocalypse Now|1979|Francis Ford Coppola|Drama, Mystery, War|147|8.4|U|||Klasyka|ss:19 palma:1979
tt0079417|f|Kramer vs. Kramer|1979|Robert Benton|Drama|105|7.8|U||||oscar:1979
tt0079522|f|Manhattan|1979|Woody Allen|Comedy, Drama, Romance|96|7.8|U|||Klasyka|
tt0079470|f|Monty Python's Life of Brian|1979|Terry Jones|Comedy|94|8.0|E|||Klasyka|
tt0079696|f|Panny z Wilka|1979|Andrzej Wajda|Drama, Romance|116|7.4|E|||Polska, Klasyka|
tt0079944|f|Stalker|1979|Andrei Tarkovsky|Drama, Sci-Fi|162|8.0|E|||Klasyka|
tt0079095|f|The Marriage of Maria Braun|1979|Rainer Werner Fassbinder|Drama|120|7.7|E|||Klasyka|
tt0078875|f|The Tin Drum|1979|Volker Schlöndorff|Drama, War|162|7.4|E||||palma:1979
tt0079182|f|Vengeance Is Mine|1979|Shôhei Imamura|Crime, Drama|140|7.7|A||||
tt0080176|f|Zmory|1979|Wojciech Marczewski|Drama|100|6.7|E|||Polska, Klasyka|
tt0080388|f|Atlantic City|1980|Louis Malle|Crime, Drama, Romance|104|7.3|E||||lew:1980
tt0080561|f|Constans|1980|Krzysztof Zanussi|Drama|87|7.1|E|||Polska, Klasyka|
tt0079090|f|Dyrygent|1980|Andrzej Wajda|Drama, Music|101|6.9|E|||Polska, Klasyka|
tt0080798|f|Gloria|1980|John Cassavetes|Crime, Drama, Thriller|122|7.1|U||||lew:1980
tt0080806|f|Golem|1980|Piotr Szulkin|Sci-Fi|88|6.7|E|||Polska, Klasyka|
tt0080979|f|Kagemusha: The Shadow Warrior|1980|Akira Kurosawa|Drama, History, War|180|7.9|A||||palma:1980
tt0079579|f|Moscow Does Not Believe in Tears|1980|Vladimir Menshov|Comedy, Drama, Romance|142|8.0|E||||
tt0081283|f|Ordinary People|1980|Robert Redford|Drama|124|7.7|U||||oscar:1980
tt0081295|f|Paciorki jednego różańca|1980|Kazimierz Kutz|Drama|106|7.3|E|||Polska, Klasyka|
tt0081398|f|Raging Bull|1980|Martin Scorsese|Biography, Drama, Sport|129|8.1|U|||Klasyka|
tt0083069|f|Shogun|1980|Jerry London|Adventure, Drama, History|125|7.8|A||||
tt0075256|f|Spokój|1980|Krzysztof Kieślowski|Drama, TV Movie|81|7.1|E|||Polska, Klasyka|
tt0080684|f|Star Wars: Episode V - The Empire Strikes Back|1980|Irvin Kershner|Adventure, Fantasy, Sci-Fi|124|8.7|U|||Klasyka|
tt0080455|f|The Blues Brothers|1980|John Landis|Adventure, Comedy, Crime|133|7.9|U||||
tt0080678|f|The Elephant Man|1980|David Lynch|Biography, Drama|124|8.2|U|||Klasyka|
tt0081505|f|The Shining|1980|Stanley Kubrick|Drama, Horror|144|8.4|U|||Klasyka|
tt0082158|f|Chariots of Fire|1981|Hugh Hudson|Biography, Drama, Sport|123|7.1|E||||oscar:1981
tt0082222|f|Człowiek z żelaza|1981|Andrzej Wajda|Drama, History|147|7.3|E|||Polska, Klasyka|palma:1981
tt0082294|f|Dreszcze|1981|Wojciech Marczewski|Drama, History|106|6.9|E|||Polska, Klasyka|
tt0082374|f|Gorączka|1981|Agnieszka Holland|History, Drama|122|6.7|E|||Polska, Klasyka|
tt0082081|f|Marianne & Juliane|1981|Margarethe von Trotta|Drama|106|7.3|E||||lew:1981
tt0082755|f|Miś|1981|Stanislaw Bareja|Comedy|110|8.1|E|||Polska, Klasyka|
tt0082971|f|Raiders of the Lost Ark|1981|Steven Spielberg|Adventure|115|8.4|U|||Klasyka|
tt0062181|f|Ręce do góry|1981|Jerzy Skolimowski|Drama|76|6.5|E|||Polska, Klasyka|
tt0157894|f|The Killing of America|1981|Sheldon Renan|Documentary, Crime|95|7.5|A||||
tt0083271|f|Vabank|1981|Juliusz Machulski|Comedy, Crime|104|7.9|E|||Polska, Klasyka|
tt0083335|f|Wojna światów – następne stulecie|1981|Piotr Szulkin|Sci-Fi, Drama|94|6.9|E|||Polska, Klasyka|
tt0085198|f|Austeria|1982|Jerzy Kawalerowicz|Drama, War|102|6.7|E|||Polska, Klasyka|
tt0083658|f|Blade Runner|1982|Ridley Scott|Action, Drama, Sci-Fi|118|8.1|U|||Klasyka|
tt0082096|f|Das Boot|1982|Wolfgang Petersen|Drama, War|150|8.3|E|||Klasyka|
tt0083866|f|E.T. the Extra-Terrestrial|1982|Steven Spielberg|Adventure, Family, Sci-Fi|115|7.9|U|||Klasyka|
tt0083922|f|Fanny and Alexander|1982|Ingmar Bergman|Drama|188|8.1|E|||Klasyka|
tt0083946|f|Fitzcarraldo|1982|Werner Herzog|Adventure, Drama, Music|157|7.9|E|||Klasyka|
tt0083987|f|Gandhi|1982|Richard Attenborough|Biography, Drama, History|192|8.0|E||||oscar:1982
tt0085807|f|Konopielka|1982|Witold Leszczynski|Comedy, Drama|92|7.5|E|||Polska, Klasyka|
tt0084335|f|Missing|1982|Costa-Gavras|Biography, Drama, History|123|7.7|U||||palma:1982
tt0084503|f|Pink Floyd: The Wall|1982|Alan Parker|Drama, Fantasy, Music|95|8.0|E||||
tt0084725|f|The State of Things|1982|Wim Wenders|Drama|121|6.9|E||||lew:1982
tt0084787|f|The Thing|1982|John Carpenter|Horror, Mystery, Sci-Fi|109|8.2|U|||Klasyka|
tt0084934|f|Yol|1982|Serif Gören|Drama|110|8.0|A||||palma:1982
tt0084953|f|Znachor|1982|Jerzy Hoffman|Drama, Romance|128|7.8|E|||Polska, Klasyka|
tt0085334|f|A Christmas Story|1983|Bob Clark|Comedy, Family|93|7.9|U||||
tt0083789|f|Danton|1983|Andrzej Wajda|Biography, Drama, History|136|7.4|E|||Polska, Klasyka|
tt0084740|f|El Sur|1983|Víctor Erice|Drama, Mystery, Romance|94|7.8|E||||
tt0086153|f|First Name: Carmen|1983|Jean-Luc Godard|Crime, Drama, Music|85|6.3|E||||lew:1983
tt0086022|f|Nostalgia|1983|Andrei Tarkovsky|Drama|124|7.9|E||||
tt0086250|f|Scarface|1983|Brian De Palma|Crime, Drama|170|8.3|U|||Klasyka|
tt0083931|f|Son of the White Mare|1983|Marcell Jankovics|Animation, Adventure, Drama|86|7.8|E||||
tt0086190|f|Star Wars: Episode VI - Return of the Jedi|1983|Richard Marquand|Action, Adventure, Fantasy|132|8.3|U||||
tt0086425|f|Terms of Endearment|1983|James L. Brooks|Comedy, Drama|132|7.4|U||||oscar:1983
tt0084390|f|The Ballad of Narayama|1983|Shohei Imamura|Drama, Family, Mystery|130|7.8|A||||palma:1983
tt0084901|f|Wielki Szu|1983|Sylwester Chęciński|Drama|96|7.3|E|||Polska, Klasyka|
tt0087056|f|A Christmas Carol|1984|Clive Donner|Drama, Family, Fantasy|101|7.8|E||||
tt0086879|f|Amadeus|1984|Miloš Forman|Biography, Drama, Music|160|8.4|U|||Klasyka|oscar:1984
tt0087544|f|Nausicaä of the Valley of the Wind|1984|Hayao Miyazaki|Animation, Adventure, Sci-Fi|95|8.0|A||||
tt0087843|f|Once Upon a Time in America|1984|Sergio Leone|Crime, Drama|139|8.3|U|||Klasyka|
tt0087884|f|Paris, Texas|1984|Wim Wenders|Drama|145|8.1|E|||Klasyka|palma:1984
tt0088009|f|Rok spokojnego słońca|1984|Krzysztof Zanussi|Romance, Drama|110|7.1|E|||Polska, Klasyka|
tt0088083|f|Seksmisja|1984|Juliusz Machulski|Adventure, Comedy, Sci-Fi|117|7.5|E|||Polska, Klasyka|
tt0088247|f|The Terminator|1984|James Cameron|Action, Adventure, Sci-Fi|108|8.1|U|||Klasyka|
tt0088258|f|This Is Spinal Tap|1984|Rob Reiner|Comedy, Music|82|7.9|U||||
tt0090163|f|Threads|1984|Mick Jackson|Drama, Sci-Fi, Thriller|117|7.9|E||||
tt0090185|f|A Time to Live and a Time to Die|1985|Hsiao-Hsien Hou|Biography, Drama|136|7.5|A||||
tt0088763|f|Back to the Future|1985|Robert Zemeckis|Adventure, Comedy, Sci-Fi|116|8.5|U|||Klasyka|
tt0086961|f|Bez końca|1985|Krzysztof Kieslowski|Drama, Romance|108|7.3|E|||Polska, Klasyka|
tt0088846|f|Brazil|1985|Terry Gilliam|Drama, Sci-Fi, Thriller|143|7.8|E||||
tt0091251|f|Come and See|1985|Elem Klimov|Drama, Thriller, War|142|8.3|E|||Klasyka|
tt0089603|f|Mishima: A Life in Four Chapters|1985|Paul Schrader|Biography, Drama|121|7.9|A||||
tt0089714|f|O-bi, o-ba. Koniec cywilizacji|1985|Piotr Szulkin|Drama, Mystery, Sci-Fi|89|7.2|E|||Polska, Klasyka|
tt0089755|f|Out of Africa|1985|Sydney Pollack|Biography, Drama, Romance|161|7.2|U||||oscar:1985
tt0089881|f|Ran|1985|Akira Kurosawa|Action, Drama, War|160|8.2|A|||Klasyka|
tt0090015|f|Shoah|1985|Claude Lanzmann|Documentary, History, War|566|8.7|E|||Klasyka|
tt0088178|f|Stop Making Sense|1985|Jonathan Demme|Documentary, Music|88|8.7|U||||
tt0089866|f|Taipei Story|1985|Edward Yang|Drama|120|7.6|A||||
tt0092048|f|Tampopo|1985|Juzo Itami|Comedy|115|7.9|A||||
tt0088847|f|The Breakfast Club|1985|John Hughes|Comedy, Drama|98|7.8|U||||
tt0087553|f|The Killing Fields|1985|Roland Joffé|Biography, Drama, History|142|7.8|E||||
tt0090246|f|Vabank II, czyli riposta|1985|Juliusz Machulski|Comedy, Crime|97|7.4|E|||Polska, Klasyka|
tt0089960|f|Vagabond|1985|Agnès Varda|Drama|106|7.6|E||||lew:1985
tt0089748|f|When Father Was Away on Business|1985|Emir Kusturica|Drama|136|7.7|E||||palma:1985
tt0090605|f|Aliens|1986|James Cameron|Action, Adventure, Sci-Fi|137|8.4|U||||
tt0090756|f|Blue Velvet|1986|David Lynch|Crime, Drama, Mystery|120|7.7|U|||Klasyka|
tt0092713|f|C.K. Dezerterzy|1986|Janusz Majewski|Adventure, Comedy, War|155|7.3|E|||Polska, Klasyka|
tt0092067|f|Castle in the Sky|1986|Hayao Miyazaki|Animation, Adventure, Family|125|8.0|A||||
tt0091406|f|Dust in the Wind|1986|Hsiao-Hsien Hou|Drama, Romance|109|7.6|A||||
tt0091042|f|Ferris Bueller's Day Off|1986|John Hughes|Comedy|103|7.8|U||||
tt0091763|f|Platoon|1986|Oliver Stone|Drama, War|120|8.0|U||||oscar:1986
tt0092005|f|Stand by Me|1986|Rob Reiner|Adventure, Drama|89|8.1|U|||Klasyka|
tt0091830|f|The Green Ray|1986|Éric Rohmer|Drama, Romance|99|7.6|E||||lew:1986
tt0091530|f|The Mission|1986|Roland Joffé|Adventure, Drama, History|125|7.4|E||||palma:1986
tt0091605|f|The Name of the Rose|1986|Jean-Jacques Annaud|Drama, Mystery, Thriller|130|7.7|E||||
tt0091355|f|The Terrorizers|1986|Edward Yang|Crime, Drama|109|7.7|A||||
tt0092593|f|Au Revoir les Enfants|1987|Louis Malle|Drama, War|105|8.0|E||||lew:1987
tt0093058|f|Full Metal Jacket|1987|Stanley Kubrick|Drama, War|117|8.2|U|||Klasyka|
tt0082625|f|Kobieta samotna|1987|Agnieszka Holland|Drama|92|7.1|E|||Polska, Klasyka|
tt0085916|f|Matka Królów|1987|Janusz Zaorski|History, War, Drama|127|7.3|E|||Polska, Klasyka|
tt0093713|f|Pelle the Conqueror|1987|Bille August|Drama|157|7.7|E||||palma:1988
tt0084549|f|Przypadek|1987|Krzysztof Kieslowski|Drama, Romance|114|7.7|E|||Polska, Klasyka|
tt0093389|f|The Last Emperor|1987|Bernardo Bertolucci|Biography, Drama, History|163|7.7|A||||oscar:1987
tt0093779|f|The Princess Bride|1987|Rob Reiner|Adventure, Comedy, Family|99|8.0|U||||
tt0093132|f|The Story of Hachiko|1987|Seijiro Koyama|Biography, Drama, Family|107|7.9|A||||
tt0094226|f|The Untouchables|1987|Brian De Palma|Crime, Drama, Thriller|119|7.8|U||||
tt0094011|f|Under the Sun of Satan|1987|Maurice Pialat|Drama, Fantasy|98|6.7|E||||palma:1987
tt0093342|f|Where Is the Friend's House?|1987|Abbas Kiarostami|Adventure, Drama, Family|83|8.1|A|||Klasyka|
tt0094625|f|Akira|1988|Katsuhiro Otomo|Animation, Action, Drama|124|8.0|A|||Klasyka|
tt0092603|f|Babette's Feast|1988|Gabriel Axel|Drama|104|7.7|E||||
tt0095765|f|Cinema Paradiso|1988|Giuseppe Tornatore|Drama, Romance|124|8.5|E|||Klasyka|
tt0095016|f|Die Hard|1988|John McTiernan|Action, Thriller|132|8.2|U||||
tt0095452|f|Kingsajz|1988|Juliusz Machulski|Adventure, Comedy, Fantasy|105|7.3|E|||Polska, Klasyka|
tt0095467|f|Krótki film o miłości|1988|Krzysztof Kieslowski|Drama, Romance|87|8.1|E|||Polska, Klasyka|
tt0095468|f|Krótki film o zabijaniu|1988|Krzysztof Kieslowski|Crime, Drama|85|7.9|E|||Polska, Klasyka|
tt0096283|f|My Neighbor Totoro|1988|Hayao Miyazaki|Animation, Adventure, Comedy|86|8.1|A||||ss:72
tt0093593|f|Na srebrnym globie|1988|Andrzej Zulawski|Adventure, Drama, Fantasy|165|7.1|E|||Polska, Klasyka|
tt0095953|f|Rain Man|1988|Barry Levinson|Drama|134|8.0|U||||oscar:1988
tt0095513|f|The Legend of the Holy Drinker|1988|Ermanno Olmi|Drama|128|7.1|E||||lew:1988
tt0093191|f|Wings of Desire|1988|Wim Wenders|Drama, Fantasy, Romance|128|7.9|E|||Klasyka|
tt0096908|f|A City of Sadness|1989|Hsiao-Hsien Hou|Drama, History|158|7.7|A|||Klasyka|lew:1989
tt0096894|f|Bashu, the Little Stranger|1989|Bahram Beyzaie|Drama, War|120|8.0|A||||
tt0097694|f|Black Rain|1989|Shôhei Imamura|Drama, War|123|7.8|A||||
tt0097165|f|Dead Poets Society|1989|Peter Weir|Comedy, Drama|129|8.1|U||||
tt0097216|f|Do the Right Thing|1989|Spike Lee|Comedy, Drama|120|7.9|U|||Klasyka|ss:24
tt0097239|f|Driving Miss Daisy|1989|Bruce Beresford|Comedy, Drama|99|7.3|U||||oscar:1989
tt0084548|f|Przesłuchanie|1989|Ryszard Bugajski|Crime, Drama, Thriller|118|7.9|E|||Polska, Klasyka|
tt0098724|f|Sex, Lies, and Videotape|1989|Steven Soderbergh|Drama|101|7.2|U||||palma:1989
tt0095800|f|The Bear|1989|Jean-Jacques Annaud|Adventure, Drama, Family|97|7.7|E||||
tt0097202|f|The Killer|1989|John Woo|Action, Crime, Drama|110|7.7|A||||
tt0100234|f|Close-Up|1990|Abbas Kiarostami|Biography, Crime, Drama|98|8.2|A|||Klasyka|ss:17
tt0099348|f|Dances with Wolves|1990|Kevin Costner|Adventure, Drama, Western|181|8.0|U||||oscar:1990
tt0099776|f|Europa, Europa|1990|Agnieszka Holland|Drama, History, War|112|7.5|E|||Polska, Klasyka|
tt0099685|f|GoodFellas|1990|Martin Scorsese|Biography, Crime, Drama|145|8.7|U|||Klasyka|
tt0099949|f|Korczak|1990|Andrzej Wajda|Biography, Drama, War|115|7.4|E|||Polska, Klasyka|
tt0100157|f|Misery|1990|Rob Reiner|Drama, Thriller|107|7.8|U||||
tt0097937|f|My Left Foot|1990|Jim Sheridan|Biography, Drama|103|7.8|E||||
tt0100519|f|Rosencrantz & Guildenstern Are Dead|1990|Tom Stoppard|Comedy, Drama|117|7.3|E||||lew:1990
tt0103150|f|Ucieczka z kina „Wolność”|1990|Wojciech Marczewski|Drama, Fantasy|87|7.1|E|||Polska, Klasyka|
tt0100935|f|Wild at Heart|1990|David Lynch|Crime, Drama, Thriller|125|7.2|U||||palma:1990
tt0101985|f|A Brighter Summer Day|1991|Edward Yang|Crime, Drama, Romance|237|8.2|A|||Klasyka|
tt0101410|f|Barton Fink|1991|Joel Coen, Ethan Coen|Comedy, Drama, Thriller|117|7.6|U||||palma:1991
tt0101414|f|Beauty and the Beast|1991|Gary Trousdale, Kirk Wise|Animation, Family, Fantasy|84|8.0|U||||
tt0103176|f|Close to Eden|1991|Nikita Mikhalkov|Adventure, Drama, Romance|119|7.6|E||||lew:1991
tt0102138|f|JFK|1991|Oliver Stone|Drama, History, Thriller|189|8.0|U||||
tt0101765|f|Podwójne życie Weroniki|1991|Krzysztof Kieslowski|Drama, Fantasy, Music|98|7.6|E|||Polska, Klasyka|
tt0101640|f|Raise the Red Lantern|1991|Yimou Zhang|Drama, Romance|125|8.1|A|||Klasyka|
tt0102815|f|Rozmowy kontrolowane|1991|Sylwester Checinski|Comedy|93|7.2|E|||Polska, Klasyka|
tt0103064|f|Terminator 2: Judgment Day|1991|James Cameron|Action, Adventure, Sci-Fi|137|8.6|U|||Klasyka|
tt0102926|f|The Silence of the Lambs|1991|Jonathan Demme|Crime, Drama, Horror|119|8.6|U|||Klasyka|oscar:1991
tt0103639|f|Aladdin|1992|Ron Clements, John Musker|Animation, Adventure, Comedy|91|8.0|U||||
tt0105888|f|And Life Goes On|1992|Abbas Kiarostami|Adventure, Drama|95|7.9|A||||
tt0104684|f|Hard Boiled|1992|John Woo|Action, Crime, Thriller|126|7.7|A|||Klasyka|
tt0105185|f|Psy|1992|Wladyslaw Pasikowski|Action, Crime, Drama|104|7.6|E|||Polska, Klasyka|
tt0103935|f|Rebels of the Neon God|1992|Tsai Ming-liang|Crime, Drama, Romance|106|7.5|A||||
tt0105236|f|Reservoir Dogs|1992|Quentin Tarantino|Crime, Thriller|99|8.2|U|||Klasyka|
tt0104350|f|The Best Intentions|1992|Bille August|Biography, Drama, Romance|182|7.7|E||||palma:1992
tt0105197|f|The Story of Qiu Ju|1992|Yimou Zhang|Comedy, Drama|100|7.5|A||||lew:1992
tt0105695|f|Unforgiven|1992|Clint Eastwood|Drama, Western|130|8.2|U|||Klasyka|oscar:1992
tt0106489|f|A Bronx Tale|1993|Robert De Niro|Crime, Drama|121|7.8|U||||
tt0103767|f|Baraka|1993|Ron Fricke|Documentary|97|8.5|U||||
tt0106469|f|Blood in Blood Out|1993|Taylor Hackford|Biography, Crime, Drama|190|7.9|U||||
tt0106519|f|Carlito's Way|1993|Brian De Palma|Crime, Drama, Thriller|144|7.9|U||||
tt0106332|f|Farewell My Concubine|1993|Kaige Chen|Drama, Music, Romance|171|8.1|A|||Klasyka|palma:1993
tt0108289|f|Flirting Scholar|1993|Lik-Chi Lee|Comedy, Romance|102|7.6|A||||
tt0107048|f|Groundhog Day|1993|Harold Ramis|Comedy, Drama, Fantasy|101|8.0|U||||
tt0107290|f|Jurassic Park|1993|Steven Spielberg|Adventure, Sci-Fi|127|8.2|U||||
tt0107736|f|Moving|1993|Shinji Sômai|Drama|124|7.6|A||||
tt0105323|f|Scent of a Woman|1993|Martin Brest|Drama|156|8.0|U||||
tt0108052|f|Schindler's List|1993|Steven Spielberg|Biography, Drama, History|195|9.0|U|||Klasyka|oscar:1993
tt0108122|f|Short Cuts|1993|Robert Altman|Comedy, Drama|188|7.6|U||||lew:1993
tt0107688|f|The Nightmare Before Christmas|1993|Henry Selick|Animation, Adventure, Family|76|7.9|U||||
tt0107822|f|The Piano|1993|Jane Campion|Drama, Music, Romance|120|7.5|-||||palma:1993
tt0108394|f|Three Colors: Blue|1993|Krzysztof Kieslowski|Drama, Music, Mystery|98|7.8|E|||Klasyka|lew:1993
tt0108399|f|True Romance|1993|Tony Scott|Crime, Drama, Romance|119|7.9|U||||
tt0110882|f|Before the Rain|1994|Milcho Manchevski|Drama, Romance, War|113|7.8|E||||lew:1994
tt0109424|f|Chungking Express|1994|Wong Kar-Wai|Comedy, Crime, Drama|102|7.9|A|||Klasyka|
tt0111797|f|Eat Drink Man Woman|1994|Ang Lee|Comedy, Drama, Romance|123|7.8|A||||
tt0109830|f|Forrest Gump|1994|Robert Zemeckis|Drama, Romance|142|8.8|U|||Klasyka|oscar:1994
tt0107207|f|In the Name of the Father|1994|Jim Sheridan|Biography, Crime, Drama|133|8.1|E||||
tt0110413|f|Léon: The Professional|1994|Luc Besson|Action, Crime, Drama|111|8.5|E||||
tt0110912|f|Pulp Fiction|1994|Quentin Tarantino|Crime, Drama|154|8.8|U|||Klasyka|palma:1994
tt0111341|f|Satantango|1994|Béla Tarr|Drama|432|8.2|E|||Klasyka|
tt0110357|f|The Lion King|1994|Roger Allers, Rob Minkoff|Animation, Adventure, Drama|89|8.5|U|||Klasyka|
tt0110877|f|The Postman|1994|Michael Radford|Biography, Comedy, Drama|114|7.8|E||||
tt0111161|f|The Shawshank Redemption|1994|Frank Darabont|Drama|142|9.3|U|||Klasyka|
tt0111495|f|Three Colors: Red|1994|Krzysztof Kieslowski|Drama, Mystery, Romance|100|8.0|E|||Klasyka|
tt0110081|f|To Live|1994|Yimou Zhang|Drama, War|133|8.3|A||||
tt0111507|f|Trzy kolory: Biały|1994|Krzysztof Kieslowski|Comedy, Drama, Romance|92|7.6|E|||Polska, Klasyka|
tt0109066|f|Vive L'Amour|1994|Tsai Ming-liang|Drama, Romance|118|7.3|A||||lew:1994
tt0112573|f|Braveheart|1995|Mel Gibson|Drama, War|178|8.3|U||||oscar:1995
tt0112641|f|Casino|1995|Martin Scorsese|Crime, Drama|179|8.2|U||||
tt0112767|f|Cyclo|1995|Anh Hung Tran|Crime, Drama|123|7.1|A||||lew:1995
tt0113568|f|Ghost in the Shell|1995|Mamoru Oshii|Animation, Action, Crime|83|7.9|A||||
tt0113277|f|Heat|1995|Michael Mann|Action, Crime, Drama|170|8.3|U|||Klasyka|
tt0111786|f|In the Heat of the Sun|1995|Wen Jiang|Drama, Romance|141|8.0|A||||
tt0113703|f|Love Letter|1995|Shunji Iwai|Drama, Romance|117|7.9|A||||
tt0114369|f|Seven|1995|David Fincher|Crime, Drama, Mystery|127|8.6|U|||Klasyka|
tt0114814|f|The Usual Suspects|1995|Bryan Singer|Crime, Drama, Mystery|106|8.5|U|||Klasyka|
tt0111845|f|Through the Olive Trees|1995|Abbas Kiarostami|Drama|104|7.7|A||||
tt0114709|f|Toy Story|1995|John Lasseter|Animation, Adventure, Comedy|81|8.3|U|||Klasyka|
tt0114787|f|Underground|1995|Emir Kusturica|Comedy, Drama, Fantasy|170|8.0|E||||palma:1995
tt0113824|f|Whisper of the Heart|1995|Yoshifumi Kondo|Animation, Drama, Family|111|7.8|A||||
tt0114746|f|12 Monkeys|1996|Terry Gilliam|Mystery, Sci-Fi, Thriller|129|8.0|U||||
tt0117214|f|A Moment of Innocence|1996|Mohsen Makhmalbaf|Comedy, Drama|78|7.7|A||||
tt0115751|f|Breaking the Waves|1996|Lars von Trier|Drama|159|7.8|E|||Klasyka|
tt0117905|f|Comrades: Almost a Love Story|1996|Peter Ho-Sun Chan|Drama, Romance|118|8.1|A||||
tt0116282|f|Fargo|1996|Joel Coen, Ethan Coen|Crime, Drama, Thriller|98|8.1|U|||Klasyka|
tt0116477|f|Hamlet|1996|Kenneth Branagh|Drama|242|7.7|E||||
tt0113247|f|La haine|1996|Mathieu Kassovitz|Crime, Drama|98|8.1|E|||Klasyka|
tt0117039|f|Michael Collins|1996|Neil Jordan|Biography, Drama, History|132|7.1|E||||lew:1996
tt0114204|f|Pułkownik Kwiatkowski|1996|Kazimierz Kutz|Comedy, History|123|7.0|E|||Polska, Klasyka|
tt0117589|f|Secrets & Lies|1996|Mike Leigh|Comedy, Drama|142|8.0|E||||palma:1996
tt0116209|f|The English Patient|1996|Anthony Minghella|Drama, Romance, War|162|7.4|E||||oscar:1996
tt0117951|f|Trainspotting|1996|Danny Boyle|Crime, Drama|94|8.1|E|||Klasyka|
tt0118749|f|Boogie Nights|1997|Paul Thomas Anderson|Drama|156|7.9|U||||
tt0119250|f|Fireworks|1997|Takeshi Kitano|Crime, Drama, Romance|103|7.7|A||||lew:1997
tt0118845|f|Happy Together|1997|Wong Kar-Wai|Drama, Romance|96|7.6|A|||Klasyka|
tt0127626|f|Kiler|1997|Juliusz Machulski|Action, Comedy, Crime|104|7.5|E|||Polska, Klasyka|
tt0119488|f|L.A. Confidential|1997|Curtis Hanson|Crime, Drama, Mystery|138|8.2|U||||
tt0118799|f|Life Is Beautiful|1997|Roberto Benigni|Comedy, Drama, Romance|116|8.6|E|||Klasyka|
tt0123328|f|Made in Hong Kong|1997|Fruit Chan|Comedy, Crime, Drama|109|7.5|A||||
tt0169858|f|Neon Genesis Evangelion: The End of Evangelion|1997|Hideaki Anno, Kazuya Tsurumaki|Animation, Action, Drama|87|8.1|A||||
tt0125659|f|Open Your Eyes|1997|Alejandro Amenábar|Drama, Mystery, Sci-Fi|117|7.7|E||||
tt0119698|f|Princess Mononoke|1997|Hayao Miyazaki|Animation, Adventure, Fantasy|134|8.3|A|||Klasyka|
tt0120265|f|Taste of Cherry|1997|Abbas Kiarostami|Drama|99|7.7|A|||Klasyka|palma:1997
tt0120408|f|The Eel|1997|Shôhei Imamura|Comedy, Drama|117|7.3|A||||palma:1997
tt0120338|f|Titanic|1997|James Cameron|Drama, Romance|194|8.0|U||||oscar:1997
tt0133170|f|Welcome Back, Mr. McDonald|1997|Koki Mitani|Comedy|103|7.7|A||||
tt0120586|f|American History X|1998|Tony Kaye|Crime, Drama|119|8.5|U||||
tt0118843|f|Black Cat, White Cat|1998|Emir Kusturica|Comedy, Crime, Romance|127|8.0|E||||
tt0156794|f|Eternity and a Day|1998|Theodoros Angelopoulos|Drama|133|7.8|E||||palma:1998
tt0119217|f|Good Will Hunting|1998|Gus Van Sant|Drama, Romance|127|8.4|U|||Klasyka|
tt0120735|f|Lock, Stock and Two Smoking Barrels|1998|Guy Ritchie|Comedy, Crime|105|8.1|E||||
tt0120815|f|Saving Private Ryan|1998|Steven Spielberg|Drama, War|169|8.6|U|||Klasyka|
tt0138097|f|Shakespeare in Love|1998|John Madden|Comedy, Drama, History|124|7.1|E||||oscar:1998
tt0118715|f|The Big Lebowski|1998|Joel Coen, Ethan Coen|Comedy, Crime|117|8.1|U|||Klasyka|
tt0154420|f|The Celebration|1998|Thomas Vinterberg|Drama|101|8.0|E|||Klasyka|
tt0120731|f|The Legend of 1900|1998|Giuseppe Tornatore|Drama, Music, Romance|170|8.0|E||||
tt0120382|f|The Truman Show|1998|Peter Weir|Comedy, Drama|103|8.2|U|||Klasyka|
tt0139951|f|The Way We Laughed|1998|Gianni Amelio|Drama|124|6.8|E||||lew:1998
tt0185125|f|All About My Mother|1999|Pedro Almodóvar|Comedy, Drama, Romance|101|7.8|E|||Klasyka|
tt0169547|f|American Beauty|1999|Sam Mendes|Drama|122|8.3|U|||Klasyka|oscar:1999
tt0209933|f|Beau Travail|1999|Claire Denis|Drama, War|93|7.3|E|||Klasyka|ss:7
tt0118849|f|Children of Heaven|1999|Majid Majidi|Drama, Family, Sport|88|8.2|A||||
tt0225535|f|Dług|1999|Krzysztof Krauze|Drama, Crime|106|7.8|E|||Polska, Klasyka|
tt0137523|f|Fight Club|1999|David Fincher|Crime, Drama, Thriller|139|8.8|U|||Klasyka|
tt0209189|f|Not One Less|1999|Yimou Zhang|Drama|106|7.7|A||||lew:1999
tt0210916|f|Postmen in the Mountains|1999|Jianqi Huo|Drama|93|7.8|A||||
tt0200071|f|Rosetta|1999|Jean-Pierre Dardenne, Luc Dardenne|Drama|95|7.4|E||||palma:1999
tt0120689|f|The Green Mile|1999|Frank Darabont|Crime, Drama, Fantasy|189|8.6|U||||
tt0129167|f|The Iron Giant|1999|Brad Bird|Animation, Action, Adventure|86|8.1|U||||
tt0133093|f|The Matrix|1999|Lana Wachowski, Lilly Wachowski|Action, Sci-Fi|136|8.7|U|||Klasyka|
tt0235060|f|The Road Home|1999|Yimou Zhang|Drama, Romance|89|7.7|A||||
tt0167404|f|The Sixth Sense|1999|M. Night Shyamalan|Drama, Mystery, Thriller|107|8.2|U||||
tt0166896|f|The Straight Story|1999|David Lynch|Biography, Drama|112|8.0|U||||
tt0120363|f|Toy Story 2|1999|Ash Brannon, John Lasseter, Lee Unkrich|Animation, Adventure, Comedy|92|7.9|U||||
tt0181875|f|Almost Famous|2000|Cameron Crowe|Adventure, Comedy, Drama|124|7.9|U||||
tt0249462|f|Billy Elliot|2000|Stephen Daldry|Drama, Music|111|7.7|E||||
tt0168629|f|Dancer in the Dark|2000|Lars von Trier|Crime, Drama, Musical|140|7.9|E|||Klasyka|palma:2000
tt0172495|f|Gladiator|2000|Ridley Scott|Action, Adventure, Drama|155|8.5|E|||Klasyka|oscar:2000
tt0118694|f|In the Mood for Love|2000|Wong Kar-Wai|Drama, Romance|99|8.0|A|||Klasyka|ss:5
tt0260991|f|Joint Security Area|2000|Park Chan-wook|Action, Drama, Thriller|108|7.7|A||||
tt0199683|f|Kikujiro|2000|Takeshi Kitano|Drama, Comedy|121|7.7|A||||
tt0175880|f|Magnolia|2000|Paul Thomas Anderson|Drama|189|8.0|U|||Klasyka|
tt0210945|f|Remember the Titans|2000|Boaz Yakin|Biography, Comedy, Drama|113|7.8|U||||
tt0180093|f|Requiem for a Dream|2000|Darren Aronofsky|Drama|102|8.3|U||||
tt0255094|f|The Circle|2000|Jafar Panahi|Drama|91|7.4|A||||lew:2000
tt0249241|f|Werckmeister Harmonies|2000|Ágnes Hranitzky, Béla Tarr|Drama, Mystery|139|7.9|E|||Klasyka|
tt0244316|f|Yi Yi|2000|Edward Yang|Drama|174|8.1|A|||Klasyka|
tt0257289|f|Życie jako śmiertelna choroba przenoszona drogą płciową|2000|Krzysztof Zanussi|Drama|97|7.0|E|||Polska, Klasyka|
tt0268978|f|A Beautiful Mind|2001|Ron Howard|Biography, Drama, Mystery|136|8.2|U||||oscar:2001
tt0211915|f|Amélie|2001|Jean-Pierre Jeunet|Comedy, Romance|122|8.2|E|||Klasyka|
tt0190332|f|Crouching Tiger, Hidden Dragon|2001|Ang Lee|Action, Adventure, Drama|120|7.8|A|||Klasyka|
tt0245929|f|Devils on the Doorstep|2001|Wen Jiang|Comedy, Drama, War|139|8.2|A||||
tt0209144|f|Memento|2001|Christopher Nolan|Mystery, Thriller|113|8.4|U||||
tt0265343|f|Monsoon Wedding|2001|Mira Nair|Comedy, Drama, Romance|114|7.3|A||||lew:2001
tt0198781|f|Monsters, Inc.|2001|Pete Docter, David Silverman, Lee Unkrich|Animation, Adventure, Comedy|92|8.1|U||||
tt0166924|f|Mulholland Drive|2001|David Lynch|Drama, Mystery, Thriller|147|7.9|U|||Klasyka|ss:8
tt0293715|f|My Sassy Girl|2001|Kwak Jae-young|Comedy, Drama, Romance|137|7.9|A||||
tt0190590|f|O Brother, Where Art Thou?|2001|Joel Coen, Ethan Coen|Adventure, Comedy, Crime|107|7.7|U||||
tt0208092|f|Snatch|2001|Guy Ritchie|Comedy, Crime|103|8.2|E||||
tt0245429|f|Spirited Away|2001|Hayao Miyazaki|Animation, Adventure, Family|125|8.6|A|||Klasyka|ss:75
tt0120737|f|The Lord of the Rings: The Fellowship of the Ring|2001|Peter Jackson|Adventure, Drama, Fantasy|179|8.9|-|||Klasyka|
tt0208990|f|The Son's Room|2001|Nanni Moretti|Drama|99|7.3|E||||palma:2001
tt0264464|f|Catch Me If You Can|2002|Steven Spielberg|Biography, Crime, Drama|141|8.1|U||||
tt0299658|f|Chicago|2002|Rob Marshall|Comedy, Crime, Musical|113|7.2|U||||oscar:2002
tt0330243|f|Dzień świra|2002|Marek Koterski|Comedy, Drama, Romance|93|8.1|E|||Polska, Klasyka|
tt0338949|f|Edi|2002|Piotr Trzaskalski|Drama|97|7.4|E|||Polska, Klasyka|
tt0299977|f|Hero|2002|Yimou Zhang|Action, Adventure, Drama|99|7.9|A|||Klasyka|
tt0338564|f|Infernal Affairs|2002|Wai Keung Lau, Alan Mak|Crime, Drama, Mystery|101|8.0|A|||Klasyka|
tt0300140|f|Lilya 4-Ever|2002|Lukas Moodysson|Crime, Drama|109|7.8|E||||
tt0291350|f|Millennium Actress|2002|Satoshi Kon|Animation, Drama, Fantasy|87|7.8|A||||
tt0253474|f|Pianista|2002|Roman Polanski|Biography, Drama, Music|150|8.5|E|||Polska, Klasyka|palma:2002
tt0287467|f|Talk to Her|2002|Pedro Almodóvar|Drama, Mystery, Romance|112|7.9|E|||Klasyka|
tt0318411|f|The Magdalene Sisters|2002|Peter Mullan|Drama|119|7.7|E||||lew:2002
tt0351817|f|The Twilight Samurai|2002|Yoji Yamada|Drama, Romance|129|8.0|A||||
tt0363589|f|Elephant|2003|Gus Van Sant|Crime, Drama, Thriller|81|7.1|U||||palma:2003
tt0266697|f|Kill Bill: Vol. 1|2003|Quentin Tarantino|Action, Crime, Thriller|111|8.2|U||||
tt0335266|f|Lost in Translation|2003|Sofia Coppola|Comedy, Drama|102|7.7|A|||Klasyka|
tt0353969|f|Memories of Murder|2003|Bong Joon Ho|Crime, Drama, Mystery|131|8.1|A|||Klasyka|
tt0399040|f|My Girl|2003|Vijjapat Kojiw, Songyos Sugmakanan, Nithiwat Tharatorn|Comedy, Romance|114|7.9|A||||
tt0327056|f|Mystic River|2003|Clint Eastwood|Crime, Drama, Mystery|138|7.9|U||||
tt0364569|f|Oldboy|2003|Park Chan-wook|Action, Drama, Mystery|120|8.3|A|||Klasyka|
tt0325980|f|Pirates of the Caribbean: The Curse of the Black Pearl|2003|Gore Verbinski|Action, Adventure, Fantasy|143|8.1|U||||
tt0374546|f|Spring, Summer, Fall, Winter... and Spring|2003|Kim Ki-duk|Drama, Romance|103|8.0|A||||
tt0167260|f|The Lord of the Rings: The Return of the King|2003|Peter Jackson|Adventure, Drama, Fantasy|201|9.0|-|||Klasyka|oscar:2003
tt0376968|f|The Return|2003|Andrey Zvyagintsev|Drama|111|7.9|E||||lew:2003
tt0388473|f|Tokyo Godfathers|2003|Shogo Furuya, Satoshi Kon|Animation, Adventure, Comedy|92|7.8|A||||
tt0423866|f|3-Iron|2004|Kim Ki-duk|Crime, Drama, Romance|88|7.9|A||||
tt0428870|f|A Moment to Remember|2004|Park Kyung-Jin, John H. Lee, Kim Tae-won|Drama, Romance|117|8.1|A||||
tt0442268|f|Be with You|2004|Nobuhiro Doi|Drama, Fantasy, Romance|119|7.8|A||||
tt0319061|f|Big Fish|2004|Tim Burton|Adventure, Drama, Fantasy|125|7.9|U||||
tt0338013|f|Eternal Sunshine of the Spotless Mind|2004|Michel Gondry|Drama, Romance, Sci-Fi|108|8.3|U|||Klasyka|
tt0361596|f|Fahrenheit 9/11|2004|Michael Moore|Documentary, Drama, War|123|7.5|U||||palma:2004
tt0347149|f|Howl's Moving Castle|2004|Hayao Miyazaki|Animation, Adventure, Family|119|8.2|A||||
tt0405159|f|Million Dollar Baby|2004|Clint Eastwood|Drama, Sport|132|8.1|U||||oscar:2004
tt0386651|f|Mountain Patrol|2004|Chuan Lu|Action, Drama|85|7.6|A||||
tt0408664|f|Nobody Knows|2004|Hirokazu Koreeda|Drama|141|8.0|A||||
tt0320193|f|Oasis|2004|Lee Chang-dong|Drama, Romance|132|7.8|A||||
tt0435434|f|Swing Girls|2004|Shinobu Yaguchi|Comedy, Drama, Music|105|7.6|A||||
tt0317705|f|The Incredibles|2004|Brad Bird|Animation, Action, Adventure|115|8.0|U||||
tt0379557|f|Touching the Void|2004|Kevin Macdonald|Documentary, Adventure, Drama|106|7.9|E||||
tt0424227|f|Turtles Can Fly|2004|Bahman Ghobadi|Drama, War|98|8.0|A||||
tt0383694|f|Vera Drake|2004|Mike Leigh|Crime, Drama|125|7.6|E||||lew:2004
tt0420318|f|Wesele|2004|Wojciech Smarzowski|Comedy, Drama|109|7.7|E|||Polska, Klasyka|
tt0488870|f|Always: Sunset on Third Street|2005|Takashi Yamazaki|Comedy, Drama, Family|133|7.7|A||||
tt0388795|f|Brokeback Mountain|2005|Ang Lee|Drama, Romance|134|7.7|-||||lew:2005
tt0375679|f|Crash|2005|Paul Haggis|Crime, Drama, Thriller|112|7.7|U||||oscar:2005
tt0363163|f|Downfall|2005|Oliver Hirschbiegel|Biography, Drama, History|155|8.2|E|||Klasyka|
tt0395169|f|Hotel Rwanda|2005|Terry George|Biography, Drama, History|122|8.1|U||||
tt0414387|f|Pride & Prejudice|2005|Joe Wright|Drama, Romance|128|7.8|E||||
tt0379786|f|Serenity|2005|Joss Whedon|Action, Adventure, Sci-Fi|119|7.8|U||||
tt0456396|f|The Child|2005|Jean-Pierre Dardenne, Luc Dardenne|Crime, Drama, Romance|96|7.4|E||||palma:2005
tt0369702|f|The Sea Inside|2005|Alejandro Amenábar|Biography, Drama|126|7.9|E||||
tt0413893|f|The Taste of Tea|2005|Katsuhito Ishii|Comedy, Fantasy|143|7.6|A||||
tt0358273|f|Walk the Line|2005|James Mangold|Biography, Drama, Music|136|7.8|U||||
tt0472043|f|Apocalypto|2006|Mel Gibson|Action, Adventure, Drama|138|7.9|U||||
tt0450259|f|Blood Diamond|2006|Edward Zwick|Adventure, Drama, Thriller|143|8.0|U||||
tt0381061|f|Casino Royale|2006|Martin Campbell|Action, Adventure, Thriller|144|8.0|U||||
tt0483578|f|Love and Honor|2006|Yôji Yamada|Drama, History, Romance|121|7.7|A||||
tt0457430|f|Pan's Labyrinth|2006|Guillermo del Toro|Drama, Fantasy, War|118|8.2|-|||Klasyka|
tt0851578|f|Paprika|2006|Satoshi Kon|Animation, Drama, Fantasy|90|7.7|A||||
tt0859765|f|Still Life|2006|Jia Zhang-ke|Drama|108|7.3|A||||lew:2006
tt0407887|f|The Departed|2006|Martin Scorsese|Crime, Drama, Thriller|151|8.5|U||||oscar:2006
tt0405094|f|The Lives of Others|2006|Florian Henckel von Donnersmarck|Drama, Mystery, Thriller|137|8.4|E|||Klasyka|
tt0482571|f|The Prestige|2006|Christopher Nolan|Drama, Mystery, Sci-Fi|131|8.5|U||||
tt0454921|f|The Pursuit of Happyness|2006|Gabriele Muccino|Biography, Drama|117|8.0|U||||
tt0460989|f|The Wind That Shakes the Barley|2006|Ken Loach|Drama, War|127|7.5|E||||palma:2006
tt1032846|f|4 Months, 3 Weeks and 2 Days|2007|Cristian Mungiu|Drama|114|7.9|E||||palma:2007
tt0765429|f|American Gangster|2007|Ridley Scott|Biography, Crime, Drama|157|7.8|U||||
tt0389557|f|Black Book|2007|Paul Verhoeven|Drama, Thriller, War|145|7.7|E||||
tt0206634|f|Children of Men|2007|Alfonso Cuarón|Drama, Sci-Fi, Thriller|109|7.9|U|||Klasyka|
tt0783475|f|Getting Home|2007|Yang Zhang|Comedy, Drama|110|7.5|A||||
tt0758758|f|Into the Wild|2007|Sean Penn|Adventure, Biography, Drama|148|8.0|U||||
tt0879843|f|Katyń|2007|Andrzej Wajda|Drama, History, War|122|7.0|E|||Polska, Klasyka|
tt1152282|f|Love of Siam|2007|Chookiat Sakveerakul|Drama, Mystery, Romance|154|7.7|A||||
tt0808357|f|Lust, Caution|2007|Ang Lee|Drama, History, Romance|158|7.5|A||||lew:2007
tt0477348|f|No Country for Old Men|2007|Ethan Coen, Joel Coen|Crime, Drama, Thriller|122|8.2|U|||Klasyka|oscar:2007
tt1121794|f|Sword of the Stranger|2007|Masahiro Andô|Animation, Action, Adventure|103|7.7|A||||
tt1032856|f|The Band's Visit|2007|Eran Kolirin|Comedy, Drama, Music|83|7.5|A||||
tt1292594|f|Front of the Class|2008|Peter Werner|Biography, Drama|95|8.1|U||||
tt1220719|f|Ip Man|2008|Wilson Yip|Action, Biography, Drama|106|8.0|A||||
tt1139797|f|Let the Right One In|2008|Tomas Alfredson|Drama, Fantasy, Horror|115|7.8|E||||
tt1128075|f|Love Exposure|2008|Sion Sono|Action, Comedy, Drama|237|8.0|A||||
tt1010048|f|Slumdog Millionaire|2008|Danny Boyle, Loveleen Tandan|Crime, Drama, Romance|121|8.0|E||||oscar:2008
tt1068646|f|The Class|2008|Laurent Cantet|Drama|128|7.5|E||||palma:2008
tt0468569|f|The Dark Knight|2008|Christopher Nolan|Crime, Thriller|152|9.1|U|||Klasyka|
tt0997246|f|The Song of Sparrows|2008|Majid Majidi|Drama, Family|96|7.9|A||||
tt1125849|f|The Wrestler|2008|Darren Aronofsky|Drama, Sport|109|7.9|U||||lew:2008
tt0469494|f|There Will Be Blood|2008|Paul Thomas Anderson|Drama|158|8.2|U|||Klasyka|
tt0910970|f|WALL·E|2008|Andrew Stanton|Animation, Adventure, Family|98|8.4|U|||Klasyka|
tt0499549|f|Avatar|2009|James Cameron|Action, Adventure, Fantasy|162|7.9|U||||
tt1069238|f|Departures|2009|Yojiro Takita|Drama|130|8.0|A||||
tt1485698|f|Dom zły|2009|Wojciech Smarzowski|Crime, Drama, Thriller|105|7.3|E|||Polska, Klasyka|
tt0432283|f|Fantastic Mr. Fox|2009|Wes Anderson|Animation, Adventure, Comedy|87|7.9|U||||
tt1205489|f|Gran Torino|2009|Clint Eastwood|Drama|116|8.1|U||||
tt1483831|f|Lebanon|2009|Samuel Maoz|Drama, War|93|6.9|A||||lew:2009
tt1216496|f|Mother|2009|Bong Joon Ho|Crime, Drama, Mystery|129|7.7|A|||Klasyka|
tt1514837|f|Rewers|2009|Borys Lankosz|Comedy, Drama, Romance|99|7.0|E|||Polska, Klasyka|
tt0887912|f|The Hurt Locker|2009|Kathryn Bigelow|Drama, Thriller, War|131|7.5|U||||oscar:2009
tt1149362|f|The White Ribbon|2009|Michael Haneke|Drama, Mystery, Thriller|144|7.8|E||||palma:2009
tt0947798|f|Black Swan|2010|Darren Aronofsky|Drama, Thriller|108|8.0|U||||
tt1561768|f|Essential Killing|2010|Jerzy Skolimowski|Action, Thriller, War|84|6.1|E|||Polska, Klasyka|
tt1375666|f|Inception|2010|Christopher Nolan|Adventure, Sci-Fi, Thriller|148|8.8|U|||Klasyka|
tt1645089|f|Inside Job|2010|Charles Ferguson|Documentary, Crime|109|8.2|U||||
tt1424432|f|Senna|2010|Asif Kapadia|Documentary, Biography, Sport|106|8.4|E||||
tt1421051|f|Somewhere|2010|Sofia Coppola|Comedy, Drama, Romance|98|6.3|U||||lew:2010
tt1504320|f|The King's Speech|2010|Tom Hooper|Biography, Drama, History|118|8.0|U||||oscar:2010
tt1588895|f|Uncle Boonmee Who Can Recall His Past Lives|2010|Apichatpong Weerasethakul|Drama, Fantasy|114|6.7|A||||palma:2010
tt2125423|f|5 Broken Cameras|2011|Emad Burnat, Guy Davidi|Documentary, War|90|7.9|A||||
tt1832382|f|A Separation|2011|Asghar Farhadi|Drama|123|8.3|A|||Klasyka|
tt2082180|f|Always|2011|Song Il-gon|Action, Drama, Romance|108|7.7|A||||
tt1437357|f|Faust|2011|Aleksandr Sokurov|Drama, Fantasy, Mystery|140|6.5|E||||lew:2011
tt1606384|f|My Way|2011|Kang Je-kyu|Action, Drama, War|137|7.6|A||||
tt2043979|f|Róża|2011|Wojciech Smarzowski|Drama, War|90|7.6|E|||Polska, Klasyka|
tt2070649|f|Silenced|2011|Hwang Dong-hyuk|Crime, Drama, Thriller|125|8.0|A||||
tt1655442|f|The Artist|2011|Michel Hazanavicius|Comedy, Drama, Romance|100|7.8|E||||oscar:2011
tt2292955|f|The Billionaire|2011|Songyos Sugmakanan|Biography, Drama|124|7.6|A||||
tt1568346|f|The Girl with the Dragon Tattoo|2011|David Fincher|Crime, Drama, Mystery|158|7.8|U||||
tt1675434|f|The Intouchables|2011|Olivier Nakache, Éric Toledano|Comedy, Drama|113|8.5|E||||
tt0478304|f|The Tree of Life|2011|Terrence Malick|Drama, Fantasy|139|6.8|U||||palma:2011
tt4164468|f|Warriors of the Rainbow: Seediq Bale II|2011|Te-Sheng Wei|Action, Drama, History|132|7.6|A||||
tt1602620|f|Amour|2012|Michael Haneke|Drama|127|7.9|E||||palma:2012
tt1024648|f|Argo|2012|Ben Affleck|Biography, Drama, History|120|7.7|U||||oscar:2012
tt2313197|f|Batman: The Dark Knight Returns, Part 1|2012|Jay Oliva|Animation, Action, Crime, Drama, Thriller|76|8.0|U||||
tt1853728|f|Django Unchained|2012|Quentin Tarantino|Drama, Western|165|8.5|U||||
tt1816518|f|Ernest & Celestine|2012|Stéphane Aubier, Vincent Patar, Benjamin Renner|Animation, Adventure, Comedy|80|7.8|E||||
tt0454876|f|Life of Pi|2012|Ang Lee|Adventure, Drama, Fantasy|127|7.9|U||||
tt2290840|f|Masquerade|2012|Choo Chang-min|Drama, History|131|7.8|A||||
tt2299842|f|Pieta|2012|Kim Ki-duk|Crime, Drama, Thriller|104|7.1|A||||lew:2012
tt0770802|f|Samsara|2012|Ron Fricke|Documentary, Music|102|8.4|U||||
tt1074638|f|Skyfall|2012|Sam Mendes|Action, Adventure, Thriller|143|7.8|E||||
tt2375605|f|The Act of Killing|2012|Anonymous, Christine Cynn, Joshua Oppenheimer|Documentary, Biography, Crime|159|8.2|E||||
tt2106476|f|The Hunt|2012|Thomas Vinterberg|Drama|116|8.3|E||||
tt1659337|f|The Perks of Being a Wallflower|2012|Stephen Chbosky|Drama|103|7.9|U||||
tt2024544|f|12 Years a Slave|2013|Steve McQueen|Biography, Drama, History|134|8.1|U||||oscar:2013
tt2278871|f|Blue Is the Warmest Colour|2013|Abdellatif Kechiche|Drama, Romance|180|7.6|E||||palma:2013
tt1535109|f|Captain Phillips|2013|Paul Greengrass|Action, Biography, Crime|134|7.8|U||||
tt0790636|f|Dallas Buyers Club|2013|Jean-Marc Vallée|Biography, Drama|117|7.9|U||||
tt3153634|f|Hope|2013|Lee Joon-ik|Drama|123|8.2|A||||
tt2718492|f|Ida|2013|Pawel Pawlikowski|Drama|82|7.4|E|||Polska, Klasyka|
tt2331143|f|Like Father, Like Son|2013|Hirokazu Koreeda|Drama|120|7.8|A||||
tt0485947|f|Mr. Nobody|2013|Jaco Van Dormael|Drama, Fantasy, Romance|141|7.7|E||||
tt1392214|f|Prisoners|2013|Denis Villeneuve|Crime, Drama, Mystery|153|8.2|U||||
tt3172520|f|Sacro GRA|2013|Gianfranco Rosi|Documentary|93|6.3|E||||lew:2013
tt3204392|f|The Kingdom of Dreams and Madness|2013|Mami Sunada|Documentary|118|7.7|A||||
tt2576852|f|The Tale of The Princess Kaguya|2013|Isao Takahata|Animation, Drama, Family|137|8.0|A||||
tt0993846|f|The Wolf of Wall Street|2013|Martin Scorsese|Biography, Comedy, Crime|180|8.2|U||||
tt1883180|f|A Pigeon Sat on a Branch Reflecting on Existence|2014|Roy Andersson|Comedy, Drama, Fantasy|101|6.9|E||||lew:2014
tt2562232|f|Birdman or (The Unexpected Virtue of Ignorance)|2014|Alejandro G. Iñárritu|Comedy, Drama|120|7.7|U||||oscar:2014
tt2267998|f|Gone Girl|2014|David Fincher|Drama, Mystery, Thriller|149|8.1|U||||
tt1798709|f|Her|2014|Spike Jonze|Drama, Romance, Sci-Fi|126|7.9|U||||
tt0816692|f|Interstellar|2014|Christopher Nolan|Adventure, Sci-Fi|169|8.7|U|||Klasyka|
tt3812366|f|Ode to My Father|2014|JK Youn|Drama, War|126|7.8|A||||
tt3404140|f|The Attorney|2014|Yang Woo-seok|Crime, Drama, History|127|7.7|A||||
tt2084970|f|The Imitation Game|2014|Morten Tyldum|Biography, Drama, Thriller|113|8.0|U||||
tt2980516|f|The Theory of Everything|2014|James Marsh|Biography, Drama, Romance|123|7.7|E||||
tt2582802|f|Whiplash|2014|Damien Chazelle|Drama, Music|107|8.5|U|||Klasyka|
tt2758880|f|Winter Sleep|2014|Nuri Bilge Ceylan|Drama|196|8.0|A||||palma:2014
tt4082068|f|Dheepan|2015|Jacques Audiard|Crime, Drama|115|7.2|E||||palma:2015
tt4721400|f|From Afar|2015|Lorenzo Vigas|Drama, Romance|93|6.6|-||||lew:2015
tt4780662|f|Happy Hour|2015|Ryusuke Hamaguchi|Drama|317|7.6|A||||
tt3841424|f|Land of Mine|2015|Martin Zandvliet|Drama, History, War|100|7.8|E||||
tt1392190|f|Mad Max: Fury Road|2015|George Miller|Action, Adventure, Sci-Fi|121|8.1|-|||Klasyka|
tt1895587|f|Spotlight|2015|Tom McCarthy|Biography, Crime, Drama|129|8.1|U||||oscar:2015
tt4078856|f|The Coffin in the Mountain|2015|Yukun Xin|Drama, Mystery|119|7.7|A||||
tt3659388|f|The Martian|2015|Ridley Scott|Adventure, Drama, Sci-Fi|141|8.0|U||||
tt5895028|f|13th|2016|Ava DuVernay|Documentary, Crime, History|101|8.2|U||||
tt4080728|f|A Man Called Ove|2016|Hannes Holm|Comedy, Drama, Romance|116|7.7|E||||
tt2119532|f|Hacksaw Ridge|2016|Mel Gibson|Biography, Drama, History|139|8.1|U||||
tt5168192|f|I, Daniel Blake|2016|Ken Loach|Drama|100|7.8|E||||palma:2016
tt4769824|f|In This Corner of the World|2016|Sunao Katabuchi|Animation, Drama, History|130|7.8|A||||
tt3783958|f|La La Land|2016|Damien Chazelle|Comedy, Drama, Music|129|8.0|U||||
tt5354160|f|Mirror Game|2016|Amitabh Reza Chowdhury|Crime, Mystery, Thriller|144|8.8|A||||
tt4975722|f|Moonlight|2016|Barry Jenkins|Drama|112|7.4|U|||Klasyka|ss:60 oscar:2016
tt3170832|f|Room|2016|Lenny Abrahamson|Drama, Thriller|118|8.1|E||||
tt4016934|f|The Handmaiden|2016|Park Chan-wook|Drama, Romance, Thriller|145|8.1|A|||Klasyka|
tt1663202|f|The Revenant|2016|Alejandro G. Iñárritu|Action, Drama, Western|157|8.0|U||||
tt5843990|f|The Woman Who Left|2016|Lav Diaz|Drama|229|7.1|A||||lew:2016
tt6068960|f|Wołyń|2016|Wojciech Smarzowski|Drama, War|150|7.5|E|||Polska, Klasyka|
tt1856101|f|Blade Runner 2049|2017|Denis Villeneuve|Action, Drama, Mystery|164|8.0|U||||
tt2380307|f|Coco|2017|Adrian Molina, Lee Unkrich|Animation, Adventure, Drama|105|8.4|U||||
tt5052448|f|Get Out|2017|Jordan Peele|Horror, Mystery, Thriller|104|7.8|U|||Klasyka|ss:95
tt3741834|f|Lion|2017|Garth Davis|Biography, Drama|118|8.0|E||||
tt6578572|f|Ryuichi Sakamoto: Coda|2017|Stephen Nomura Schible|Documentary, Music|100|7.6|A||||
tt4857264|f|The Invisible Guest|2017|Oriol Paulo|Crime, Drama, Mystery|107|8.0|E||||
tt5580390|f|The Shape of Water|2017|Guillermo del Toro|Drama, Fantasy, Romance|123|7.3|U||||lew:2017 oscar:2017
tt4995790|f|The Square|2017|Ruben Östlund|Comedy, Drama|151|7.1|E||||palma:2017
tt3501632|f|Thor: Ragnarok|2017|Taika Waititi|Action, Adventure, Comedy|131|7.9|U||||
tt5027774|f|Three Billboards Outside Ebbing, Missouri|2017|Martin McDonagh|Comedy, Crime, Drama|115|8.1|U||||
tt2543472|f|Wonder|2017|Stephen Chbosky|Drama, Family|113|7.9|U||||
tt6493286|f|1987: When the Day Comes|2018|Jang Joon-hwan|Drama, History, Thriller|129|7.7|A||||
tt1727824|f|Bohemian Rhapsody|2018|Bryan Singer|Biography, Drama, Music|135|7.9|U||||
tt7282468|f|Burning|2018|Lee Chang-dong|Crime, Drama, Mystery|148|7.4|A|||Klasyka|
tt6966692|f|Green Book|2018|Peter Farrelly|Biography, Comedy, Drama|130|8.2|A||||oscar:2018
tt5311542|f|Never Look Away|2018|Florian Henckel von Donnersmarck|Biography, Drama, Romance|188|7.7|E||||
tt4468740|f|Paddington 2|2018|Paul King|Adventure, Comedy, Family|104|7.8|E||||
tt6155172|f|Roma|2018|Alfonso Cuarón|Drama|135|7.6|-||||lew:2018
tt8075192|f|Shoplifters|2018|Hirokazu Koreeda|Crime, Drama, Thriller|120|7.9|A|||Klasyka|palma:2018
tt4633694|f|Spider-Man: Into the Spider-Verse|2018|Bob Persichetti, Peter Ramsey, Rodney Rothman|Animation, Action, Adventure|117|8.4|U||||
tt7010412|f|The Great Buddha+|2018|Hsin-yao Huang|Comedy, Crime, Drama|102|7.6|A||||
tt6543652|f|Zimna wojna|2018|Pawel Pawlikowski|Drama, Music, Romance|88|7.5|E|||Polska, Klasyka|
tt10883506|f|A Sun|2019|Mong-Hong Chung|Crime, Drama|156|7.6|A||||
tt8020896|f|An Elephant Sitting Still|2019|Bo Hu|Crime, Drama|235|7.8|A||||
tt9586294|f|Better Days|2019|Derek Tsang|Crime, Drama, Romance|135|7.6|A||||
tt8649186|f|Boże Ciało|2019|Jan Komasa|Drama|116|7.7|E|||Polska, Klasyka|
tt1950186|f|Ford v Ferrari|2019|James Mangold|Action, Biography, Drama|153|8.1|U||||
tt7286456|f|Joker|2019|Todd Phillips|Drama|122|8.3|U||||lew:2019
tt4729430|f|Klaus|2019|Carlos Martínez López, Sergio Pablos|Animation, Adventure, Comedy|97|8.2|E||||
tt8946378|f|Knives Out|2019|Rian Johnson|Comedy, Crime, Drama|131|7.9|U||||
tt7914416|f|One Cut of the Dead|2019|Shin'ichiro Ueda|Comedy, Drama, Horror|96|7.6|A||||
tt6751668|f|Parasite|2019|Bong Joon Ho|Drama, Thriller|133|8.5|A|||Klasyka|ss:90 palma:2019 oscar:2019
tt8613070|f|Portrait of a Lady on Fire|2019|Céline Sciamma|Drama, Romance|121|8.0|E|||Klasyka|ss:30
tt7905466|f|They Shall Not Grow Old|2019|Peter Jackson|Documentary, History, War|99|8.2|E||||
tt5116302|f|Togo|2019|Ericson Core|Adventure, Biography, Drama|113|7.9|U||||
tt8579674|f|1917|2020|Sam Mendes|Drama, War|119|8.2|E||||
tt11989890|f|David Attenborough: A Life on Our Planet|2020|Alastair Fothergill, Jonathan Hughes, Keith Scholey|Documentary, Biography|83|8.9|E||||
tt8503618|f|Hamilton|2020|Thomas Kail|Biography, Drama, History|160|8.3|U||||
tt12879624|f|Josee, the Tiger and the Fish|2020|Kotaro Tamura|Animation, Drama, Romance|98|7.7|A||||
tt9770150|f|Nomadland|2020|Chloé Zhao|Drama|108|7.3|U||||lew:2020 oscar:2020
tt13273172|f|Pawn|2020|Dae-gyu Kang|Comedy, Drama, Family|113|7.7|A||||
tt2948372|f|Soul|2020|Pete Docter, Kemp Powers|Animation, Adventure, Comedy|101|8.0|U||||
tt1070874|f|The Trial of the Chicago 7|2020|Aaron Sorkin|Drama, History, Thriller|130|7.7|U||||
tt11697844|f|There Is No Evil|2020|Mohammad Rasoulof|Drama|151|7.5|A||||
tt5198068|f|Wolfwalkers|2020|Tomm Moore, Ross Stewart|Animation, Action, Adventure|102|8.0|E||||
tt10366460|f|CODA|2021|Sian Heder|Comedy, Drama, Music|112|8.0|E||||oscar:2021
tt14039582|f|Drive My Car|2021|Ryusuke Hamaguchi|Drama|179|7.5|A|||Klasyka|
tt1160419|f|Dune|2021|Denis Villeneuve|Action, Adventure, Drama|155|8.0|-|||Klasyka|
tt13880104|f|Happening|2021|Audrey Diwan|Drama|99|7.4|E||||lew:2021
tt10872600|f|Spider-Man: No Way Home|2021|Jon Watts|Action, Adventure, Fantasy|148|8.1|U||||
tt10272386|f|The Father|2021|Florian Zeller|Drama, Mystery|97|8.2|E||||
tt10370710|f|The Worst Person in the World|2021|Joachim Trier|Comedy, Drama, Romance|128|7.7|E||||
tt10944760|f|Titane|2021|Julia Ducournau|Drama, Horror, Sci-Fi|108|6.4|E||||palma:2021
tt11777738|f|A Hero|2022|Asghar Farhadi|Drama|127|7.5|A|||Klasyka|
tt1016150|f|All Quiet on the Western Front|2022|Edward Berger|Drama, History, War|147|7.8|E||||
tt21374850|f|All the Beauty and the Bloodshed|2022|Laura Poitras|Documentary, Biography, History|122|7.5|U||||lew:2022
tt9660502|f|Close|2022|Lukas Dhont|Drama|104|7.8|E||||
tt6710474|f|Everything Everywhere All at Once|2022|Daniel Kwan, Daniel Scheinert|Action, Adventure, Comedy|140|7.7|U||||oscar:2022
tt19652910|f|IO|2022|Jerzy Skolimowski|Drama|88|6.7|E|||Polska, Klasyka|
tt19719976|f|Joyland|2022|Saim Sadiq|Comedy, Crime, Drama|127|7.6|A||||
tt3915174|f|Puss in Boots: The Last Wish|2022|Joel Crawford, Januel P. Mercado|Animation, Action, Adventure|103|7.9|U||||
tt16428256|f|Suzume|2022|Makoto Shinkai|Animation, Adventure, Drama|122|7.6|A||||
tt7322224|f|Triangle of Sadness|2022|Ruben Östlund|Comedy, Drama|147|7.2|E||||palma:2022
tt17009710|f|Anatomy of a Fall|2023|Justine Triet|Crime, Drama, Mystery|151|7.6|E||||palma:2023
tt23289160|f|Godzilla Minus One|2023|Takashi Yamazaki|Action, Adventure, Drama|125|7.6|A||||
tt15398776|f|Oppenheimer|2023|Christopher Nolan|Biography, Drama, History|181|8.2|U|||Klasyka|oscar:2023
tt27503384|f|Perfect Days|2023|Wim Wenders|Drama|124|7.9|A||||
tt14230458|f|Poor Things|2023|Yorgos Lanthimos|Comedy, Drama, Romance|141|7.7|E||||lew:2023
tt28814949|f|Taylor Swift: The Eras Tour|2023|Sam Wrench|Documentary, Music, Musical|169|8.0|U||||
tt14849194|f|The Holdovers|2023|Alexander Payne|Comedy, Drama|133|7.9|U||||
tt20561198|f|The Promised Land|2023|Nikolaj Arcel|Action, Drama, History|127|7.7|E||||
tt27881474|f|Time Still Turns the Pages|2023|Nick Cheuk|Drama|95|7.7|A||||
tt28607951|f|Anora|2024|Sean Baker|Comedy, Drama, Romance|139|7.4|U||||palma:2024 oscar:2024
tt30476518|f|Big World|2024|Lina Yang|Drama, Family|131|7.6|A||||
tt33022813|f|Love in the Big City|2024|E.oni|Comedy, Drama, Romance|118|7.8|A||||
tt16277242|f|Society of the Snow|2024|J.A. Bayona|Adventure, Biography, Drama|143|7.8|E||||
tt31648020|f|The Last Dance|2024|Anselm Chan|Drama, Family|126|7.6|A||||
tt29439114|f|The Room Next Door|2024|Pedro Almodóvar|Drama|106|6.7|E||||lew:2024
tt29623480|f|The Wild Robot|2024|Chris Sanders|Animation, Adventure, Family|102|8.1|U||||
tt15245268|f|Young Hearts|2024|Anthony Schatteman|Drama, Family, Romance|99|7.9|E||||
tt32600395|f|100 Meters|2025|Kenji Iwaisawa|Animation, Drama, Sport|107|7.6|A||||
tt30227076|f|Black Box Diaries|2025|Shiori Ito|Documentary, Crime|103|7.5|A||||
tt31189315|f|Father Mother Sister Brother|2025|Jim Jarmusch|Comedy, Drama|111|6.5|U||||lew:2025
tt14905854|f|Hamnet|2025|Chloé Zhao|Biography, Drama, History|125|7.8|E||||
tt36491653|f|It Was Just an Accident|2025|Jafar Panahi|Crime, Drama, Mystery|103|7.4|A||||palma:2025
tt30953759|f|No Other Land|2025|Yuval Abraham, Basel Adra, Hamdan Ballal|Documentary|92|8.2|A||||
tt27714581|f|Sentimental Value|2025|Joachim Trier|Drama|133|7.7|E||||
tt21800162|f|There's Still Tomorrow|2025|Paola Cortellesi|Comedy, Drama, History|118|7.7|E||||
"""

_SERIALE = """\
tt0903747|s|Breaking Bad|2008||Crime, Drama, Thriller|49|9.5|U|5|62|Ended, Klasyka|
tt0185906|s|Band of Brothers|2001||Action, Drama, History|63|9.4|U|1|10|Ended, Klasyka|
tt2910420|s|Drzavni Posao|2012||Comedy|10|9.4|E|10|1543||
tt0795176|s|Planet Earth|2006||Documentary, Family|59|9.4|E|1|11|Ended, Klasyka|
tt5491994|s|Planet Earth II|2016||Documentary, Family|58|9.4|E|1|6|Ended|
tt8284230|s|The Last Drive-In with Joe Bob Briggs|2018||Comedy, Fantasy, Horror|143|9.4|U|40|220|Ended|
tt0417299|s|Avatar: The Last Airbender|2005||Animation, Action, Adventure|23|9.3|U|3|61|Ended, Klasyka|
tt6769208|s|Blue Planet II|2017||Documentary, Family|58|9.3|E|1|7|Ended|
tt7366338|s|Chernobyl|2019||Drama, History, Thriller|65|9.3|U|1|5|Ended, Klasyka|
tt0081846|s|Cosmos|1980||Documentary|780|9.3|U|1|13|Ended, Klasyka|
tt9805708|s|Seven Worlds One Planet|2019||Documentary, Family|58|9.3|E|1|7|Ended|
tt0306414|s|The Wire|2002||Crime, Drama, Thriller|59|9.3|U|5|60|Ended, Klasyka|
tt0108700|s|Baseball|1994||Documentary, History, Sport||9.2|U|2|11|Ended|
tt2395695|s|Cosmos: A Spacetime Odyssey|2014||Documentary, Family|45|9.2|U|2|26|Ended|
tt0944947|s|Game of Thrones|2011||Drama, Fantasy|57|9.2|U|8|73|Ended, Klasyka|
tt9253866|s|Our Planet|2019||Documentary, Family|50|9.2|U|2|12|Ended|
tt0141842|s|The Sopranos|1999||Crime, Drama|54|9.2|U|6|86|Ended, Klasyka|
tt0071075|s|The World at War|1973||Documentary, History, War|56|9.2|E|1|26|Ended, Klasyka|
tt4834232|s|Critical Role|2015||Adventure, Fantasy|228|9.1|U|4|424||
tt1708523|s|The Island|2010||Drama|45|9.1|E|1|26|Ended|
tt11126994|s|Arcane|2021||Animation, Action, Adventure|41|9.0|U|2|18|Ended|
tt13675832|s|As If|2021||Comedy|45|9.0|A|6|68|Ended|
tt0103359|s|Batman: The Animated Series|1992||Animation, Action, Adventure|23|9.0|U|4|85|Ended, Klasyka|
tt3032476|s|Better Call Saul|2015||Crime, Drama|50|9.0|U|6|63|Ended, Klasyka|
tt33043892|s|Dexter: Resurrection|2025||Crime, Drama, Mystery|54|9.0|U|2|18||
tt1831164|s|Leyla and Mecnun|2011||Adventure, Comedy, Drama|75|9.0|A|7|144|Ended|
tt7923710|s|My Mister|2018||Drama|79|9.0|A|1|16|Ended, Klasyka|
tt0081912|s|Only Fools and Horses|1981||Comedy|30|9.0|E|7|45|Ended, Klasyka|
tt5182866|s|Reply 1988|2015||Comedy, Drama, Family|95|9.0|A|1|20|Ended, Klasyka|
tt2861424|s|Rick and Morty|2013||Animation, Adventure, Comedy|22|9.0|U|9|91||
tt1475582|s|Sherlock|2010||Crime, Drama, Mystery|88|9.0|E|4|12|Ended, Klasyka|
tt0386676|s|The Office|2005||Comedy|22|9.0|U|9|195|Ended, Klasyka|
tt0052520|s|The Twilight Zone|1959||Drama, Fantasy, Horror|51|9.0|U|5|156|Ended, Klasyka|
tt26471411|s|When Life Gives You Tangerines|2025||Drama, History, Romance|62|9.0|A|1|16|Ended|
tt2845786|s|Anthony Bourdain: Parts Unknown|2013||Documentary, Adventure|60|8.9|U|12|95|Ended|
tt0092337|s|Dekalog|1989||Drama|572|8.9|E|1|10|Polska, Ended, Klasyka|
tt2063241|s|Farouk Omar|2012||Biography, Drama, History|45|8.9|E|1|31|Ended|
tt0303461|s|Firefly|2002||Adventure, Sci-Fi|44|8.9|U|1|14|Ended, Klasyka|
tt1865718|s|Gravity Falls|2012||Animation, Adventure, Comedy|25|8.9|U|2|40|Ended|
tt0101121|s|Homefront|1991||Drama, History, Romance|60|8.9|U|2|41|Ended|
tt1832668|s|How the Universe Works|2010||Documentary|46|8.9|U|11|93|Ended|
tt7920978|s|Persona|2018||Crime, Drama, Mystery|58|8.9|A|2|22|Ended|
tt0281491|s|Still Game|2002||Comedy|30|8.9|E|9|58|Ended|
tt5851616|s|Tash ma Tash|1992||Comedy, Drama|35|8.9|A|19|418|Ended|
tt31938062|s|The Pitt|2025||Drama|48|8.9|U|2|30||
tt0200276|s|The West Wing|1999||Drama||8.9|U|7|154|Ended, Klasyka|
tt1909015|s|Undercover|2011||Action, Crime, Drama|55|8.9|E|5|60|Ended|
tt1408430|s|30 for 30|2009||Documentary, Biography, History|75|8.8|U|4|142||
tt1795096|s|Behzat Ç: An Ankara Detective Story|2010||Crime, Drama, Mystery|84|8.8|A|4|105|Ended|
tt6108262|s|Black Sun|2017||Crime, Drama, Thriller|64|8.8|E|3|29|Ended|
tt3398228|s|BoJack Horseman|2014||Animation, Comedy, Drama|26|8.8|U|6|76|Ended, Klasyka|
tt0264235|s|Curb Your Enthusiasm|2000||Comedy|33|8.8|U|12|120|Ended, Klasyka|
tt0081834|s|Das Boot|1985||Drama, War|293|8.8|E|1|6|Ended, Klasyka|
tt2802850|s|Fargo|2014||Crime, Drama, Thriller|52|8.8|U|5|51|Klasyka|
tt0072500|s|Fawlty Towers|1975||Comedy||8.8|E|2|12|Ended, Klasyka|
tt0247882|s|Forensic Files|1996||Documentary, Crime|31|8.8|U|14|400|Ended|
tt0108778|s|Friends|1994||Comedy, Romance|22|8.8|U|10|236|Ended, Klasyka|
tt0401001|s|Het eiland|2004||Comedy|35|8.8|E|2|14|Ended|
tt0074006|s|I, Claudius|1976||Biography, Drama, History|56|8.8|E|1|12|Ended, Klasyka|
tt0491739|s|In the Nick of Time|2005||Comedy, Drama, Mystery|45|8.8|E|2|40|Ended|
tt0472954|s|It's Always Sunny in Philadelphia|2005||Comedy|25|8.8|U|18|187||
tt0063929|s|Latający cyrk Monty Pythona|1969||Comedy||8.8|E|4|45|Ended, Klasyka|
tt0364843|s|Most Extreme Elimination Challenge|2003||Action, Adventure, Comedy|30|8.8|U|5|81|Ended|
tt5141800|s|Nirvana in Fire|2015||Action, Drama, Fantasy|45|8.8|A|2|104|Ended|
tt0112130|s|Pride and Prejudice|1995||Drama, Romance|327|8.8|E|1|6|Ended, Klasyka|
tt0098904|s|Seinfeld|1989||Comedy|22|8.8|U|9|180|Ended, Klasyka|
tt7660850|s|Succession|2018||Comedy, Drama|61|8.8|U|4|39|Ended, Klasyka|
tt2392261|s|The Lizzie Bennet Diaries|2012||Comedy, Drama|8|8.8|U|4|142|Ended|
tt1841462|s|Towards the Republic|2003||Drama, History|40|8.8|A|1|68|Ended|
tt2356777|s|True Detective|2014||Crime, Drama, Mystery|61|8.8|U|4|30|Klasyka|
tt27446493|s|Twinkling Watermelon|2023||Comedy, Drama, Fantasy|64|8.8|A|1|16|Ended|
tt1370332|s|1 Litre of Tears|2005||Drama, Romance|48|8.7|A|1|11|Ended|
tt1305826|s|Adventure Time|2010||Animation, Action, Adventure|10|8.7|U|10|279|Ended|
tt20859920|s|Alchemy of Souls|2022||Action, Drama, Fantasy|76|8.7|A|2|30|Ended|
tt0084971|s|Alternatywy 4|1986||Comedy|60|8.7|E|1|9|Polska, Ended, Klasyka|
tt0407362|s|Battlestar Galactica|2004||Action, Adventure, Drama|44|8.7|U|4|73|Ended, Klasyka|
tt2085059|s|Black Mirror|2011||Crime, Drama, Mystery|59|8.7|E|7|32|Klasyka|
tt10850932|s|Crash Landing on You|2019||Adventure, Comedy, Drama|84|8.7|A|1|16|Ended|
tt5753856|s|Dark|2017||Crime, Drama, Mystery|56|8.7|E|3|26|Ended, Klasyka|
tt1606375|s|Downton Abbey|2010||Drama, Romance|55|8.7|E|6|47|Ended, Klasyka|
tt5687612|s|Fleabag|2016||Comedy, Drama|25|8.7|E|2|12|Ended, Klasyka|
tt0193676|s|Freaks and Geeks|1999||Comedy, Drama|44|8.7|U|1|18|Ended, Klasyka|
tt0758745|s|Friday Night Lights|2006||Drama, Sport|44|8.7|U|5|76|Ended|
tt0087400|s|Heimat: A Chronicle of Germany|1984||Drama, History, War|924|8.7|E|5|33|Ended, Klasyka|
tt0106028|s|Homicide: Life on the Street|1993||Crime, Drama, Mystery|34|8.7|U|7|122|Ended|
tt1400819|s|Horrible Histories|2009||Comedy, Family, History|28|8.7|E|11|155||
tt11769304|s|Hospital Playlist|2020||Comedy, Drama, Romance|92|8.7|A|2|24|Ended|
tt0412142|s|House|2004||Drama|44|8.7|U|8|176|Ended, Klasyka|
tt6741278|s|Invincible|2021||Animation, Action, Adventure|50|8.7|U|4|32||
tt1163129|s|Journey to the West|1986||Action, Adventure, Fantasy|45|8.7|A|2|41|Ended|
tt6025022|s|Justice League Unlimited|2004||Animation, Action, Adventure||8.7|U|3|39|Ended|
tt2303687|s|Line of Duty|2012||Crime, Drama, Mystery|60|8.7|E|6|36|Ended|
tt0804503|s|Mad Men|2007||Drama|50|8.7|U|7|92|Ended, Klasyka|
tt7094780|s|Mr. Sunshine|2018||Action, Drama, History|75|8.7|A|1|24|Ended, Klasyka|
tt2707408|s|Narcos|2015||Biography, Crime, Drama|52|8.7|U|3|30|Ended, Klasyka|
tt0206501|s|Nova|1974||Documentary|60|8.7|U|53|1007||
tt0118421|s|Oz|1997||Crime, Drama, Thriller|31|8.7|U|6|56|Ended, Klasyka|
tt2442560|s|Peaky Blinders|2013||Crime, Drama|59|8.7|E|6|36|Ended, Klasyka|
tt0387764|s|Peep Show|2003||Comedy|25|8.7|E|9|54|Ended|
tt0384766|s|Rome|2005||Action, Drama, Romance|52|8.7|U|2|22|Ended, Klasyka|
tt0069628|s|Seventeen Moments of Spring|1973||Drama, History, War|69|8.7|E|1|3|Ended, Klasyka|
tt0248654|s|Six Feet Under|2001||Comedy, Drama|55|8.7|U|5|63|Ended, Klasyka|
tt0121955|s|South Park|1997||Animation, Comedy|22|8.7|U|29|337|Klasyka|
tt0092455|s|Star Trek: The Next Generation|1987||Action, Adventure, Drama|44|8.7|U|7|178|Ended, Klasyka|
tt10986410|s|Ted Lasso|2020||Comedy, Sport|43|8.7|U|4|44||
tt0086661|s|The Adventures of Sherlock Holmes|1984||Crime, Drama, Mystery|60|8.7|E|7|44|Ended|
tt4063800|s|The Bureau|2015||Drama, Thriller|54|8.7|E|5|50|Ended, Klasyka|
tt5712554|s|The Grand Tour|2016||Adventure, Comedy, Sport|68|8.7|E|7|52||
tt0424754|s|The Rose and the Thorn|2004||Drama, History, Thriller|60|8.7|A|1|40|Ended|
tt0077078|s|The Sandbaggers|1978||Thriller|60|8.7|E|3|20|Ended|
tt0286486|s|The Shield|2002||Crime, Drama, Thriller|47|8.7|U|7|88|Ended, Klasyka|
tt0459159|s|The Thick of It|2005||Comedy|29|8.7|E|4|21|Ended|
tt5555260|s|This Is Us|2016||Comedy, Drama, Romance|43|8.7|U|6|106|Ended|
tt1628033|s|Top Gear|2002||Adventure, Comedy, Sport|60|8.7|E|33|230|Ended|
tt0098936|s|Twin Peaks|1990||Crime, Drama, Mystery|86|8.7|U|2|30|Ended, Klasyka|
tt16026746|s|X-Men '97|2024||Animation, Action, Adventure|31|8.7|U|2|19||
tt0124218|s|You Rang, M'Lord?|1988||Comedy|50|8.7|E|4|25|Ended|
tt15248880|s|Adventure Time: Fionna & Cake|2023||Animation, Action, Adventure|25|8.6|U|2|20||
tt10590066|s|All Creatures Great & Small|2020||Comedy, Drama|47|8.6|E|7|48||
tt0094416|s|American Experience|1987||Documentary, Biography, History|62|8.6|U|37|414||
tt9253284|s|Andor|2022||Adventure, Drama, Fantasy|48|8.6|U|2|24|Ended|
tt1486217|s|Archer|2009||Animation, Action, Comedy|25|8.6|U|14|140|Ended|
tt0367279|s|Arrested Development|2003||Comedy|26|8.6|U|5|84|Ended, Klasyka|
tt4288182|s|Atlanta|2016||Comedy, Drama, Music|29|8.6|U|4|41|Ended, Klasyka|
tt0118273|s|Brass Eye|1997||Comedy|25|8.6|E|1|6|Ended|
tt0083390|s|Brideshead Revisited|1981||Drama, Romance|659|8.6|E|1|11|Ended, Klasyka|
tt1983079|s|Call the Midwife|2012||Drama, History|59|8.6|E|15|117||
tt3322312|s|Daredevil|2015||Action, Crime, Drama|53|8.6|U|3|39|Ended|
tt0348914|s|Deadwood|2004||Crime, Drama, History|31|8.6|U|3|36|Ended, Klasyka|
tt4082744|s|Detectorists|2014||Comedy|29|8.6|E|3|18|Ended|
tt0773262|s|Dexter|2006||Crime, Drama, Mystery|53|8.6|U|8|96|Ended, Klasyka|
tt0366010|s|Early Doors|2003||Comedy|30|8.6|E|2|12|Ended|
tt2701582|s|Endeavour|2012||Crime, Drama, Mystery|90|8.6|E|9|35|Ended|
tt1534360|s|Ezel|2009||Crime, Drama, Thriller|90|8.6|A|2|71|Ended|
tt0111958|s|Father Ted|1995||Comedy||8.6|E|3|24|Ended|
tt0310455|s|Foyle's War|2002||Crime, Drama, Mystery|118|8.6|E|8|28|Ended|
tt2049116|s|Gomorrah|2014||Crime, Drama, Thriller|49|8.6|E|5|58|Ended, Klasyka|
tt28076458|s|Hidden Love|2023||Drama, Romance|45|8.6|A|1|25|Ended|
tt6385540|s|Hilda|2018||Animation, Adventure, Drama|26|8.6|E|3|34|Ended|
tt1856010|s|House of Cards|2013||Drama, Thriller|51|8.6|U|6|73|Ended, Klasyka|
tt0129690|s|I'm Alan Partridge|1997||Comedy|29|8.6|E|2|12|Ended|
tt1489428|s|Justified|2010||Action, Crime, Drama|45|8.6|U|6|78|Ended|
tt1139655|s|Madan Senki Ryukendo|2006||Action, Sci-Fi||8.6|A|1|52|Ended|
tt4580372|s|Merlí|2015||Comedy, Drama, Romance|50|8.6|E|3|40|Ended|
tt1882928|s|Midnight Diner|2009||Comedy, Drama|30|8.6|A|3|30|Ended, Klasyka|
tt5290382|s|Mindhunter|2017||Crime, Drama, Mystery|54|8.6|U|2|19|Ended, Klasyka|
tt5320412|s|Moon Lovers: Scarlet Heart Ryeo|2016||Action, Drama, Fantasy|60|8.6|A|1|20|Ended|
tt13634792|s|Mouse|2021||Action, Crime, Drama|75|8.6|A|1|20|Ended|
tt0096657|s|Mr. Bean|1990||Comedy, Family|25|8.6|E|1|14|Ended, Klasyka|
tt13400006|s|Mr. Queen|2020||Comedy, Fantasy, Romance|72|8.6|A|1|20|Ended|
tt7278862|s|My Brilliant Friend|2018||Drama|56|8.6|E|4|34|Ended|
tt0094517|s|Mystery Science Theater 3000|1988||Comedy, Sci-Fi|92|8.6|U|10|176|Ended|
tt19115260|s|Our Blues|2022||Drama, Romance|66|8.6|A|1|20|Ended|
tt1266020|s|Parks and Recreation|2009||Comedy|25|8.6|U|7|125|Ended|
tt0273379|s|Phoenix Nights|2001||Comedy|25|8.6|E|2|12|Ended|
tt0094525|s|Poirot|1989||Crime, Drama, Mystery|81|8.6|E|13|70|Ended|
tt1710308|s|Regular Show|2010||Animation, Action, Adventure|11|8.6|U|8|246|Ended|
tt0075579|s|Secret Army|1977||Drama, History, War|50|8.6|E|3|43|Ended|
tt11280740|s|Severance|2022||Drama, Mystery, Sci-Fi|49|8.6|U|2|19|Klasyka|
tt2788316|s|Shogun|2024||Action, Adventure, Drama|59|8.6|U|1|10|Klasyka|
tt3069894|s|Shtisel|2013||Drama|49|8.6|A|3|33|Ended|
tt4574334|s|Stranger Things|2016||Drama, Fantasy, Horror|65|8.6|U|5|42|Ended, Klasyka|
tt1733785|s|The Bridge|2011||Crime, Mystery, Thriller|60|8.6|E|4|38|Ended, Klasyka|
tt4786824|s|The Crown|2016||Biography, Drama, History|55|8.6|E|6|60|Ended, Klasyka|
tt0108740|s|The Day Today|1994||Comedy|30|8.6|E|1|6|Ended|
tt8111088|s|The Mandalorian|2019||Action, Adventure, Fantasy|40|8.6|U|3|24|Ended|
tt5788792|s|The Marvelous Mrs. Maisel|2017||Comedy, Drama|55|8.6|U|5|43|Ended|
tt0108855|s|The Memoirs of Sherlock Holmes|1994||Crime, Drama, Mystery|306|8.6|E|1|6|Ended|
tt1870479|s|The Newsroom|2012||Drama|57|8.6|U|3|25|Ended|
tt8050756|s|The Owl House|2020||Animation, Action, Adventure|24|8.6|U|3|43|Ended|
tt0096697|s|The Simpsons|1989||Animation, Comedy|24|8.6|U|38|813|Klasyka|
tt0417373|s|The Venture Bros.|2003||Animation, Action, Adventure|30|8.6|U|7|81|Ended|
tt0106179|s|The X-Files|1993||Adventure, Crime, Drama|45|8.6|U|11|218|Ended, Klasyka|
tt10383046|s|Veneno|2020||Biography, Drama|55|8.6|E|1|8|Ended|
tt4236770|s|Yellowstone|2018||Drama, Western|51|8.6|U|5|53|Ended|
tt0080306|s|Yes Minister|1980||Comedy|60|8.6|E|3|21|Ended, Klasyka|
tt0086831|s|Yes, Prime Minister|1986||Comedy|30|8.6|E|2|16|Ended|
tt1641384|s|Young Justice|2010||Animation, Action, Adventure|25|8.6|U|4|98|Ended|
tt0493331|s|Barareh Nights|2005||Comedy|60|8.5|A|1|92|Ended|
tt0979432|s|Boardwalk Empire|2010||Crime, Drama|56|8.5|U|5|56|Ended, Klasyka|
tt1020116|s|Boris|2007||Comedy|25|8.5|E|3|42|Ended|
tt3502248|s|Bosch|2014||Crime, Drama|45|8.5|U|7|68|Ended|
tt0402711|s|Boston Legal|2004||Comedy, Crime, Drama|44|8.5|U|5|101|Ended|
tt1439629|s|Community|2009||Comedy|25|8.5|U|6|110|Ended|
tt0237123|s|Coupling|2000||Comedy, Romance|30|8.5|E|4|28|Ended|
tt1711386|s|Dag|2010||Comedy, Drama|25|8.5|E|4|40|Ended|
tt2147995|s|Der Tatortreiniger|2011||Comedy, Crime|25|8.5|E|7|31|Ended|
tt7120662|s|Derry Girls|2018||Comedy|25|8.5|E|3|19|Ended|
tt0436992|s|Doctor Who|2005||Adventure, Drama, Sci-Fi|47|8.5|E|13|153|Ended, Klasyka|
tt2374683|s|Empresses in the Palace|2011||Drama, History, Romance|90|8.5|A|1|76|Ended|
tt11691684|s|Flower of Evil|2020||Crime, Mystery, Romance|71|8.5|A|1|16|Ended|
tt0149460|s|Futurama|1999||Animation, Comedy, Sci-Fi & Fantasy|22|8.5|U|14|168|Ended, Klasyka|
tt0397150|s|Garth Marenghi's Darkplace|2004||Comedy, Fantasy, Horror|22|8.5|E|1|6|Ended|
tt5994364|s|Guardian: The Lonely and Great God|2016||Comedy, Drama, Fantasy|77|8.5|A|1|16|Ended|
tt2243973|s|Hannibal|2013||Crime, Drama, Horror|45|8.5|U|3|39|Ended|
tt10638036|s|Heartstopper|2022||Drama, Romance|33|8.5|E|3|24|Ended|
tt0043208|s|I Love Lucy|1951||Comedy|31|8.5|U|9|193|Ended|
tt2674806|s|Inside No. 9|2014||Comedy, Crime, Drama|29|8.5|E|9|53|Ended|
tt12451520|s|It's Okay to Not Be Okay|2020||Comedy, Drama, Romance|77|8.5|A|1|16|Ended|
tt0434695|s|Klovn|2005||Comedy|27|8.5|E|11|102||
tt31324295|s|Lovely Runner|2024||Comedy, Drama, Fantasy|65|8.5|A|1|16|Ended|
tt0068098|s|M*A*S*H|1972||Comedy, Drama, War|16|8.5|U|11|251|Ended, Klasyka|
tt4240730|s|Misaeng|2014||Drama|74|8.5|A|1|20|Ended|
tt1442437|s|Modern Family|2009||Comedy, Drama, Romance|21|8.5|U|11|250|Ended|
tt4158110|s|Mr. Robot|2015||Crime, Drama, Thriller|50|8.5|U|4|45|Ended|
tt1839578|s|Person of Interest|2011||Action, Crime, Drama|43|8.5|U|5|103|Ended|
tt1242773|s|Romanzo criminale - La serie|2008||Crime, Drama, Thriller||8.5|E|2|22|Ended|
tt0278238|s|Samurai Jack|2001||Animation, Action, Adventure|22|8.5|U|5|62|Ended|
tt0070644|s|Scenes from a Marriage|1973||Drama|283|8.5|E|1|6|Ended, Klasyka|
tt1586680|s|Shameless|2011||Comedy, Drama|54|8.5|U|11|134|Ended|
tt5288312|s|Skam|2015||Drama, Romance|28|8.5|E|4|43|Ended|
tt6439752|s|Snowfall|2017||Crime, Drama|46|8.5|U|6|60|Ended|
tt1124373|s|Sons of Anarchy|2008||Crime, Drama, Thriller|52|8.5|U|7|92|Ended|
tt0187664|s|Spaced|1999||Comedy|25|8.5|E|2|14|Ended|
tt0477507|s|Spiral|2005||Crime, Drama, Mystery|51|8.5|E|8|86|Ended|
tt0458290|s|Star Wars: The Clone Wars|2008||Animation, Action, Adventure|22|8.5|U|7|133|Ended|
tt0055657|s|The Alfred Hitchcock Hour|1962||Crime, Drama, Horror|50|8.5|U|3|93|Ended|
tt14452776|s|The Bear|2022||Comedy, Drama|35|8.5|U|5|46|Ended, Klasyka|
tt0373732|s|The Boondocks|2005||Animation, Action, Comedy|25|8.5|U|4|55|Ended|
tt1190634|s|The Boys|2019||Action, Comedy, Crime|64|8.5|U|5|40|Ended|
tt0054533|s|The Dick Van Dyke Show|1961||Comedy, Family|30|8.5|U|5|158|Ended|
tt3230854|s|The Expanse|2015||Drama, Mystery, Sci-Fi|46|8.5|U|6|62|Ended|
tt1547606|s|The Great Queen Seondeok|2009||Biography, Drama, History|60|8.5|A|1|62|Ended|
tt0487831|s|The IT Crowd|2006||Comedy|25|8.5|E|4|24|Ended|
tt0103466|s|The Larry Sanders Show|1992||Comedy|30|8.5|U|6|90|Ended|
tt4179452|s|The Last Kingdom|2015||Action, Drama, History|57|8.5|E|5|46|Ended|
tt0290978|s|The Office|2001||Comedy, Drama|30|8.5|E|2|12|Ended, Klasyka|
tt0115390|s|This Life|1996||Drama|45|8.5|E|2|32|Ended|
tt17513352|s|Twenty Five Twenty One|2022||Drama, Romance|76|8.5|A|1|16|Ended|
tt2306299|s|Vikings|2013||Action, Adventure, Drama|46|8.5|E|6|89|Ended|
tt7908628|s|What We Do in the Shadows|2019||Comedy, Fantasy, Horror|25|8.5|U|6|61|Ended|
tt0086659|s|'Allo 'Allo!|1982||Comedy, History, War|45|8.4|E|9|83|Ended|
tt0285331|s|24|2001||Action, Crime, Drama|45|8.4|U|9|204|Ended|
tt8398600|s|After Life|2019||Comedy, Drama|29|8.4|E|3|18|Ended|
tt0105946|s|Babylon 5|1993||Action, Adventure, Drama||8.4|U|5|110|Ended|
tt4378376|s|Babylon Berlin|2017||Crime, Drama, History|46|8.4|E|5|48|Ended, Klasyka|
tt0080196|s|Berlin Alexanderplatz|1980||Crime, Drama|931|8.4|E|1|14|Ended, Klasyka|
tt0262150|s|Black Books|2000||Comedy||8.4|E|3|18|Ended|
tt1526318|s|Borgen|2010||Drama|58|8.4|E|4|38|Ended, Klasyka|
tt2044128|s|Bref.|2011||Comedy||8.4|E|1|82|Ended|
tt2467372|s|Brooklyn Nine-Nine|2013||Comedy, Crime|22|8.4|U|8|153|Ended|
tt7221388|s|Cobra Kai|2018||Action, Comedy, Drama|35|8.4|U|6|65|Ended|
tt0105977|s|Cracker|1993||Crime, Drama, Mystery|100|8.4|E|3|23|Ended|
tt1093078|s|Crazy, Confused, Normal|2007||Comedy|30|8.4|E|13|312|Ended|
tt26225038|s|Death's Game|2023||Drama, Fantasy, Horror|52|8.4|A|1|8|Ended|
tt0408381|s|Doc Martin|2004||Comedy, Drama, Romance|45|8.4|E|10|77|Ended|
tt0056751|s|Doctor Who|1963||Adventure, Drama, Family|45|8.4|E|26|696|Ended, Klasyka|
tt6157190|s|Dr. Romantic|2016||Drama, Romance|67|8.4|A|3|52|Ended|
tt0387199|s|Entourage|2004||Comedy, Drama|27|8.4|U|8|96|Ended|
tt15289042|s|First Love|2022||Drama, Romance|55|8.4|A|1|9|Ended|
tt1119644|s|Fringe|2008||Drama, Mystery, Sci-Fi||8.4|U|5|100|Ended|
tt0209631|s|GTO: Great Teacher Onizuka|1998||Drama, Comedy, Action|60|8.4|A|1|12|Ended|
tt8594324|s|Ghosts|2019||Comedy, Fantasy|28|8.4|E|5|30|Ended|
tt0050025|s|Have Gun - Will Travel|1957||Western|16|8.4|U|6|225|Ended|
tt4284216|s|Healer|2014||Action, Comedy, Crime|62|8.4|A|1|20|Ended|
tt0098833|s|Jeeves and Wooster|1990||Comedy|55|8.4|E|4|23|Ended|
tt0409546|s|Jewel in the Palace|2003||Biography, Drama, History|60|8.4|A|1|54|Ended|
tt0080986|s|Kariera Nikodema Dyzmy|1980||Comedy|50|8.4|E|1|7|Polska, Ended, Klasyka|
tt2276587|s|Legal High|2012||Comedy, Drama|45|8.4|A|2|21|Ended|
tt14922556|s|Love Between Fairy and Devil|2022||Comedy, Drama, Fantasy|44|8.4|A|1|36|Ended|
tt1474684|s|Luther|2010||Crime, Drama, Mystery|58|8.4|E|5|20|Ended|
tt6150576|s|Midnight Diner: Tokyo Stories|2016||Drama|23|8.4|A|3|30||
tt24640580|s|Moving|2023||Action, Adventure, Drama|47|8.4|A|1|20|Ended|
tt0108872|s|My So-Called Life|1994||Drama, Romance|60|8.4|U|1|19|Ended, Klasyka|
tt9059760|s|Normal People|2020||Drama, Romance|29|8.4|E|1|12|Ended|
tt8888462|s|Pachinko|2022||Drama|53|8.4|A|2|16|Ended|
tt0491738|s|Psych|2006||Comedy, Crime, Mystery|45|8.4|U|8|121|Ended|
tt0094535|s|Red Dwarf|1988||Comedy, Sci-Fi|30|8.4|E|12|73|Ended|
tt14687200|s|Red Sleeve|2021||Drama, History, Romance|74|8.4|A|1|17|Ended|
tt0086791|s|Robin of Sherwood|1984||Action, Drama, Fantasy||8.4|E|3|26|Ended|
tt0075572|s|Roots|1977||Biography, Drama, History|588|8.4|U|1|6|Ended, Klasyka|
tt9151274|s|SKY Castle|2018||Drama, Mystery|68|8.4|A|1|20|Ended|
tt0285403|s|Scrubs|2001||Comedy, Drama||8.4|U|9|181|Ended|
tt12749392|s|Sharpe|1993||Action, Adventure, Drama||8.4|E|7|18|Ended|
tt5332206|s|Signal|2016||Crime, Drama, Fantasy|68|8.4|A|2|23|Klasyka|
tt5875444|s|Slow Horses|2022||Drama, Thriller|46|8.4|E|6|36||
tt1442449|s|Spartacus|2010||Action, Adventure, Biography|55|8.4|U|3|33|Ended|
tt0060028|s|Star Trek|1966||Action, Adventure, Sci-Fi|50|8.4|U|3|79|Ended, Klasyka|
tt0118480|s|Stargate SG-1|1997||Action, Adventure, Drama|44|8.4|U|10|214|Ended|
tt1632701|s|Suits|2011||Comedy, Drama|43|8.4|U|9|134|Ended|
tt0460681|s|Supernatural|2005||Drama, Fantasy, Horror|42|8.4|U|15|327|Ended|
tt2149175|s|The Americans|2013||Crime, Drama, Mystery|47|8.4|U|6|75|Ended, Klasyka|
tt0053479|s|The Andy Griffith Show|1960||Comedy, Family|30|8.4|U|8|249|Ended|
tt6905542|s|The Dark Crystal: Age of Resistance|2019||Adventure, Family, Fantasy|50|8.4|U|1|10|Ended|
tt3322566|s|The Empress Ki|2013||Action, Drama, History|65|8.4|A|1|51|Ended|
tt31887832|s|The First Frost|2025||Drama, Romance|45|8.4|A|1|32|Ended|
tt1220617|s|The Inbetweeners|2008||Comedy|24|8.4|E|3|18|Ended|
tt0826760|s|The Killing|2007||Crime, Drama, Mystery|57|8.4|E|3|40|Ended, Klasyka|
tt2930610|s|The Kitchen|2012||Comedy|25|8.4|E|6|120|Ended|
tt0074028|s|The Muppet Show|1976||Comedy, Family, Musical|30|8.4|U|5|120|Ended|
tt0061287|s|The Prisoner|1967||Drama, Mystery, Sci-Fi|60|8.4|E|1|17|Ended, Klasyka|
tt22265394|s|The Queen's Umbrella|2022||Comedy, Drama|67|8.4|A|1|16|Ended|
tt7052634|s|The Rise of Phoenixes|2018||Drama, History, Romance|45|8.4|A|1|70|Ended|
tt0080297|s|Tinker Tailor Soldier Spy|1979||Drama, Mystery, Thriller|290|8.4|E|1|7|Ended, Klasyka|
tt1288631|s|Un village français|2009||Drama, History|55|8.4|E|7|72|Ended|
tt4192812|s|Unforgotten|2015||Crime, Drama, Mystery|46|8.4|E|6|36||
tt2384811|s|Utopia|2013||Drama, Mystery, Sci-Fi|60|8.4|E|2|12|Ended|
tt1759761|s|Veep|2012||Comedy|30|8.4|U|7|65|Ended|
tt13433812|s|Vincenzo|2021||Action, Comedy, Crime|81|8.4|A|1|20|Ended|
tt20234568|s|Weak Hero Class 1|2022||Action, Drama, Thriller|42|8.4|A|2|16|Ended|
tt0475784|s|Westworld|2016||Drama, Mystery, Sci-Fi|61|8.4|U|4|36|Ended|
tt0496424|s|30 Rock|2006||Comedy|22|8.3|U|7|138|Ended, Klasyka|
tt10691888|s|AEW Dynamite|2019||Action, Sport|103|8.3|U|8|377||
tt0105943|s|As Time Goes By|1992||Comedy, Romance|31|8.3|E|10|67|Ended|
tt4270492|s|Billions|2016||Drama|55|8.3|U|7|84|Ended|
tt0118276|s|Buffy the Vampire Slayer|1997||Action, Adventure, Drama|44|8.3|U|7|144|Ended, Klasyka|
tt4277922|s|Call My Agent!|2015||Comedy, Drama|55|8.3|E|4|24|Ended, Klasyka|
tt1466074|s|Columbo|1971||Crime, Drama, Mystery|50|8.3|U|10|61|Ended, Klasyka|
tt0920489|s|Detective Montalbano|1999||Crime, Drama, Mystery|119|8.3|E|15|37|Ended|
tt0445114|s|Extras|2005||Comedy, Drama|30|8.3|E|2|12|Ended|
tt4565380|s|Fauda|2015||Action, Drama, Thriller|44|8.3|A|5|59||
tt1699748|s|Hell on Wheels|2011||Drama, Western|45|8.3|E|5|57|Ended|
tt1796960|s|Homeland|2011||Crime, Drama, Mystery|53|8.3|U|8|96|Ended|
tt14518756|s|Hometown Cha-Cha-Cha|2021||Comedy, Drama, Romance|78|8.3|A|1|16|Ended|
tt0460649|s|How I Met Your Mother|2005||Comedy, Drama, Romance|25|8.3|U|9|208|Ended|
tt6611916|s|Kingdom|2019||Action, Drama, Horror|48|8.3|A|2|12|Ended, Klasyka|
tt0411008|s|Lost|2004||Adventure, Drama, Fantasy|44|8.3|U|6|120|Ended, Klasyka|
tt0160904|s|MI-5|2002||Action, Crime, Drama||8.3|E|10|86|Ended|
tt31510819|s|MobLand|2025||Crime, Drama|47|8.3|E|2|20||
tt11737520|s|One Piece|2023||Action, Adventure, Comedy|59|8.3|U|2|16||
tt0367380|s|Oshin|1983||Biography, Drama, Family||8.3|A|1|1|Ended, Klasyka|
tt3006802|s|Outlander|2014||Adventure, Drama, Fantasy|59|8.3|U|8|101|Ended|
tt0455275|s|Prison Break|2005||Action, Crime, Drama|45|8.3|U|5|88|Ended|
tt7622902|s|Prison Playbook|2017||Comedy, Drama|92|8.3|A|1|16|Ended|
tt2396135|s|Shetland|2013||Crime, Drama, Mystery|59|8.3|E|11|62||
tt0362192|s|State of Play|2003||Crime, Drama, Mystery|312|8.3|E|1|6|Ended|
tt0179552|s|The Adventures of Tintin|1991||Animation, Action, Adventure|30|8.3|E|3|39|Ended|
tt1442462|s|The Good Wife|2009||Crime, Drama, Mystery|45|8.3|U|7|156|Ended|
tt5834204|s|The Handmaid's Tale|2017||Drama, Sci-Fi, Thriller|51|8.3|U|6|66|Ended|
tt2699128|s|The Leftovers|2014||Drama, Fantasy, Mystery|58|8.3|U|3|28|Ended, Klasyka|
tt20600022|s|The Worst of Evil|2023||Action, Crime, Drama|57|8.3|A|1|12|Ended|
tt1514753|s|Three Kingdoms|2010||Drama, History, War|45|8.3|A|1|95|Ended|
tt6356086|s|Tunnel|2017||Crime, Drama, Fantasy|65|8.3|A|1|16|Ended|
tt6157148|s|Weightlifting Fairy Kim Bok-Joo|2016||Comedy, Drama, Romance|60|8.3|A|1|16|Ended|
tt6256484|s|While You Were Sleeping|2017||Comedy, Drama, Fantasy|35|8.3|A|1|32|Ended|
tt0105929|s|Absolutely Fabulous|1992||Comedy|45|8.2|E|6|39|Ended|
tt0381733|s|Aquí no hay quien viva|2003||Comedy, Romance|60|8.2|E|5|91|Ended|
tt11950864|s|Astrid|2019||Crime, Drama, Thriller|52|8.2|E|7|53||
tt26315487|s|Bloodhounds|2023||Action, Crime, Drama|60|8.2|A|2|15|Ended|
tt14466018|s|Blue Lights|2023||Crime, Drama, Thriller|58|8.2|E|4|24||
tt1561755|s|Bob's Burgers|2011||Animation, Comedy|22|8.2|U|16|313||
tt13024974|s|D.P.|2021||Action, Crime, Drama|51|8.2|A|2|12|Ended|
tt6488862|s|Eternal Love|2017||Drama, Fantasy, Romance|45|8.2|A|1|58|Ended|
tt30365813|s|Family by Choice|2024||Comedy, Drama, Family|62|8.2|A|1|16|Ended|
tt0106004|s|Frasier|1993||Comedy|22|8.2|U|11|264|Ended, Klasyka|
tt0238784|s|Gilmore Girls|2000||Comedy, Drama|57|8.2|U|7|153|Ended|
tt0081873|s|Hill Street Blues|1981||Crime, Drama, Mystery|60|8.2|U|7|146|Ended, Klasyka|
tt0379632|s|Hustle|2004||Crime, Drama, Mystery|37|8.2|E|8|48|Ended|
tt0874608|s|Inspector Lewis|2006||Crime, Drama, Mystery||8.2|E|9|42|Ended|
tt0092379|s|Inspector Morse|1987||Crime, Drama, Mystery|100|8.2|E|7|28|Ended|
tt11273352|s|Joy of Life|2019||Action, Comedy, Drama|45|8.2|A|2|82||
tt9140554|s|Loki|2021||Action, Adventure, Fantasy|49|8.2|U|2|12|Ended|
tt6468322|s|Money Heist|2017||Crime, Drama|70|8.2|E|5|48|Ended, Klasyka|
tt15146130|s|My Liberation Diary|2022||Drama, Romance|67|8.2|A|1|16|Ended|
tt3636060|s|Poldark|2015||Drama, Romance|60|8.2|E|5|43|Ended|
tt27668559|s|Queen of Tears|2024||Comedy, Drama, Romance|88|8.2|A|1|16|Ended|
tt7767422|s|Sex Education|2019||Comedy, Drama, Romance|55|8.2|E|4|32|Ended|
tt0840196|s|Skins|2007||Drama||8.2|E|7|61|Ended|
tt8865016|s|Story of Yanxi Palace|2018||Comedy, Drama, History|45|8.2|A|1|70|Ended|
tt31840873|s|The Best Thing|2025||Drama, Romance|43|8.2|A|1|28|Ended|
tt32484114|s|The Double|2024||Comedy, Drama, Romance|50|8.2|A|1|40|Ended|
tt23635250|s|The First Responders|2022||Action, Adventure, Drama|66|8.2|A|2|24|Ended|
tt21344706|s|The Glory|2022||Drama, Mystery, Thriller|53|8.2|A|1|16|Ended|
tt1196946|s|The Mentalist|2008||Crime, Drama, Mystery|43|8.2|U|7|151|Ended|
tt1693592|s|Vera|2011||Crime, Drama, Mystery|90|8.2|E|14|55|Ended|
tt14819828|s|Business Proposal|2022||Comedy, Drama, Romance|60|8.1|A|1|12|Ended|
tt0452046|s|Criminal Minds|2005||Crime, Drama, Mystery|46|8.1|U|19|364||
tt0059978|s|Dark Shadows|1966||Drama, Fantasy, Horror|36|8.1|U|12|1225|Ended|
tt1666209|s|Dong Yi|2010||Adventure, Drama, History|60|8.1|A|1|60|Ended|
tt0182576|s|Family Guy|1999||Animation, Comedy|22|8.1|U|24|457||
tt0978061|s|Jumong|2006||Biography, Drama, History|60|8.1|A|1|81|Ended|
tt0203259|s|Law & Order: Special Victims Unit|1999||Crime, Drama, Mystery|44|8.1|U|28|601||
tt5766194|s|Legend of the Blue Sea|2016||Comedy, Drama, Fantasy|60|8.1|A|1|20|Ended|
tt3469052|s|My Love from Another Star|2013||Comedy, Drama, Fantasy|65|8.1|A|1|21|Ended|
tt0063951|s|Sesame Street|1969||Animation, Comedy, Drama|40|8.1|U|57|2716||
tt13304700|s|Snowdrop|2021||Crime, Drama, Romance|86|8.1|A|1|16|Ended|
tt1492179|s|Strike Back|2010||Action, Drama, Thriller|45|8.1|E|8|76|Ended|
tt24053860|s|The Day of the Jackal|2024||Action, Crime, Drama|51|8.1|E|1|10||
tt13210838|s|The Gentlemen|2024||Crime, Drama|53|8.1|E|2|16||
tt4406178|s|The Gilded Age|2022||Drama|55|8.1|U|4|33||
tt0758790|s|The Tudors|2007||Drama, History, Romance|60|8.1|E|4|38|Ended|
tt2887954|s|Tokyo Vice|2022||Crime, Drama, Thriller|57|8.1|A|2|18|Ended|
tt14596630|s|Yumi's Cells|2021||Comedy, Drama, Romance|65|8.1|A|3|36|Ended|
tt26450613|s|A Shop for Killers|2024||Action, Drama, Mystery|56|8.0|A|2|16|Ended|
tt0083399|s|Cheers|1982||Comedy, Drama|22|8.0|U|11|273|Ended, Klasyka|
tt0065345|s|Die Sendung mit der Maus|1971||Animation, Comedy, Family|30|8.0|E|22|1045||
tt0127384|s|Lalka|1978||Drama|78|8.0|E|1|9|Polska, Ended, Klasyka|
tt11691774|s|Only Murders in the Building|2021||Comedy, Crime, Drama|35|8.0|U|6|55||
tt0377260|s|Shameless|2004||Comedy, Crime, Drama|90|8.0|E|11|138|Ended|
tt0084988|s|The Black Adder|1982||Comedy|195|8.0|E|4|24|Ended, Klasyka|
tt17491088|s|The Diplomat|2023||Drama, Thriller|50|8.0|U|4|30||
tt7587890|s|The Rookie|2018||Action, Crime, Drama|44|8.0|U|8|144||
tt13273826|s|The Uncanny Counter|2020||Action, Drama, Fantasy|66|8.0|A|2|28|Ended|
tt0108757|s|ER|1994||Drama, Romance|44|7.9|U|15|331|Ended, Klasyka|
tt11379026|s|Ghosts|2021||Comedy, Fantasy|21|7.9|E|6|98||
tt0118401|s|Midsomer Murders|1997||Crime, Drama, Mystery|91|7.9|E|24|139||
tt1871731|s|Ninjago|2011||Animation, Action, Adventure|16|7.9|E|15|210|Ended|
tt0115355|s|Silent Witness|1996||Crime, Drama, Mystery|57|7.9|E|29|268||
tt10919420|s|Squid Game|2021||Action, Crime, Drama|59|7.9|A|3|22|Ended, Klasyka|
tt0169517|s|Zmiennicy|1987||Comedy|58|7.9|E|1|15|Polska, Ended, Klasyka|
tt10795658|s|Alice in Borderland|2020||Action, Drama, Horror|58|7.8|A|3|22|Ended|
tt0120948|s|Czterej pancerni i pies|1966||War, Adventure|55|7.8|E|3|21|Polska, Ended, Klasyka|
tt1888075|s|Death in Paradise|2011||Crime, Drama, Mystery|58|7.8|E|15|120||
tt0171992|s|Dom|1980||Drama|85|7.8|E|4|25|Polska, Ended, Klasyka|
tt0065035|s|Stawka większa niż życie|1968||Drama, Action & Adventure, War & Politics|55|7.8|E|1|18|Polska, Ended, Klasyka|
tt0124249|s|Polskie drogi|1977||Drama, War|60|7.7|E|1|1|Polska, Ended, Klasyka|
tt0364904|s|Wojna domowa|1965||Comedy|40|7.7|E|1|15|Polska, Ended, Klasyka|
tt0831833|s|Ranczo|2006||Comedy|45|7.4|E|10|130|Polska, Ended, Klasyka|
tt0120947|s|Czterdziestolatek|1975||Comedy|50|7.3|E|1|21|Polska, Ended, Klasyka|
tt0399943|s|07 zgłoś się|1976||Crime, Mystery|60|7.2|E|5|21|Polska, Ended, Klasyka|
tt0069875|s|Chłopi|1972||Drama|50|7.2|E|1|13|Polska, Ended, Klasyka|
tt0173563|s|Janosik|1974||Adventure, Drama, Romance|45|7.2|E|1|12|Polska, Ended, Klasyka|
"""

_ANIME = """\
tt22248376|s|Frieren: Beyond Journey's End|2023|MADHOUSE|Adventure, Drama, Fantasy|24|9.0|A|2|38|Philosophy, Shounen, Iyashikei, Klasyka|
tt1355642|s|Fullmetal Alchemist: Brotherhood|2009|bones|Action, Adventure, Drama, Fantasy|25|9.0|A|1|64|Military, Tragedy, Shounen, Philosophy, Coming of Age, Super Power, Gore, Klasyka|
tt2098220|s|Hunter X Hunter|2011|MADHOUSE|Action, Adventure, Fantasy|24|8.9|A|3|148|Shounen, Super Power, Tragedy, Martial Arts, Philosophy, Coming of Age, Gore, Klasyka|
tt1910272|s|Steins; Gate|2011|WHITE FOX|Drama, Psychological, Sci-Fi, Thriller|24|8.9|A|1|24|Time Manipulation, Tragedy, Gore, Klasyka|
tt5323662|f|A Silent Voice|2016|Kyoto Animation|Drama, Romance, Slice of Life|130|8.8|A|||Coming of Age, Tragedy, School, Klasyka|
tt0096633|s|Legend of the Galactic Heroes|1988|Kitty Film|Drama, Sci-Fi|26|8.8|A|4|110|Military, Space, Tragedy, Philosophy, Gore, Klasyka|
tt0434706|s|Monster|2004|MADHOUSE|Drama, Horror, Mystery, Psychological, Thriller|24|8.8|A|1|74|Seinen, Detective, Philosophy, Tragedy, Historical, Klasyka|
tt17158756|s|Bocchi the Rock!|2022|CloverWorks|Comedy, Music, Slice of Life|24|8.7|A|1|12|Coming of Age, Seinen|
tt0481256|s|Fighting Spirit|2000|MADHOUSE|Comedy, Drama, Sports|23|8.7|A|3|127|Shounen, Martial Arts, Coming of Age|
tt32336365|s|Journal with Witch|2026|Shuka|Drama, Slice of Life|24|8.7|A|1|13|Coming of Age, Josei, Family Life, Tragedy, School|
tt23770418|s|Kaguya-sama: Love is War -The First Kiss That Never Ends-|2023|A-1 Pictures|Comedy, Psychological, Romance, Slice of Life|25|8.7|A|1|4|Coming of Age, School, Seinen, Philosophy|
tt0388629|s|One Piece|1999|Toei Animation|Action, Adventure, Comedy, Drama, Fantasy|24|8.7|A|23|1179|Shounen, Super Power, Tragedy, Philosophy, Klasyka|
kitsu:46225|f|THE FIRST SLAM DUNK|2022|Toei Animation|Sports|124|8.7|A|||Coming of Age, Tragedy, School, Shounen|
tt26743760|s|The Apothecary Diaries|2023|OLM|Drama, Mystery|23|8.7|A|3|60|Historical, Detective, Work|
tt10233448|s|Vinland Saga|2019|WIT STUDIO|Action, Adventure, Drama|24|8.7|A|2|48|Historical, Philosophy, Tragedy, Coming of Age, Seinen, Military, Gore, Klasyka|
tt0213338|s|Cowboy Bebop|1998|Sunrise|Action, Adventure, Drama, Sci-Fi|24|8.6|A|1|26|Space, Philosophy, Tragedy, Cyberpunk, Work, Martial Arts, Klasyka|
kitsu:14095|s|Gintama.: Silver Soul Arc|2018|Bandai Namco Pictures|Action, Comedy, Drama, Sci-Fi|24|8.6|A|1|12|Parody, Space, Historical, Shounen, Tragedy|
tt31711040|f|LOOK BACK|2024|Studio Durian|Drama, Slice of Life|58|8.6|A|||Tragedy, Coming of Age, Work, Philosophy|
tt14976292|s|Link Click|2021|Studio LAN|Drama, Mystery, Supernatural, Thriller|24|8.6|A|4|41|Time Manipulation, Super Power, Tragedy, Detective|
tt0169858|f|Neon Genesis Evangelion: The End of Evangelion|1997|GAINAX|Action, Drama, Mecha, Psychological, Sci-Fi|87|8.6|A|||Philosophy, Tragedy, Post-Apocalyptic, Coming of Age, Gore|
tt33044444|s|Orb: On the Movements of the Earth|2024|MADHOUSE|Drama, Psychological|25|8.6|A|1|25|Philosophy, Seinen, Historical, Tragedy, Gore|
tt3592032|s|Ping Pong the Animation|2014|Tatsunoko Production|Drama, Psychological, Sports|23|8.6|A|1|11|Coming of Age, Seinen, Philosophy, School, Klasyka|
tt0245429|f|Spirited Away|2001|Studio Ghibli|Adventure, Drama, Fantasy, Supernatural|125|8.6|A|||Coming of Age, Work, Isekai, Klasyka|
tt36988358|s|Takopi's Original Sin|2025|ENISHIYA|Drama, Psychological, Sci-Fi|23|8.6|A|1|6|Tragedy, Time Manipulation, Philosophy, School|
tt1572781|f|The Disappearance of Haruhi Suzumiya|2010|Kyoto Animation|Drama, Mystery, Sci-Fi, Supernatural|162|8.6|A|||Time Manipulation, Philosophy, Coming of Age, School|
tt30648377|f|Umamusume: Pretty Derby - Beginning of a New Era|2024|CygamesPictures|Drama, Psychological, Slice of Life, Sports|108|8.6|A|||School, Tragedy|
tt5311514|f|Your Name.|2016|CoMix Wave|Drama, Romance, Supernatural|107|8.6|A|||Time Manipulation, Coming of Age, Tragedy, Klasyka|
tt2560140|s|Attack on Titan|2013|WIT STUDIO|Action, Drama, Fantasy, Mystery|24|8.5|A|4|89|Tragedy, Military, Post-Apocalyptic, Super Power, Gore, Shounen, Coming of Age, Klasyka|
tt0994314|s|Code Geass: Lelouch of the Rebellion|2006|Sunrise|Action, Drama, Mecha, Sci-Fi, Thriller|24|8.5|A|2|50|Military, Super Power, Tragedy, School, Philosophy|
tt12590266|s|Cyberpunk: Edgerunners|2022|TRIGGER|Action, Drama, Psychological, Sci-Fi|24|8.5|A|2|20|Cyberpunk, Tragedy, Gore, Coming of Age, Klasyka|
tt21621494|s|Delicious in Dungeon|2024|TRIGGER|Adventure, Comedy, Fantasy|25|8.5|A|1|24|Tragedy|
tt0988818|s|Gintama|2006|Sunrise|Action, Comedy, Drama, Sci-Fi|25|8.5|A|10|367|Parody, Satire, Shounen, Historical, Tragedy, Klasyka|
tt0948103|s|Gurren Lagann|2007|GAINAX|Action, Comedy, Drama, Mecha, Romance, Sci-Fi|24|8.5|A|1|27|Coming of Age, Post-Apocalyptic, Shounen, Tragedy, Space, Philosophy, Klasyka|
tt0347149|f|Howl‘s Moving Castle|2004|Studio Ghibli|Adventure, Drama, Fantasy, Romance|119|8.5|A|||Klasyka|
tt28618556|s|Lord of Mysteries|2025|B.CMAY PICTURES|Action, Drama, Fantasy, Mystery, Supernatural, Thriller|35|8.5|A|1|13|Gore, Detective, Isekai, Tragedy|
tt0807832|s|Mushi-Shi|2005|Artland|Adventure, Fantasy, Mystery, Psychological, Slice of Life, Supernatural|25|8.5|A|2|46|Iyashikei, Philosophy, Seinen, Tragedy, Historical, Klasyka|
tt0810705|s|Nana|2006|MADHOUSE|Drama, Music, Romance, Slice of Life|23|8.5|A|1|47|Shoujo, Coming of Age, Tragedy, Klasyka|
tt14134550|s|Odd Taxi|2021|OLM|Drama, Mystery, Psychological, Thriller|24|8.5|A|1|13|Satire, Work, Tragedy, Philosophy, Klasyka|
tt0156887|f|Perfect Blue|1998|MADHOUSE|Drama, Horror, Psychological, Thriller|82|8.5|A|||Work, Tragedy, Philosophy, Gore, Klasyka|
tt0119698|f|Princess Mononoke|1997|Studio Ghibli|Action, Adventure, Drama, Fantasy|134|8.5|A|||Philosophy, Historical, Klasyka|
tt23139038|s|To Be Hero X|2025|Paper Plane Animation Studio|Action, Drama, Mystery, Supernatural|24|8.5|A|1|24|Super Power, Tragedy, Philosophy|
tt35437675|s|Umamusume: Cinderella Gray|2025|CygamesPictures|Drama, Sports|24|8.5|A|1|23|Seinen, Historical|
tt7078180|s|Violet Evergarden|2018|Kyoto Animation|Drama, Fantasy, Slice of Life|24|8.5|A|1|13|Tragedy, Coming of Age, Work, Military, Philosophy, Historical, Klasyka|
tt32550889|s|Witch Hat Atelier|2026|BUG FILMS|Adventure, Drama, Fantasy|24|8.5|A|1|13|Coming of Age, Philosophy, Seinen|
tt7836688|s|A Place Further Than the Universe|2018|MADHOUSE|Adventure, Comedy, Drama|24|8.4|A|1|13|Coming of Age, Tragedy, Family Life, Work|
tt8515016|s|Banana Fish|2018|MAPPA|Action, Drama, Psychological, Thriller|23|8.4|A|1|24|Tragedy, Shoujo, Coming of Age|
tt0318871|s|Berserk|1997|OLM|Action, Adventure, Drama, Fantasy, Horror, Supernatural|25|8.4|A|1|25|Tragedy, Seinen, Gore, Military, Philosophy, Klasyka|
tt0877057|s|Death Note|2006|MADHOUSE|Mystery, Psychological, Supernatural, Thriller|23|8.4|A|1|37|Detective, Philosophy, Shounen, Klasyka|
tt0315008|s|Great Teacher Onizuka|1999|Studio Pierrot|Comedy, Drama, Slice of Life|25|8.4|A|1|43|School, Work, Coming of Age, Satire, Klasyka|
tt7236034|f|I Want to Eat Your Pancreas|2018|Studio VOLN|Drama, Romance, Slice of Life|108|8.4|A|||Tragedy, Coming of Age, Philosophy|
tt12343534|s|Jujutsu Kaisen|2020|MAPPA|Action, Drama, Supernatural|24|8.4|A|3|59|Shounen, Super Power, Martial Arts, Gore, Tragedy, School, Klasyka|
tt39050141|s|Love Through A Prism|2026|WIT STUDIO|Drama, Romance|27|8.4|A|1|20|Historical, Coming of Age|
tt7222086|s|Made in Abyss|2017|Kinema Citrus|Adventure, Drama, Fantasy, Horror, Mystery, Sci-Fi|25|8.4|A|2|25|Tragedy, Philosophy, Seinen, Gore, Klasyka|
tt5897304|s|Mob Psycho 100|2016|bones|Action, Comedy, Drama, Psychological, Slice of Life, Supernatural|24|8.4|A|3|37|Super Power, Coming of Age, Philosophy, Parody, Satire, Shounen, School, Klasyka|
tt40548519|s|Nippon Sangoku: The Three Nations of the Crimson Sun|2026|Studio Kafka|Action, Drama, Sci-Fi|26|8.4|A|1|12|Military, Philosophy, Post-Apocalyptic, Seinen, Tragedy, Gore, Satire|
tt21030032|s|Oshi No Ko|2023|Doga Kobo|Drama, Mystery, Psychological, Supernatural|24|8.4|A|3|35|Tragedy, Detective, Coming of Age, Seinen|
tt26737616|s|Pluto|2023|Studio M2|Action, Drama, Mecha, Mystery, Psychological, Sci-Fi, Thriller|60|8.4|A|1|8|Detective, Seinen, Tragedy, Philosophy|
tt0423731|s|Samurai Champloo|2004|Manglobe|Action, Adventure, Comedy|24|8.4|A|1|26|Historical, Martial Arts, Gore, Klasyka|
tt5419278|s|Showa Genroku Rakugo Shinju|2016|Studio DEEN|Drama|24|8.4|A|2|25|Tragedy, Historical, Josei|
tt5514358|s|Steins;Gate 0|2018|WHITE FOX|Drama, Psychological, Sci-Fi, Thriller|24|8.4|A|1|23|Time Manipulation, Tragedy, Post-Apocalyptic, Philosophy, Military|
tt36592690|s|The Fragrant Flower Blooms with Dignity|2025|CloverWorks|Comedy, Drama, Romance|24|8.4|A|1|13|School, Iyashikei, Coming of Age, Shounen|
tt1847445|s|The Tatami Galaxy|2010|MADHOUSE|Comedy, Mystery, Psychological, Romance|23|8.4|A|1|11|Coming of Age, Philosophy, Time Manipulation, Satire, Klasyka|
tt39304754|s|Tomei na Yoru ni Kakeru Kimi to, Me ni Mienai Koi wo Shita|2026|Makaria|Drama, Romance|24|8.4|A|1|12|Tragedy|
tt3895150|s|Your Lie in April|2014|A-1 Pictures|Drama, Music, Romance, Slice of Life|23|8.4|A|1|22|Tragedy, Coming of Age, Shounen, Philosophy, School|
kitsu:42279|s|Zoku Owarimonogatari|2019|Shaft|Drama, Mystery, Supernatural|26|8.4|A|1|6|Philosophy, Time Manipulation|
tt32600395|f|100 METERS|2025|ROCK'N ROLL MOUNTAIN|Drama, Sports|106|8.3|A|||Philosophy, Coming of Age|
tt13718450|s|86|2021|A-1 Pictures|Action, Drama, Mecha, Sci-Fi|24|8.3|A|1|23|Military, Tragedy, Post-Apocalyptic, Philosophy, Gore|
tt15737898|f|Blue Giant|2023|NUT|Drama, Music|120|8.3|A|||Seinen|
tt13616990|s|Chainsaw Man|2022|MAPPA|Action, Drama, Horror, Supernatural|25|8.3|A|1|12|Gore, Tragedy, Shounen, Coming of Age, Klasyka|
tt30217403|s|Dandadan|2024|Science SARU|Action, Comedy, Drama, Romance, Sci-Fi, Supernatural|24|8.3|A|2|24|Super Power, Shounen, School|
tt31250134|s|Girls Band Cry|2024|Toei Animation|Drama, Music, Slice of Life|24|8.3|A|1|13|Coming of Age|
tt0095327|f|Grave of the Fireflies|1988|Studio Ghibli|Drama|88|8.3|A|||Tragedy, Family Life, Historical, Military, Klasyka|
tt3398540|s|Haikyuu!!|2014|Production I.G|Comedy, Drama, Sports|24|8.3|A|4|85|Shounen, School, Coming of Age|
tt13375866|s|Heaven Official's Blessing|2020|Haoliners Animation|Adventure, Drama, Fantasy, Romance|25|8.3|A|2|23|Tragedy|
tt0426719|s|Hunter x Hunter|1999|Nippon Animation|Action, Adventure, Fantasy|23|8.3|A|4|92|Shounen, Super Power, Klasyka|
tt39281887|s|Jaadugar: A Witch in Mongolia|2026|Science SARU|Adventure, Drama|23|8.3|A|1|12|Historical, Tragedy, Josei, Philosophy, Coming of Age|
tt12879624|f|Josee, the Tiger and the Fish|2020|bones|Drama, Romance, Slice of Life|98|8.3|A|||Tragedy, Coming of Age|
tt9522300|s|Kaguya-sama: Love Is War|2019|A-1 Pictures|Comedy, Psychological, Romance, Slice of Life|24|8.3|A|3|37|School, Parody, Seinen|
kitsu:10880|s|Kamisama Kiss◎ OVA|2015|TMS Entertainment|Comedy, Fantasy, Romance, Supernatural|30|8.3|A|1|4|Shoujo, Time Manipulation, Historical|
tt39123061|s|Koori no Jyouheki|2026|Studio KAI|Comedy, Drama, Romance, Slice of Life|24|8.3|A|2|26|Shoujo, School, Coming of Age|
tt7790776|s|Land of the Lustrous|2017|Orange|Action, Drama, Fantasy, Mystery, Psychological|24|8.3|A|1|12|Coming of Age, Philosophy, Tragedy, Post-Apocalyptic, Seinen|
tt7089878|f|Liz and the Blue Bird|2018|Kyoto Animation|Drama, Music, Slice of Life|90|8.3|A|||Coming of Age, School|
tt6074794|s|March Comes in Like a Lion|2016|Shaft|Drama, Slice of Life|25|8.3|A|2|44|Coming of Age, Seinen, Family Life, Tragedy, Philosophy, Iyashikei, Klasyka|
tt33310730|s|Medalist|2025|ENGI|Drama, Psychological, Sports|23|8.3|A|2|22|Coming of Age, Seinen, Work|
tt0988824|s|Naruto: Shippuden|2007|Studio Pierrot|Action, Adventure, Comedy, Drama, Fantasy, Supernatural|23|8.3|A|22|500|Shounen, Super Power, Tragedy, Martial Arts, Coming of Age, Philosophy, Military, Klasyka|
tt0112159|s|Neon Genesis Evangelion|1995|GAINAX|Action, Drama, Mecha, Mystery, Psychological, Sci-Fi|24|8.3|A|1|26|Philosophy, Tragedy, Coming of Age, Post-Apocalyptic, Military, Klasyka|
tt2098308|s|Nichijou: My Ordinary Life|2011|Kyoto Animation|Comedy, Slice of Life|23|8.3|A|1|26|School, Parody|
tt1773185|s|Puella Magi Madoka Magica|2011|Shaft|Action, Drama, Fantasy, Mahou Shoujo, Psychological, Thriller|24|8.3|A|1|12|Tragedy, Time Manipulation, Philosophy, Coming of Age, Klasyka|
tt13409432|s|Ranking of Kings|2021|WIT STUDIO|Action, Adventure, Drama, Fantasy|23|8.3|A|1|23|Coming of Age, Philosophy, Tragedy, Seinen|
tt0205410|s|Revolutionary Girl Utena|1997|J.C.STAFF|Action, Drama, Fantasy, Mystery, Psychological, Romance|23|8.3|A|4|39|Coming of Age, Philosophy, Tragedy, School, Time Manipulation, Klasyka|
tt9402026|s|Run with the Wind|2018|Production I.G|Drama, Sports|24|8.3|A|1|23||
tt0965547|s|Slam Dunk|1993|Toei Animation|Comedy, Drama, Slice of Life, Sports|23|8.3|A|1|101|Shounen, School, Klasyka|
tt2267446|s|Space Brothers|2012|A-1 Pictures|Comedy, Sci-Fi, Slice of Life|24|8.3|A|2|99|Space, Work, Seinen, Tragedy|
tt13706018|s|Spy x Family|2022|CloverWorks|Action, Comedy, Slice of Life, Supernatural|24|8.3|A|3|50|Family Life, Super Power, Shounen, School, Parody, Klasyka|
tt15686254|s|Summer Time Rendering|2022|OLM|Action, Drama, Mystery, Supernatural, Thriller|24|8.3|A|1|25|Time Manipulation, Super Power, Tragedy, Shounen, Gore|
tt8788458|s|The Promised Neverland|2019|CloverWorks|Drama, Fantasy, Horror, Mystery, Psychological, Thriller|23|8.3|A|2|23|Tragedy, Coming of Age, Gore|
tt2140203|f|Wolf Children|2012|MADHOUSE|Drama, Fantasy, Romance, Slice of Life|117|8.3|A|||Family Life, Coming of Age, Philosophy, Tragedy, Klasyka|
tt0185133|s|Yu Yu Hakusho: Ghost Files|1992|Studio Pierrot|Action, Adventure, Comedy, Supernatural|24|8.3|A|4|112|Coming of Age, Shounen, Philosophy, Super Power, Martial Arts, Klasyka|
tt1480925|s|Bakemonogatari|2009|Shaft|Comedy, Drama, Mystery, Psychological, Romance, Supernatural|24|8.2|A|6|82|Philosophy, Coming of Age, Satire, Parody, Gore|
tt3660104|s|Barakamon|2014|Kinema Citrus|Slice of Life|22|8.2|A|1|12|Iyashikei, Family Life, Philosophy, Coming of Age, Seinen|
tt38273912|s|Botan Kamiina Fully Blossoms When Drunk|2026|Soigne|Romance, Slice of Life|24|8.2|A|1|12|Iyashikei, Seinen|
tt9335498|s|Demon Slayer: Kimetsu no Yaiba|2019|ufotable|Action, Adventure, Drama, Fantasy, Supernatural|24|8.2|A|5|63|Shounen, Tragedy, Gore|
tt32864316|s|Fate/Strange Fake|2026|A-1 Pictures|Action, Adventure, Fantasy, Mystery, Supernatural|25|8.2|A|1|13|Tragedy, Gore|
tt43613803|s|Fool Night|2026|Shaft|Drama, Psychological, Sci-Fi, Thriller|26|8.2|A|1|12|Post-Apocalyptic, Seinen, Philosophy, Tragedy, Gore, Work, Cyberpunk|
tt9304350|s|Fruits Basket|2019|TMS Entertainment|Comedy, Drama, Romance, Slice of Life, Supernatural|24|8.2|A|3|63|Family Life, Shoujo, Coming of Age, Philosophy, School, Iyashikei, Klasyka|
tt32612521|s|Gachiakuta|2025|bones film|Action, Drama, Fantasy|24|8.2|A|1|24|Super Power, Shounen, Post-Apocalyptic, Tragedy|
tt0346314|s|Ghost in the Shell: Stand Alone Complex|2002|Production I.G|Action, Mystery, Psychological, Sci-Fi|25|8.2|A|2|52|Cyberpunk, Philosophy, Work, Detective, Military, Seinen, Klasyka|
kitsu:13726|s|Gintama.: Slip Arc|2017|Bandai Namco Pictures|Action, Comedy, Drama, Sci-Fi|24|8.2|A|1|13|Parody, Shounen|
tt7474942|s|Girls' Last Tour|2017|WHITE FOX|Adventure, Sci-Fi, Slice of Life|24|8.2|A|1|12|Post-Apocalyptic, Philosophy, Iyashikei, Tragedy, Military, Seinen|
tt10479420|s|Given|2019|Lerche|Drama, Music, Romance, Slice of Life|23|8.2|A|1|11|Coming of Age, Tragedy, School|
tt8086718|s|Grand Blue Dreaming|2018|Zero-G|Comedy, Slice of Life, Sports|24|8.2|A|3|36|Seinen|
tt0385426|s|Initial D: First Stage|1998|Studio Comet|Action, Drama, Sports|25|8.2|A|6|82|Seinen, Coming of Age, Klasyka|
tt1202625|s|Kaiji: Ultimate Survivor|2007|MADHOUSE|Psychological, Thriller|23|8.2|A|2|52|Seinen, Philosophy, Tragedy, Work|
tt0078570|s|Lady Oscar: The Rose of Versailles|1979|Tokyo Movie Shinsha|Adventure, Drama, Romance|23|8.2|A|1|40|Historical, Tragedy, Military, Shoujo, Philosophy|
tt7339826|f|Maquia: When the Promised Flower Blooms|2018|P.A.WORKS|Drama, Fantasy, Psychological|115|8.2|A|||Family Life, Coming of Age, Tragedy, Work|
tt1992935|s|Mononoke|2007|Toei Animation|Fantasy, Horror, Mystery, Psychological, Supernatural|22|8.2|A|1|12|Historical, Detective, Philosophy, Gore|
tt4508902|s|One Punch Man|2015|MADHOUSE|Action, Comedy, Sci-Fi, Supernatural|24|8.2|A|3|36|Super Power, Parody, Satire, Seinen, Klasyka|
tt1610860|s|Rainbow: The Seven from Compound Two, Cell Six|2010|MADHOUSE|Drama, Psychological, Thriller|23|8.2|A|1|26|Seinen, Tragedy, Coming of Age, Historical, Gore|
tt3158246|s|Space Dandy|2014|bones|Comedy, Sci-Fi|23|8.2|A|1|26|Space, Parody, Philosophy|
tt9005728|s|The Founder of Diabolism|2018|B.CMAY PICTURES|Action, Adventure, Drama, Fantasy, Mystery, Supernatural|24|8.2|A|3|35|Tragedy, Historical|
tt13851958|s|Vivy: Fluorite Eye's Song|2021|WIT STUDIO|Action, Drama, Music, Sci-Fi, Thriller|23|8.2|A|1|13|Tragedy, Time Manipulation, Philosophy, Cyberpunk|
tt0857297|s|Welcome to the N.H.K.|2006|GONZO|Comedy, Drama, Psychological, Romance, Slice of Life|24|8.2|A|1|24|Philosophy, Coming of Age, Tragedy, Satire|
tt36034547|s|You and I Are Polar Opposites|2026|Lapin Track|Comedy, Romance, Slice of Life|24|8.2|A|2|25|School, Coming of Age, Iyashikei, Shounen|
tt30024091|s|A Sign of Affection|2024|Ajiado|Romance, Slice of Life|24|8.1|A|1|12|Shoujo, Iyashikei, School|
tt15792808|s|Aoashi|2022|Production I.G|Drama, Sports|25|8.1|A|2|36|Seinen|
tt1334722|s|Baccano!|2007|Brain's Base|Action, Mystery, Supernatural|25|8.1|A|1|16|Historical, Gore|
tt32639706|s|Blue Box|2024|Telecom Animation Film|Romance, Slice of Life, Sports|24|8.1|A|2|36|Coming of Age, School, Shounen|
tt5679720|s|Bungo Stray Dogs|2016|bones|Action, Comedy, Mystery, Supernatural|24|8.1|A|3|60|Super Power, Seinen, Detective, Tragedy, Philosophy|
tt2061551|s|Bunny Drop|2011|Production I.G|Slice of Life|22|8.1|A|1|11|Iyashikei, Family Life, Josei|
tt0221735|s|Cardcaptor Sakura|1998|MADHOUSE|Comedy, Drama, Fantasy, Mahou Shoujo, Romance|25|8.1|A|3|70|Shoujo, Coming of Age, Family Life, School, Klasyka|
tt1414416|s|Cross Game|2009|SynergySP|Comedy, Drama, Romance, Sports|23|8.1|A|1|50|Coming of Age, Tragedy, School|
tt9458304|s|Dororo|2019|MAPPA|Action, Adventure, Drama, Supernatural|24|8.1|A|1|24|Tragedy, Historical, Gore, Philosophy, Shounen|
kitsu:10846|f|Doukyuusei -Classmates-|2016|A-1 Pictures|Drama, Music, Romance, Slice of Life|60|8.1|A|||Coming of Age, School|
tt9679542|s|Dr. Stone|2019|TMS Entertainment|Action, Adventure, Comedy, Sci-Fi|24|8.1|A|4|94|Post-Apocalyptic, Shounen|
tt0121220|s|Dragon Ball Z|1989|Toei Animation|Action, Adventure, Comedy, Fantasy, Supernatural|24|8.1|A|9|291|Shounen, Super Power, Martial Arts, Space, Coming of Age, Klasyka|
tt5249462|s|Erased|2016|A-1 Pictures|Drama, Mystery, Psychological, Supernatural, Thriller|23|8.1|A|1|12|Time Manipulation, Tragedy, Detective, Super Power, Seinen, School|
tt2051178|s|Fate/Zero|2011|ufotable|Action, Drama, Fantasy, Supernatural|24|8.1|A|1|25|Tragedy, Philosophy, Gore|
tt41293157|s|Futsutsuka na Akujo de wa Gozaimasu ga - Suuguu Chouso Torikae Den|2026|Doga Kobo|Drama, Fantasy, Romance|24|8.1|A|1|11|Historical|
tt11680468|s|Great Pretender|2020|WIT STUDIO|Action, Comedy, Drama, Thriller|23|8.1|A|2|23|Work|
tt22817632|s|Heavenly Delusion|2023|Production I.G|Adventure, Mystery, Sci-Fi, Thriller|24|8.1|A|1|13|Post-Apocalyptic, Seinen, Tragedy, Super Power, Gore|
tt0495212|s|Hellsing Ultimate|2006|MADHOUSE|Action, Horror, Supernatural|50|8.1|A|1|10|Gore, Seinen, Military|
tt13103134|s|Horimiya|2021|CloverWorks|Comedy, Romance, Slice of Life|24|8.1|A|1|13|School, Family Life, Coming of Age, Shounen|
tt28261206|s|Horimiya: The Missing Pieces|2023|CloverWorks|Comedy, Romance, Slice of Life|24|8.1|A|1|13|School, Shounen, Family Life|
tt4769824|f|In This Corner of the World|2016|MAPPA|Drama, Slice of Life|130|8.1|A|||Historical, Family Life, Tragedy, Military, Seinen|
tt21975436|s|Kaiju No. 8|2024|Production I.G|Action, Sci-Fi|24|8.1|A|2|23|Super Power, Shounen, Military, Work, Gore|
tt2320220|s|Kamisama Kiss|2012|TMS Entertainment|Comedy, Fantasy, Romance, Supernatural|24|8.1|A|2|25|Shoujo, Time Manipulation|
tt1945730|s|Katanagatari|2010|WHITE FOX|Action, Adventure, Romance|50|8.1|A|1|12|Martial Arts, Tragedy, Historical, Philosophy, Gore, Coming of Age|
tt0097814|f|Kiki's Delivery Service|1989|Studio Ghibli|Adventure, Drama, Fantasy, Slice of Life|105|8.1|A|||Coming of Age, Work, Klasyka|
tt0433498|s|Kino's Journey|2003|A.C.G.T.|Adventure, Drama, Fantasy, Psychological, Slice of Life|25|8.1|A|1|13|Philosophy, Iyashikei, Tragedy|
tt15490038|s|Kotaro Lives Alone|2022|LIDENFILMS|Comedy, Drama, Slice of Life|28|8.1|A|1|10|Family Life, Tragedy, Coming of Age, Seinen|
tt7742120|s|Laid-Back Camp|2018|C-Station|Comedy, Slice of Life|24|8.1|A|3|37|Iyashikei, Seinen|
tt16755706|s|Lycoris Recoil|2022|A-1 Pictures|Action, Slice of Life|24|8.1|A|1|13|Work|
tt0291350|f|Millennium Actress|2002|MADHOUSE|Drama, Fantasy, Romance|87|8.1|A|||Historical, Work, Klasyka|
tt4483100|s|Mobile Suit Gundam: The Origin|2015|Sunrise|Action, Mecha, Sci-Fi|71|8.1|A|1|6|Military, Space, Coming of Age, Tragedy|
tt13293588|s|Mushoku Tensei: Jobless Reincarnation|2021|Studio Bind|Adventure, Drama, Ecchi, Fantasy|24|8.1|A|3|61|Isekai, Coming of Age, Family Life, Tragedy|
tt0096283|f|My Neighbor Totoro|1988|Studio Ghibli|Adventure, Fantasy, Slice of Life, Supernatural|86|8.1|A|||Family Life, Iyashikei, Klasyka|
tt0087544|f|Nausicaä of the Valley of the Wind|1984|Topcraft|Action, Adventure, Drama, Fantasy, Sci-Fi|117|8.1|A|||Post-Apocalyptic, Philosophy, Military, Klasyka|
tt7785128|f|Non Non Biyori Vacation|2018|SILVER LINK.|Comedy, Slice of Life|71|8.1|A|||Iyashikei, Seinen|
tt1411815|s|One Outs|2008|MADHOUSE|Psychological, Sports|23|8.1|A|1|25|Philosophy, Seinen|
tt0816397|s|Ouran High School Host Club|2006|bones|Comedy, Drama, Romance, Slice of Life|24|8.1|A|1|26|Shoujo, Parody, School, Satire, Klasyka|
tt3358020|s|Parasyte: The Maxim|2014|MADHOUSE|Action, Drama, Horror, Psychological, Sci-Fi|24|8.1|A|1|24|Philosophy, Seinen, Super Power, Gore, Tragedy, Coming of Age, School|
tt12439248|f|Pompo: The Cinéphile|2021|CLAP|Comedy, Drama|94|8.1|A|||Work, Coming of Age|
tt0444745|s|Princess Tutu|2002|Hal Film Maker|Drama, Fantasy, Mahou Shoujo, Mystery, Psychological, Romance|16|8.1|A|1|38|Philosophy, Tragedy|
tt2379308|s|Psycho-Pass|2012|Production I.G|Action, Psychological, Sci-Fi, Thriller|23|8.1|A|3|41|Detective, Cyberpunk, Philosophy, Gore|
tt8993398|s|Rascal Does Not Dream of Bunny Girl Senpai|2018|CloverWorks|Comedy, Drama, Mystery, Psychological, Romance, Supernatural|25|8.1|A|2|26|Coming of Age, School, Time Manipulation, Tragedy|
tt5607616|s|Re: Zero - Starting Life in Another World|2016|WHITE FOX|Action, Adventure, Drama, Fantasy, Psychological, Romance, Thriller|25|8.1|A|4|85|Time Manipulation, Tragedy, Seinen, Isekai, Gore|
tt1483797|f|Redline|2009|MADHOUSE|Action, Romance, Sci-Fi, Sports|103|8.1|A|||Space, Cyberpunk, Military, Klasyka|
tt14980764|s|Sasaki and Miyano|2022|Studio DEEN|Comedy, Romance, Slice of Life|24|8.1|A|1|12|School, Shoujo, Coming of Age, Iyashikei|
tt33317800|s|Secrets of the Silent Witch|2025|Studio Gokumi|Drama, Fantasy|24|8.1|A|1|13|School, Coming of Age|
tt3985228|s|Shirobako|2014|P.A.WORKS|Comedy, Drama, Slice of Life|24|8.1|A|1|24|Work, Coming of Age|
tt16156718|s|Skip and Loafer|2023|P.A.WORKS|Comedy, Romance, Slice of Life|24|8.1|A|1|12|School, Coming of Age, Iyashikei, Seinen|
tt37614297|s|Super no ura de yani sû futari|2026|Asahi Production|Comedy, Romance, Slice of Life|24|8.1|A|1|12|Seinen, Work, Iyashikei|
tt16428256|f|Suzume|2022|CoMix Wave|Adventure, Fantasy, Mystery, Supernatural|121|8.1|A|||Coming of Age, Family Life|
tt14641098|s|The Case Study of Vanitas|2022|bones|Action, Drama, Fantasy, Mystery, Supernatural|24|8.1|A|1|24|Tragedy, Historical, Shounen|
tt21423786|s|The Dangers in My Heart|2023|Shin-Ei Animation|Comedy, Romance, Slice of Life|23|8.1|A|2|25|Coming of Age, School, Shounen|
tt14115938|s|The Eminence in Shadow|2022|Nexus|Action, Comedy, Fantasy|24|8.1|A|2|32|Isekai, Parody, Satire, School|
tt6335734|f|The Night is Short, Walk on Girl|2017|Science SARU|Comedy, Romance|93|8.1|A|||Philosophy, Coming of Age|
tt33028568|s|The Summer Hikaru Died|2025|CygamesPictures|Horror, Mystery, Psychological, Supernatural, Thriller|23|8.1|A|1|12|Tragedy, Philosophy, Seinen, School, Detective|
tt2576852|f|The Tale of The Princess Kaguya|2013|Studio Ghibli|Drama, Fantasy, Romance|137|8.1|A|||Tragedy, Philosophy, Historical, Family Life|
tt12063450|s|To Your Eternity|2021|Brain's Base|Adventure, Drama, Fantasy, Psychological, Supernatural|25|8.1|A|3|62|Tragedy, Coming of Age, Philosophy, Shounen|
tt0388473|f|Tokyo Godfathers|2003|MADHOUSE|Adventure, Comedy, Drama|92|8.1|A|||Family Life, Tragedy, Klasyka|
tt1690397|s|Tomorrow's Joe|1970|Mushi Production|Action, Drama, Slice of Life, Sports|25|8.1|A|2|126|Coming of Age, Tragedy, Shounen|
tt9426210|f|Weathering With You|2019|CoMix Wave|Drama, Romance, Slice of Life, Supernatural|115|8.1|A|||Coming of Age, Family Life, Super Power, Work, Tragedy|
tt0113824|f|Whisper of the Heart|1995|Studio Ghibli|Adventure, Drama, Romance, Slice of Life|111|8.1|A|||Coming of Age, Shoujo, School, Klasyka|
tt3105422|s|Ace of Diamond|2013|Production I.G|Sports|24|8.0|A|4|202|Shounen, School|
tt1913273|s|Anohana: The Flower We Saw That Day|2011|A-1 Pictures|Drama, Romance, Slice of Life, Supernatural|22|8.0|A|1|11|Coming of Age, Tragedy|
tt35636155|s|Apocalypse Hotel|2025|CygamesPictures|Comedy, Sci-Fi, Slice of Life|23|8.0|A|1|12|Post-Apocalyptic, Work, Iyashikei|
tt0339955|s|Azumanga Daioh: The Animation|2002|J.C.STAFF|Comedy, Slice of Life|24|8.0|A|1|26|School, Coming of Age|
tt0434662|s|Beck: Mongolian Chop Squad|2004|MADHOUSE|Comedy, Drama, Music, Slice of Life|25|8.0|A|1|26|Coming of Age, School, Shounen|
tt22986710|s|Buddy Daddies|2023|P.A.WORKS|Action, Comedy, Drama, Slice of Life|24|8.0|A|1|12|Family Life, Work, School|
tt0092067|f|Castle in the Sky|1986|Studio Ghibli|Adventure, Fantasy, Sci-Fi|125|8.0|A|||Military, Klasyka|
tt2150751|s|Chihayafuru|2011|MADHOUSE|Drama, Romance, Slice of Life, Sports|22|8.0|A|3|74|Josei, Coming of Age, School|
tt33472011|s|City the Animation|2025|Kyoto Animation|Comedy, Slice of Life|27|8.0|A|1|13|Seinen, Philosophy, School|
tt2180883|s|Daily Lives of High School Boys|2012|Sunrise|Comedy, Slice of Life|24|8.0|A|1|12|School, Satire, Shounen|
tt4279012|s|Death Parade|2015|MADHOUSE|Drama, Mystery, Psychological, Supernatural, Thriller|23|8.0|A|1|12|Philosophy, Tragedy|
tt1671144|s|Erin|2009|Production I.G|Drama, Fantasy|25|8.0|A|1|50|Coming of Age, Tragedy, Philosophy|
tt3621796|s|Fate/stay night [Unlimited Blade Works]|2014|ufotable|Action, Fantasy, Supernatural|24|8.0|A|1|25|Super Power, Philosophy|
tt2309320|s|From the New World|2012|A-1 Pictures|Drama, Horror, Mystery, Psychological, Sci-Fi, Supernatural|23|8.0|A|1|25|Post-Apocalyptic, Philosophy, Coming of Age, Tragedy, Super Power|
tt0113568|f|Ghost in the Shell|1995|Production I.G|Action, Psychological, Sci-Fi|83|8.0|A|||Cyberpunk, Philosophy, Seinen, Klasyka|
tt37182080|s|Go for It, Nakamura-kun!!|2026|Drive|Comedy, Romance, Slice of Life|24|8.0|A|1|13|School, Parody|
tt0380113|s|Haibane Renmei|2002|Radix|Drama, Fantasy, Mystery, Psychological, Slice of Life|24|8.0|A|1|13|Philosophy, Tragedy, Coming of Age, Iyashikei, Family Life, Klasyka|
tt13911284|s|Hell's Paradise|2023|MAPPA|Action, Adventure, Mystery, Supernatural|24|8.0|A|2|25|Shounen, Gore, Historical, Tragedy, Super Power, Philosophy, Martial Arts|
tt8253044|s|Hinamatsuri|2018|feel.|Comedy, Sci-Fi, Slice of Life, Supernatural|24|8.0|A|1|12|Family Life, Satire, Seinen, Super Power|
tt26450257|s|Insomniacs After School|2023|LIDENFILMS|Romance, Slice of Life|24|8.0|A|1|13|Coming of Age, Iyashikei, Seinen, School|
tt10320398|s|Keep Your Hands Off Eizouken!|2020|Science SARU|Adventure, Comedy, Slice of Life|25|8.0|A|1|12|Coming of Age, Seinen|
tt2341375|s|Kids on the Slope|2012|Tezuka Productions|Drama, Music, Romance, Slice of Life|22|8.0|A|1|12|Coming of Age, Josei, School, Historical, Klasyka|
tt0079833|f|Lupin The 3rd: The Castle of Cagliostro|1979|Tokyo Movie Shinsha|Action, Adventure, Comedy, Mystery|100|8.0|A|||Seinen, Klasyka|
tt32332831|s|Makeine: Too Many Losing Heroines!|2024|A-1 Pictures|Comedy, Romance, Slice of Life|24|8.0|A|1|12|School, Coming of Age, Satire|
tt12831098|s|Moriarty the Patriot|2020|Production I.G|Drama, Mystery, Psychological, Thriller|24|8.0|A|1|24|Detective, Historical|
tt15765670|s|My Dress-Up Darling|2022|CloverWorks|Comedy, Ecchi, Romance, Slice of Life|24|8.0|A|2|24|Seinen, Iyashikei|
tt0409591|s|Naruto|2002|Studio Pierrot|Action, Adventure, Comedy, Drama, Fantasy, Supernatural|23|8.0|A|5|220|Shounen, Coming of Age, Super Power, Martial Arts, Klasyka|
tt1352421|s|Natsume's Book of Friends|2008|Brain's Base|Drama, Fantasy, Slice of Life, Supernatural|24|8.0|A|7|86|Iyashikei, Shoujo, Philosophy|
tt18311412|s|NieR:Automata Ver1.1a|2024|A-1 Pictures|Action, Drama, Fantasy, Mystery, Psychological, Sci-Fi|24|8.0|A|1|24|Philosophy, Tragedy, Post-Apocalyptic|
tt43691353|s|Overgeared|2026|J.C.STAFF|Action, Adventure, Comedy, Fantasy|24|8.0|A|1|12|Shounen|
tt0816398|s|Planetes|2003|Sunrise|Drama, Romance, Sci-Fi, Slice of Life|25|8.0|A|1|26|Space, Work, Philosophy, Seinen, Iyashikei, Tragedy|
tt0876563|f|Ponyo|2008|Studio Ghibli|Adventure, Fantasy|101|8.0|A|||Family Life, Klasyka|
tt32536168|s|Sentenced to Be a Hero|2026|Studio KAI|Action, Drama, Fantasy|25|8.0|A|1|12|Gore, Tragedy, Military|
tt0500092|s|Serial Experiments Lain|1998|Triangle Staff|Drama, Mystery, Psychological, Sci-Fi, Supernatural|23|8.0|A|1|13|Philosophy, Cyberpunk, Tragedy, Klasyka|
tt28776190|s|Shangri-La Frontier|2023|C2C|Action, Adventure, Comedy, Fantasy, Sci-Fi|26|8.0|A|2|50|Shounen|
tt21209876|s|Solo Leveling|2024|A-1 Pictures|Action, Adventure, Fantasy|24|8.0|A|2|25|Super Power, Gore, Tragedy|
tt4384306|s|Sound! Euphonium|2015|Kyoto Animation|Drama, Music, Slice of Life|24|8.0|A|3|39|Coming of Age, School|
tt2496120|s|Space Battleship Yamato 2199|2012|Xebec|Action, Drama, Sci-Fi|25|8.0|A|4|86|Space, Military, Post-Apocalyptic|
tt1158671|s|Spice and Wolf|2008|Imagin|Adventure, Fantasy, Romance, Slice of Life|24|8.0|A|2|24|Work, Historical, Klasyka|
tt9054364|s|That Time I Got Reincarnated as a Slime|2018|8-bit|Action, Adventure, Comedy, Fantasy|24|8.0|A|4|96|Isekai, Super Power, Shounen|
tt17382524|f|The Tunnel to Summer, the Exit of Goodbyes|2022|CLAP|Drama, Romance, Supernatural|83|8.0|A|||Time Manipulation, Coming of Age, Tragedy, School|
tt2013293|f|The Wind Rises|2013|Studio Ghibli|Drama, Romance|126|8.0|A|||Historical, Work, Tragedy, Klasyka|
tt0251439|s|Trigun|1998|MADHOUSE|Action, Adventure, Comedy, Drama, Sci-Fi|24|8.0|A|1|26|Philosophy, Post-Apocalyptic, Tragedy, Shounen, Space, Klasyka|
tt38797595|s|Akane-banashi|2026|ZEXCS|Drama|25|7.9|A|1|12|Shounen, Coming of Age, Work|
tt0094625|f|Akira|1988|Tokyo Movie Shinsha|Action, Adventure, Horror, Psychological, Sci-Fi, Supernatural|125|7.9|A|||Cyberpunk, Post-Apocalyptic, Super Power, Tragedy, Seinen, Gore, Military, Philosophy, Klasyka|
tt10885406|s|Ascendance of a Bookworm|2020|Ajiado|Fantasy, Slice of Life|24|7.9|A|1|60|Isekai, Work, Historical, Iyashikei|
tt8515062|s|Asobi Asobase: Workshop of Fun|2018|Lerche|Comedy, Slice of Life|24|7.9|A|1|12|School, Parody, Seinen|
tt3837246|s|Assassination Classroom|2015|Lerche|Action, Comedy, Drama, Supernatural|23|7.9|A|2|47|School, Shounen, Super Power|
tt1738419|s|Bakuman.|2010|J.C.STAFF|Comedy, Drama, Romance, Slice of Life|24|7.9|A|3|75|Work, Coming of Age|
kitsu:10043|f|Beyond the Boundary -I'LL BE HERE-: Future|2015|Kyoto Animation|Action, Drama, Fantasy, Romance, Slice of Life, Supernatural|90|7.9|A|||Super Power|
tt7441658|s|Black Clover|2017|Studio Pierrot|Action, Adventure, Comedy, Fantasy|24|7.9|A|2|182|Shounen, Super Power, Coming of Age|
tt0434665|s|Bleach|2004|Studio Pierrot|Action, Adventure, Supernatural|24|7.9|A|16|366|Shounen, Super Power, Philosophy, School, Isekai, Klasyka|
tt15222080|s|Blue Lock|2022|8-bit|Action, Drama, Sports|25|7.9|A|2|38|Shounen|
tt15975122|s|Call of the Night|2022|LIDENFILMS|Comedy, Psychological, Romance, Slice of Life, Supernatural|23|7.9|A|2|25|Coming of Age, Shounen|
tt11147852|s|Dorohedoro|2020|MAPPA|Action, Adventure, Comedy, Fantasy, Horror, Mystery|24|7.9|A|2|23|Gore, Seinen|
tt0279077|s|FLCL|2000|GAINAX|Action, Comedy, Mecha, Sci-Fi|25|7.9|A|5|24|Coming of Age, Philosophy, Parody, Klasyka|
tt0421357|s|Fullmetal Alchemist|2003|bones|Action, Adventure, Drama, Fantasy|25|7.9|A|1|51|Philosophy, Tragedy, Military, Coming of Age, Shounen|
tt2340841|s|Hyouka|2012|Kyoto Animation|Mystery, Romance, Slice of Life|26|7.9|A|1|22|Detective, School, Coming of Age|
tt37532971|s|I Made Friends with the Second Prettiest Girl in My Class|2026|CONNECT|Comedy, Romance|24|7.9|A|1|12|School, Coming of Age, Seinen|
tt2061702|f|Into the Forest of Fireflies' Light|2011|Brain's Base|Drama, Fantasy, Romance, Supernatural|45|7.9|A|||Coming of Age, Tragedy, Shoujo, Iyashikei|
tt1209386|s|Kaiba|2008|MADHOUSE|Adventure, Mystery, Psychological, Romance, Sci-Fi|24|7.9|A|1|12|Philosophy, Space, Tragedy, Cyberpunk, Post-Apocalyptic|
tt3114390|s|Kill La Kill|2013|TRIGGER|Action, Comedy, Ecchi|24|7.9|A|1|24|Parody, Super Power, Coming of Age, School, Military|
tt1745240|s|Kimi Ni Todoke: From Me to You|2009|Production I.G|Comedy, Drama, Romance, Slice of Life|23|7.9|A|2|37|Shoujo, Coming of Age, School|
tt5370118|s|Konosuba: God's Blessing on This Wonderful World!|2016|Studio DEEN|Adventure, Comedy, Ecchi, Fantasy|23|7.9|A|3|31|Isekai, Satire, Parody|
tt1029248|s|Moribito: Guardian of the Spirit|2007|Production I.G|Action, Adventure, Fantasy|25|7.9|A|1|26|Historical|
tt0928099|s|Nodame Cantabile|2007|J.C.STAFF|Comedy, Drama, Music, Romance, Slice of Life|22|7.9|A|3|45|Josei|
tt0851578|f|Paprika|2006|MADHOUSE|Fantasy, Mystery, Psychological, Sci-Fi, Thriller|90|7.9|A|||Philosophy, Detective, Cyberpunk, Klasyka|
tt2017925|s|Penguindrum|2011|Brain's Base|Drama, Mystery, Psychological, Supernatural|24|7.9|A|1|24|Philosophy, Family Life, Coming of Age, Tragedy, Parody, Satire|
tt1746043|s|Princess Jellyfish|2010|Brain's Base|Comedy, Romance, Slice of Life|22|7.9|A|1|11|Josei|
tt32766897|s|Ranma ½|2024|MAPPA|Action, Comedy, Ecchi, Romance, Slice of Life|24|7.9|A|3|36|Martial Arts, School, Shounen|
tt37113118|s|Ruri Rocks|2025|Studio Bind|Adventure, Slice of Life|24|7.9|A|1|13|Iyashikei, Seinen, Work|
tt0182629|s|Rurouni Kenshin|1996|Studio Gallop|Action, Adventure, Comedy, Drama, Romance|25|7.9|A|3|95|Martial Arts, Historical, Shounen, Klasyka|
tt13129190|s|SK8 the Infinity|2021|bones|Action, Drama, Sports|24|7.9|A|1|12||
tt17069148|s|Sakamoto Days|2025|TMS Entertainment|Action, Comedy|24|7.9|A|1|22|Shounen, Super Power, Family Life|
tt7964088|s|School Babysitters|2018|Brain's Base|Comedy, Slice of Life|24|7.9|A|1|12|Iyashikei, School, Family Life, Shoujo|
tt16969708|s|Scott Pilgrim Takes Off|2023|Science SARU|Action, Comedy, Drama, Mystery, Romance, Supernatural|26|7.9|A|1|8|Detective, Time Manipulation, Parody, Super Power|
tt2909912|s|Silver Spoon|2013|A-1 Pictures|Comedy, Slice of Life|24|7.9|A|2|22|Coming of Age, School, Philosophy|
tt4542568|s|Snow White with the Red Hair|2016|bones|Drama, Fantasy, Romance|24|7.9|A|1|24|Shoujo, Historical, Work|
tt28534254|s|Spice and Wolf: Merchant Meets the Wise Wolf|2024|Passione|Adventure, Fantasy, Romance, Slice of Life|24|7.9|A|1|25|Work, Historical|
tt1121794|f|Sword of the Stranger|2007|bones|Action, Adventure|103|7.9|A|||Historical, Gore|
tt5970298|s|The Ancient Magus' Bride: Those Awaiting a Star|2016|WIT STUDIO|Drama, Fantasy|24|7.9|A|1|3||
tt4272866|f|The Boy and the Beast|2015|Studio Chizu|Action, Adventure, Comedy, Drama, Fantasy, Supernatural|118|7.9|A|||Coming of Age, Martial Arts, Isekai, Tragedy, Family Life|
tt6859260|s|The King's Avatar|2018|Colored Pencil Animation|Action, Comedy|27|7.9|A|3|41||
tt0216651|f|Vampire Hunter D: Bloodlust|2000|MADHOUSE|Action, Adventure, Drama, Fantasy, Horror, Romance, Sci-Fi|97|7.9|A|||Post-Apocalyptic|
tt7161104|s|Welcome to the Ballroom|2017|Production I.G|Drama, Romance, Sports|25|7.9|A|1|24|Coming of Age, Shounen|
tt31889371|s|Wistoria: Wand and Sword|2024|Actas|Action, Comedy, Drama, Fantasy|24|7.9|A|2|24|School, Shounen|
tt15978212|s|Ya Boy Kongming!|2022|P.A.WORKS|Comedy, Drama, Music, Supernatural|24|7.9|A|1|12|Historical, Work|
tt3957196|s|Yona of the Dawn|2014|Studio Pierrot|Action, Adventure, Comedy, Drama, Fantasy, Romance|24|7.9|A|1|24|Shoujo, Historical, Coming of Age, Tragedy|
tt6472710|s|As the Moon, So Beautiful|2017|feel.|Drama, Romance, Slice of Life|25|7.8|A|1|12|Coming of Age, School|
tt10483250|s|Astra Lost in Space|2019|Lerche|Adventure, Mystery, Sci-Fi|28|7.8|A|1|12|Space, Coming of Age, Post-Apocalyptic, Shounen|
tt0962826|s|Black Lagoon|2006|MADHOUSE|Action, Adventure, Drama, Thriller|24|7.8|A|1|24|Seinen, Military, Klasyka|
tt8993464|s|Bloom Into You|2018|TROYCA|Drama, Romance, Slice of Life|24|7.8|A|1|13|Coming of Age, School, Philosophy|
tt32420174|s|DEAD DEAD DEMONS DEDEDEDE DESTRUCTION|2024|Production +h|Comedy, Drama, Sci-Fi, Slice of Life|24|7.8|A|1|17|Philosophy, Coming of Age, Tragedy, Post-Apocalyptic, Time Manipulation, Military, Seinen, Gore, School|
tt0088509|s|Dragon Ball|1986|Toei Animation|Action, Adventure, Comedy, Fantasy, Sci-Fi, Supernatural|25|7.8|A|1|153|Shounen, Martial Arts, Super Power, Coming of Age, Military, Klasyka|
tt1584000|s|Durarara!!|2010|Brain's Base|Action, Mystery, Supernatural|24|7.8|A|2|60|School|
tt0437719|s|Gankutsuou: The Count of Monte Cristo|2004|GONZO|Drama, Mystery, Sci-Fi, Supernatural, Thriller|24|7.8|A|1|24|Tragedy, Space, Military|
tt43650300|s|Hello, I am a Witch and my Crush Wants me to Make a Love Potion!|2026|diomedéa|Fantasy, Romance|24|7.8|A|1|12|Josei, Iyashikei|
tt0426711|s|Hikaru No Go|2001|Studio Pierrot|Comedy, Sports, Supernatural|23|7.8|A|3|75|Coming of Age, Shounen|
tt1410218|s|K-On!|2009|Kyoto Animation|Comedy, Music, Slice of Life|24|7.8|A|2|40|School, Iyashikei, Seinen, Coming of Age|
tt9886006|s|Kono Oto Tomare!: Sounds of Life|2019|Platinum Vision|Drama, Music, Romance, Slice of Life|24|7.8|A|1|26|Coming of Age, School, Shounen|
tt2348803|s|Kuroko's Basketball|2012|Production I.G|Comedy, Sports|24|7.8|A|3|75|Shounen, School|
tt1587394|s|Lovely Complex|2007|Toei Animation|Comedy, Romance, Slice of Life|24|7.8|A|1|24|Shoujo, School|
tt0090479|s|Maison Ikkoku|1986|Studio DEEN|Comedy, Drama, Romance, Slice of Life|25|7.8|A|4|96|Coming of Age, Seinen|
tt9044262|s|Mobile Suit Gundam UC|2010|Sunrise|Action, Drama, Mecha, Sci-Fi|59|7.8|A|1|7|Military, Space, Tragedy|
tt5344382|s|Mobile Suit Gundam: Iron-Blooded Orphans|2015|Sunrise|Action, Drama, Mecha, Sci-Fi|24|7.8|A|2|50|Military, Tragedy, Space, Coming of Age|
tt15433166|s|Mobile Suit Gundam: The Witch from Mercury|2022|Sunrise|Action, Drama, Mecha, Sci-Fi|24|7.8|A|1|24|Space, School|
tt0159186|s|Mobile Suit Zeta Gundam|1985|Sunrise|Drama, Mecha, Sci-Fi|24|7.8|A|1|50|Space, Military, Tragedy, Super Power, Family Life|
tt2703720|s|My Teen Romantic Comedy SNAFU|2013|Brain's Base|Comedy, Drama, Romance, Slice of Life|24|7.8|A|3|38|School, Philosophy, Satire|
tt41278620|s|Neko to Ryuu|2026|OLM|Adventure, Fantasy|24|7.8|A|1|12|Iyashikei, Family Life|
kitsu:46227|s|New PANTY & STOCKING with GARTERBELT|2025|TRIGGER|Action, Comedy, Ecchi, Supernatural|24|7.8|A|1|13|Parody, Family Life|
tt0498443|s|Paradise Kiss|2005|MADHOUSE|Comedy, Drama, Romance, Slice of Life|24|7.8|A|1|12|Coming of Age, Josei, School|
tt0104652|f|Porco Rosso|1992|Studio Ghibli|Action, Adventure, Comedy, Drama, Romance|93|7.8|A|||Historical, Philosophy, Military|
tt5857720|s|ReLIFE|2016|TMS Entertainment|Comedy, Drama, Romance, Slice of Life|24|7.8|A|1|13|School, Coming of Age, Seinen, Work, Time Manipulation, Tragedy|
tt21991254|s|Romantic Killer|2022|domerica|Comedy, Romance|26|7.8|A|1|12|Parody, School|
tt1909586|s|SKET Dance|2011|Tatsunoko Production|Comedy, Drama, Slice of Life|24|7.8|A|2|77|School, Coming of Age, Shounen, Parody, Tragedy|
tt10384610|s|Scissor Seven|2018|Sharefun Studio|Action, Comedy, Drama, Mystery, Romance|16|7.8|A|5|50|Satire, Martial Arts, Super Power|
tt14642342|s|Sonny Boy|2021|MADHOUSE|Drama, Mystery, Psychological, Sci-Fi, Supernatural|25|7.8|A|1|12|Philosophy, Coming of Age, Super Power, Isekai, School, Tragedy|
tt3413018|f|Tamako -love story-|2014|Kyoto Animation|Romance, Slice of Life|78|7.8|A|||Coming of Age, School|
tt3613454|s|Terror in Resonance|2014|MAPPA|Drama, Mystery, Psychological, Thriller|23|7.8|A|1|11|Detective, Tragedy|
tt7326322|s|The Ancient Magus' Bride|2017|WIT STUDIO|Drama, Fantasy, Romance, Slice of Life, Supernatural|25|7.8|A|2|48|Tragedy, Philosophy|
tt28329410|s|The Fable|2024|Tezuka Productions|Action, Comedy, Drama, Romance, Thriller|23|7.8|A|1|25|Seinen, Work, Martial Arts|
tt0808506|f|The Girl Who Leapt Through Time|2006|MADHOUSE|Drama, Romance, Sci-Fi|97|7.8|A|||Time Manipulation, Coming of Age, School, Tragedy, Klasyka|
tt31970593|f|Witch on the Holy Night|2026|ufotable|Action, Drama, Fantasy|129|7.8|A|||Time Manipulation, School, Philosophy|
tt8254880|s|Wotakoi: Love Is Hard for Otaku|2018|A-1 Pictures|Comedy, Romance, Slice of Life|23|7.8|A|1|11|Josei, Work|
tt1118804|s|Clannad|2007|Kyoto Animation|Comedy, Drama, Romance, Slice of Life, Supernatural|24|7.7|A|2|47|Coming of Age, School, Family Life, Tragedy, Klasyka|
tt2359704|s|JoJo's Bizarre Adventure|2012|david production|Action, Adventure, Supernatural|24|7.7|A|6|202|Super Power, Shounen, Tragedy, Gore, Historical, Klasyka|
tt0159172|s|Mobile Suit Gundam|1979|Sunrise|Drama, Mecha, Sci-Fi|25|7.7|A|1|43|Military, Space, Coming of Age, Tragedy, Super Power, Klasyka|
tt0103369|s|Sailor Moon|1992|Toei Animation|Action, Adventure, Fantasy, Mahou Shoujo, Romance|24|7.7|A|5|200|Shoujo, Super Power, Coming of Age, Tragedy, School, Klasyka|
tt0091211|s|Fist of the North Star|1984|Toei Animation|Action, Drama, Sci-Fi|25|7.6|A|6|152|Martial Arts, Post-Apocalyptic, Tragedy, Super Power, Shounen, Gore, Klasyka|
tt0433722|s|Paranoia Agent|2004|MADHOUSE|Drama, Mystery, Psychological, Supernatural, Thriller|24|7.6|A|1|13|Philosophy, Detective, Satire, Klasyka|
tt0085218|f|Barefoot Gen|1983|MADHOUSE|Drama|83|7.4|A|||Tragedy, Historical, Gore, Military, Klasyka|
tt1920940|f|Night on the Galactic Railroad|1985|Group TAC|Drama, Fantasy, Mystery|108|7.3|A|||Philosophy, Space, Tragedy, Klasyka|
tt0107692|f|Ninja Scroll|1993|Animate Film|Action, Adventure, Fantasy, Horror, Romance|94|7.3|A|||Historical, Gore, Klasyka|
tt0102587|f|Only Yesterday|1991|Studio Ghibli|Drama, Romance, Slice of Life|118|7.3|A|||Iyashikei, Coming of Age, Josei, Philosophy, Family Life, Historical, School, Klasyka|
tt0138919|s|The Vision of Escaflowne|1996|Sunrise|Adventure, Fantasy, Mecha, Romance|24|7.3|A|1|26|Isekai, Klasyka|
tt0983213|f|5 Centimeters per Second|2007|CoMix Wave|Drama, Romance, Slice of Life|22|7.1|A|||Coming of Age, Tragedy, Klasyka|
tt0056739|s|Astro Boy|1963|Mushi Production|Action, Adventure, Drama, Mecha, Sci-Fi|26|6.6|A|1|7|Shounen, Klasyka|
"""

_4CHAN_FILMY = """\
tt0019422|f|Steamboat Willie|1928|Ub Iwerks, Walt Disney|Animation, Short, Comedy|8|7.4|U||||
tt0032910|f|Pinocchio|1940|Norman Ferguson, T. Hee, Wilfred Jackson|Animation, Adventure, Comedy|88|7.4|U||||
tt0058275|f|Lemonade Joe|1964|Oldrich Lipský|Adventure, Comedy, Musical|99|7.4|E||||
tt0061852|f|The Jungle Book|1967|Wolfgang Reitherman|Animation, Adventure, Comedy|78|7.6|U||||
tt0061029|f|Happy End|1967|Oldrich Lipský|Comedy, Crime|71|7.9|E||||
tt0062765|f|Bullitt|1968|Peter Yates|Action, Crime, Thriller|113|7.4|U||||
tt0200301|f|Yokai Monsters: 100 Monsters|1968|Kimiyoshi Yasuda|Horror|80|6.5|A||||
tt0063751|f|The Howl|1970|Tinto Brass|Comedy|93|5.0|E||||
tt0066999|f|Dirty Harry|1971|Don Siegel, Clint Eastwood|Action, Crime, Thriller|102|7.7|U||||
tt0070379|f|Mean Streets|1973|Martin Scorsese|Crime, Drama, Thriller|112|7.1|U||||
tt0072962|f|F for Fake|1973|Orson Welles, Gary Graver, Oja Kodar|Documentary|89|7.7|E||||
tt0070235|f|I Will Walk Like a Crazy Horse|1973|Fernando Arrabal|Drama|100|6.7|E||||
tt0071615|f|The Holy Mountain|1973|Alejandro Jodorowsky|Adventure, Drama, Fantasy|115|7.7|-||||
tt0069369|f|Themroc|1973|Claude Faraldo|Comedy|104|6.9|E||||
tt0181947|f|Three Giant Men|1973|T. Fikret Uçak|Action, Crime, Sci-Fi|81|4.0|A||||
tt0072979|f|Female Trouble|1974|John Waters|Comedy, Crime|98|7.1|U||||
tt0073298|f|Lisztomania|1975|Ken Russell|Biography, Comedy, Music|103|6.1|E||||
tt0076162|f|House|1977|Nobuhiko Obayashi|Comedy, Horror|88|7.2|A||||
tt0081631|f|The Battle Wizard|1977|Hsueh-Li Pao|Action, Fantasy|77|6.2|A||||
tt0079501|f|Mad Max|1979|George Miller|Action, Adventure, Sci-Fi|91|6.8|-||||
tt0229520|f|Grass Labyrinth|1979|Shūji Terayama|Drama, Fantasy|42|7.3|A||||
tt0080752|f|Forbidden Zone|1980|Richard Elfman|Comedy, Fantasy, Musical|74|6.5|U||||
tt0082340|f|Escape from New York|1981|John Carpenter|Action, Adventure, Sci-Fi|99|7.1|U||||
tt0200642|f|For Y'ur Height Only|1981|Eddie Nicart|Action, Adventure, Comedy|88|5.6|A||||
tt0125434|f|School in the Crosshairs|1981|Nobuhiko Obayashi|Fantasy, Sci-Fi, Comedy|90|6.4|A||||
tt0083944|f|First Blood|1982|Ted Kotcheff|Action, Adventure, Thriller|93|7.7|U||||
tt0085852|f|Liquid Sky|1982|Slava Tsukerman|Sci-Fi, Thriller|113|6.0|U||||
tt0085951|f|The Boxer's Omen|1983|Chih-Hung Kuei|Horror|105|7.0|A||||
tt0338049|f|Futuropolis|1984|Steve Segal, Phil Trumbo|Animation, Sci-Fi|40|7.4|U||||
tt0085628|f|Taoism Drunkard|1984|Cheung-Yan Yuen|Action, Comedy, Horror|95|6.2|A||||
tt0089789|f|The Peanut Butter Solution|1985|Michael Rubbo|Adventure, Comedy, Family|93|5.9|-||||
tt0093700|f|Pandemonium|1987|Haydn Keenan|Mystery, Comedy, Fantasy, Sci-Fi|88|4.3|-||||
tt0096251|f|Tetsuo: The Iron Man|1989|Shin'ya Tsukamoto|Horror, Sci-Fi|67|6.9|A||||
tt0097839|f|Marquis|1989|Henri Xhonneux|Animation, Comedy|83|6.8|E||||
tt0222798|f|Battle Heater|1989|Jôji Iida|Comedy, Horror|93|6.4|A||||
tt0122088|f|Ginseng King|1989|Wang Chu-Chin|Action, Fantasy, Horror|86|6.1|A||||
tt0097228|f|Dr. Caligari|1989|Stephen Sayadian|Comedy, Horror, Sci-Fi|78|6.1|U||||
tt0102511|f|Naked Lunch|1991|David Cronenberg|Drama, Mystery|115|6.9|-||||
tt0104815|f|El Mariachi|1992|Robert Rodriguez|Action, Crime, Thriller|81|6.8|-||||
tt0106977|f|The Fugitive|1993|Andrew Davis|Action, Crime, Drama|131|7.8|U||||
tt0112851|f|Desperado|1995|Robert Rodriguez|Action, Crime, Drama|104|7.1|U||||
tt0119094|f|Face/Off|1997|John Woo|Action, Crime, Sci-Fi|139|7.3|U||||
tt0119346|f|I Married a Strange Person!|1997|Bill Plympton|Animation, Comedy, Drama|72|6.9|U||||
tt0125381|f|Love God|1997|Frank Grow|Horror, Comedy|82|5.3|U||||
tt0120623|f|A Bug's Life|1998|John Lasseter, Andrew Stanton|Animation, Adventure, Comedy|95|7.2|U||||
tt0120762|f|Mulan|1998|Tony Bancroft, Barry Cook|Animation, Adventure, Comedy|88|7.7|U||||
tt0120863|f|The Thin Red Line|1998|Terrence Malick|Drama, History, War|171|7.6|U||||
tt0179196|f|Goodbye, 20th Century|1998|Darko Mitrevski, Aleksandar Popovski|Adventure, Comedy, Fantasy, Sci-Fi, Horror|85|6.5|E||||
tt0144084|f|American Psycho|2000|Mary Harron|Crime, Drama, Horror|102|7.6|U||||
tt0266308|f|Battle Royale|2000|Kinji Fukasaku|Action, Drama, Thriller|114|7.5|A||||
tt0120917|f|The Emperor's New Groove|2000|Mark Dindal|Animation, Adventure, Comedy|78|7.4|U||||
tt0286098|f|Zu Warriors|2001|Hark Tsui|Action, Fantasy|104|5.2|A||||
tt0167261|f|The Lord of the Rings: The Two Towers|2002|Peter Jackson|Adventure, Drama, Fantasy|179|8.8|-||||
tt0145487|f|Spider-Man|2002|Sam Raimi|Action, Adventure, Sci-Fi|121|7.4|U||||
tt0285823|f|Once Upon a Time in Mexico|2003|Robert Rodriguez|Action, Crime, Thriller|102|6.3|U||||
tt0266543|f|Finding Nemo|2003|Andrew Stanton, Lee Unkrich|Animation, Adventure, Comedy|100|8.2|U||||
tt0378194|f|Kill Bill: Vol. 2|2004|Quentin Tarantino|Action, Crime, Thriller|136|8.0|U||||
tt0375912|f|Layer Cake|2004|Matthew Vaughn|Crime, Drama, Thriller|105|7.2|E||||
tt0316654|f|Spider-Man 2|2004|Sam Raimi|Action, Adventure, Sci-Fi|127|7.5|U||||
tt0381681|f|Before Sunset|2004|Richard Linklater|Drama, Romance|80|8.1|U||||
tt0430651|f|Survive Style 5+|2004|Gen Sekiguchi|Comedy, Fantasy, Horror|120|7.4|A||||
tt0428662|f|The Calamari Wrestler|2004|Minoru Kawasaki|Comedy|91|6.0|A||||
tt0420116|f|A Journey Into Bliss|2004|Wenzel Storch|Comedy, Fantasy|73|6.2|E||||
tt0401792|f|Sin City|2005|Frank Miller, Robert Rodriguez|Crime, Thriller|124|8.0|U||||
tt0451094|f|Sympathy for Lady Vengeance|2005|Park Chan-wook|Crime, Drama, Thriller|115|7.5|A||||
tt0451829|f|Funky Forest: The First Contact|2005|Katsuhito Ishii, Hajime Ishimine, Shunichiro Miki|Comedy, Fantasy|150|6.6|A||||
tt0477018|f|Jerkbeast|2005|Calvin Lee Reeder, Brady Hall|Comedy|83|6.6|U||||
tt1077258|f|Planet Terror|2007|Robert Rodriguez|Action, Comedy, Horror|105|7.0|U||||
tt0382932|f|Ratatouille|2007|Brad Bird, Jan Pinkava|Animation, Adventure, Comedy|111|8.1|U||||
tt0780536|f|In Bruges|2008|Martin McDonagh|Comedy, Crime, Drama|108|7.9|E||||
tt0383028|f|Synecdoche, New York|2008|Charlie Kaufman|Drama|124|7.5|U||||
tt1136608|f|District 9|2009|Neill Blomkamp|Action, Sci-Fi, Thriller|112|7.9|-||||
tt0327597|f|Coraline|2009|Henry Selick|Animation, Drama, Family|100|7.8|U||||
tt1285016|f|The Social Network|2010|David Fincher|Biography, Drama|121|7.8|U||||
tt0780504|f|Drive|2011|Nicolas Winding Refn|Action, Drama|100|7.8|U||||
tt1345836|f|The Dark Knight Rises|2012|Christopher Nolan|Crime, Thriller|165|8.4|U||||
tt1560747|f|The Master|2012|Paul Thomas Anderson|Drama|137|7.1|U||||
tt2872718|f|Nightcrawler|2014|Dan Gilroy|Crime, Drama, Thriller|118|7.8|U||||
tt2278388|f|The Grand Budapest Hotel|2014|Wes Anderson|Comedy, Drama|100|8.1|U||||
"""

_4CHAN_ANIME = """\
tt0140644|s|Space Battleship Yamato|1974|Office Academy|Action, Adventure, Drama, Sci-Fi|25|7.2|A|3|77|Space, Military, Post-Apocalyptic|
kitsu:890|s|Captain Harlock Space Pirate|1978|Toei Animation|Action, Adventure, Drama, Sci-Fi|25|7.3|A|1|42|Space, Seinen|
tt0185066|s|Galaxy Express: 999|1978|Toei Animation|Adventure, Drama, Mecha, Sci-Fi|25|7.5|A|1|113|Space, Coming of Age, Philosophy, Tragedy|
tt0142183|s|Super Dimension Fortress Macross|1982|Tatsunoko Production|Action, Drama, Mecha, Music, Romance, Sci-Fi|26|7.5|A|1|36|Military, Space, Philosophy, Tragedy|
tt0235138|s|Space Cobra|1982|Tokyo Movie Shinsha|Action, Adventure, Sci-Fi|24|7.4|A|1|31|Space, Shounen|
tt0085092|s|Armored Trooper VOTOMS|1983|Sunrise|Action, Drama, Mecha, Mystery, Romance, Sci-Fi|25|7.6|A|1|52|Military, Space, Post-Apocalyptic, Philosophy|
tt0294497|s|Dallos|1983|Studio Pierrot|Action, Drama, Mecha, Sci-Fi|30|5.9|A|1|4|Space|
tt0156403|s|Super Dimension Century Orguss|1983|Tokyo Movie Shinsha|Adventure, Mecha, Sci-Fi|25|6.2|A|1|35|Time Manipulation, Isekai|
tt0087660|f|Macross: Do You Remember Love?|1984|Tatsunoko Production|Action, Mecha, Music, Romance, Sci-Fi|115|7.7|A|||Space, Military|
tt0149893|f|BIRTH|1984|Kaname Production|Action, Adventure, Comedy, Fantasy, Mecha, Psychological, Sci-Fi|79|5.9|A|||Space, Shounen|
tt0294208|s|Touch|1985|Group TAC|Drama, Romance, Slice of Life, Sports|25|7.8|A|1|101|School, Coming of Age, Tragedy, Shounen|
tt0208502|f|Angel's Egg|1985|Studio DEEN|Drama, Fantasy, Psychological|71|7.6|A|||Philosophy, Tragedy, Post-Apocalyptic|
tt0158615|s|Fight!! Iczer-One|1985|AIC|Action, Ecchi, Horror, Mecha, Sci-Fi|30|5.9|A|2|9|Gore, Space, Tragedy, Military|
tt0158628|f|Gall Force 1: Eternal Story|1986|AIC|Action, Adventure, Mecha, Sci-Fi|86|6.0|A|||Military, Space|
tt0093207|f|Royal Space Force: The Wings of Honnêamise|1987|GAINAX|Action, Drama, Sci-Fi|121|7.2|A|||Space, Military|
tt0093896|f|Lupin the 3rd: The Fuma Conspiracy|1987|Tokyo Movie Shinsha|Adventure, Comedy|73|7.2|A||||
tt1262969|s|Twilight Q|1987|Ajiado|Mystery, Psychological, Romance, Sci-Fi|30|6.1|A|1|2|Detective, Time Manipulation|
tt0185481|f|Manie Manie: Neo Tokyo|1987|MADHOUSE|Adventure, Fantasy, Horror, Sci-Fi, Supernatural|16|6.8|A|||Cyberpunk, Work|
tt0093871|f|Robot Carnival|1987|APPP|Action, Adventure, Comedy, Drama, Fantasy, Mecha, Sci-Fi|10|7.0|A|||Post-Apocalyptic|
tt2722696|f|X Densha de Ikou|1987|MADHOUSE|Comedy, Mystery, Psychological, Sci-Fi, Supernatural|50|5.8|A|||Satire|
tt0098492|s|Gunbuster|1988|GAINAX|Action, Comedy, Mecha, Sci-Fi|30|7.4|A|2|12|Space, Coming of Age, Super Power, Tragedy|
tt0160423|s|Patlabor: Early Days|1988|Studio DEEN|Comedy, Mecha, Sci-Fi|30|7.2|A|1|7|Work|
tt0100339|f|Patlabor: The Movie|1989|Production I.G|Drama, Mecha, Sci-Fi|99|7.6|A|||Cyberpunk, Detective, Philosophy|
tt2404235|f|Maroko|1990||Comedy, Sci-Fi|90|6.4|A||||
tt0102812|f|Roujin Z|1991|APPP|Action, Comedy, Drama, Mecha, Sci-Fi|79|6.8|A|||Cyberpunk, Satire, Military|
tt0159567|s|Mobile Suit Gundam 0083: Stardust Memory|1991|Sunrise|Adventure, Drama, Mecha, Sci-Fi|30|6.7|A|1|13|Space, Military|
tt1740055|f|Who's Left Behind?|1991|Mushi Production|Drama, Slice of Life|90|6.9|A|||Historical, Family Life, Coming of Age|
tt0106076|s|The Irresponsible Captain Tylor|1993|Tatsunoko Production|Adventure, Comedy, Sci-Fi|24|7.6|A|1|26|Military, Space, Parody, Satire|
tt0108432|f|Ocean Waves|1993|Studio Ghibli|Drama, Romance, Slice of Life|72|6.3|A|||School, Coming of Age|
tt0159145|s|Golden Boy|1995|APPP|Adventure, Comedy, Ecchi|29|7.8|A|1|6|Work, Satire, Seinen|
tt0112166|s|The Slayers|1995|E&G Films|Adventure, Comedy, Fantasy|23|7.4|A|5|104|Parody|
tt0113799|f|Memories|1995|Studio 4°C|Adventure, Comedy, Drama, Horror, Mystery, Psychological, Sci-Fi|37|7.6|A|||Seinen, Cyberpunk, Space, Military, Tragedy, Work|
tt0159569|s|Mobile Suit Gundam: The 08th MS Team|1996|Sunrise|Adventure, Drama, Mecha, Romance, Sci-Fi|24|7.7|A|1|12|Military|
tt0115263|s|Martian Successor Nadesico|1996|Xebec|Action, Comedy, Mecha, Romance, Sci-Fi|23|7.3|A|1|26|Space, Parody, Time Manipulation|
tt0380887|f|Eternal Family|1997|Studio 4°C|Comedy, Psychological|28|5.6|A|||Family Life|
tt0266171|s|Outlaw Star|1998|Sunrise|Action, Adventure, Comedy, Sci-Fi|25|7.5|A|1|26|Space, Seinen|
tt0202430|s|His and Her Circumstances|1998|GAINAX|Comedy, Drama, Romance, Slice of Life|24|7.6|A|1|26|Coming of Age, Shoujo, School, Philosophy, Tragedy|
tt1160947|s|Yokohama Kaidashi Kikou|1998|Ajiado|Sci-Fi, Slice of Life|29|7.5|A|2|4|Iyashikei, Post-Apocalyptic, Philosophy|
tt2402540|f|Glassy Ocean|1998|Ai ga areba Daijobu|Drama, Fantasy|22|6.3|A|||Time Manipulation, Iyashikei|
tt0272402|s|Infinite Ryvius|1999|Sunrise|Drama, Mecha, Psychological, Sci-Fi|23|7.2|A|1|26|Space|
tt0240493|s|Excel Saga|1999|J.C.STAFF|Comedy, Sci-Fi|24|7.1|A|1|26|Parody|
tt0206013|f|My Neighbors the Yamadas|1999|Studio Ghibli|Comedy, Slice of Life|104|6.9|A|||Family Life|
tt0280240|s|The Big O|1999|Sunrise|Action, Mecha, Mystery, Psychological, Sci-Fi|24|7.4|A|2|26|Philosophy, Tragedy, Cyberpunk|
tt0286390|s|Crest of the Stars|1999|Sunrise|Action, Romance, Sci-Fi|25|7.3|A|3|36||
tt0279570|s|Love Hina|2000|Xebec|Comedy, Ecchi, Romance, Slice of Life|23|6.6|A|1|25|Shounen|
tt0324700|s|Boogiepop Never Laughs: Boogiepop Phantom|2000|MADHOUSE|Drama, Horror, Mystery, Psychological, Supernatural|24|7.1|A|1|12|Philosophy|
tt0193253|f|Jin-Roh: The Wolf Brigade|2000|Production I.G|Action, Drama, Psychological, Romance, Thriller|102|7.7|A|||Philosophy, Tragedy, Military, Seinen, Gore|
tt0275230|f|Blood: The Last Vampire|2000|Production I.G|Horror, Supernatural|48|6.6|A|||Gore, Historical, School|
tt0299357|s|NieA_7|2000|Triangle Staff|Comedy, Sci-Fi, Slice of Life|23|6.6|A|1|13|Family Life, Work|
tt0833572|s|Galaxy Angel|2001|MADHOUSE|Comedy, Sci-Fi|13|6.9|A|4|74|Military, Parody, Space|
tt0466352|s|The Prince of Tennis|2001|Production I.G|Action, Comedy, Sports|22|7.5|A|7|178|Shounen|
tt0293416|f|Metropolis|2001|MADHOUSE|Adventure, Drama, Romance, Sci-Fi|109|7.4|A|||Detective, Cyberpunk|
tt0306474|f|Princess Arete|2001|Studio 4°C|Adventure, Fantasy|105|6.7|A|||Philosophy, Coming of Age|
tt0385586|f|Cat Soup|2001|J.C.STAFF|Comedy, Horror, Psychological|32|7.1|A|||Philosophy, Seinen|
tt0372650|s|Cyborg 009: The Cyborg Soldier|2001|Vistec Entertainment|Action, Adventure, Mecha, Sci-Fi|25|7.0|A|1|51|Super Power, Shounen, Time Manipulation|
kitsu:1447|s|SALARYMAN KINTARO|2001|JCF|Action, Comedy, Drama|25|6.9|A|1|20|Work, Seinen|
tt0374454|s|The SoulTaker|2001|Tatsunoko Production|Action, Horror, Sci-Fi, Supernatural|25|6.0|A|1|13||
tt0398412|s|Magical Shopping Arcade Abenobashi|2002|GAINAX|Comedy, Ecchi, Fantasy|24|6.9|A|1|13|Parody, Isekai, Coming of Age, Tragedy, Philosophy|
tt0328739|s|Full Metal Panic!|2002|GONZO|Action, Comedy, Mecha, Sci-Fi|24|7.2|A|4|61|Military, School, Super Power|
tt0327386|s|The Twelve Kingdoms|2002|Studio Pierrot|Action, Adventure, Fantasy, Supernatural|25|7.7|A|4|45|Isekai, Coming of Age, Tragedy, Military|
tt0364863|s|RahXephon|2002|bones|Drama, Mecha, Music, Mystery, Psychological, Romance, Sci-Fi|23|7.1|A|1|26|Coming of Age, Philosophy, Post-Apocalyptic, Time Manipulation, Military|
tt0374407|s|Mobile Suit Gundam SEED|2002|Sunrise|Action, Drama, Mecha, Sci-Fi|24|7.3|A|2|100|Military, Tragedy, Space, Gore|
tt0378730|s|Yukikaze|2002|GONZO|Action, Drama, Psychological, Sci-Fi|37|6.9|A|1|5|Military|
tt0347618|f|The Cat Returns|2002|Studio Ghibli|Adventure, Comedy, Drama, Fantasy|75|7.5|A|||Isekai, Shoujo|
tt0426265|s|Trava: Fist Planet|2002|MADHOUSE|Action, Comedy, Mecha, Sci-Fi|13|6.1|A|1|4|Space|
kitsu:990|s|Digital Juice|2002|Studio 4°C|Comedy, Fantasy, Psychological, Romance, Sci-Fi|3|4.9|A|1|6||
tt5776342|s|Hanada Shounen-shi|2002|MADHOUSE|Comedy, Drama, Slice of Life, Supernatural|25|7.5|A|1|25|Seinen, Coming of Age, Family Life|
tt1415212|f|Sweat Punch|2002|Studio 4°C|Action, Fantasy, Horror, Mecha, Music, Sci-Fi|11|6.3|A|||Historical|
tt0425710|s|R.O.D the TV|2003|J.C.STAFF|Action, Drama, Mystery, Sci-Fi|25|7.5|A|1|26|Super Power, Seinen|
tt0411002|s|Rumbling Hearts|2003|Studio Fantasia|Drama, Romance, Slice of Life|23|6.6|A|1|14|Tragedy, Work|
tt0387775|s|Cromartie High School|2003|Production I.G|Comedy|12|7.5|A|1|26|School, Parody, Shounen|
tt0367439|s|Wolf's Rain|2003|bones|Action, Adventure, Drama, Fantasy, Mystery, Sci-Fi|23|7.4|A|1|30|Tragedy, Post-Apocalyptic|
tt0476042|s|Gunslinger Girl|2003|MADHOUSE|Action, Drama, Psychological, Sci-Fi|24|7.1|A|2|26|Tragedy, Seinen, Gore|
tt0434723|s|Stellvia|2003||Action, Mecha, Romance, Sci-Fi|23|7.0|A|1|26|Space, School|
tt0444953|s|Kaleido Star|2003|GONZO|Comedy, Drama, Sports, Supernatural|23|7.6|A|2|51|Coming of Age, Work|
tt0409630|s|Texhnolyze|2003|MADHOUSE|Action, Drama, Psychological, Sci-Fi|23|7.7|A|1|22|Cyberpunk, Philosophy, Tragedy, Post-Apocalyptic, Gore|
tt0409612|s|Scrapped Princess|2003|bones|Adventure, Comedy, Drama, Fantasy, Mecha, Sci-Fi|23|7.1|A|1|24|Philosophy, Super Power|
tt0382868|f|Nasu: Summer in Andalusia|2003|MADHOUSE|Sports|47|6.7|A||||
tt3370400|s|The Diary of Tortov Roddle|2003|Robot|Adventure, Fantasy|3|6.6|A|1|6|Iyashikei|
tt2091114|s|Rumiko Takahashi Anthology|2003|TMS Entertainment|Comedy, Drama, Romance, Slice of Life, Supernatural|25|6.9|A|1|13||
tt1290729|s|Requiem from the Darkness|2003|TMS Entertainment|Horror, Mystery, Psychological, Supernatural|24|6.7|A|1|13|Gore, Historical|
tt0473578|s|Genshiken|2004|Palm Studio|Comedy, Slice of Life|25|7.4|A|3|37|Parody, Seinen|
tt0808082|s|Magical Girl Lyrical Nanoha|2004|Seven Arcs|Action, Comedy, Drama, Fantasy, Mahou Shoujo|25|7.8|A|5|76|Super Power, Space, Military, Tragedy|
tt0439533|f|Dead Leaves|2004|Production I.G|Action, Adventure, Comedy, Psychological, Sci-Fi|50|6.9|A|||Gore, Space|
tt0407414|s|Tweeny Witches|2004|Studio 4°C|Adventure, Comedy, Fantasy|9|6.7|A|1|40|Isekai|
tt0774065|s|Fantastic Children|2004|Nippon Animation|Adventure, Drama, Fantasy, Mystery, Romance, Sci-Fi|24|7.2|A|1|26|Tragedy, Historical, Philosophy, Space, Detective|
tt0878036|s|School Rumble|2004|Studio Comet|Comedy, Romance, Slice of Life|23|7.6|A|2|52|School, Parody|
tt0861287|s|Rozen Maiden|2004|Nomad|Action, Comedy, Drama, Supernatural|24|7.1|A|2|24|Seinen, Family Life|
tt1693435|s|MAJOR|2004|Studio Hibari|Comedy, Drama, Sports|25|8.0|A|6|154|Coming of Age, Tragedy, Shounen|
tt0452039|f|Mind Game|2004|Studio 4°C|Adventure, Comedy, Psychological, Romance|104|7.6|A|||Philosophy, Seinen|
tt0348121|f|Steamboy|2004|Sunrise|Action, Adventure, Drama, Sci-Fi|126|7.0|A|||Military, Historical, Coming of Age|
tt1863338|f|NITABOH: Tsugaru Shamisen Shiso Gaibun|2004|WAO World|Drama, Music|99|6.6|A|||Historical|
tt1256124|s|Area 88|2004|Studio Pierrot|Action, Adventure, Drama, Romance|25|7.3|A|1|12|Tragedy, Military, Seinen|
tt2185700|f|Hijikata Toshizo: Shiro no Kiseki|2004|Studio 4°C|Action, Drama|30|5.5|A||||
tt1324042|s|Phoenix|2004||Adventure, Drama, Sci-Fi, Supernatural|25|6.6|A|1|13|Historical, Philosophy|
tt0961173|s|Kamichu!|2005|Brain's Base|Comedy, Slice of Life, Supernatural|26|7.1|A|1|12|Iyashikei, School|
tt0765491|s|Eureka Seven|2005|bones|Action, Adventure, Drama, Mecha, Romance, Sci-Fi|24|7.8|A|2|74|Coming of Age, Philosophy, Tragedy, Military|
tt0977907|s|Aria|2005|Hal Film Maker|Fantasy, Sci-Fi, Slice of Life|24|7.6|A|3|52|Iyashikei, Work, Philosophy|
tt1094084|s|Pani Poni Dash!|2005|Shaft|Comedy|24|7.0|A|1|26|School, Parody, Shounen|
tt0872308|s|Noein: To Your Other Self|2005|Satelight|Adventure, Drama, Psychological, Sci-Fi, Slice of Life|25|7.1|A|1|24|Time Manipulation, Tragedy, Coming of Age, Post-Apocalyptic, Super Power|
tt0810056|s|Strawberry Marshmallow|2005|Daume|Comedy, Slice of Life|24|7.5|A|1|12|Iyashikei, School|
tt0940874|s|Air|2005|Kyoto Animation|Drama, Romance, Slice of Life, Supernatural|24|6.9|A|1|13|Tragedy, Historical, Family Life|
tt0478838|s|Honey and Clover|2005|J.C.STAFF|Comedy, Drama, Romance, Slice of Life|23|7.6|A|2|36|Coming of Age, Josei|
tt0962740|s|Hell Girl|2005|Studio DEEN|Drama, Horror, Mystery, Psychological, Supernatural|25|7.2|A|4|90|Tragedy, Detective, School, Gore|
tt0498448|s|Starship Operators|2005|J.C.STAFF|Drama, Sci-Fi|24|6.4|A|1|13|Space, Military|
tt0910592|s|Akagi|2005|MADHOUSE|Psychological, Sports, Thriller|23|7.7|A|1|26|Seinen, Historical|
tt0996695|s|Eyeshield 21|2005|Studio Gallop|Action, Comedy, Sports|23|7.6|A|1|145|School, Shounen, Coming of Age, Tragedy|
tt0856348|s|Basilisk|2005|GONZO|Action, Adventure, Drama, Romance|25|7.1|A|1|24|Seinen, Martial Arts, Super Power, Historical, Tragedy|
tt1506448|f|Pale Cocoon|2005|Studio Rikka|Drama, Sci-Fi|23|6.8|A|||Post-Apocalyptic, Tragedy, Space|
tt0904056|f|Open Your Mind|2005||Fantasy|35|5.2|A||||
tt6087358|f|Hotori ~Simply Wishing For Hope~|2005|Sunrise|Drama, Sci-Fi|40|6.5|A|||Tragedy|
tt0816407|s|The Melancholy of Haruhi Suzumiya|2006|Kyoto Animation|Comedy, Mystery, Sci-Fi, Slice of Life, Supernatural|23|7.6|A|2|28|School, Time Manipulation, Philosophy, Parody|
tt0928094|s|Kemonozume|2006|MADHOUSE|Action, Horror, Romance, Supernatural|24|7.1|A|1|13|Tragedy, Gore|
tt0831888|f|Tekkonkinkreet|2006|Studio 4°C|Action, Psychological, Supernatural|111|7.7|A|||Coming of Age, Seinen, Philosophy|
tt0985285|s|Ghost Hunt|2006|J.C.STAFF|Comedy, Horror, Mystery, Supernatural|25|7.3|A|1|25|Detective, Tragedy, Super Power|
tt0972751|s|Zegapain|2006|Sunrise|Action, Mecha, Romance, Sci-Fi|23|7.0|A|1|26|Isekai, Post-Apocalyptic, Time Manipulation, Philosophy|
tt0791205|s|Ergo Proxy|2006|Manglobe|Adventure, Mystery, Psychological, Sci-Fi|25|7.6|A|1|23|Post-Apocalyptic, Philosophy, Cyberpunk, Detective, Tragedy|
tt1687093|s|The Story of Saiunkoku|2006|MADHOUSE|Adventure, Comedy, Drama, Fantasy, Romance|25|7.4|A|2|78|Historical, Philosophy, Work, Coming of Age, Family Life|
tt0875778|s|Bartender|2006|Palm Studio|Drama, Slice of Life|23|7.0|A|1|11|Work, Seinen, Philosophy|
tt0928093|s|Kanon|2006|Kyoto Animation|Drama, Romance, Slice of Life, Supernatural|24|7.6|A|1|24|School, Tragedy, Coming of Age, Family Life, Super Power|
tt0774809|s|Fate/stay night|2006|Studio DEEN|Action, Fantasy, Romance, Supernatural|24|6.9|A|1|24|Super Power|
tt0845738|s|When They Cry|2006|Studio DEEN|Horror, Mystery, Psychological, Supernatural, Thriller|24|7.6|A|3|55|Time Manipulation, Tragedy, Gore|
tt0488477|s|XXXHOLiC|2006|Production I.G|Comedy, Drama, Horror, Mystery, Psychological, Supernatural|24|7.7|A|2|37|Philosophy, Seinen, Work|
tt0928385|s|Freedom|2006|Sunrise|Action, Adventure, Sci-Fi|27|7.0|A|1|7|Space, Post-Apocalyptic|
tt0493247|f|Origin: Spirits of the Past|2006|GONZO|Adventure, Drama, Fantasy, Romance, Sci-Fi|94|6.5|A|||Post-Apocalyptic, Philosophy|
tt0991062|s|Simoun|2006|Studio DEEN|Drama, Fantasy, Romance|23|7.0|A|1|26|Coming of Age, Military, Philosophy, Isekai, Time Manipulation, Tragedy, Super Power|
kitsu:1798|s|Amazing Nuts!|2006|Studio 4°C|Action, Adventure, Drama, Fantasy, Music, Romance, Sci-Fi|10|5.6|A|1|4||
tt8023846|s|Demon Prince Enma|2006|Brain's Base|Ecchi, Fantasy, Horror, Mystery, Supernatural, Thriller|40|6.5|A|1|4|Gore, Seinen, Detective|
tt1033796|s|Den-noh Coil|2007|MADHOUSE|Adventure, Comedy, Drama, Mystery, Sci-Fi|25|7.7|A|1|26|Tragedy, Coming of Age, Philosophy|
tt1739796|s|My Bride Is a Mermaid|2007|GONZO|Comedy, Romance|24|7.3|A|1|26|Parody, School|
kitsu:2357|f|the Garden of sinners Chapter 1: Thanatos. (Overlooking View)|2007|ufotable|Action, Mystery, Supernatural, Thriller|50|7.3|A|||Philosophy, Super Power, Gore, Tragedy|
tt2171086|s|Ani*Kuri15|2007|Studio 4°C|Adventure, Comedy, Drama, Fantasy|1|6.2|A|3|15|Work, Historical|
tt0962762|f|Genius Party|2007|Studio 4°C|Action, Fantasy, Mecha, Music, Psychological, Romance, Sci-Fi|14|6.6|A||||
tt0985492|s|Toward the Terra|2007|Minami Machi Bugyousho|Action, Drama, Sci-Fi|24|7.5|A|1|24|Space, Shounen, Super Power, Philosophy, Tragedy|
tt1409383|s|Big Windup!|2007|A-1 Pictures|Comedy, Sports|25|7.6|A|2|38|Seinen, Coming of Age|
tt1143514|s|Tales of Agriculture|2007|Telecom Animation Film|Comedy, Supernatural|23|7.2|A|2|22|School, Seinen|
tt0995941|s|Darker Than Black|2007|bones|Action, Mystery, Sci-Fi|24|7.7|A|2|37|Super Power, Tragedy, Gore|
tt0972656|s|Hidamari Sketch|2007|Shaft|Comedy, Slice of Life|24|7.4|A|5|51|Iyashikei, School, Seinen|
tt1086236|s|Lucky Star|2007|Kyoto Animation|Comedy, Slice of Life|24|7.5|A|1|24|Parody, School, Coming of Age, Philosophy|
tt1132205|s|Minami-ke|2007|Daume|Comedy, Slice of Life|24|7.3|A|4|52|Family Life, School|
tt1118543|s|Sketchbook ~full color's~|2007|Hal Film Maker|Comedy, Slice of Life|23|7.2|A|1|13|Iyashikei, School|
tt1132203|s|Ef: A Tale of Memories.|2007|Shaft|Drama, Mystery, Psychological, Romance|24|7.5|A|2|24|Philosophy, Tragedy|
tt1120961|s|Sola|2007|Nomad|Drama, Romance, Slice of Life, Supernatural|24|6.7|A|1|13|Super Power, Tragedy|
tt1161699|s|Sayonara Zetsubou Sensei|2007|Shaft|Comedy|24|7.6|A|3|38|Satire, Parody, School, Philosophy|
tt1068993|s|School Days|2007|TNK|Drama, Psychological, Romance|25|5.0|A|1|12|School, Tragedy|
tt1433670|s|Heroic Age|2007|Xebec|Action, Mecha, Sci-Fi|23|7.1|A|1|26|Military, Space, Time Manipulation|
tt1155604|s|Bamboo Blade|2007|AIC A.S.T.A.|Comedy, Sports|24|7.2|A|1|26|School, Coming of Age, Martial Arts|
tt0985344|s|Claymore|2007|MADHOUSE|Action, Adventure, Fantasy, Horror|23|7.4|A|1|26|Tragedy, Gore, Super Power|
tt1179773|f|Summer Days with Coo|2007|Shin-Ei Animation|Adventure, Comedy, Drama, Supernatural|138|7.2|A|||Coming of Age, Family Life, School|
tt1077274|f|Yobi, The Five Tailed Fox|2007||Fantasy|86|6.6|A|||School|
tt1119194|f|Piano no Mori|2007|MADHOUSE|Adventure, Comedy, Drama, Music|100|7.3|A||||
tt1118665|f|Franz Kafka's A Country Doctor|2007||Drama, Psychological|21|6.4|A|||Philosophy, Historical|
tt1161426|f|Iblard Jikan|2007|Studio Ghibli|Fantasy|30|6.3|A||||
tt1161688|s|Shigofumi: Letters from the Departed|2008|J.C.STAFF|Drama, Fantasy, Psychological, Supernatural, Thriller|24|7.1|A|1|13|Work, Tragedy, School, Coming of Age|
tt1216131|s|Kurenai|2008|Brain's Base|Action, Comedy, Drama|25|6.9|A|1|12|Martial Arts|
tt1245698|s|Birdy the Mighty Decode|2008|A-1 Pictures|Action, Comedy, Sci-Fi|24|7.1|A|2|25|Seinen|
tt1301842|s|Hyakko|2008|Nippon Animation|Comedy, Slice of Life|24|6.8|A|1|13|School, Shounen|
tt1216223|s|Library War|2008|Production I.G|Action, Comedy, Romance|23|7.1|A|1|13|Military|
tt1300170|s|Xam'd: Lost Memories|2008|bones|Action, Sci-Fi|24|7.3|A|1|26|Military, Super Power|
tt1354538|s|Detroit Metal City|2008|Studio 4°C|Comedy, Music|13|7.6|A|1|12|Parody, Seinen|
tt0235119|s|Casshern Sins|2008|MADHOUSE|Action, Adventure, Drama, Psychological, Sci-Fi|24|7.4|A|1|24|Post-Apocalyptic, Philosophy, Super Power, Tragedy|
tt1216150|s|Macross Frontier|2008|Satelight|Action, Mecha, Music, Romance, Sci-Fi|24|7.6|A|1|25|Military, Space|
tt1279025|s|Tytania|2008|Artland|Adventure, Psychological, Romance, Sci-Fi|24|6.3|A|1|26|Space, Military|
tt1213889|s|Real Drive|2008|Production I.G|Action, Mystery, Sci-Fi|22|6.7|A|1|26|Cyberpunk|
tt1056437|f|The Sky Crawlers|2008|Production I.G|Drama, Psychological|122|7.1|A|||Tragedy, Military, Philosophy|
tt2172914|s|Box of Goblins|2008|MADHOUSE|Mystery, Supernatural, Thriller|23|6.8|A|1|13|Historical, Detective, Philosophy|
tt1361566|f|La Maison en Petits Cubes|2008|Robot|Drama|12|7.6|A|||Post-Apocalyptic, Coming of Age, Family Life, Tragedy|
tt1305678|f|Genius Party Beyond|2008|Studio 4°C|Action, Fantasy, Music, Sci-Fi|15|6.7|A||||
tt2636966|s|Electromagnetic Girlfriend|2009|Brain's Base|Horror, Mystery, Thriller|42|7.0|A|1|2|Tragedy, Detective, School, Gore|
tt1474276|f|Summer Wars|2009|MADHOUSE|Action, Comedy, Drama, Romance, Sci-Fi|114|7.7|A|||Family Life, Coming of Age|
kitsu:2783|f|Cencoroll|2009|Think Corporation|Action, Sci-Fi|27|6.8|A|||Military|
tt1695823|s|TO|2009|Oxybot|Action, Sci-Fi|43|5.6|A|1|2|Space|
tt1715210|f|Time of Eve: The Movie|2010|Studio Rikka|Sci-Fi, Slice of Life|106|7.7|A|||Philosophy, Cyberpunk|
tt1546649|f|Bungaku Shoujo|2010|Production I.G|Drama, Mystery, Psychological, Romance|100|6.9|A|||Coming of Age, School|
tt2629754|s|Tamayura: Hitotose|2010|Hal Film Maker|Comedy, Slice of Life|18|7.0|A|3|28|Iyashikei, Coming of Age|
kitsu:5298|s|Shoka|2010||Action, Fantasy|24|5.4|A|1|1|Historical, Super Power|
"""

_4CHAN = {
    "tv": "tt1345836 tt0060196 tt0083658 tt0103064 tt0780504 tt0062622 tt0499549 tt0068646 tt0080684 tt0084787 tt0073486 tt0137523 tt0118715 tt0075314 tt2582802 tt0078748 tt0056172 tt0090605 tt0057012 tt0099685 tt0133093 tt0078788 tt0144084 tt0120737 tt0469494 tt0093058 tt0167260 tt0066921 tt0050083 tt0047478 tt0338013 tt0477348 tt0071315 tt0088247 tt0105236 tt0071562 tt1285016 tt2872718 tt0033467 tt1136608 tt0245429 tt0076759 tt1392214 tt0209144 tt0120338 tt0169547 tt2278388 tt0107290 tt0109830 tt0088763 tt0172495 tt0110413 tt0110912 tt0059578 tt0114369 tt0095016 tt2106476 tt0457430 tt0091763 tt0780536 tt0206634 tt0034583",
    "tvtop": "tt0060196 tt0083658 tt0780504 tt0062622 tt0068646 tt0137523 tt0075314 tt0056172 tt0057012 tt0078788 tt0120737 tt0469494 tt0066921 tt0047478 tt0338013 tt0477348 tt0033467 tt0172495 tt0034583 tt0079944 tt0383028 tt0064116 tt0077405 tt0118694 tt0335266 tt0166924 tt0081398 tt0478304 tt0019254 tt0087843 tt0050634 tt0120863 tt0090756 tt0049730 tt0047396 tt0050825 tt0056801 tt0109424 tt0017136 tt1560747 tt0057565 tt0072962 tt0108394 tt0451094 tt0070047 tt0019760 tt0082096 tt0088846 tt0111341 tt0381681",
    "tvess": "tt0103064 tt0090605 tt0099685 tt0133093 tt0120737 tt0167260 tt0047478 tt0088247 tt0245429 tt0110912 tt0114369 tt0095016 tt0043265 tt0058946 tt0266308 tt0062765 tt0407887 tt0112851 tt0066999 tt0104815 tt0082340 tt0119094 tt0083944 tt0067116 tt0106977 tt0104684 tt0082971 tt0338564 tt0266697 tt0378194 tt0097202 tt0375912 tt0167261 tt0079501 tt0070379 tt0053125 tt0364569 tt0285823 tt1077258 tt0401792 tt0145487 tt0316654 tt0120623 tt0092067 tt0327597 tt0120917 tt0432283 tt0266543 tt0317705 tt0129167 tt0347149 tt0061852 tt0110357 tt0198781 tt0120762 tt0096283 tt0032910 tt0119698 tt0382932 tt0019422 tt0114709",
    "tvdziw": "tt0070235 tt0102511 tt0089789 tt0096251 tt0085852 tt0071615 tt0069369 tt0072979 tt0451829 tt0085951 tt0080752 tt0200642 tt0076162 tt0119346 tt0229520 tt0073298 tt0430651 tt0428662 tt0181947 tt0286098 tt0420116 tt0200301 tt0097839 tt0081631 tt0058275 tt0222798 tt0122088 tt0097228 tt0338049 tt0061029 tt0477018 tt0125381 tt0085628 tt0125434 tt0063751 tt0093700 tt0179196",
    "a1": "tt0079833 tt0315008 tt0096633 tt0182629 tt0142183 tt0251439 tt0266171 tt0159145 tt0112166 tt0159186 tt0202430 tt0272402 tt0240493 tt0119698 tt0318871 tt0159569 tt0398412 tt0347149 tt0961173 tt1033796 tt0113568 tt0765491 tt0948103 tt0808506 tt0807832 tt0291350 tt0245429 tt0213338 tt0206013 tt0816398 tt0087544 tt0098492 tt0328739 tt0423731 tt1334722 tt0473578 tt0112159 tt0962826 tt0977907 tt0425710 tt0339955 tt1739796 tt0816407 tt0433722 tt1202625 tt1094084 tt0279077 tt0444745 tt0994314 tt0833572 tt0434706 tt0808082 tt0280240 tt0380113 tt0500092 tt0113799 tt0439533 kitsu:2357 tt0437719 tt0928094 tt1121794 tt2171086 tt2636966 tt0831888 tt0872308 tt0407414 tt0495212 tt1992935 tt0962762 tt1715210 tt1161688 tt1216131 tt0102812 tt0985492 tt1029248 tt0985285 tt0327386 tt1245698 tt0774065 tt1409383 tt1301842 tt1143514 tt0972751 tt0791205 tt1216223 tt1687093",
    "a2": "tt0091211 tt0318871 tt0266171 tt0251439 tt0213338 tt0328739 tt0421357 tt0423731 tt0962826 tt0495212 tt1334722 tt0995941 tt1300170 tt1160947 tt0315008 tt0473578 tt0434662 tt0977907 tt0810056 tt0961173 tt0875778 tt0972656 tt1086236 tt1132205 tt1143514 tt1118543 tt0202430 tt0279570 tt0940874 tt0478838 tt0808506 tt0928093 tt0810705 tt0983213 tt1132203 tt0928099 tt1120961 tt1118804 tt0411002 tt0159145 tt0240493 tt0279077 tt0398412 tt0339955 tt0387775 tt0878036 tt1094084 tt0816407 tt0816397 tt1161699 tt1354538 tt0280240 tt0324700 tt0861287 tt0434706 tt0962740 tt0774809 tt0845738 tt0928094 tt0488477 tt0877057 tt1033796 kitsu:2357 tt1161688 tt0085218 tt0095327 tt0205410 tt0182629 tt0388473 tt0367439 tt0476042 tt0437719 tt0872308 tt0857297 tt0994314 tt1068993 tt0235119 tt0159172 tt0142183 tt0085092 tt0087660 tt0160423 tt0159567 tt0112159 tt0159569 tt0364863 tt0374407 tt0765491 tt0948103 tt1216150 tt0140644 kitsu:890 tt0185066 tt0096633 tt0106076 tt0115263 tt0272402 tt0286390 tt0434723 tt0498448 tt1433670 tt0985492 tt1279025 tt0294208 tt0965547 tt0385426 tt0481256 tt0426711 tt0466352 tt0444953 tt1693435 tt0910592 tt0996695 tt1155604 tt1202625 tt1411815 tt0113568 tt0193253 tt0500092 tt0156887 tt0380113 tt0433498 tt0409630 tt0452039 tt0433722 tt0807832 tt0851578 tt1992935 tt1209386 tt0087544 tt0096283 tt0112166 tt0221735 tt0245429 tt0444745 tt0409612 tt0808082 tt0407414 tt0856348 tt0985344 tt1029248 tt1158671 tt0235138 tt0093207 tt0094625 tt0113799 tt0346314 tt0378730 tt0816398 tt0774065 tt1506448 tt0791205 tt0928385 tt1213889 tt1715210",
    "a3": "tt0245429 tt0808506 tt0095327 tt1121794 tt0291350 tt0831888 tt1056437 tt0452039 tt0193253 tt0094625 tt1179773 tt0093207 tt0100339 tt0107692 tt1077274 tt0208502 tt0113799 kitsu:2357 tt0085218 tt0093896 tt0079833 tt0439533 tt1715210 tt0087544 tt0156887 tt0347618 tt0348121 tt0388473 tt0102587 tt0113824 tt0851578 tt0293416 tt1863338 tt0119698 tt0275230 tt0493247 tt0113568 tt0096283 tt1474276 tt0983213 tt0382868 tt0104652 tt0347149 tt0306474 tt1119194 tt0092067 tt0097814 tt0108432",
    "a4": "tt2171086 tt1740055 tt1256124 tt0294497 tt0158615 tt0158628 tt3370400 tt0102812 tt2172914 tt0385586 tt0904056 tt0928385 tt1361566 tt0426265 tt1506448 tt0991062 tt0299357 tt0962762 tt1305678 tt2185700 tt6087358 tt0774065 tt2091114 tt0372650 tt0156403 tt0093207 tt0306474 tt1546649 kitsu:990 tt5776342 kitsu:1447 tt0380887 kitsu:1798 tt2404235 tt1262969 tt0831888 tt2629754 tt1290729 tt0113799 tt0185481 kitsu:2783 tt0093871 tt1695823 tt1118665 tt0102587 tt0374454 tt8023846 tt1324042 tt0149893 kitsu:5298 tt1161426 tt2402540 tt1415212 tt2722696",
}


def _tytul(wiersz):
    vid, typ, name, year, director, genres, minutes, rating, region, seasons, episodes, tags, listy = wiersz.split("|")
    lista = lambda x: [v for v in x.split(", ") if v]
    return {"id": vid, "kind": "series" if typ == "s" else "movie", "name": name, "year": year, "director": lista(director), "genres": lista(genres),
            "minutes": int(minutes or 0), "rating": rating, "region": region, "seasons": int(seasons or 0), "episodes": int(episodes or 0), "tags": lista(tags),
            "lists": {k: int(v) for k, v in (x.split(":") for x in listy.split())}}


BAZA = {dzial: {t["id"]: t for t in map(_tytul, wiersze.splitlines())} for dzial, wiersze in (("film", _FILMY), ("serial", _SERIALE), ("anime", _ANIME))}
for _dzial, _wiersze in (("film", _4CHAN_FILMY), ("anime", _4CHAN_ANIME), ("film", ebert.FILMY)):
    for _t in map(_tytul, _wiersze.splitlines()):
        BAZA[_dzial].setdefault(_t["id"], _t)
for _skrot, _numery in {**_4CHAN, "ebert": " ".join(ebert.RECENZJE)}.items():
    for _vid in _numery.split():
        next(d[_vid] for d in BAZA.values() if _vid in d)["lists"][_skrot] = 0

BAZA["manga"] = mangi_baza.BAZA
LISTY.update(mangi_baza.NAGRODY)


def opis(skrot, liczba):
    nazwa, link = LISTY[skrot]
    if skrot in CZAN:
        return {"name": nazwa + " (4chan)", "url": link}
    return {"name": nazwa + (f", miejsce {liczba}" if skrot == "ss" else "" if skrot in ("oscar", "ebert") else f", {liczba}"), "url": link}

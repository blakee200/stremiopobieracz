"""Filmy z cyklu „Great Movies” Rogera Eberta: sama lista i linki do recenzji na rogerebert.com, bez ich treści.

Regulamin rogerebert.com zabrania kopiowania i automatycznego pobierania tekstów, więc nie ma tu cytatów ani streszczeń.
Lista z linkami: https://sive.rs/ebert2 (Derek Sivers, 6.04.2013). Opisy filmów, których nie było w bazie: Cinemeta, zebrane 2026-12-24.
Recenzja kilku filmów naraz (np. „Trzy kolory”) jest podpięta pod każdy z nich. Wiersz filmu wygląda tak jak w kanon.py.
"""

ADRES = "https://www.rogerebert.com/reviews/"

# Filmy, których nie wypada polecać bez wyjaśnienia
UWAGI = {
    "tt0025913": "To nazistowska propaganda nakręcona na zlecenie Hitlera. Warto oglądać ją tylko jako dokument tego, jak działa propaganda.",
    "tt0004972": "Film jest otwarcie rasistowski i gloryfikuje Ku Klux Klan. Na listy trafia za wpływ na język kina, nie za przesłanie.",
}

FILMY = """\
tt0003740|f|Cabiria|1914|Giovanni Pastrone|Adventure, Drama, History|148|7.1|E||||
tt0004972|f|The Birth of a Nation|1915|D.W. Griffith|Drama, War|195|6.1|U||||
tt0009968|f|Broken Blossoms|1919|D.W. Griffith|Drama, Romance|88|7.2|U||||
tt0013427|f|Nanook of the North|1922|Robert J. Flaherty|Documentary|79|7.6|E||||
tt0014341|f|Our Hospitality|1923|John G. Blystone, Buster Keaton|Comedy, Romance, Thriller|73|7.7|U||||
tt0014429|f|Safety Last!|1923|Fred C. Newmeyer, Sam Taylor|Action, Comedy, Thriller|73|8.1|U||||
tt0014497|f|Souls for Sale|1923|Rupert Hughes|Comedy, Drama, Romance|90|7|U||||
tt0015163|f|The Navigator|1924|Donald Crisp, Buster Keaton|Action, Adventure, Comedy|69|7.5|U||||
tt0015064|f|The Last Laugh|1924|F.W. Murnau|Drama|90|8.0|E||||
tt0016332|f|Seven Chances|1925|Buster Keaton|Comedy, Romance|56|7.8|U||||
tt0015863|f|Go West|1925|Buster Keaton|Comedy, Western|83|7.1|U||||
tt0016220|f|The Phantom of the Opera|1925|Rupert Julian, Lon Chaney, Ernst Laemmle|Horror, Music|107|7.5|U||||
tt0016847|f|Faust|1926|F.W. Murnau|Drama, Fantasy, Horror|106|8.1|E||||
tt0016630|f|Battling Butler|1926|Buster Keaton|Comedy, Sport|77|7.0|U||||
tt0017765|f|College|1927|James W. Horne, Buster Keaton|Comedy, Drama, Sport|65|6.9|U||||
tt0018773|f|The Circus|1928|Charles Chaplin|Comedy, Family, Romance|72|8.1|U||||
tt0018770|f|The Fall of the House of Usher|1928|Jean Epstein|Drama, Fantasy, Horror|63|7.2|E||||
tt0019421|f|Steamboat Bill, Jr.|1928|Charles Reisner, Buster Keaton|Action, Comedy, Drama|70|7.8|U||||
tt0018742|f|The Cameraman|1928|Edward Sedgwick, Buster Keaton|Comedy, Drama, Family|74|8.0|U||||
tt0019130|f|The Man Who Laughs|1928|Paul Leni|Drama, Horror, Mystery|110|7.6|U||||
tt0020530|f|Un chien andalou|1929|Luis Buñuel|Short, Fantasy, Horror|17|7.6|E||||
tt0020475|f|Diary of a Lost Girl|1929|Georg Wilhelm Pabst|Drama|113|7.8|E||||
tt0018737|f|Pandora's Box|1929|Georg Wilhelm Pabst|Crime, Drama, Romance|141|7.7|E||||
tt0021814|f|Dracula|1931|Tod Browning, Karl Freund|Drama, Fantasy, Horror|74|7.3|U||||
tt0025746|f|The Scarlet Empress|1934|Josef von Sternberg|Drama, History, Romance|104|7.5|U||||
tt0025878|f|The Thin Man|1934|W.S. Van Dyke|Comedy, Crime, Mystery|91|7.9|U||||
tt0027125|f|Top Hat|1935|Mark Sandrich|Comedy, Musical, Romance|99|7.7|U||||
tt0025913|f|Triumph of the Will|1935|Leni Riefenstahl|Documentary, History|114|7.1|E||||
tt0028010|f|My Man Godfrey|1936|Gregory La Cava|Comedy, Drama, Romance|95|7.9|U||||
tt0028333|f|Swing Time|1936|George Stevens|Comedy, Musical, Romance|103|7.4|U||||
tt0029192|f|Make Way for Tomorrow|1937|Leo McCarey|Drama, Romance|92|8.2|U||||
tt0029583|f|Snow White and the Seven Dwarfs|1937|William Cottrell, David Hand, Wilfred Jackson|Animation, Adventure, Family|83|7.6|U||||
tt0032234|f|The Bank Dick|1940|Edward F. Cline|Comedy|72|7.1|U||||
tt0033152|f|The Thief of Bagdad|1940|Ludwig Berger, Michael Powell, Tim Whelan|Adventure, Family, Fantasy|107|7.4|E||||
tt0033804|f|The Lady Eve|1941|Preston Sturges|Comedy, Romance|97|7.7|U||||
tt0034587|f|Cat People|1942|Jacques Tourneur|Fantasy, Horror, Thriller|73|7.2|U||||
tt0035575|f|Yankee Doodle Dandy|1942|Michael Curtiz|Biography, Drama, Family|126|7.6|U||||
tt0036112|f|The Life and Death of Colonel Blimp|1943|Michael Powell, Emeric Pressburger|Drama, Romance, War|163|8.0|E||||
tt0036342|f|Shadow of a Doubt|1943|Alfred Hitchcock|Film-Noir, Thriller|108|7.8|U||||
tt0037824|f|Ivan the Terrible, Part I|1944|Sergei Eisenstein|Biography, Drama, History|95|7.7|E||||
tt0037008|f|Laura|1944|Otto Preminger, Rouben Mamoulian|Drama, Film-Noir, Mystery|88|7.9|U||||
tt0037638|f|Detour|1945|Edgar G. Ulmer|Crime, Drama, Film-Noir|68|7.3|U||||
tt0038355|f|The Big Sleep|1946|Howard Hawks|Crime, Drama, Film-Noir|114|7.9|U||||
tt0051790|f|Ivan the Terrible, Part II: The Boyars' Plot|1946|Sergei Eisenstein|Biography, Drama, History|82|7.8|E||||
tt0038762|f|My Darling Clementine|1946|John Ford, Lloyd Bacon|Drama, Romance, Western|97|7.7|U||||
tt0039689|f|Out of the Past|1947|Jacques Tourneur|Crime, Drama, Film-Noir|97|7.9|U||||
tt0040724|f|Red River|1948|Howard Hawks, Arthur Rosson|Drama, Western|133|7.7|U||||
tt0041546|f|Kind Hearts and Coronets|1949|Robert Hamer|Comedy, Crime|104|8.0|E||||
tt0042593|f|In a Lonely Place|1950|Nicholas Ray|Drama, Film-Noir, Mystery|93|7.9|U||||
tt0041719|f|Orpheus|1950|Jean Cocteau|Drama, Fantasy, Romance|95|7.8|E||||
tt0043338|f|Ace in the Hole|1951|Billy Wilder|Drama, Film-Noir|112|8.0|U||||
tt0042619|f|Diary of a Country Priest|1951|Robert Bresson|Drama|115|7.7|E||||
tt0043972|f|The River|1951|Jean Renoir|Drama, Romance|99|7.4|E||||
tt0045537|f|The Band Wagon|1953|Vincente Minnelli|Comedy, Musical, Romance|112|7.4|U||||
tt0046414|f|Beat the Devil|1953|John Huston|Action, Adventure, Comedy|95|6.4|E||||
tt0045555|f|The Big Heat|1953|Fritz Lang|Crime, Drama, Film-Noir|89|7.9|U||||
tt0045708|f|Duck Amuck|1953|Chuck Jones|Animation, Short, Comedy|7|8.6|U||||
tt0046022|f|The Earrings of Madame De...|1953|Max Ophüls|Drama, Romance|105|7.8|E||||
tt0046487|f|Monsieur Hulot's Holiday|1953|Jacques Tati|Comedy|87|7.3|E||||
tt0046303|f|Shane|1953|George Stevens|Drama, Western|118|7.6|U||||
tt0047136|f|Johnny Guitar|1954|Nicholas Ray|Drama, Western|110|7.6|U||||
tt0047469|f|Senso|1954|Luchino Visconti|Drama, Romance, War|123|7.4|E||||
tt0046451|f|Touchez pas au grisbi|1954|Jacques Becker|Crime, Drama|95|7.6|E||||
tt0048449|f|One Froggy Evening|1955|Chuck Jones|Animation, Comedy, Music|7|8.4|U||||
tt0046998|f|French Cancan|1955|Jean Renoir|Comedy, Drama, Musical|102|7.3|E||||
tt0048545|f|Rebel Without a Cause|1955|Nicholas Ray|Drama|111|7.6|U||||
tt0047892|f|Bob le Flambeur|1956|Jean-Pierre Melville|Crime, Drama, Thriller|103|7.5|E||||
tt0049406|f|The Killing|1956|Stanley Kubrick|Crime, Drama, Film-Noir|85|7.9|U||||
tt0049966|f|Written on the Wind|1956|Douglas Sirk|Drama|99|7.3|U||||
tt0051189|f|What's Opera, Doc?|1957|Chuck Jones|Animation, Short, Comedy|7|8.3|U||||
tt0051036|f|Sweet Smell of Success|1957|Alexander Mackendrick|Drama, Film-Noir|97|8.0|U||||
tt0050706|f|My Uncle|1958|Jacques Tati|Comedy|118|7.6|E||||
tt0053390|f|Floating Weeds|1959|Yasujiro Ozu|Drama|115|7.9|A||||
tt0053946|f|Inherit the Wind|1960|Stanley Kramer|Biography, Drama, History|128|8.1|U||||
tt0054167|f|Peeping Tom|1960|Michael Powell|Drama, Horror, Thriller|101|7.6|E||||
tt0054997|f|The Hustler|1961|Robert Rossen|Drama, Sport|135|7.9|U||||
tt0055082|f|Léon Morin, Priest|1961|Jean-Pierre Melville|Drama, Romance, War|118|7.5|E||||
tt0055499|f|Through a Glass Darkly|1961|Ingmar Bergman|Drama|91|7.9|E||||
tt0055597|f|Victim|1961|Basil Dearden|Drama|101|7.7|E||||
tt0056218|f|The Manchurian Candidate|1962|John Frankenheimer|Drama, Thriller|127|7.9|U||||
tt0057611|f|The Silence|1963|Ingmar Bergman|Drama|95|7.7|E||||
tt0057358|f|Winter Light|1963|Ingmar Bergman|Drama|80|8.0|E||||
tt0058715|f|The Gospel According to St. Matthew|1964|Pier Paolo Pasolini|Biography, Drama, History|137|7.6|E||||
tt0058182|f|A Hard Day's Night|1964|Richard Lester|Comedy, Musical|88|7.5|E||||
tt0058578|f|Seven Up!|1964|Paul Almond|Documentary, Biography, Reality-TV|40|7.9|E||||
tt0059012|f|Chimes at Midnight|1965|Orson Welles|Comedy, Drama, History|115|7.6|E||||
tt0059229|f|Juliet of the Spirits|1965|Federico Fellini|Comedy, Drama, Fantasy|148|7.4|E||||
tt0058888|f|Red Beard|1965|Akira Kurosawa|Drama|185|8.3|A||||
tt0061495|f|The Collector|1967|Éric Rohmer|Comedy, Drama, Romance|86|7.3|E||||
tt0061809|f|In Cold Blood|1967|Richard Brooks|Biography, Crime, Drama|134|7.9|U||||
tt0063462|f|The Producers|1967|Mel Brooks|Comedy, Music|89|7.5|U||||
tt0063518|f|Romeo and Juliet|1968|Franco Zeffirelli|Drama, Romance|138|7.6|E||||
tt0063823|f|Yellow Submarine|1968|George Dunning|Animation, Adventure, Comedy|90|7.4|E||||
tt0065214|f|The Wild Bunch|1969|Sam Peckinpah|Action, Adventure, Drama|145|7.9|U||||
tt0067866|f|El Topo|1970|Alejandro Jodorowsky|Drama, Western|124|7.2|-||||
tt0065724|f|Five Easy Pieces|1970|Bob Rafelson|Drama|98|7.3|U||||
tt0064106|f|The Butcher|1970|Claude Chabrol|Drama, Mystery, Thriller|93|7.3|E||||
tt0066356|f|7 Plus Seven|1970|Michael Apted|Documentary, Biography|52|7.9|E||||
tt0066580|f|Woodstock|1970|Michael Wadleigh|Documentary, History, Music|224|8.1|U||||
tt0067411|f|McCabe & Mrs. Miller|1971|Robert Altman|Drama, Western|120|7.6|U||||
tt0067439|f|My Uncle Antoine|1971|Claude Jutra|Drama|105|7.4|-||||
tt0067959|f|Walkabout|1971|Nicolas Roeg|Adventure, Drama|95|7.6|E||||
tt0067958|f|WR: Mysteries of the Organism|1971|Dusan Makavejev|Comedy, Drama, Fantasy|85|6.7|E||||
tt0070849|f|Last Tango in Paris|1972|Bernardo Bertolucci|Drama, Romance|129|6.8|E||||
tt0070460|f|Day for Night|1973|François Truffaut|Comedy, Drama, Romance|116|8.0|E||||
tt0070334|f|The Long Goodbye|1973|Robert Altman|Comedy, Crime, Drama|112|7.5|U||||
tt0071249|f|Bring Me the Head of Alfredo Garcia|1974|Sam Peckinpah|Action, Crime, Drama|113|7.4|U||||
tt0071691|f|The Enigma of Kaspar Hauser|1974|Werner Herzog|Biography, Drama, History|109|7.6|E||||
tt0072417|f|A Woman Under the Influence|1974|John Cassavetes|Drama, Romance|155|8.0|U||||
tt0073440|f|Nashville|1975|Robert Altman|Comedy, Drama, Music|160|7.6|U||||
tt0073453|f|Night Moves|1975|Arthur Penn|Crime, Drama, Mystery|100|7.1|U||||
tt0073540|f|Picnic at Hanging Rock|1975|Peter Weir|Drama, Mystery|107|7.3|-||||
tt0074626|f|Heart of Glass|1976|Werner Herzog|Drama|94|6.8|E||||
tt0076666|f|Saturday Night Fever|1977|John Badham|Drama, Music|118|6.8|U||||
tt0075276|f|Stroszek|1977|Werner Herzog|Comedy, Drama|108|7.7|E||||
tt0075612|f|3 Women|1977|Robert Altman|Drama, Mystery, Thriller|124|7.7|U||||
tt0075610|f|21 Up|1977|Michael Apted|Documentary, Biography|100|8.0|E||||
tt0077598|f|Gates of Heaven|1978|Errol Morris|Documentary|83|7.3|U||||
tt0078346|f|Superman|1978|Richard Donner|Action, Adventure, Sci-Fi|144|7.4|E||||
tt0078841|f|Being There|1979|Hal Ashby|Comedy, Drama|130|7.9|U||||
tt0079641|f|Nosferatu the Vampyre|1979|Werner Herzog|Drama, Horror|107|7.3|E||||
tt0080437|f|The Big Red One|1980|Samuel Fuller|Drama, War|162|7.1|U||||
tt0081176|f|My American Uncle|1980|Alain Resnais|Comedy, Drama, Romance|126|7.6|E||||
tt0082912|f|Pixote|1980|Hector Babenco|Crime, Drama|127|7.9|-||||
tt0082089|f|Body Heat|1981|Lawrence Kasdan|Crime, Drama, Romance|113|7.4|U||||
tt0082269|f|Diva|1981|Jean-Jacques Beineix|Crime, Music, Thriller|117|7.1|E||||
tt0082736|f|Mephisto|1981|István Szabó|Drama|145|7.7|E||||
tt0082783|f|My Dinner with Andre|1981|Louis Malle|Comedy, Drama|112|7.6|U||||
tt0084654|f|Veronika Voss|1982|Rainer Werner Fassbinder|Drama|105|7.6|E||||
tt0085482|f|El Norte|1983|Gregory Nava|Adventure, Drama|141|7.7|U||||
tt0086197|f|The Right Stuff|1983|Philip Kaufman|Adventure, Biography, Drama|193|7.8|U||||
tt0086423|f|Tender Mercies|1983|Bruce Beresford|Drama, Music|92|7.3|U||||
tt0088318|f|A Sunday in the Country|1984|Bertrand Tavernier|Drama|94|7.4|E||||
tt0088650|f|28 Up|1984|Michael Apted|Documentary, Biography|136|8.1|E||||
tt0088680|f|After Hours|1985|Martin Scorsese|Comedy, Crime, Drama|97|7.6|U||||
tt0088939|f|The Color Purple|1985|Steven Spielberg|Drama|154|7.7|U||||
tt0093223|f|House of Games|1987|David Mamet|Crime, Thriller|102|7.2|U||||
tt0093565|f|Moonstruck|1987|Norman Jewison|Comedy, Drama, Romance|102|7.2|U||||
tt0093748|f|Planes, Trains & Automobiles|1987|John Hughes|Comedy, Drama|92|7.6|U||||
tt0094336|f|Withnail and I|1987|Bruce Robinson|Comedy, Drama|108|7.5|E||||
tt0095497|f|The Last Temptation of Christ|1988|Martin Scorsese|Drama|164|7.5|-||||
tt0097123|f|Crimes and Misdemeanors|1989|Woody Allen|Comedy, Drama|104|7.8|U||||
tt0097904|f|Monsieur Hire|1989|Patrice Leconte|Crime, Drama, Romance|79|7.5|E||||
tt0097940|f|Mystery Train|1989|Jim Jarmusch|Comedy, Crime, Drama|106|7.5|A||||
tt0098253|f|Santa Sangre|1989|Alejandro Jodorowsky|Drama, Horror, Thriller|122|7.4|-||||
tt0098258|f|Say Anything|1989|Cameron Crowe|Comedy, Drama, Romance|100|7.3|U||||
tt0098994|f|After Dark, My Sweet|1990|James Foley|Crime, Drama, Mystery|114|6.5|U||||
tt0100112|f|The Hairdresser's Husband|1990|Patrice Leconte|Comedy, Drama, Romance|82|7.1|E||||
tt0098532|f|The Match Factory Girl|1990|Aki Kaurismäki|Comedy, Crime, Drama|69|7.5|E||||
tt0101428|f|La belle noiseuse|1991|Jacques Rivette|Drama|238|7.5|E||||
tt0103282|f|A Woman's Tale|1991|Paul Cox|Comedy, Drama|93|7.1|-||||
tt0104454|f|Howards End|1992|James Ivory|Drama, Romance|142|7.3|E||||
tt0104782|f|Leolo|1992|Jean-Claude Lauzon|Comedy, Drama, Fantasy|107|7.4|-||||
tt0104008|f|A Tale of Winter|1992|Éric Rohmer|Drama, Romance|114|7.2|E||||
tt0101254|f|35 Up|1991|Michael Apted|Documentary, Biography, Romance|116|8.0|E||||
tt0106226|f|The Age of Innocence|1993|Martin Scorsese|Drama, Romance|138|7.2|U||||
tt0107358|f|The Blue Kite|1993|Zhuangzhuang Tian|Drama, History|141|7.5|A||||
tt0109508|f|Crumb|1994|Terry Zwigoff|Documentary, Biography, Comedy|121|8.0|U||||
tt0109759|f|Exotica|1994|Atom Egoyan|Drama|103|7.0|-||||
tt0110057|f|Hoop Dreams|1994|Steve James|Documentary, Drama, Sport|174|8.3|U||||
tt0112769|f|La cérémonie|1995|Claude Chabrol|Crime, Drama, Thriller|112|7.5|E||||
tt0113627|f|Leaving Las Vegas|1995|Mike Figgis|Drama, Romance|111|7.5|U||||
tt0114279|f|Richard III|1995|Richard Loncraine|Drama, Sci-Fi, War|104|7.3|E||||
tt0118884|f|Contact|1997|Robert Zemeckis|Drama, Mystery, Sci-Fi|150|7.5|U||||
tt0118929|f|Dark City|1998|Alex Proyas|Fantasy, Mystery, Sci-Fi|101|7.5|-||||
tt0169302|f|The Terrorist|1998|Santosh Sivan|Drama|95|7.0|A||||
tt0212720|f|A.I. Artificial Intelligence|2001|Steven Spielberg|Adventure, Drama, Sci-Fi|146|7.2|U||||
tt0252480|f|The Grey Zone|2001|Tim Blake Nelson|Drama, History, War|108|7.0|U||||
tt0237572|f|The Pledge|2001|Sean Penn|Crime, Drama, Mystery|124|6.7|U||||
tt0243017|f|Waking Life|2001|Richard Linklater|Animation, Drama, Fantasy|101|7.6|U||||
tt0268126|f|Adaptation.|2002|Spike Jonze|Comedy, Drama|115|7.6|U||||
tt0265651|f|Ripley's Game|2002|Liliana Cavani|Crime, Drama, Mystery|110|6.6|E||||
tt0307901|f|25th Hour|2002|Spike Lee|Drama|135|7.6|U||||
tt0416991|f|Moolaadé|2004|Ousmane Sembene|Drama|124|7.6|-||||
tt0164312|f|42 Up|1998|Michael Apted|Documentary, Biography|139||E||||
tt0387898|f|Caché|2005|Michael Haneke|Drama, Mystery, Thriller|118|7.3|E||||
tt0473434|f|49 Up|2005|Michael Apted, Paul Almond|Documentary, Biography|135|8.1|E||||
tt0449467|f|Babel|2006|Alejandro G. Iñárritu|Drama|143|7.4|U||||
tt0420087|f|A Prairie Home Companion|2006|Robert Altman|Comedy, Drama, Music|105|6.7|U||||
tt0990404|f|Chop Shop|2007|Ramin Bahrani|Drama|84|7.2|U||||
tt2147134|f|56 Up|2012|Paul Almond, Michael Apted|Documentary, Biography|144|7.9|E||||
"""

RECENZJE = dict(x.split() for x in """\
tt0307901 25th-hour-2002
tt0420087 a-prairie-home-companion-2006-1
tt0088680 after-hours-1985-1
tt0449467 babel-2006
tt0072684 barry-lyndon-1975
tt0990404 chop-shop-2008-1
tt0082269 diva-2008
tt0338013 eternal-sunshine-of-the-spotless-mind-2004-1
tt0109759 exotica-1994
tt0050083 great-movie-12-angry-men-1957
tt0062622 great-movie-2001-a-space-odyssey-1968
tt0075612 great-movie-3-women-1977
tt0056801 great-movie-8-12--eight-and-a-half-1963
tt0085334 great-movie-a-christmas-story-1983
tt0058182 great-movie-a-hard-days-night-1964
tt0049902 great-movie-a-man-escaped-1956
tt0088318 great-movie-a-sunday-in-the-country-1984
tt0104008 great-movie-a-tale-of-winter-1992
tt0072417 great-movie-a-woman-under-the-influence-1974
tt0103282 great-movie-a-womans-tale-1992
tt0088009 great-movie-a-year-of-the-quiet-sun-1984
tt0043338 great-movie-ace-in-the-hole-1951
tt0268126 great-movie-adaptation-2002
tt0098994 great-movie-after-dark-my-sweet-1990
tt0068182 great-movie-aguirre-the-wrath-of-god-1972
tt0212720 great-movie-ai-artificial-intelligence-2001
tt0071141 great-movie-ali-fear-eats-the-soul-1974
tt0078748 great-movie-alien-1979
tt0042192 great-movie-all-about-eve-1950
tt0086879 great-movie-amadeus-1984
tt0071129 great-movie-amarcord-1974
tt0056444 great-movie-an-autumn-afternoon-1962
tt0075686 great-movie-annie-hall-1977
tt0078788 great-movie-apocalypse-now-1979
tt0064040 great-movie-army-of-shadows-1969
tt0080388 great-movie-atlantic-city-1980
tt0060138 great-movie-au-hasard-balthazar-1966
tt0092593 great-movie-au-revoir-les-enfants-1987
tt0069762 great-movie-badlands-1973
tt0103767 great-movie-baraka-1992
tt0046414 great-movie-beat-the-devil-1954
tt0038348 great-movie-beauty-and-the-beast-1946
tt0078841 great-movie-being-there-1979
tt0061395 great-movie-belle-de-jour-1967
tt0083658 great-movie-blade-runner-the-final-cut-1982
tt0060176 great-movie-blow-up-1966
tt0047892 great-movie-bob-le-flambeur-1955
tt0082089 great-movie-body-heat-1981
tt0061418 great-movie-bonnie-and-clyde-1967
tt0053472 great-movie-breathless-1960
tt0026138 great-movie-bride-of-frankenstein
tt0071249 great-movie-bring-me-the-head-of-alfredo-garcia-1974
tt0009968 great-movie-broken-blossoms-1919
tt0003740 great-movie-cabiria-1914
tt0387898 great-movie-cache-2005
tt0034583 great-movie-casablanca-1942
tt0034587 great-movie-cat-people-1942
tt0037674 great-movie-children-of-paradise-1945
tt0059012 great-movie-chimes-at-midnight-1965
tt0071315 great-movie-chinatown-1974
tt0045708 great-movie-chuck-jones-three-cartoons
tt0048449 great-movie-chuck-jones-three-cartoons
tt0051189 great-movie-chuck-jones-three-cartoons
tt0033467 great-movie-citizen-kane-1941
tt0021749 great-movie-city-lights-1931
tt0055852 great-movie-cleo-from-5-to-7-1962
tt0091251 great-movie-come-and-see-1985
tt0118884 great-movie-contact-1997
tt0061512 great-movie-cool-hand-luke-1967
tt0069467 great-movie-cries-and-whispers-1972
tt0097123 great-movie-crimes-and-misdemeanors-1989
tt0109508 great-movie-crumb-1994
tt0118929 great-movie-dark-city-2005
tt0070460 great-movie-day-for-night-1973
tt0077405 great-movie-days-of-heaven-1978
tt1069238 great-movie-departures-2009
tt0037638 great-movie-detour-1945
tt0042619 great-movie-diary-of-a-country-priest-1951
tt0020475 great-movie-diary-of-a-lost-girl-1929
tt0097216 great-movie-do-the-right-thing-1989
tt0072890 great-movie-dog-day-afternoon-1975
tt0069995 great-movie-dont-look-now-1974
tt0036775 great-movie-double-indemnity-1944
tt0057012 great-movie-dr-strangelove-1964
tt0021814 great-movie-dracula-1931
tt0023969 great-movie-duck-soup-1933
tt0064276 great-movie-easy-rider-1969
tt0085482 great-movie-el-norte-1983
tt0067866 great-movie-el-topo-1970
tt0083866 great-movie-et-the-extra-terrestrial-1982
tt0083922 great-movie-fanny-and-alexander-1983
tt0116282 great-movie-fargo-1996
tt0016847 great-movie-faust-1926
tt0083946 great-movie-fitzcarraldo-1982
tt0065724 great-movie-five-easy-pieces-1970
tt0053390 great-movie-floating-weeds-1959
tt0043686 great-movie-forbidden-games-1952
tt0046998 great-movie-french-cancan-1954
tt0077598 great-movie-gates-of-heaven-1978
tt0058150 great-movie-goldfinger-1964
tt0031381 great-movie-gone-with-the-wind-1939
tt0099685 great-movie-goodfellas-1991
tt0058715 great-movie-gospel-according-to-st-matthew-1964
tt0028950 great-movie-grand-illusion-1937
tt0095327 great-movie-grave-of-the-fireflies-1988
tt0038574 great-movie-great-expectations-1946
tt0015881 great-movie-greed-1925
tt0107048 great-movie-groundhog-day-1993
tt0056058 great-movie-harakiri-1962
tt0074626 great-movie-heart-of-glass-1976
tt0110057 great-movie-hoop-dreams-1994
tt0093223 great-movie-house-of-games-1987
tt0104454 great-movie-howards-end-1992
tt0044741 great-movie-ikiru-1952
tt0061809 great-movie-in-cold-blood-1967
tt0053946 great-movie-inherit-the-wind-1960
tt0038650 great-movie-its-a-wonderful-life-1946
tt0037824 great-movie-ivan-the-terrible-parts-i-and-ii
tt0051790 great-movie-ivan-the-terrible-parts-i-and-ii
tt0073195 great-movie-jaws-1975
tt0102138 great-movie-jfk-1991
tt0055032 great-movie-jules-and-jim-1961
tt0059229 great-movie-juliet-of-the-spirits-1965
tt0076263 great-movie-killer-of-sheep-1977
tt0041546 great-movie-kind-hearts-and-coronets-1949
tt0024216 great-movie-king-kong-1933
tt0112769 great-movie-la-ceremonie-1995
tt0061495 great-movie-la-collectionneuse-1967
tt0119488 great-movie-la-confidential-1997
tt0053779 great-movie-la-dolce-vita-1960
tt0070849 great-movie-last-tango-in-paris-1972
tt0054632 great-movie-last-year-at-marienbad-1961
tt0024844 great-movie-latalante-1934
tt0041154 great-movie-late-spring-1972
tt0037008 great-movie-laura-1944
tt0053619 great-movie-lavventura-1960
tt0056172 great-movie-lawrence-of-arabia-1962
tt0064106 great-movie-le-boucher--the-butcher-2003
tt0062229 great-movie-le-samourai-1967
tt0113627 great-movie-leaving-las-vegas-1995
tt0104782 great-movie-leolo-1993
tt0335266 great-movie-lost-in-translation-2003
tt0022100 great-movie-m-1931
tt0175880 great-movie-magnolia-1999
tt0019760 great-movie-man-with-a-movie-camera-1929
tt0079522 great-movie-manhattan-1979
tt0067411 great-movie-mccabe-and-mrs-miller-1971
tt0070379 great-movie-mean-streets-1973
tt0082736 great-movie-mephisto-1981
tt0017136 great-movie-metropolis-1927
tt0089603 great-movie-mishima-a-life-in-four-chapters-1985
tt0050706 great-movie-mon-oncle-1958
tt0067439 great-movie-mon-oncle-antoine-1971
tt0097904 great-movie-monsieur-hire-1989
tt0416991 great-movie-moolaade-2007
tt0093565 great-movie-moonstruck-1987
tt0046487 great-movie-mr-hulots-holiday-1953
tt0166924 great-movie-mulholland-dr-2001
tt0038762 great-movie-my-darling-clementine-1946
tt0082783 great-movie-my-dinner-with-andre-1981
tt0058385 great-movie-my-fair-lady-1964
tt0028010 great-movie-my-man-godfrey-1936
tt0096283 great-movie-my-neighbor-totoro-1993
tt0097940 great-movie-mystery-train-1989
tt0013427 great-movie-nanook-of-the-north-1922
tt0073440 great-movie-nashville-1975
tt0074958 great-movie-network-1976
tt0073453 great-movie-night-moves-1975
tt0050783 great-movie-nights-of-cabiria-1957
tt0013442 great-movie-nosferatu-1922
tt0079641 great-movie-nosferatu-the-vampyre-1979
tt0038787 great-movie-notorious-1946
tt0047296 great-movie-on-the-waterfront-1954
tt0073486 great-movie-one-flew-over-the-cuckoos-nest-1975
tt0048452 great-movie-ordet-1955
tt0041719 great-movie-orpheus-1949
tt0039689 great-movie-out-of-the-past-1947
tt0056327 great-movie-pale-flower-1964
tt0018737 great-movie-pandoras-box-1928
tt0457430 great-movie-pans-labyrinth-2006
tt0087884 great-movie-paris-texas-1984
tt0050825 great-movie-paths-of-glory-1957
tt0066206 great-movie-patton-1970
tt0054167 great-movie-peeping-tom-1960
tt0060827 great-movie-persona-1966
tt0053168 great-movie-pickpocket-1959
tt0073540 great-movie-picnic-at-hanging-rock-1975
tt0084503 great-movie-pink-floyd-the-wall-1982
tt0032910 great-movie-pinocchio-1940
tt0082912 great-movie-pixote-1981
tt0093748 great-movie-planes-trains-and-automobiles-1987
tt0062136 great-movie-playtime-1967
tt0054215 great-movie-psycho-1960
tt0110912 great-movie-pulp-fiction-1994
tt0081398 great-movie-raging-bull-1980
tt0082971 great-movie-raiders-of-the-lost-ark-1981
tt0101640 great-movie-raise-the-red-lantern-1990
tt0089881 great-movie-ran-1985
tt0042876 great-movie-rashomon-1950
tt0047396 great-movie-rear-window-1954
tt0048545 great-movie-rebel-without-a-cause-1955
tt0058888 great-movie-red-beard-1965
tt0040724 great-movie-red-river-1948
tt0048021 great-movie-rififi-1954
tt0265651 great-movie-ripleys-game-2002
tt0054248 great-movie-rocco-and-his-brothers-1960
tt0063518 great-movie-romeo-and-juliet-1968
tt0014429 great-movie-safety-last-1923
tt0061847 great-movie-samurai-rebellion-1967
tt0047445 great-movie-sansho-the-bailiff-1954
tt0098253 great-movie-santa-sangre-1989
tt0076666 great-movie-saturday-night-fever-1977
tt0098258 great-movie-say-anything-1989
tt0086250 great-movie-scarface-1983
tt0108052 great-movie-schindlers-list-1993
tt0047469 great-movie-senso-1954
tt0114369 great-movie-seven-1995
tt0036342 great-movie-shadow-of-a-doubt-1943
tt0046303 great-movie-shane-1953
tt0090015 great-movie-shoah-1985
tt0045152 great-movie-singin-in-the-rain-1952
tt0048641 great-movie-smiles-of-a-summer-night-1955
tt0029583 great-movie-snow-white-and-the-seven-dwarfs-1937
tt0069293 great-movie-solaris-1972
tt0053291 great-movie-some-like-it-hot-1959
tt0070040 great-movie-spirit-of-the-beehive-1973
tt0245429 great-movie-spirited-away-2002
tt0031971 great-movie-stagecoach-1939
tt0076759 great-movie-star-wars-episode-iv-a-new-hope-1977
tt0044079 great-movie-strangers-on-a-train-1951
tt0075276 great-movie-stroszek-1977
tt0018455 great-movie-sunrise-1928
tt0043014 great-movie-sunset-boulevard-1950
tt0078346 great-movie-superman-1978
tt0028333 great-movie-swing-time-1936
tt0075314 great-movie-taxi-driver-1976
tt0086423 great-movie-tender-mercies-1983
tt0053198 great-movie-the-400-blows-1959
tt0029843 great-movie-the-adventures-of-robin-hood-1938
tt0106226 great-movie-the-age-of-innocence-1993
tt0053604 great-movie-the-apartment-1960
tt0048473 great-movie-the-apu-trilogy-1959
tt0048956 great-movie-the-apu-trilogy-1959
tt0052572 great-movie-the-apu-trilogy-1959
tt0051980 great-movie-the-ballad-of-narayama-1958
tt0045537 great-movie-the-band-wagon-1953
tt0032234 great-movie-the-bank-dick-1940
tt0058946 great-movie-the-battle-of-algiers-1967
tt0015648 great-movie-the-battleship-potemkin-1925
tt0040522 great-movie-the-bicycle-thief--bicycle-thieves-1949
tt0045555 great-movie-the-big-heat-1953
tt0118715 great-movie-the-big-lebowski-1998
tt0080437 great-movie-the-big-red-one-1980
tt0038355 great-movie-the-big-sleep-1946
tt0004972 great-movie-the-birth-of-a-nation-1915
tt0107358 great-movie-the-blue-kite-1993
tt0050212 great-movie-the-bridge-on-the-river-kwai-1957
tt0010323 great-movie-the-cabinet-of-dr-caligari-1920
tt0018773 great-movie-the-circus-1928
tt0088939 great-movie-the-color-purple-1985
tt0071360 great-movie-the-conversation-1974
tt0095016 great-movie-the-dead-1987
tt0092337 great-movie-the-decalogue-1988
tt0068361 great-movie-the-discreet-charm-of-the-bourgeoisie-1972
tt0046022 great-movie-the-earrings-of-madame-de-1953
tt0056732 great-movie-the-exterminating-angel-1962
tt0018770 great-movie-the-fall-of-the-house-of-usher-1928
tt0014341 great-movie-the-films-of-buster-keaton
tt0015324 great-movie-the-films-of-buster-keaton
tt0015163 great-movie-the-films-of-buster-keaton
tt0016332 great-movie-the-films-of-buster-keaton
tt0015863 great-movie-the-films-of-buster-keaton
tt0016630 great-movie-the-films-of-buster-keaton
tt0017765 great-movie-the-films-of-buster-keaton
tt0019421 great-movie-the-films-of-buster-keaton
tt0018742 great-movie-the-films-of-buster-keaton
tt0061781 great-movie-the-firemens-ball-1968
tt0017925 great-movie-the-general-1927
tt0068646 great-movie-the-godfather-1972
tt0071562 great-movie-the-godfather-part-ii-1974
tt0060196 great-movie-the-good-the-bad-and-the-ugly-1968
tt0032551 great-movie-the-grapes-of-wrath-1940
tt0032553 great-movie-the-great-dictator-1940
tt0252480 great-movie-the-grey-zone-2001
tt0054997 great-movie-the-hustler-1961
tt0049406 great-movie-the-killing-1956
tt0033804 great-movie-the-lady-eve-1941
tt0015064 great-movie-the-last-laugh-1924
tt0067328 great-movie-the-last-picture-show-1971
tt0057091 great-movie-the-leopard-1963
tt0036112 great-movie-the-life-and-death-of-colonel-blimp-1943
tt0045112 great-movie-the-life-of-oharu-1952
tt0070334 great-movie-the-long-goodbye-1973
tt0033870 great-movie-the-maltese-falcon-1941
tt0019130 great-movie-the-man-who-laughs-1928
tt0056217 great-movie-the-man-who-shot-liberty-valance-1962
tt0056218 great-movie-the-manchurian-candidate-1962
tt0079095 great-movie-the-marriage-of-maria-braun-1979
tt0098532 great-movie-the-match-factory-girl-1990
tt0051792 great-movie-the-music-room-1958
tt0048424 great-movie-the-night-of-the-hunter-1955
tt0027752 great-movie-the-only-son-1936
tt0019254 great-movie-the-passion-of-joan-of-arc-1928
tt0016220 great-movie-the-phantom-of-the-opera-1925
tt0237572 great-movie-the-pledge-2001
tt0063462 great-movie-the-producers-1968
tt0040725 great-movie-the-red-shoes-1948
tt0086197 great-movie-the-right-stuff-1983
tt0043972 great-movie-the-river-le-fleuve-1951
tt0031885 great-movie-the-rules-of-the-game-1939
tt0025746 great-movie-the-scarlet-empress-1934
tt0049730 great-movie-the-searchers-1956
tt0047478 great-movie-the-seven-samurai-1954
tt0050976 great-movie-the-seventh-seal-1957
tt0111161 great-movie-the-shawshank-redemption-1994
tt0081505 great-movie-the-shining-1980
tt0102926 great-movie-the-silence-of-the-lambs-1991
tt0051036 great-movie-the-sweet-smell-of-success-1957
tt0169302 great-movie-the-terrorist-2000
tt0025878 great-movie-the-thin-man-1934
tt0041959 great-movie-the-third-man-1949
tt0040897 great-movie-the-treasure-of-the-sierra-madre-1948
tt0058578 great-movie-the-up-documentaries-1985
tt0066356 great-movie-the-up-documentaries-1985
tt0075610 great-movie-the-up-documentaries-1985
tt0088650 great-movie-the-up-documentaries-1985
tt0101254 great-movie-the-up-documentaries-1985
tt0164312 great-movie-the-up-documentaries-1985
tt0473434 great-movie-the-up-documentaries-1985
tt2147134 great-movie-the-up-documentaries-1985
tt0065214 great-movie-the-wild-bunch-1969
tt0032138 great-movie-the-wizard-of-oz-1939
tt0088258 great-movie-this-is-spinal-tap-1984
tt0108394 great-movie-three-colors-trilogy-blue-white-red
tt0111507 great-movie-three-colors-trilogy-blue-white-red
tt0111495 great-movie-three-colors-trilogy-blue-white-red
tt0055499 great-movie-through-a-glass-darkly-1961
tt0046438 great-movie-tokyo-story-1953
tt0027125 great-movie-top-hat-1935
tt0052311 great-movie-touch-of-evil-1958
tt0046451 great-movie-touchez-pas-au-grisbi-1954
tt0025913 great-movie-triumph-of-the-will-1935
tt0023622 great-movie-trouble-in-paradise-1932
tt0046478 great-movie-ugetsu-1953
tt0045274 great-movie-umberto-d-1952
tt0020530 great-movie-un-chien-andalou-1928
tt0105695 great-movie-unforgiven-1992
tt0084654 great-movie-veronika-voss-1982
tt0052357 great-movie-vertigo-1958
tt0055597 great-movie-victim-1961
tt0055601 great-movie-viridiana-1961
tt0056663 great-movie-vivre-sa-vie--my-life-to-live-1963
tt0067959 great-movie-walkabout-1971
tt0055614 great-movie-west-side-story-1961
tt0056687 great-movie-what-ever-happened-to-baby-jane-1962
tt0093191 great-movie-wings-of-desire-1988
tt0057358 great-movie-winter-light-1962
tt0058625 great-movie-woman-in-the-dunes-1964
tt0066580 great-movie-woodstock-1970
tt0067958 great-movie-wr-mysteries-of-the-organism-1971
tt0049966 great-movie-written-on-the-wind-1956
tt0035575 great-movie-yankee-doodle-dandy-1942
tt0063823 great-movie-yellow-submarine-1968
tt0055630 great-movie-yojimbo-1961
tt0042593 in-a-lonely-place-1950
tt0047136 johnny-guitar-1954
tt0101428 la-belle-noiseuse-1991
tt0055082 leon-morin-priest-1961
tt0029192 make-way-for-tomorrow-1937
tt0081176 mon-oncle-damerique-1980
tt0114279 richard-iii-1996-1
tt0053221 rio-bravo-1959
tt0117589 secrets-and-lies-1996-1
tt0014497 souls-for-sale-1923
tt0374546 spring-summer-fall-winter_and-spring-2003
tt0036868 the-best-years-of-our-lives-1946
tt0101765 the-double-life-of-veronique-1991-1
tt0071691 the-enigma-of-kaspar-hauser-1974
tt0100112 the-hairdressers-husband-1990
tt0095497 the-last-temptation-of-christ-1988
tt0057611 the-silence-1963
tt0033152 the-thief-of-bagdad-1940
tt0079182 vengeance-is-mine-2008
tt0243017 waking-life-2001-1
tt0249241 werckmeister-harmonies-2000
tt0094336 withnail-and-i-1987
""".splitlines())

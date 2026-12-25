"""Baza sag i kolekcji filmowych. Same fakty: numery IMDb, tytuły, lata i kolejność.

Zebrane 2026-12-25. Skład i kolejność ułożone ręcznie, a każdy numer sprawdzony w Cinemeta (tytuł, rok, reżyser), więc saga nigdy nie jest
zgadywana z tytułu. Remaki i osobne serie (np. „Planeta małp” z 1968 i ta od 2011) to osobne sagi. Film może należeć do kilku.

_SAGI: klucz|polska nazwa|numery w kolejności premier (+ to film poboczny, np. spin-off)|kolejność wydarzeń, jeśli jest inna niż premier
_FILMY: numer|tytuł|rok|data premiery, tylko od 2026, bo wcześniejsze na pewno już wyszły
"""

_SAGI = """\
star-wars|Gwiezdne wojny|tt0076759 tt0080684 tt0086190 tt0120915 tt0121765 tt0121766 tt2488496 +tt3748528 tt2527336 +tt3778644 tt2527338 +tt30825738 +tt28069611|4,5,6,10,8,1,2,3,12,7,9,11,13
srodziemie|Śródziemie: Hobbit i Władca Pierścieni|tt0120737 tt0167261 tt0167260 tt0903624 tt1170358 tt2310332 +tt14824600|7,4,5,6,1,2,3
harry-potter|Harry Potter|tt0241527 tt0295297 tt0304141 tt0330373 tt0373889 tt0417741 tt0926084 tt1201607|
fantastyczne-zwierzeta|Fantastyczne zwierzęta|tt3183660 tt4123430 tt4123432|
mcu|Filmowe Uniwersum Marvela|tt0371746 tt0800080 tt1228705 tt0800369 tt0458339 tt0848228 tt1300854 tt1981115 tt1843866 tt2015381 tt2395427 tt0478970 tt3498820 tt1211837 tt3896198 tt2250912 tt3501632 tt1825683 tt4154756 tt5095030 tt4154664 tt4154796 tt6320628 tt3480822 tt9376612 tt9032400 tt10872600 tt9419884 tt10648342 tt9114286 tt10954600 tt6791350 tt10676048 tt6263850 tt14513804 tt20969586 tt10676052 tt22084616 tt21357150 tt21361444|5,21,1,3,2,4,6,7,8,9,10,15,11,12,13,24,16,14,18,17,20,19,22,23,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40
avengers|Avengers|tt0848228 tt2395427 tt4154756 tt4154796 tt21357150 tt21361444|
spider-man-raimi|Spider-Man (Tobey Maguire)|tt0145487 tt0316654 tt0413300|
niesamowity-spider-man|Niesamowity Spider-Man|tt0948470 tt1872181|
spider-man-mcu|Spider-Man (Tom Holland)|tt2250912 tt6320628 tt10872600 tt22084616|
spider-verse|Spider-Man: Uniwersum|tt4633694 tt9362722 tt16360004|
venom|Venom|tt1270797 tt7097896 tt16366836|
x-men|X-Men|tt0120903 tt0290334 tt0376994 +tt0458525 tt1270798 +tt1430132 tt1877832 +tt1431045 tt3385516 +tt3315342 +tt5463162 tt6565702 +tt4682266|
deadpool|Deadpool|tt1431045 tt5463162 tt6263850|
blade|Blade|tt0120611 tt0187738 tt0359013|
mroczny-rycerz|Mroczny Rycerz (trylogia Nolana)|tt0372784 tt0468569 tt1345836|
batman|Batman (1989–1997)|tt0096895 tt0103776 tt0112462 tt0118688|
superman|Superman (Christopher Reeve)|tt0078346 tt0081573 tt0086393 tt0094074 +tt0348150|
dceu|Uniwersum DC (2013–2023)|tt0770828 tt2975590 tt1386697 tt0451279 tt0974015 tt1477834 tt0448115 tt7713068 tt7126948 +tt12361974 tt6334354 tt6443346 tt10151854 tt0439572 tt9362930 tt9663764|
joker|Joker|tt7286456 tt11315808|
hellboy|Hellboy|tt0167190 tt0411477|
kick-ass|Kick-Ass|tt1250777 tt1650554|
sin-city|Sin City|tt0401792 tt0458481|
diuna|Diuna|tt1160419 tt15239678 tt31378509|
avatar|Avatar|tt0499549 tt1630029 tt1757678|
matrix|Matrix|tt0133093 tt0234215 tt0242653 tt10838180|
obcy|Obcy|tt0078748 tt0090605 tt0103644 tt0118583 tt1446714 tt2316204 tt18412256|5,6,1,7,2,3,4
predator|Predator|tt0093773 tt0100403 tt1424381 tt3829266 tt11866324 +tt36463894 tt31227572|
obcy-kontra-predator|Obcy kontra Predator|tt0370263 tt0758730|
terminator|Terminator|tt0088247 tt0103064 tt0181852 tt0438488 tt1340138 tt6450804|
powrot-do-przyszlosci|Powrót do przyszłości|tt0088763 tt0096874 tt0099088|
park-jurajski|Park Jurajski|tt0107290 tt0119567 tt0163025 tt0369610 tt4881806 tt8041270 tt31036941|
indiana-jones|Indiana Jones|tt0082971 tt0087469 tt0097576 tt0367882 tt1462764|2,1,3,4,5
piraci-z-karaibow|Piraci z Karaibów|tt0325980 tt0383574 tt0449088 tt1298650 tt1790809|
szybcy-i-wsciekli|Szybcy i wściekli|tt0232500 tt0322259 tt0463985 tt1013752 tt1596343 tt1905041 tt2820852 tt4630562 +tt6806448 tt5433138 tt5433140 tt27550022|1,2,4,5,6,3,7,8,9,10,11,12
mission-impossible|Mission: Impossible|tt0117060 tt0120755 tt0317919 tt1229238 tt2381249 tt4912910 tt9603212 tt9603208|
james-bond|James Bond|tt0055928 tt0057076 tt0058150 tt0059800 tt0062512 tt0064757 tt0066995 tt0070328 tt0071807 tt0076752 tt0079574 tt0082398 tt0086034 tt0090264 tt0093428 tt0097742 tt0113189 tt0120347 tt0143145 tt0246460 tt0381061 tt0830515 tt1074638 tt2379713 tt2382320|
bourne|Jason Bourne|tt0258463 tt0372183 tt0440963 +tt1194173 tt4196776|
john-wick|John Wick|tt2911666 tt4425200 tt6146586 tt10366206 +tt7181546|1,2,3,5,4
szklana-pulapka|Szklana pułapka|tt0095016 tt0099423 tt0112864 tt0337978 tt1606378|
zabojcza-bron|Zabójcza broń|tt0093409 tt0097733 tt0104714 tt0122151|
rambo|Rambo|tt0083944 tt0089880 tt0095956 tt0462499 tt1206885|
rocky|Rocky i Creed|tt0075148 tt0079817 tt0084602 tt0089927 tt0100507 tt0479143 tt3076658 tt6343314 tt11145118|
niezniszczalni|Niezniszczalni|tt1320253 tt1764651 tt2333784 tt3291150|
uprowadzona|Uprowadzona|tt0936501 tt1397280 tt2446042|
transporter|Transporter|tt0293662 tt0388482 tt1129442 +tt2938956|
bez-litosci|Bez litości|tt0455944 tt3766354 tt17024450|
bad-boys|Bad Boys|tt0112442 tt0172156 tt1502397 tt4919268|
gliniarz-z-beverly-hills|Gliniarz z Beverly Hills|tt0086960 tt0092644 tt0109254 tt3083016|
godziny-szczytu|Godziny szczytu|tt0120812 tt0266915 tt0293564|
kingsman|Kingsman|tt2802144 tt4649466 +tt6856242|3,1,2
oceans|Ocean’s Eleven|tt0240772 tt0349903 tt0496806 +tt5164214|
top-gun|Top Gun|tt0092099 tt1745960|
gladiator|Gladiator|tt0172495 tt9218128|
mad-max|Mad Max|tt0079501 tt0082694 tt0089530 tt1392190 +tt12037194|1,2,3,5,4
blade-runner|Łowca androidów|tt0083658 tt1856101|
tron|Tron|tt0084827 tt1104001 tt6604188|
robocop|RoboCop|tt0093870 tt0100502 tt0107978|
faceci-w-czerni|Faceci w czerni|tt0119654 tt0120912 tt1409024 +tt2283336|
transformers|Transformers|tt0418279 tt1055369 tt1399103 tt2109248 tt3371366 +tt4701182 tt5090568|6,7,1,2,3,4,5
planeta-malp|Planeta małp (1968–1973)|tt0063442 tt0065462 tt0067065 tt0068408 tt0069768|
planeta-malp-nowa|Planeta małp (od 2011)|tt1318514 tt2103281 tt3450958 tt11389872|
star-trek|Star Trek|tt0079945 tt0084726 tt0088170 tt0092007 tt0098382 tt0102975 tt0111280 tt0117731 tt0120844 tt0253754|
star-trek-nowy|Star Trek (od 2009)|tt0796366 tt1408101 tt2660888|
igrzyska-smierci|Igrzyska śmierci|tt1392170 tt1951264 tt1951265 tt1951266 +tt10545296 +tt32558705|5,6,1,2,3,4
wiezien-labiryntu|Więzień labiryntu|tt1790864 tt4046784 tt4500922|
niezgodna|Niezgodna|tt1840309 tt2908446 tt3410834|
zmierzch|Zmierzch|tt1099212 tt1259571 tt1325004 tt1324999 tt1673434|
narnia|Opowieści z Narnii|tt0363771 tt0499448 tt0980970|
mumia|Mumia|tt0120616 tt0209163 +tt0277296 tt0859163|3,1,2,4
piecdziesiat-twarzy|Pięćdziesiąt twarzy Greya|tt2322441 tt4465564 tt4477536|
przed-wschodem|Przed wschodem słońca|tt0112471 tt0381681 tt2209418|
bridget-jones|Bridget Jones|tt0243155 tt0317198 tt1473832 tt32063050|
mamma-mia|Mamma Mia!|tt0795421 tt6911608|
ojciec-chrzestny|Ojciec chrzestny|tt0068646 tt0071562 tt0099674|
dolarowa|Trylogia dolarowa|tt0058461 tt0059578 tt0060196|
kill-bill|Kill Bill|tt0266697 tt0378194|
trainspotting|Trainspotting|tt0117951 tt2763304|
sicario|Sicario|tt3397884 tt5052474|
hannibal|Hannibal Lecter|tt0091474 tt0102926 tt0212985 tt0289765 tt0367959|5,1,4,2,3
trzy-kolory|Trzy kolory|tt0108394 tt0111507 tt0111495|
millennium|Millennium|tt1132620 tt1216487 tt1343097|
pusher|Pusher|tt0117407 tt0396184 tt0425379|
zemsta|Trylogia zemsty|tt0310775 tt0364569 tt0451094|
infernal-affairs|Infernal Affairs|tt0338564 tt0369060 tt0374339|2,1,3
raid|Raid|tt1899353 tt2265171|
ip-man|Ip Man|tt1220719 tt1386932 tt2888046 tt2076298|
apu|Trylogia Apu|tt0048473 tt0048956 tt0052572|
cornetto|Trylogia Cornetto|tt0365748 tt0425112 tt1213663|
sherlock-holmes|Sherlock Holmes (Robert Downey Jr.)|tt0988045 tt1515091|
herkules-poirot|Herkules Poirot (Kenneth Branagh)|tt3402236 tt7657566 tt22687790|
na-noze|Na noże|tt8946378 tt11564570 tt14364480|
kod-da-vinci|Kod da Vinci|tt0382625 tt0808151 tt3062096|
niezniszczalny|Niezniszczalny, Split i Glass|tt0217869 tt4972582 tt6823368|
kac-vegas|Kac Vegas|tt1119646 tt1411697 tt1951261|
american-pie|American Pie|tt0163651 tt0252866 tt0328828 tt1605630|
austin-powers|Austin Powers|tt0118655 tt0145660 tt0295178|
naga-bron|Naga broń|tt0095705 tt0102510 tt0110622 +tt3402138|
akademia-policyjna|Akademia policyjna|tt0087928 tt0089822 tt0091777 tt0093756 tt0095882 tt0098105 tt0110857|
kevin|Kevin sam w domu|tt0099785 tt0104431 tt0119303|
pogromcy-duchow|Pogromcy duchów|tt0087332 tt0097428 tt4513678 tt21235248|
jumanji|Jumanji|tt0113497 tt2283362 tt7975244 tt26735127|
noc-w-muzeum|Noc w muzeum|tt0477347 tt1078912 tt2692250|
poznaj-mojego-tate|Poznaj mojego tatę|tt0212338 tt0290002 tt0970866 tt34966140|
straszny-film|Straszny film|tt0175142 tt0257106 tt0306047 tt0362120 tt0795461 tt32093575|
bill-i-ted|Bill i Ted|tt0096928 tt0101452 tt1086064|
legalna-blondynka|Legalna blondynka|tt0250494 tt0333780|
paddington|Paddington|tt1109624 tt4468740 tt5822536|
sonic|Sonic|tt3794354 tt12412888 tt18259086 tt16744566|
super-mario|Super Mario Bros.|tt6718170 tt28650488|
shrek|Shrek|tt0126029 tt0298148 tt0413267 tt0892791 +tt0448694 +tt3915174 tt6113186|
epoka-lodowcowa|Epoka lodowcowa|tt0268380 tt0438097 tt1080016 tt1667889 tt3416828 tt34512981|
madagaskar|Madagaskar|tt0351283 tt0479952 tt1277953 +tt1911658|
toy-story|Toy Story|tt0114709 tt0120363 tt0435761 tt1979376 +tt10298810 tt29355505|
jak-wytresowac-smoka|Jak wytresować smoka|tt0892769 tt1646971 tt2386490|
kung-fu-panda|Kung Fu Panda|tt0441773 tt1302011 tt2267968 tt21692408|
jak-ukrasc-ksiezyc|Minionki rozrabiają i Jak ukraść księżyc|tt1323594 tt1690953 +tt2293640 tt3469046 +tt5113044 tt7510222 +tt32890033|7,3,5,1,2,4,6
hotel-transylwania|Hotel Transylwania|tt0837562 tt2510894 tt5220122 tt9848626|
auta|Auta|tt0317219 tt1216475 tt3606752|
iniemamocni|Iniemamocni|tt0317705 tt3606756|
gdzie-jest-nemo|Gdzie jest Nemo|tt0266543 tt2277860|
potwory-i-spolka|Potwory i spółka|tt0198781 tt1453405|2,1
w-glowie-sie-nie-miesci|W głowie się nie mieści|tt2096673 tt22022452|
kraina-lodu|Kraina lodu|tt2294629 tt4520988 tt26680923|
vaiana|Vaiana|tt3521164 tt13622970|
zwierzogrod|Zwierzogród|tt2948356 tt26443597|
krol-lew|Król Lew|tt0110357 tt0120131 tt0318403|
evangelion|Rebuild of Evangelion|tt0923811 tt0860906 tt0860907 tt2458948|
ghost-in-the-shell|Ghost in the Shell|tt0113568 tt0347246|
halloween|Halloween (1978–2002)|tt0077651 tt0082495 +tt0085636 tt0095271 tt0097474 tt0113253 tt0120694 tt0220506|
halloween-nowe|Halloween (od 2018)|tt1502407 tt10665338 tt10665342|
piatek-trzynastego|Piątek trzynastego|tt0080761 tt0082418 tt0083972 tt0087298 tt0089173 tt0091080 tt0095179 tt0097388 tt0107254 tt0211443 +tt0329101|
koszmar-z-ulicy-wiazow|Koszmar z ulicy Wiązów|tt0087800 tt0089686 tt0093629 tt0095742 tt0097981 tt0101917 tt0111686 +tt0329101|
krzyk|Krzyk|tt0117571 tt0120082 tt0134084 tt1262416 tt11245972 tt17663992 tt27047903|
pila|Piła|tt0387564 tt0432348 tt0489270 tt0890870 tt1132626 tt1233227 tt1477076 tt3348730 +tt10342730 tt21807222|1,10,2,3,4,5,6,7,8,9
obecnosc|Obecność|tt1457767 +tt3322940 tt3065204 +tt5140878 +tt5814060 +tt8350360 tt7069210 +tt10160976 tt22898462|5,4,8,2,1,6,3,7,9
naznaczony|Naznaczony|tt1591095 tt2226417 tt3195644 tt5726086 tt13405778 tt32393988|3,4,1,2,5,6
paranormal-activity|Paranormal Activity|tt1179904 tt1536044 tt1778304 tt2109184 tt2473682 tt2473510 +tt10515988|
oszukac-przeznaczenie|Oszukać przeznaczenie|tt0195714 tt0309593 tt0414982 tt1144884 tt1622979 tt9619824 tt37855651|5,1,2,3,4,6,7
egzorcysta|Egzorcysta|tt0070047 tt0076009 tt0099528 +tt0204313 +tt12921446|
omen|Omen|tt0075005 tt0077394 tt0082377 +tt5672290|4,1,2,3
martwe-zlo|Martwe zło|tt0083907 tt0092991 tt0106308 +tt1288558 +tt13345606 +tt31170389|
zywe-trupy|Żywe trupy George’a Romero|tt0063350 tt0077402 tt0088993 tt0418819 tt0848557 tt1134854|
28-dni|28 dni później|tt0289043 tt0463854 tt10548174 tt32141377|
ciche-miejsce|Ciche miejsce|tt6644200 tt8332922 +tt13433802|3,1,2
to|To|tt1396484 tt7349950|
x-pearl|X, Pearl i MaXXXine|tt13560574 tt18925334 tt22048412|2,1,3
laleczka-chucky|Laleczka Chucky|tt0094862 tt0099253 tt0103956 tt0144120 tt0387575 tt2230358 tt3280262|
hellraiser|Hellraiser|tt0093177 tt0095294 tt0104409 tt0116514|
szczeki|Szczęki|tt0073195 tt0077766 tt0085750 tt0093300|
poltergeist|Duch|tt0084516 tt0091778 tt0095889|
psychoza|Psychoza|tt0054215 tt0086154 tt0091799|
krag|Krąg|tt0298130 tt0377109 +tt0498381|
resident-evil|Resident Evil|tt0120804 tt0318627 tt0432021 tt1220634 tt1855325 tt2592614|
underworld|Underworld|tt0320691 tt0401855 +tt0834001 tt1496025 tt3717252|3,1,2,4,5
noc-oczyszczenia|Noc oczyszczenia|tt2184339 tt2975578 tt4094724 tt6133466 tt10327252|4,1,2,3,5
riddick|Riddick|tt0134847 tt0296572 tt1411250|
monsterverse|MonsterVerse: Godzilla i Kong|tt0831387 tt3731562 tt3741700 tt5034838 tt14539740 tt32561550|2,1,3,4,5,6
pacific-rim|Pacific Rim|tt1663662 tt2557478|
dzien-niepodleglosci|Dzień Niepodległości|tt0116629 tt1628841|
sok-z-zuka|Sok z żuka|tt0094721 tt2049403|
300|300|tt0416449 tt1253863|
olimp-w-ogniu|Olimp w ogniu|tt2302755 tt3300542 tt6189022|
iluzja|Iluzja|tt1670345 tt3110958 tt4712810|
diabel-ubiera-sie|Diabeł ubiera się u Prady|tt0458352 tt33612209|
karate-kid|Karate Kid|tt0087538 tt0091326 tt0097647 +tt0110657 +tt1155076 +tt1674782|
sami-swoi|Sami swoi|tt0062228 tt0071907 tt0077814 +tt27578313|4,1,2,3
psy|Psy|tt0105185 tt0110908 tt10590530|
kogel-mogel|Kogel-mogel|tt0097676 tt0097408 tt9249432 tt15939446|
listy-do-m|Listy do M.|tt1927077 tt5268648 tt7128042 tt13162484 tt21847254 tt34201844|
planeta-singli|Planeta Singli|tt5127398 tt8115282 tt8115320|
vabank|Vabank|tt0083271 tt0090246|
mortal-kombat|Mortal Kombat (od 2021)|tt0293429 tt17490712|
zabawa-w-pochowanego|Zabawa w pochowanego|tt7798634 tt33978029|
m3gan|M3GAN|tt8760708 tt26342662|
usmiechnij-sie|Uśmiechnij się|tt15474916 tt29268110|
terrifier|Terrifier|tt4281724 tt10403420 tt27911000|
czarny-telefon|Czarny telefon|tt7144666 tt29644189|
wicked|Wicked|tt1262426 tt19847976|
ulica-strachu|Ulica strachu|tt6566576 tt9701940 tt9701942 +tt31433402|
magic-mike|Magic Mike|tt1915581 tt2268016 tt16280138|
pitch-perfect|Pitch Perfect|tt1981677 tt2848292 tt4765284|
johnny-english|Johnny English|tt0274166 tt1634122 tt6921996|
jas-fasola|Jaś Fasola|tt0118689 tt0453451|
percy-jackson|Percy Jackson|tt0814255 tt1854564|
zorro|Zorro|tt0120746 tt0386140|
conan|Conan|tt0082198 tt0087078|
krokodyl-dundee|Krokodyl Dundee|tt0090555 tt0092493 tt0231402|
i-kto-to-mowi|I kto to mówi|tt0097778 tt0100050 tt0107438|
duze-dzieci|Duże dzieci|tt1375670 tt2191701|
ted|Ted|tt1637725 tt2637276|
jump-street|21 i 22 Jump Street|tt1232829 tt2294449|
szefowie-wrogowie|Szefowie wrogowie|tt1499658 tt2170439|
zoolander|Zoolander|tt0196229 tt1608290|
legenda-telewizji|Legenda telewizji|tt0357413 tt1229340|
glupi-i-glupszy|Głupi i głupszy|tt0109686 tt2096672|
ace-ventura|Ace Ventura|tt0109040 tt0112281|
red|RED|tt1245526 tt1821694|
jack-reacher|Jack Reacher|tt0790724 tt3393786|
skok-stulecia|Skok stulecia|tt1259528 tt8008948|
mechanik|Mechanik|tt0472399 tt3522806|
adrenalina|Adrenalina|tt0479884 tt1121931|
hostel|Hostel|tt0450278 tt0498353 tt1255916|
cube|Cube|tt0123755 tt0285492 tt0377713|
gremliny|Gremliny rozrabiają|tt0087363 tt0099700|
rec|REC|tt1038988 tt1245112 tt1649444 tt1649443|
zombie-express|Zombie express|tt5700672 tt8850222|
sinister|Sinister|tt1922777 tt2752772|
taxi|Taxi|tt0152930 tt0183869 tt0295721 tt0804540|
asterix|Asterix i Obelix|tt0133385 tt0250223 tt0463872 tt1597522 tt11210390|
rodzina-addamsow|Rodzina Addamsów|tt0101272 tt0106220|
enola-holmes|Enola Holmes|tt7846844 tt14641788 tt32278481|
tyler-rake|Tyler Rake|tt8936646 tt12263384|
old-guard|The Old Guard|tt7556122 tt14961624|
rebel-moon|Rebel Moon|tt14998742 tt23137904|
rio|Rio|tt1436562 tt2357291|
klopsiki|Klopsiki i inne zjawiska pogodowe|tt0844471 tt1985966|
trolle|Trolle|tt1679335 tt6587640 tt14362112|
sing|Sing|tt3470600 tt6467266|
sekretne-zycie|Sekretne życie zwierzaków domowych|tt2709768 tt5113040|
krudowie|Krudowie|tt0481499 tt2850386|
dzieciak-rzadzi|Dzieciak rządzi|tt3874544 tt6932874|
uciekajace-kurczaki|Uciekające kurczaki|tt0120630 tt8337264|
happy-feet|Happy Feet|tt0366548 tt1402488|
aladyn|Aladyn|tt0103639 tt0107952 tt0115491|
samuraj|Trylogia samurajska|tt0047444 tt0048579 tt0049710|
yojimbo|Straż przyboczna i Sanjuro|tt0055630 tt0056443|
dawno-temu-w-chinach|Dawno temu w Chinach|tt0103285 tt0105839 tt0108592|
desperado|Trylogia Mariachi|tt0104815 tt0112851 tt0285823|
maczeta|Maczeta|tt0985694 tt2002718|
clerks|Sprzedawcy|tt0109445 tt0424345 tt11128440|
wall-street|Wall Street|tt0094291 tt1027718|
francuski-lacznik|Francuski łącznik|tt0067116 tt0073018|
brudny-harry|Brudny Harry|tt0066999 tt0070355 tt0074483 tt0086383 tt0094963|
zyczenie-smierci|Życzenie śmierci|tt0071402 tt0082250 tt0089003 tt0092857 tt0109578|
elitarni|Elitarni|tt0861739 tt1555149|
lsnienie|Lśnienie i Doktor Sen|tt0081505 tt5606664|
odyseja|Odyseja kosmiczna|tt0062622 tt0086837|
starship-troopers|Żołnierze kosmosu|tt0120201 tt0367093 tt0844760|
uniwersalny-zolnierz|Uniwersalny żołnierz|tt0105698 tt0176269 tt1288403 tt1659343|
fantastyczna-czworka|Fantastyczna Czwórka (2005–2007)|tt0120667 tt0486576|
u-pana-boga|U Pana Boga|tt0178031 tt1105300 tt1368448|
kiler|Kiler|tt0127626 tt0190506|
pitbull|Pitbull|tt0459505 tt5377604 tt6212346 tt7874378|
batman-pattinson|Batman (Robert Pattinson)|tt1877830 tt19850008|
dcu|Uniwersum DC (od 2025)|tt5950044 tt8814476|
"""

_FILMY = """\
tt0076759|Star Wars: Episode IV - A New Hope|1977|
tt0080684|Star Wars: Episode V - The Empire Strikes Back|1980|
tt0086190|Star Wars: Episode VI - Return of the Jedi|1983|
tt0120915|Star Wars: Episode I - The Phantom Menace|1999|
tt0121765|Star Wars: Episode II - Attack of the Clones|2002|
tt0121766|Star Wars: Episode III - Revenge of the Sith|2005|
tt2488496|Star Wars: Episode VII - The Force Awakens|2015|
tt3748528|Rogue One: A Star Wars Story|2016|
tt2527336|Star Wars: Episode VIII - The Last Jedi|2017|
tt3778644|Solo: A Star Wars Story|2018|
tt2527338|Star Wars: Episode IX - The Rise of Skywalker|2019|
tt30825738|Star Wars: The Mandalorian and Grogu|2026|2026-05-22
tt28069611|Star Wars: Starfighter|2027|
tt0120737|The Lord of the Rings: The Fellowship of the Ring|2001|
tt0167261|The Lord of the Rings: The Two Towers|2002|
tt0167260|The Lord of the Rings: The Return of the King|2003|
tt0903624|The Hobbit: An Unexpected Journey|2012|
tt1170358|The Hobbit: The Desolation of Smaug|2013|
tt2310332|The Hobbit: The Battle of the Five Armies|2014|
tt14824600|The Lord of the Rings: The War of the Rohirrim|2024|
tt0241527|Harry Potter and the Sorcerer's Stone|2001|
tt0295297|Harry Potter and the Chamber of Secrets|2002|
tt0304141|Harry Potter and the Prisoner of Azkaban|2004|
tt0330373|Harry Potter and the Goblet of Fire|2005|
tt0373889|Harry Potter and the Order of the Phoenix|2007|
tt0417741|Harry Potter and the Half-Blood Prince|2009|
tt0926084|Harry Potter and the Deathly Hallows: Part 1|2010|
tt1201607|Harry Potter and the Deathly Hallows: Part 2|2011|
tt3183660|Fantastic Beasts and Where to Find Them|2016|
tt4123430|Fantastic Beasts: The Crimes of Grindelwald|2018|
tt4123432|Fantastic Beasts: The Secrets of Dumbledore|2022|
tt0371746|Iron Man|2008|
tt0800080|The Incredible Hulk|2008|
tt1228705|Iron Man 2|2010|
tt0800369|Thor|2011|
tt0458339|Captain America: The First Avenger|2011|
tt0848228|The Avengers|2012|
tt1300854|Iron Man 3|2013|
tt1981115|Thor: The Dark World|2013|
tt1843866|Captain America: The Winter Soldier|2014|
tt2015381|Guardians of the Galaxy|2014|
tt2395427|Avengers: Age of Ultron|2015|
tt0478970|Ant-Man|2015|
tt3498820|Captain America: Civil War|2016|
tt1211837|Doctor Strange|2016|
tt3896198|Guardians of the Galaxy: Vol. 2|2017|
tt2250912|Spider-Man: Homecoming|2017|
tt3501632|Thor: Ragnarok|2017|
tt1825683|Black Panther|2018|
tt4154756|Avengers: Infinity War|2018|
tt5095030|Ant-Man and the Wasp|2018|
tt4154664|Captain Marvel|2019|
tt4154796|Avengers: Endgame|2019|
tt6320628|Spider-Man: Far from Home|2019|
tt3480822|Black Widow|2021|
tt9376612|Shang-Chi and the Legend of the Ten Rings|2021|
tt9032400|Eternals|2021|
tt10872600|Spider-Man: No Way Home|2021|
tt9419884|Doctor Strange in the Multiverse of Madness|2022|
tt10648342|Thor: Love and Thunder|2022|
tt9114286|Black Panther: Wakanda Forever|2022|
tt10954600|Ant-Man and the Wasp: Quantumania|2023|
tt6791350|Guardians of the Galaxy Vol. 3|2023|
tt10676048|The Marvels|2023|
tt6263850|Deadpool & Wolverine|2024|
tt14513804|Captain America: Brave New World|2025|
tt20969586|Thunderbolts*|2025|
tt10676052|The Fantastic Four: First Steps|2025|
tt22084616|Spider-Man: Brand New Day|2026|2026-07-31
tt21357150|Avengers: Doomsday|2026|2026-12-18
tt21361444|Avengers: Secret Wars|2027|2027-12-17
tt0145487|Spider-Man|2002|
tt0316654|Spider-Man 2|2004|
tt0413300|Spider-Man 3|2007|
tt0948470|The Amazing Spider-Man|2012|
tt1872181|The Amazing Spider-Man 2|2014|
tt4633694|Spider-Man: Into the Spider-Verse|2018|
tt9362722|Spider-Man: Across the Spider-Verse|2023|
tt16360004|Spider-Man: Beyond the Spider-Verse|2027|2027-06-20
tt1270797|Venom|2018|
tt7097896|Venom: Let There Be Carnage|2021|
tt16366836|Venom: The Last Dance|2024|
tt0120903|X-Men|2000|
tt0290334|X2: X-Men United|2003|
tt0376994|X-Men: The Last Stand|2006|
tt0458525|X-Men Origins: Wolverine|2009|
tt1270798|X-Men: First Class|2011|
tt1430132|The Wolverine|2013|
tt1877832|X-Men: Days of Future Past|2014|
tt1431045|Deadpool|2016|
tt3385516|X-Men: Apocalypse|2016|
tt3315342|Logan|2017|
tt5463162|Deadpool 2|2018|
tt6565702|X-Men: Dark Phoenix|2019|
tt4682266|The New Mutants|2020|
tt0120611|Blade|1998|
tt0187738|Blade II|2002|
tt0359013|Blade: Trinity|2004|
tt0372784|Batman Begins|2005|
tt0468569|The Dark Knight|2008|
tt1345836|The Dark Knight Rises|2012|
tt0096895|Batman|1989|
tt0103776|Batman Returns|1992|
tt0112462|Batman Forever|1995|
tt0118688|Batman & Robin|1997|
tt0078346|Superman|1978|
tt0081573|Superman II|1980|
tt0086393|Superman III|1983|
tt0094074|Superman IV: The Quest for Peace|1987|
tt0348150|Superman Returns|2006|
tt0770828|Man of Steel|2013|
tt2975590|Batman v Superman: Dawn of Justice|2016|
tt1386697|Suicide Squad|2016|
tt0451279|Wonder Woman|2017|
tt0974015|Justice League|2017|
tt1477834|Aquaman|2018|
tt0448115|Shazam!|2019|
tt7713068|Birds of Prey and the Fantabulous Emancipation of One Harley Quinn|2020|
tt7126948|Wonder Woman 1984|2020|
tt12361974|Zack Snyder's Justice League|2021|
tt6334354|The Suicide Squad|2021|
tt6443346|Black Adam|2022|
tt10151854|Shazam! Fury of the Gods|2023|
tt0439572|The Flash|2023|
tt9362930|Blue Beetle|2023|
tt9663764|Aquaman and the Lost Kingdom|2023|
tt7286456|Joker|2019|
tt11315808|Joker: Folie à Deux|2024|
tt0167190|Hellboy|2004|
tt0411477|Hellboy II: The Golden Army|2008|
tt1250777|Kick-Ass|2010|
tt1650554|Kick-Ass 2|2013|
tt0401792|Sin City|2005|
tt0458481|Sin City: A Dame to Kill For|2014|
tt1160419|Dune|2021|
tt15239678|Dune: Part Two|2024|
tt31378509|Dune: Part Three|2026|2026-12-18
tt0499549|Avatar|2009|
tt1630029|Avatar: The Way of Water|2022|
tt1757678|Avatar: Fire and Ash|2025|
tt0133093|The Matrix|1999|
tt0234215|The Matrix Reloaded|2003|
tt0242653|The Matrix Revolutions|2003|
tt10838180|The Matrix Resurrections|2021|
tt0078748|Alien|1979|
tt0090605|Aliens|1986|
tt0103644|Alien³|1992|
tt0118583|Alien: Resurrection|1997|
tt1446714|Prometheus|2012|
tt2316204|Alien: Covenant|2017|
tt18412256|Alien: Romulus|2024|
tt0093773|Predator|1987|
tt0100403|Predator 2|1990|
tt1424381|Predators|2010|
tt3829266|The Predator|2018|
tt11866324|Prey|2022|
tt36463894|Predator: Killer of Killers|2025|
tt31227572|Predator: Badlands|2025|
tt0370263|Alien vs. Predator|2004|
tt0758730|Aliens vs. Predator: Requiem|2007|
tt0088247|The Terminator|1984|
tt0103064|Terminator 2: Judgment Day|1991|
tt0181852|Terminator 3: Rise of the Machines|2003|
tt0438488|Terminator Salvation|2009|
tt1340138|Terminator Genisys|2015|
tt6450804|Terminator: Dark Fate|2019|
tt0088763|Back to the Future|1985|
tt0096874|Back to the Future Part II|1989|
tt0099088|Back to the Future Part III|1990|
tt0107290|Jurassic Park|1993|
tt0119567|The Lost World: Jurassic Park|1997|
tt0163025|Jurassic Park III|2001|
tt0369610|Jurassic World|2015|
tt4881806|Jurassic World: Fallen Kingdom|2018|
tt8041270|Jurassic World: Dominion|2022|
tt31036941|Jurassic World: Rebirth|2025|
tt0082971|Raiders of the Lost Ark|1981|
tt0087469|Indiana Jones and the Temple of Doom|1984|
tt0097576|Indiana Jones and the Last Crusade|1989|
tt0367882|Indiana Jones and the Kingdom of the Crystal Skull|2008|
tt1462764|Indiana Jones and the Dial of Destiny|2023|
tt0325980|Pirates of the Caribbean: The Curse of the Black Pearl|2003|
tt0383574|Pirates of the Caribbean: Dead Man's Chest|2006|
tt0449088|Pirates of the Caribbean: At World's End|2007|
tt1298650|Pirates of the Caribbean: On Stranger Tides|2011|
tt1790809|Pirates of the Caribbean: Dead Men Tell No Tales|2017|
tt0232500|The Fast and the Furious|2001|
tt0322259|2 Fast 2 Furious|2003|
tt0463985|The Fast and the Furious: Tokyo Drift|2006|
tt1013752|Fast & Furious|2009|
tt1596343|Fast Five|2011|
tt1905041|Fast & Furious 6|2013|
tt2820852|Furious 7|2015|
tt4630562|The Fate of the Furious|2017|
tt6806448|Fast & Furious Presents: Hobbs & Shaw|2019|
tt5433138|F9: The Fast Saga|2021|
tt5433140|Fast X|2023|
tt27550022|Fast Forever|2028|2028-03-17
tt0117060|Mission: Impossible|1996|
tt0120755|Mission: Impossible II|2000|
tt0317919|Mission: Impossible III|2006|
tt1229238|Mission: Impossible - Ghost Protocol|2011|
tt2381249|Mission: Impossible - Rogue Nation|2015|
tt4912910|Mission: Impossible - Fallout|2018|
tt9603212|Mission: Impossible - Dead Reckoning Part One|2023|
tt9603208|Mission: Impossible - The Final Reckoning|2025|
tt0055928|Dr. No|1962|
tt0057076|From Russia with Love|1963|
tt0058150|Goldfinger|1964|
tt0059800|Thunderball|1965|
tt0062512|You Only Live Twice|1967|
tt0064757|On Her Majesty's Secret Service|1969|
tt0066995|Diamonds Are Forever|1971|
tt0070328|Live and Let Die|1973|
tt0071807|The Man with the Golden Gun|1974|
tt0076752|The Spy Who Loved Me|1977|
tt0079574|Moonraker|1979|
tt0082398|For Your Eyes Only|1981|
tt0086034|Octopussy|1983|
tt0090264|A View to a Kill|1985|
tt0093428|The Living Daylights|1987|
tt0097742|Licence to Kill|1989|
tt0113189|GoldenEye|1995|
tt0120347|Tomorrow Never Dies|1997|
tt0143145|The World Is Not Enough|1999|
tt0246460|Die Another Day|2002|
tt0381061|Casino Royale|2006|
tt0830515|Quantum of Solace|2008|
tt1074638|Skyfall|2012|
tt2379713|Spectre|2015|
tt2382320|No Time to Die|2021|
tt0258463|The Bourne Identity|2002|
tt0372183|The Bourne Supremacy|2004|
tt0440963|The Bourne Ultimatum|2007|
tt1194173|The Bourne Legacy|2012|
tt4196776|Jason Bourne|2016|
tt2911666|John Wick|2014|
tt4425200|John Wick: Chapter 2|2017|
tt6146586|John Wick: Chapter 3 - Parabellum|2019|
tt10366206|John Wick: Chapter 4|2023|
tt7181546|Ballerina|2025|
tt0095016|Die Hard|1988|
tt0099423|Die Hard 2|1990|
tt0112864|Die Hard with a Vengeance|1995|
tt0337978|Live Free or Die Hard|2007|
tt1606378|A Good Day to Die Hard|2013|
tt0093409|Lethal Weapon|1987|
tt0097733|Lethal Weapon 2|1989|
tt0104714|Lethal Weapon 3|1992|
tt0122151|Lethal Weapon 4|1998|
tt0083944|First Blood|1982|
tt0089880|Rambo: First Blood Part II|1985|
tt0095956|Rambo III|1988|
tt0462499|Rambo|2008|
tt1206885|Rambo: Last Blood|2019|
tt0075148|Rocky|1976|
tt0079817|Rocky II|1979|
tt0084602|Rocky III|1982|
tt0089927|Rocky IV|1985|
tt0100507|Rocky V|1990|
tt0479143|Rocky Balboa|2006|
tt3076658|Creed|2015|
tt6343314|Creed II|2018|
tt11145118|Creed III|2023|
tt1320253|The Expendables|2010|
tt1764651|The Expendables 2|2012|
tt2333784|The Expendables 3|2014|
tt3291150|The Expendables 4|2023|
tt0936501|Taken|2008|
tt1397280|Taken 2|2012|
tt2446042|Taken 3|2014|
tt0293662|The Transporter|2002|
tt0388482|Transporter 2|2005|
tt1129442|Transporter 3|2008|
tt2938956|The Transporter Refueled|2015|
tt0455944|The Equalizer|2014|
tt3766354|The Equalizer 2|2018|
tt17024450|The Equalizer 3|2023|
tt0112442|Bad Boys|1995|
tt0172156|Bad Boys II|2003|
tt1502397|Bad Boys for Life|2020|
tt4919268|Bad Boys: Ride or Die|2024|
tt0086960|Beverly Hills Cop|1984|
tt0092644|Beverly Hills Cop II|1987|
tt0109254|Beverly Hills Cop III|1994|
tt3083016|Beverly Hills Cop: Axel F|2024|
tt0120812|Rush Hour|1998|
tt0266915|Rush Hour 2|2001|
tt0293564|Rush Hour 3|2007|
tt2802144|Kingsman: The Secret Service|2014|
tt4649466|Kingsman: The Golden Circle|2017|
tt6856242|The King's Man|2021|
tt0240772|Ocean's Eleven|2001|
tt0349903|Ocean's Twelve|2004|
tt0496806|Ocean's Thirteen|2007|
tt5164214|Ocean's Eight|2018|
tt0092099|Top Gun|1986|
tt1745960|Top Gun: Maverick|2022|
tt0172495|Gladiator|2000|
tt9218128|Gladiator II|2024|
tt0079501|Mad Max|1979|
tt0082694|Mad Max 2: The Road Warrior|1981|
tt0089530|Mad Max: Beyond Thunderdome|1985|
tt1392190|Mad Max: Fury Road|2015|
tt12037194|Furiosa: A Mad Max Saga|2024|
tt0083658|Blade Runner|1982|
tt1856101|Blade Runner 2049|2017|
tt0084827|Tron|1982|
tt1104001|Tron: Legacy|2010|
tt6604188|Tron: Ares|2025|
tt0093870|RoboCop|1987|
tt0100502|RoboCop 2|1990|
tt0107978|RoboCop 3|1993|
tt0119654|Men in Black|1997|
tt0120912|Men in Black II|2002|
tt1409024|Men in Black 3|2012|
tt2283336|Men in Black: International|2019|
tt0418279|Transformers|2007|
tt1055369|Transformers: Revenge of the Fallen|2009|
tt1399103|Transformers: Dark of the Moon|2011|
tt2109248|Transformers: Age of Extinction|2014|
tt3371366|Transformers: The Last Knight|2017|
tt4701182|Bumblebee|2018|
tt5090568|Transformers: Rise of the Beasts|2023|
tt0063442|Planet of the Apes|1968|
tt0065462|Beneath the Planet of the Apes|1970|
tt0067065|Escape from the Planet of the Apes|1971|
tt0068408|Conquest of the Planet of the Apes|1972|
tt0069768|Battle for the Planet of the Apes|1973|
tt1318514|Rise of the Planet of the Apes|2011|
tt2103281|Dawn of the Planet of the Apes|2014|
tt3450958|War for the Planet of the Apes|2017|
tt11389872|Kingdom of the Planet of the Apes|2024|
tt0079945|Star Trek: The Motion Picture|1979|
tt0084726|Star Trek II: The Wrath of Khan|1982|
tt0088170|Star Trek III: The Search for Spock|1984|
tt0092007|Star Trek IV: The Voyage Home|1986|
tt0098382|Star Trek V: The Final Frontier|1989|
tt0102975|Star Trek VI: The Undiscovered Country|1991|
tt0111280|Star Trek: Generations|1994|
tt0117731|Star Trek: First Contact|1996|
tt0120844|Star Trek: Insurrection|1998|
tt0253754|Star Trek: Nemesis|2002|
tt0796366|Star Trek|2009|
tt1408101|Star Trek Into Darkness|2013|
tt2660888|Star Trek Beyond|2016|
tt1392170|The Hunger Games|2012|
tt1951264|The Hunger Games: Catching Fire|2013|
tt1951265|The Hunger Games: Mockingjay - Part 1|2014|
tt1951266|The Hunger Games: Mockingjay - Part 2|2015|
tt10545296|The Hunger Games: The Ballad of Songbirds & Snakes|2023|
tt32558705|The Hunger Games: Sunrise on the Reaping|2026|2026-11-20
tt1790864|The Maze Runner|2014|
tt4046784|Maze Runner: The Scorch Trials|2015|
tt4500922|Maze Runner: The Death Cure|2018|
tt1840309|Divergent|2014|
tt2908446|The Divergent Series: Insurgent|2015|
tt3410834|The Divergent Series: Allegiant|2016|
tt1099212|Twilight|2008|
tt1259571|The Twilight Saga: New Moon|2009|
tt1325004|The Twilight Saga: Eclipse|2010|
tt1324999|The Twilight Saga: Breaking Dawn - Part 1|2011|
tt1673434|The Twilight Saga: Breaking Dawn - Part 2|2012|
tt0363771|The Chronicles of Narnia: The Lion, the Witch and the Wardrobe|2005|
tt0499448|The Chronicles of Narnia: Prince Caspian|2008|
tt0980970|The Chronicles of Narnia: The Voyage of the Dawn Treader|2010|
tt0120616|The Mummy|1999|
tt0209163|The Mummy Returns|2001|
tt0277296|The Scorpion King|2002|
tt0859163|The Mummy: Tomb of the Dragon Emperor|2008|
tt2322441|Fifty Shades of Grey|2015|
tt4465564|Fifty Shades Darker|2017|
tt4477536|Fifty Shades Freed|2018|
tt0112471|Before Sunrise|1995|
tt0381681|Before Sunset|2004|
tt2209418|Before Midnight|2013|
tt0243155|Bridget Jones's Diary|2001|
tt0317198|Bridget Jones: The Edge of Reason|2004|
tt1473832|Bridget Jones's Baby|2016|
tt32063050|Bridget Jones: Mad About the Boy|2025|
tt0795421|Mamma Mia!|2008|
tt6911608|Mamma Mia! Here We Go Again|2018|
tt0068646|The Godfather|1972|
tt0071562|The Godfather Part II|1974|
tt0099674|The Godfather Part III|1990|
tt0058461|A Fistful of Dollars|1964|
tt0059578|For a Few Dollars More|1965|
tt0060196|The Good, the Bad and the Ugly|1966|
tt0266697|Kill Bill: Vol. 1|2003|
tt0378194|Kill Bill: Vol. 2|2004|
tt0117951|Trainspotting|1996|
tt2763304|T2 Trainspotting|2017|
tt3397884|Sicario|2015|
tt5052474|Sicario: Day of the Soldado|2018|
tt0091474|Manhunter|1986|
tt0102926|The Silence of the Lambs|1991|
tt0212985|Hannibal|2001|
tt0289765|Red Dragon|2002|
tt0367959|Hannibal Rising|2007|
tt0108394|Three Colors: Blue|1993|
tt0111507|Three Colors: White|1994|
tt0111495|Three Colors: Red|1994|
tt1132620|The Girl with the Dragon Tattoo|2009|
tt1216487|The Girl Who Played with Fire|2009|
tt1343097|The Girl Who Kicked the Hornet's Nest|2009|
tt0117407|Pusher|1996|
tt0396184|Pusher II|2004|
tt0425379|Pusher III|2005|
tt0310775|Sympathy for Mr. Vengeance|2002|
tt0364569|Oldboy|2003|
tt0451094|Sympathy for Lady Vengeance|2005|
tt0338564|Infernal Affairs|2002|
tt0369060|Infernal Affairs II|2003|
tt0374339|Infernal Affairs III|2003|
tt1899353|The Raid: Redemption|2011|
tt2265171|The Raid 2|2014|
tt1220719|Ip Man|2008|
tt1386932|Ip Man 2|2010|
tt2888046|Ip Man 3|2015|
tt2076298|Ip Man 4: The Finale|2019|
tt0048473|Pather Panchali|1955|
tt0048956|Aparajito|1956|
tt0052572|The World of Apu|1959|
tt0365748|Shaun of the Dead|2004|
tt0425112|Hot Fuzz|2007|
tt1213663|The World's End|2013|
tt0988045|Sherlock Holmes|2009|
tt1515091|Sherlock Holmes: A Game of Shadows|2011|
tt3402236|Murder on the Orient Express|2017|
tt7657566|Death on the Nile|2022|
tt22687790|A Haunting in Venice|2023|
tt8946378|Knives Out|2019|
tt11564570|Glass Onion|2022|
tt14364480|Wake Up Dead Man|2025|
tt0382625|The Da Vinci Code|2006|
tt0808151|Angels & Demons|2009|
tt3062096|Inferno|2016|
tt0217869|Unbreakable|2000|
tt4972582|Split|2016|
tt6823368|Glass|2019|
tt1119646|The Hangover|2009|
tt1411697|The Hangover Part II|2011|
tt1951261|The Hangover Part III|2013|
tt0163651|American Pie|1999|
tt0252866|American Pie 2|2001|
tt0328828|American Wedding|2003|
tt1605630|American Reunion|2012|
tt0118655|Austin Powers: International Man of Mystery|1997|
tt0145660|Austin Powers: The Spy Who Shagged Me|1999|
tt0295178|Austin Powers in Goldmember|2002|
tt0095705|The Naked Gun: From the Files of Police Squad!|1988|
tt0102510|The Naked Gun 2½: The Smell of Fear|1991|
tt0110622|Naked Gun 33 1/3: The Final Insult|1994|
tt3402138|The Naked Gun|2025|
tt0087928|Police Academy|1984|
tt0089822|Police Academy 2: Their First Assignment|1985|
tt0091777|Police Academy 3: Back in Training|1986|
tt0093756|Police Academy 4: Citizens on Patrol|1987|
tt0095882|Police Academy 5: Assignment: Miami Beach|1988|
tt0098105|Police Academy 6: City Under Siege|1989|
tt0110857|Police Academy: Mission to Moscow|1994|
tt0099785|Home Alone|1990|
tt0104431|Home Alone 2: Lost in New York|1992|
tt0119303|Home Alone 3|1997|
tt0087332|Ghostbusters|1984|
tt0097428|Ghostbusters II|1989|
tt4513678|Ghostbusters: Afterlife|2021|
tt21235248|Ghostbusters: Frozen Empire|2024|
tt0113497|Jumanji|1995|
tt2283362|Jumanji: Welcome to the Jungle|2017|
tt7975244|Jumanji: The Next Level|2019|
tt26735127|Jumanji: Open World|2026|2026-12-25
tt0477347|Night at the Museum|2006|
tt1078912|Night at the Museum: Battle of the Smithsonian|2009|
tt2692250|Night at the Museum: Secret of the Tomb|2014|
tt0212338|Meet the Parents|2000|
tt0290002|Meet the Fockers|2004|
tt0970866|Little Fockers|2010|
tt34966140|Focker-In-Law|2026|2026-11-25
tt0175142|Scary Movie|2000|
tt0257106|Scary Movie 2|2001|
tt0306047|Scary Movie 3|2003|
tt0362120|Scary Movie 4|2006|
tt0795461|Scary Movie 5|2013|
tt32093575|Scary Movie|2026|2026-06-05
tt0096928|Bill & Ted's Excellent Adventure|1989|
tt0101452|Bill & Ted's Bogus Journey|1991|
tt1086064|Bill & Ted Face the Music|2020|
tt0250494|Legally Blonde|2001|
tt0333780|Legally Blonde 2: Red, White & Blonde|2003|
tt1109624|Paddington|2014|
tt4468740|Paddington 2|2017|
tt5822536|Paddington in Peru|2024|
tt3794354|Sonic the Hedgehog|2020|
tt12412888|Sonic the Hedgehog 2|2022|
tt18259086|Sonic the Hedgehog 3|2024|
tt16744566|Sonic the Hedgehog 4|2027|
tt6718170|The Super Mario Bros. Movie|2023|
tt28650488|The Super Mario Galaxy Movie|2026|2026-04-01
tt0126029|Shrek|2001|
tt0298148|Shrek 2|2004|
tt0413267|Shrek the Third|2007|
tt0892791|Shrek Forever After|2010|
tt0448694|Puss in Boots|2011|
tt3915174|Puss in Boots: The Last Wish|2022|
tt6113186|Shrek 5|2027|2027-06-30
tt0268380|Ice Age|2002|
tt0438097|Ice Age: The Meltdown|2006|
tt1080016|Ice Age: Dawn of the Dinosaurs|2009|
tt1667889|Ice Age: Continental Drift|2012|
tt3416828|Ice Age: Collision Course|2016|
tt34512981|Ice Age: Boiling Point|2027|
tt0351283|Madagascar|2005|
tt0479952|Madagascar: Escape 2 Africa|2008|
tt1277953|Madagascar 3: Europe's Most Wanted|2012|
tt1911658|Penguins of Madagascar|2014|
tt0114709|Toy Story|1995|
tt0120363|Toy Story 2|1999|
tt0435761|Toy Story 3|2010|
tt1979376|Toy Story 4|2019|
tt10298810|Lightyear|2022|
tt29355505|Toy Story 5|2026|2026-06-19
tt0892769|How to Train Your Dragon|2010|
tt1646971|How to Train Your Dragon 2|2014|
tt2386490|How to Train Your Dragon: The Hidden World|2019|
tt0441773|Kung Fu Panda|2008|
tt1302011|Kung Fu Panda 2|2011|
tt2267968|Kung Fu Panda 3|2016|
tt21692408|Kung Fu Panda 4|2024|
tt1323594|Despicable Me|2010|
tt1690953|Despicable Me 2|2013|
tt2293640|Minions|2015|
tt3469046|Despicable Me 3|2017|
tt5113044|Minions: The Rise of Gru|2022|
tt7510222|Despicable Me 4|2024|
tt32890033|Minions & Monsters|2026|2026-07-01
tt0837562|Hotel Transylvania|2012|
tt2510894|Hotel Transylvania 2|2015|
tt5220122|Hotel Transylvania 3: Summer Vacation|2018|
tt9848626|Hotel Transylvania 4: Transformania|2022|
tt0317219|Cars|2006|
tt1216475|Cars 2|2011|
tt3606752|Cars 3|2017|
tt0317705|The Incredibles|2004|
tt3606756|Incredibles 2|2018|
tt0266543|Finding Nemo|2003|
tt2277860|Finding Dory|2016|
tt0198781|Monsters, Inc.|2001|
tt1453405|Monsters University|2013|
tt2096673|Inside Out|2015|
tt22022452|Inside Out 2|2024|
tt2294629|Frozen|2013|
tt4520988|Frozen II|2019|
tt26680923|Frozen III|2027|
tt3521164|Moana|2016|
tt13622970|Moana 2|2024|
tt2948356|Zootopia|2016|
tt26443597|Zootopia 2|2025|
tt0110357|The Lion King|1994|
tt0120131|The Lion King 2: Simba's Pride|1998|
tt0318403|The Lion King 3: Hakuna Matata|2004|
tt0923811|Evangelion: 1.0 You Are (Not) Alone|2007|
tt0860906|Evangelion: 2.0 You Can (Not) Advance|2009|
tt0860907|Evangelion: 3.0 You Can (Not) Redo|2012|
tt2458948|Evangelion: 3.0+1.0 Thrice Upon a Time|2021|
tt0113568|Ghost in the Shell|1995|
tt0347246|Ghost in the Shell 2: Innocence|2004|
tt0077651|Halloween|1978|
tt0082495|Halloween II|1981|
tt0085636|Halloween III: Season of the Witch|1982|
tt0095271|Halloween 4: The Return of Michael Myers|1988|
tt0097474|Halloween 5: The Revenge of Michael Myers|1989|
tt0113253|Halloween: The Curse of Michael Myers|1995|
tt0120694|Halloween H20: 20 Years Later|1998|
tt0220506|Halloween: Resurrection|2002|
tt1502407|Halloween|2018|
tt10665338|Halloween Kills|2021|
tt10665342|Halloween Ends|2022|
tt0080761|Friday the 13th|1980|
tt0082418|Friday the 13th: Part 2|1981|
tt0083972|Friday the 13th: Part 3|1982|
tt0087298|Friday the 13th: The Final Chapter|1984|
tt0089173|Friday the 13th: A New Beginning|1985|
tt0091080|Friday the 13th Part VI: Jason Lives|1986|
tt0095179|Friday the 13th: The New Blood|1988|
tt0097388|Friday the 13th Part VIII: Jason Takes Manhattan|1989|
tt0107254|Jason Goes to Hell: The Final Friday|1993|
tt0211443|Jason X|2001|
tt0329101|Freddy vs. Jason|2003|
tt0087800|A Nightmare on Elm Street|1984|
tt0089686|A Nightmare on Elm Street Part 2: Freddy's Revenge|1985|
tt0093629|A Nightmare on Elm Street 3: Dream Warriors|1987|
tt0095742|A Nightmare on Elm Street 4: The Dream Master|1988|
tt0097981|A Nightmare on Elm Street: The Dream Child|1989|
tt0101917|Freddy's Dead: The Final Nightmare|1991|
tt0111686|New Nightmare|1994|
tt0117571|Scream|1996|
tt0120082|Scream 2|1997|
tt0134084|Scream 3|2000|
tt1262416|Scream 4|2011|
tt11245972|Scream|2022|
tt17663992|Scream VI|2023|
tt27047903|Scream 7|2026|2026-02-27
tt0387564|Saw|2004|
tt0432348|Saw II|2005|
tt0489270|Saw III|2006|
tt0890870|Saw IV|2007|
tt1132626|Saw V|2008|
tt1233227|Saw VI|2009|
tt1477076|Saw 3D|2010|
tt3348730|Jigsaw|2017|
tt10342730|Spiral|2021|
tt21807222|Saw X|2023|
tt1457767|The Conjuring|2013|
tt3322940|Annabelle|2014|
tt3065204|The Conjuring 2|2016|
tt5140878|Annabelle: Creation|2017|
tt5814060|The Nun|2018|
tt8350360|Annabelle Comes Home|2019|
tt7069210|The Conjuring: The Devil Made Me Do It|2021|
tt10160976|The Nun II|2023|
tt22898462|The Conjuring: Last Rites|2025|
tt1591095|Insidious|2010|
tt2226417|Insidious: Chapter 2|2013|
tt3195644|Insidious: Chapter 3|2015|
tt5726086|Insidious: The Last Key|2018|
tt13405778|Insidious: The Red Door|2023|
tt32393988|Insidious: Out of the Further|2026|2026-08-21
tt1179904|Paranormal Activity|2007|
tt1536044|Paranormal Activity 2|2010|
tt1778304|Paranormal Activity 3|2011|
tt2109184|Paranormal Activity 4|2012|
tt2473682|Paranormal Activity: The Marked Ones|2014|
tt2473510|Paranormal Activity: The Ghost Dimension|2015|
tt10515988|Paranormal Activity: Next of Kin|2021|
tt0195714|Final Destination|2000|
tt0309593|Final Destination 2|2003|
tt0414982|Final Destination 3|2006|
tt1144884|The Final Destination|2009|
tt1622979|Final Destination 5|2011|
tt9619824|Final Destination: Bloodlines|2025|
tt37855651|Final Destination 7|2028|
tt0070047|The Exorcist|1973|
tt0076009|Exorcist II: The Heretic|1977|
tt0099528|The Exorcist III|1990|
tt0204313|Exorcist: The Beginning|2004|
tt12921446|The Exorcist: Believer|2023|
tt0075005|The Omen|1976|
tt0077394|Damien: Omen II|1978|
tt0082377|The Final Conflict|1981|
tt5672290|The First Omen|2024|
tt0083907|The Evil Dead|1981|
tt0092991|Evil Dead II|1987|
tt0106308|Army of Darkness|1992|
tt1288558|Evil Dead|2013|
tt13345606|Evil Dead Rise|2023|
tt31170389|Evil Dead Burn|2026|2026-07-10
tt0063350|Night of the Living Dead|1968|
tt0077402|Dawn of the Dead|1978|
tt0088993|Day of the Dead|1985|
tt0418819|Land of the Dead|2005|
tt0848557|Diary of the Dead|2007|
tt1134854|Survival of the Dead|2009|
tt0289043|28 Days Later|2002|
tt0463854|28 Weeks Later|2007|
tt10548174|28 Years Later|2025|
tt32141377|28 Years Later: The Bone Temple|2026|2026-01-16
tt6644200|A Quiet Place|2018|
tt8332922|A Quiet Place Part II|2020|
tt13433802|A Quiet Place: Day One|2024|
tt1396484|It|2017|
tt7349950|It: Chapter Two|2019|
tt13560574|X|2022|
tt18925334|Pearl|2022|
tt22048412|MaXXXine|2024|
tt0094862|Child's Play|1988|
tt0099253|Child's Play 2|1990|
tt0103956|Child's Play 3|1991|
tt0144120|Bride of Chucky|1998|
tt0387575|Seed of Chucky|2004|
tt2230358|Curse of Chucky|2013|
tt3280262|Cult of Chucky|2017|
tt0093177|Hellraiser|1987|
tt0095294|Hellbound: Hellraiser II|1988|
tt0104409|Hellraiser III: Hell on Earth|1992|
tt0116514|Hellraiser: Bloodline|1996|
tt0073195|Jaws|1975|
tt0077766|Jaws 2|1978|
tt0085750|Jaws 3-D|1983|
tt0093300|Jaws: The Revenge|1987|
tt0084516|Poltergeist|1982|
tt0091778|Poltergeist II: The Other Side|1986|
tt0095889|Poltergeist III|1988|
tt0054215|Psycho|1960|
tt0086154|Psycho II|1983|
tt0091799|Psycho III|1986|
tt0298130|The Ring|2002|
tt0377109|The Ring Two|2005|
tt0498381|Rings|2017|
tt0120804|Resident Evil|2002|
tt0318627|Resident Evil: Apocalypse|2004|
tt0432021|Resident Evil: Extinction|2007|
tt1220634|Resident Evil: Afterlife|2010|
tt1855325|Resident Evil: Retribution|2012|
tt2592614|Resident Evil: The Final Chapter|2016|
tt0320691|Underworld|2003|
tt0401855|Underworld: Evolution|2006|
tt0834001|Underworld: Rise of the Lycans|2009|
tt1496025|Underworld: Awakening|2012|
tt3717252|Underworld: Blood Wars|2016|
tt2184339|The Purge|2013|
tt2975578|The Purge: Anarchy|2014|
tt4094724|The Purge: Election Year|2016|
tt6133466|The First Purge|2018|
tt10327252|The Forever Purge|2021|
tt0134847|Pitch Black|2000|
tt0296572|The Chronicles of Riddick|2004|
tt1411250|Riddick|2013|
tt0831387|Godzilla|2014|
tt3731562|Kong: Skull Island|2017|
tt3741700|Godzilla: King of the Monsters|2019|
tt5034838|Godzilla vs. Kong|2021|
tt14539740|Godzilla X Kong: The New Empire|2024|
tt32561550|Godzilla x Kong: Supernova|2027|
tt1663662|Pacific Rim|2013|
tt2557478|Pacific Rim: Uprising|2018|
tt0116629|Independence Day|1996|
tt1628841|Independence Day: Resurgence|2016|
tt0094721|Beetlejuice|1988|
tt2049403|Beetlejuice Beetlejuice|2024|
tt0416449|300|2006|
tt1253863|300: Rise of an Empire|2014|
tt2302755|Olympus Has Fallen|2013|
tt3300542|London Has Fallen|2016|
tt6189022|Angel Has Fallen|2019|
tt1670345|Now You See Me|2013|
tt3110958|Now You See Me 2|2016|
tt4712810|Now You See Me: Now You Don't|2025|
tt0458352|The Devil Wears Prada|2006|
tt33612209|The Devil Wears Prada 2|2026|2026-05-01
tt0087538|The Karate Kid|1984|
tt0091326|The Karate Kid Part II|1986|
tt0097647|The Karate Kid Part III|1989|
tt0110657|The Next Karate Kid|1994|
tt1155076|The Karate Kid|2010|
tt1674782|Karate Kid: Legends|2025|
tt0062228|Sami swoi|1967|
tt0071907|Nie ma mocnych|1974|
tt0077814|Kochaj albo rzuć|1977|
tt27578313|Sami swoi. Początek|2024|
tt0105185|Psy|1992|
tt0110908|Psy 2: Ostatnia krew|1994|
tt10590530|Psy 3: W imię zasad|2020|
tt0097676|Kogel-mogel|1988|
tt0097408|Galimatias, czyli kogel-mogel II|1989|
tt9249432|Miszmasz, czyli Kogel-Mogel 3|2019|
tt15939446|Koniec świata, czyli Kogel-mogel 4|2022|
tt1927077|Listy do M.|2011|
tt5268648|Listy do M. 2|2015|
tt7128042|Listy do M. 3|2017|
tt13162484|Listy do M. 4|2021|
tt21847254|Listy do M. 5|2022|
tt34201844|Listy do M. Pożegnania i powroty|2024|
tt5127398|Planeta Singli|2016|
tt8115282|Planeta Singli 2|2018|
tt8115320|Planeta Singli 3|2019|
tt0083271|Vabank|1981|
tt0090246|Vabank II|1984|
tt0293429|Mortal Kombat|2021|
tt17490712|Mortal Kombat II|2026|2026-05-08
tt7798634|Ready or Not|2019|
tt33978029|Ready or Not 2: Here I Come|2026|2026-03-20
tt8760708|M3GAN|2022|
tt26342662|M3GAN 2.0|2025|
tt15474916|Smile|2022|
tt29268110|Smile 2|2024|
tt4281724|Terrifier|2016|
tt10403420|Terrifier 2|2022|
tt27911000|Terrifier 3|2024|
tt7144666|The Black Phone|2021|
tt29644189|Black Phone 2|2025|
tt1262426|Wicked|2024|
tt19847976|Wicked: For Good|2025|
tt6566576|Fear Street: Part One - 1994|2021|
tt9701940|Fear Street: Part Two - 1978|2021|
tt9701942|Fear Street: Part Three - 1666|2021|
tt31433402|Fear Street: Prom Queen|2025|
tt1915581|Magic Mike|2012|
tt2268016|Magic Mike XXL|2015|
tt16280138|Magic Mike's Last Dance|2023|
tt1981677|Pitch Perfect|2012|
tt2848292|Pitch Perfect 2|2015|
tt4765284|Pitch Perfect 3|2017|
tt0274166|Johnny English|2003|
tt1634122|Johnny English Reborn|2011|
tt6921996|Johnny English Strikes Again|2018|
tt0118689|Bean|1997|
tt0453451|Mr. Bean's Holiday|2007|
tt0814255|Percy Jackson & the Olympians: The Lightning Thief|2010|
tt1854564|Percy Jackson: Sea of Monsters|2013|
tt0120746|The Mask of Zorro|1998|
tt0386140|The Legend of Zorro|2005|
tt0082198|Conan the Barbarian|1982|
tt0087078|Conan the Destroyer|1984|
tt0090555|Crocodile Dundee|1986|
tt0092493|Crocodile Dundee II|1988|
tt0231402|Crocodile Dundee in Los Angeles|2001|
tt0097778|Look Who's Talking|1989|
tt0100050|Look Who's Talking Too|1990|
tt0107438|Look Who's Talking Now|1993|
tt1375670|Grown Ups|2010|
tt2191701|Grown Ups 2|2013|
tt1637725|Ted|2012|
tt2637276|Ted 2|2015|
tt1232829|21 Jump Street|2012|
tt2294449|22 Jump Street|2014|
tt1499658|Horrible Bosses|2011|
tt2170439|Horrible Bosses 2|2014|
tt0196229|Zoolander|2001|
tt1608290|Zoolander 2|2016|
tt0357413|Anchorman: The Legend of Ron Burgundy|2004|
tt1229340|Anchorman 2: The Legend Continues|2013|
tt0109686|Dumb and Dumber|1994|
tt2096672|Dumb and Dumber To|2014|
tt0109040|Ace Ventura: Pet Detective|1994|
tt0112281|Ace Ventura: When Nature Calls|1995|
tt1245526|RED|2010|
tt1821694|RED 2|2013|
tt0790724|Jack Reacher|2012|
tt3393786|Jack Reacher: Never Go Back|2016|
tt1259528|Den of Thieves|2018|
tt8008948|Den of Thieves: Pantera|2025|
tt0472399|The Mechanic|2011|
tt3522806|Mechanic: Resurrection|2016|
tt0479884|Crank|2006|
tt1121931|Crank: High Voltage|2009|
tt0450278|Hostel|2005|
tt0498353|Hostel: Part II|2007|
tt1255916|Hostel: Part III|2011|
tt0123755|Cube|1997|
tt0285492|Cube²: Hypercube|2002|
tt0377713|Cube Zero|2004|
tt0087363|Gremlins|1984|
tt0099700|Gremlins 2: The New Batch|1990|
tt1038988|REC|2007|
tt1245112|[Rec]²|2009|
tt1649444|[REC] 3: Genesis|2012|
tt1649443|[REC] 4: Apocalypse|2014|
tt5700672|Train to Busan|2016|
tt8850222|Peninsula|2020|
tt1922777|Sinister|2012|
tt2752772|Sinister 2|2015|
tt0152930|Taxi|1998|
tt0183869|Taxi 2|2000|
tt0295721|Taxi 3|2003|
tt0804540|Taxi 4|2007|
tt0133385|Asterix and Obelix vs. Caesar|1999|
tt0250223|Asterix & Obelix: Mission Cleopatra|2002|
tt0463872|Asterix at the Olympic Games|2008|
tt1597522|Astérix and Obélix: God Save Britannia|2012|
tt11210390|Asterix & Obelix: The Middle Kingdom|2023|
tt0101272|The Addams Family|1991|
tt0106220|Addams Family Values|1993|
tt7846844|Enola Holmes|2020|
tt14641788|Enola Holmes 2|2022|
tt32278481|Enola Holmes 3|2026|2026-07-01
tt8936646|Extraction|2020|
tt12263384|Extraction II|2023|
tt7556122|The Old Guard|2020|
tt14961624|The Old Guard 2|2025|
tt14998742|Rebel Moon - Part One: A Child of Fire|2023|
tt23137904|Rebel Moon - Part Two: The Scargiver|2024|
tt1436562|Rio|2011|
tt2357291|Rio 2|2014|
tt0844471|Cloudy with a Chance of Meatballs|2009|
tt1985966|Cloudy with a Chance of Meatballs 2|2013|
tt1679335|Trolls|2016|
tt6587640|Trolls World Tour|2020|
tt14362112|Trolls Band Together|2023|
tt3470600|Sing|2016|
tt6467266|Sing 2|2021|
tt2709768|The Secret Life of Pets|2016|
tt5113040|The Secret Life of Pets 2|2019|
tt0481499|The Croods|2013|
tt2850386|The Croods: A New Age|2020|
tt3874544|The Boss Baby|2017|
tt6932874|The Boss Baby: Family Business|2021|
tt0120630|Chicken Run|2000|
tt8337264|Chicken Run: Dawn of the Nugget|2023|
tt0366548|Happy Feet|2006|
tt1402488|Happy Feet Two|2011|
tt0103639|Aladdin|1992|
tt0107952|The Return of Jafar|1994|
tt0115491|Aladdin and the King of Thieves|1996|
tt0047444|Samurai I: Musashi Miyamoto|1954|
tt0048579|Samurai II: Duel at Ichijoji Temple|1955|
tt0049710|Samurai III: Duel at Ganryu Island|1956|
tt0055630|Yojimbo|1961|
tt0056443|Sanjuro|1962|
tt0103285|Once Upon a Time in China|1991|
tt0105839|Once Upon a Time in China II|1992|
tt0108592|Once Upon a Time in China III|1993|
tt0104815|El Mariachi|1992|
tt0112851|Desperado|1995|
tt0285823|Once Upon a Time in Mexico|2003|
tt0985694|Machete|2010|
tt2002718|Machete Kills|2013|
tt0109445|Clerks|1994|
tt0424345|Clerks II|2006|
tt11128440|Clerks III|2022|
tt0094291|Wall Street|1987|
tt1027718|Wall Street: Money Never Sleeps|2010|
tt0067116|The French Connection|1971|
tt0073018|French Connection II|1975|
tt0066999|Dirty Harry|1971|
tt0070355|Magnum Force|1973|
tt0074483|The Enforcer|1976|
tt0086383|Sudden Impact|1983|
tt0094963|The Dead Pool|1988|
tt0071402|Death Wish|1974|
tt0082250|Death Wish II|1982|
tt0089003|Death Wish 3|1985|
tt0092857|Death Wish 4: The Crackdown|1987|
tt0109578|Death Wish: The Face of Death|1994|
tt0861739|Elite Squad|2007|
tt1555149|Elite Squad 2: The Enemy Within|2010|
tt0081505|The Shining|1980|
tt5606664|Doctor Sleep|2019|
tt0062622|2001: A Space Odyssey|1968|
tt0086837|2010: The Year We Make Contact|1984|
tt0120201|Starship Troopers|1997|
tt0367093|Starship Troopers 2: Hero of the Federation|2004|
tt0844760|Starship Troopers 3: Marauder|2008|
tt0105698|Universal Soldier|1992|
tt0176269|Universal Soldier: The Return|1999|
tt1288403|Universal Soldier: Regeneration|2009|
tt1659343|Universal Soldier: Day of Reckoning|2012|
tt0120667|Fantastic Four|2005|
tt0486576|Fantastic Four: Rise of the Silver Surfer|2007|
tt0178031|U Pana Boga za piecem|1998|
tt1105300|U Pana Boga w ogródku|2007|
tt1368448|U Pana Boga za miedzą|2009|
tt0127626|Kiler|1997|
tt0190506|Kiler-ów 2-óch|1999|
tt0459505|Pitbull|2005|
tt5377604|Pitbull. Nowe porządki|2016|
tt6212346|Pitbull. Niebezpieczne kobiety|2016|
tt7874378|Pitbull. Ostatni pies|2018|
tt1877830|The Batman|2022|
tt19850008|The Batman: Part II|2028|
tt5950044|Superman|2025|
tt8814476|Supergirl|2026|2026-06-26
"""

FILMY = {w[0]: {"id": w[0], "name": w[1], "year": w[2], "date": w[3]} for w in (x.split("|") for x in _FILMY.splitlines())}
SAGI = {}
for _w in _SAGI.splitlines():
    _k, _nazwa, _ids, _kolej = _w.split("|")
    _l = _ids.split()
    SAGI[_k] = {"id": _k, "name": _nazwa, "films": [x.lstrip("+") for x in _l], "side": {x[1:] for x in _l if x[0] == "+"},
                "story": [int(n) - 1 for n in _kolej.split(",")] if _kolej else []}

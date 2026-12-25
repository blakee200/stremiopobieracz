"""Baza cenionych mang, manhw (Korea) i manhuy (Chiny, Tajwan). Same fakty, bez opisów i obrazków.

Zebrane 2026-12-25. Oceny, autorzy i liczby tomów: AniList. Laureaci nagród: Wikipedia. Resztę wybrały oceny AniList ważone liczbą
czytelników, najwyżej kilka tytułów jednego autora, bez tytułów dla dorosłych, kolejnych sezonów i dodatków.

Wiersz: numer AniList|tytuł|rok|autorzy|gatunki|ocena|kraj|1 = jednorazówka|tomy|rozdziały|stan|cechy|okładka|nagroda:rok
Kraj: J Japonia, K Korea, C Chiny i Tajwan. Stan: F skończona, H przerwa, X przerwana, pusty wychodzi. Liczb tomów nie ma, dopóki seria wychodzi.
"""

NAGRODY = {
    "tezuka": ("Nagroda kulturalna im. Osamu Tezuki", "https://en.wikipedia.org/wiki/Tezuka_Osamu_Cultural_Prize"),
    "taisho": ("Manga Taishō", "https://en.wikipedia.org/wiki/Manga_Taish%C5%8D"),
    "eisner": ("Nagroda Eisnera", "https://en.wikipedia.org/wiki/List_of_Eisner_Award_winners"),
    "harvey": ("Nagroda Harveya dla najlepszej mangi", "https://en.wikipedia.org/wiki/Harvey_Award_for_Best_Manga"),
    "jmaf": ("Japan Media Arts Festival", "https://en.wikipedia.org/wiki/Japan_Media_Arts_Festival"),
    "kodansha": ("Nagroda wydawnictwa Kōdansha", "https://en.wikipedia.org/wiki/Kodansha_Manga_Award"),
    "shogakukan": ("Nagroda wydawnictwa Shōgakukan", "https://en.wikipedia.org/wiki/Shogakukan_Manga_Award"),
    "kono": ("Pierwsze miejsce w „Kono Manga ga Sugoi!”", "https://en.wikipedia.org/wiki/Kono_Manga_ga_Sugoi!"),
}
OKLADKI = "https://s4.anilist.co/file/anilistcdn/media/manga/cover/medium/"

_MANGI = """\
30002|Berserk|1989|Kentarou Miura, Studio Gaga|Action, Adventure, Drama, Fantasy, Horror, Psychological|9.2|J|||||Tragedy, Seinen, Gore, Philosophy, Military, Coming of Age, Sexual Violence|bx30002-Cul4OeN7bYtn.jpg|tezuka:2002
31706|JoJo's Bizarre Adventure: Part 7–Steel Ball Run|2004|Hirohiko Araki|Action, Adventure, Drama, Mystery, Supernatural|9.2|J||24|95|F|Super Power, Seinen, Tragedy, Philosophy, Historical, Gore, Coming of Age|bx31706-lRncu9VbcBB7.png|
30013|One Piece|1997|Eiichirou Oda|Action, Adventure, Comedy, Fantasy|9.1|J|||||Shounen, Super Power, Tragedy, Military, Post-Apocalyptic|bx30013-BeslEMqiPhlk.jpg|
30656|Vagabond|1998|Takehiko Inoue, Eiji Yoshikawa|Action, Adventure, Drama|9.1|J|||||Seinen, Historical, Philosophy, Coming of Age, Martial Arts, Tragedy, Gore|bx30656-9mW113O7rDnA.png|tezuka:2002 kodansha:2000 jmaf:2000
30642|Vinland Saga|2005|Makoto Yukimura|Action, Adventure, Drama|9.0|J||29|224|F|Historical, Coming of Age, Philosophy, Seinen, Tragedy, Gore|bx30642-0mjRDkf4THpo.jpg|jmaf:2009
30001|Monster|1994|Naoki Urasawa|Drama, Mystery, Psychological, Thriller|9.0|J||18|162|F|Seinen, Philosophy, Tragedy, Historical, Detective|bx30001-Knby7l1jevE7.jpg|tezuka:1999 shogakukan:2000
30051|Slam Dunk|1990|Takehiko Inoue|Comedy, Drama, Sports|9.0|J||31|276|F|Shounen, School, Philosophy|bx30051-5KJyPlO7z5F4.png|shogakukan:1994
140407|The Greatest Estate Developer|2021|Hyeon-Min Lee, Hyeon-Su Kim, Baek-Gyeong Mun|Adventure, Comedy, Fantasy|9.0|K|||222|F|Isekai, Long Strip, Parody|bx140407-fJQr0fmqq1IO.png|
74489|Land of the Lustrous|2012|Haruko Ichikawa|Action, Drama, Fantasy, Mystery, Psychological, Sci-Fi|8.9|J||13|120|F|Philosophy, Tragedy, Seinen, Post-Apocalyptic, Space, Coming of Age|bx74489-5HtDCFfut8Be.jpg|
30025|Fullmetal Alchemist|2001|Hiromu Arakawa|Action, Adventure, Comedy, Drama, Fantasy|8.9|J||27|116|F|Philosophy, Military, Tragedy, Shounen, Super Power|bx30025-mpPVpCKFTowt.png|tezuka:2011 shogakukan:2003
46765|Kingdom|2006|Yasuhisa Hara|Action, Drama|8.9|J|||||Military, Historical, Seinen, Coming of Age, Tragedy, Gore|nx46765-KPXir4sRqJBW.png|tezuka:2013
87395|Grand Blue Dreaming|2014|Kenji Inoue, Kimitake Yoshioka|Comedy, Romance, Slice of Life, Sports|8.9|J|||||Seinen|bx87395-axsA49kSZp72.jpg|
30104|Yotsuba&!|2003|Kiyohiko Azuma|Comedy, Slice of Life|8.9|J|||||Iyashikei, Shounen|bx30104-sUVzNlTWZ5cu.jpg|tezuka:2016
30657|Real|1999|Takehiko Inoue|Drama, Psychological, Sports|8.9|J|||||Coming of Age, Seinen, Tragedy, Philosophy|bx30657-AzyyUOWMJ6fd.png|jmaf:2001
34632|Goodnight Punpun|2007|Inio Asano|Drama, Psychological, Slice of Life|8.8|J||13|147|F|Coming of Age, Seinen, Tragedy, Philosophy, School, Sexual Violence|bx34632-5xMDkx3pXsEh.png|
30026|Hunter x Hunter|1998|Yoshihiro Togashi|Action, Adventure, Comedy, Fantasy|8.8|J|||||Shounen, Super Power, Tragedy, Philosophy, Coming of Age, Martial Arts, Gore|bx30026-uCvXMudMzmwI.jpg|
30003|20th Century Boys|1999|Naoki Urasawa|Drama, Mystery, Psychological, Sci-Fi, Thriller|8.8|J||22|249|F|Coming of Age, Seinen, Post-Apocalyptic, Detective, Philosophy, Tragedy, Historical|bx30003-E84fwIh22LAQ.jpg|kodansha:2001 shogakukan:2002 eisner:2011
65243|Haikyu!!|2012|Haruichi Furudate|Comedy, Drama, Sports|8.8|J||45|404|F|Shounen, Coming of Age, Philosophy, School|bx65243-mR4MnJFmfaOF.png|shogakukan:2015
30028|Nana|2000|Ai Yazawa|Drama, Music, Romance, Slice of Life|8.8|J|||||Shoujo, Tragedy, Philosophy, Sexual Violence|bx30028-VJqBC1ar6AxE.png|shogakukan:2002
31303|Ashita no Joe: Fighting for Tomorrow|1968|Ikki Kajiwara, Tetsuya Chiba|Drama, Slice of Life, Sports|8.9|J||20|171|F|Tragedy, Coming of Age, Shounen|bx31303-l21HJn9AXl7w.jpg|tezuka:2018
86082|Delicious in Dungeon|2014|Ryouko Kui|Adventure, Comedy, Drama, Fantasy|8.8|J||14|111|F|Seinen, Philosophy|bx86082-MXizJxzbijdd.jpg|kono:2016 harvey:2024
86635|Kaguya-sama: Love is War|2015|Aka Akasaka|Comedy, Psychological, Romance, Slice of Life|8.7|J||28|281|F|School, Seinen, Coming of Age, Parody|bx86635-EdaLQmsn86Fy.png|shogakukan:2019
85135|A Silent Voice|2013|Yoshitoki Ooima|Drama, Romance, Slice of Life|8.7|J||7|64|F|Coming of Age, School|bx85135-11OOnyaqV71k.png|tezuka:2015 kono:2015
118586|Frieren: Beyond Journey’s End|2020|Kanehito Yamada, Tsukasa Abe|Adventure, Drama, Fantasy|8.7|J|||||Philosophy, Iyashikei, Tragedy|bx118586-CXKgWikBFQgS.jpg|tezuka:2021 kodansha:2024 shogakukan:2023 taisho:2021
98263|Witch Hat Atelier|2016|Kamome Shirahama|Adventure, Drama, Fantasy|8.7|J|||||Coming of Age, School, Tragedy, Seinen, Philosophy|bx98263-kIeaTXrAbGkj.jpg|harvey:2020
64053|Umineko When They Cry Episode 8: Twilight of the Golden Witch|2012|Ryukishi07, Kei Natsumi|Drama, Fantasy, Mystery, Supernatural|9.1|J||9|42|F|Tragedy, Philosophy, Coming of Age, Detective|bx64053-tHJHWLRrWbeA.png|
37375|The Climber|2007|Shinichi Sakamoto, Jirou Nitta, Yoshio Nabeta|Adventure, Drama, Psychological, Sports|8.7|J||17|170|F|Coming of Age, Seinen, Philosophy, Tragedy|bx37375-wkgev4kXhamw.png|jmaf:2010
51525|Yona of the Dawn|2009|Mizuho Kusanagi|Action, Adventure, Drama, Fantasy, Romance|8.7|J||48|295|F|Historical, Shoujo, Tragedy, Coming of Age|bx51525-wZ1AjkbXrKns.png|
75143|Kono Oto Tomare!|2012|Amyuu Sakura|Drama, Music, Romance|8.8|J||35|158|F|School, Coming of Age, Tragedy|bx75143-qPFON51fyZpt.png|
119257|Omniscient Reader|2020|UMI, Sleepy-C, Singsyong|Action, Adventure, Fantasy|8.6|K|||||Post-Apocalyptic, Philosophy, Tragedy, Historical, Isekai, Long Strip|bx119257-Pi21aq3ey9GG.jpg|
30007|Hajime no Ippo: Fighting Spirit!|1989|George Morikawa|Action, Comedy, Drama, Sports|8.7|J|||||Shounen|nx30007-jVUNk721L0Uz.jpg|kodansha:1991
31224|March Comes in Like a Lion|2007|Chica Umino|Drama, Slice of Life|8.7|J|||||Coming of Age, Philosophy, Seinen, Iyashikei, Tragedy|bx31224-dxugU08jahRT.jpg|tezuka:2014 taisho:2011 jmaf:2021
39982|Usogui|2006|Toshio Sako|Action, Psychological, Thriller|8.7|J||49|539|F|Seinen, Philosophy, Martial Arts, Tragedy, Gore|bx39982-68LS2Z9075Kw.jpg|
31133|Dorohedoro|2000|Q Hayashida|Action, Adventure, Comedy, Fantasy, Horror, Mystery|8.6|J||23|191|F|Seinen, Gore, Super Power|bx31133-Jx6map3Oidz1.png|
97553|Three Days of Happiness|2016|Sugaru Miaki, Shouichi Taguchi|Drama, Psychological, Romance, Supernatural|8.6|J||3|18|F|Philosophy, Tragedy, Coming of Age|bx97553-vqJj5DFS8v2p.jpg|
140475|The Fragrant Flower Blooms With Dignity|2021|Saka Mikami|Comedy, Drama, Romance|8.6|J|||||Iyashikei, School, Coming of Age, Shounen, Philosophy|bx140475-QEGtrmdvbpOv.jpg|
30044|Gin Tama|2003|Hideaki Sorachi|Action, Comedy, Drama, Sci-Fi|8.7|J||77|709|F|Parody, Philosophy, Historical, Space, Tragedy, Shounen|bx30044-vPmoz3vTPvZs.jpg|
107237|Blue Period|2017|Tsubasa Yamaguchi|Drama, Slice of Life|8.6|J|||||Coming of Age, Seinen, Philosophy, School, Tragedy|bx107237-tyQXghsKmE0t.jpg|kodansha:2020 taisho:2020
86218|Bloom Into You|2015|Nio Nakatani|Drama, Romance, Slice of Life|8.6|J||8|53|F|Coming of Age, School, Philosophy|bx86218-sIl9tnqHZQyh.jpg|
30336|GTO: Great Teacher Onizuka|1997|Tooru Fujisawa|Action, Comedy, Drama, Ecchi|8.6|J||25|208|F|School, Coming of Age, Tragedy, Shounen|bx30336-KWTPMwsNTeSa.png|kodansha:1998
107279|Aoashi|2015|Yuugo Kobayashi, Naohiko Ueno|Sports|8.7|J||40|410|F|Coming of Age, Seinen|nx107279-R2vxyPQRqV0X.jpg|shogakukan:2019
117620|The Summer You Were There|2020|Yuama|Drama, Psychological, Romance|8.7|J||6|32|F|Tragedy, Coming of Age|bx117620-cyvy8nO9GLm8.jpg|
86559|Golden Kamuy|2014|Satoru Noda|Action, Adventure, Comedy, Drama|8.6|J||31|314|F|Historical, Military, Seinen, Gore|bx86559-Y4xDmoz4ud43.jpg|tezuka:2018 taisho:2016
116170|Veil|2018|Ikumi Fukuda|Romance, Slice of Life|8.7|J|||||Josei|bx116170-Q9f5Wk6cod5E.jpg|
85412|Girls' Last Tour|2014|Tsukumizu|Adventure, Sci-Fi, Slice of Life|8.6|J||6|47|F|Post-Apocalyptic, Philosophy, Tragedy, Iyashikei, Seinen|bx85412-wzZ2QFwbZJED.jpg|
119521|The Legend of the Northern Blade|2019|Hae-Min, U-Gak|Action, Adventure, Fantasy|8.6|K|||202|F|Martial Arts, Tragedy, Gore|bx119521-qYqxFvn0NnXo.png|
99022|The Apothecary Diaries|2017|Erika Ikeda, Natsu Hyuuga, Itsuki Nanao|Drama, Mystery|8.6|J|||||Detective, Seinen, Tragedy|nx99022-Hh2WdyNgR8HM.jpg|
43245|Chihayafuru|2007|Yuki Suetsugu|Drama, Romance, Sports|8.7|J||50|248|F|Josei, Coming of Age|nx43245-Ied8R99LH3u6.jpg|kodansha:2011 taisho:2009 kono:2010
41054|Billy Bat|2008|Naoki Urasawa, Takashi Nagasaki|Drama, Mystery, Supernatural, Thriller|8.6|J||20|165|F|Historical, Seinen, Philosophy|bx41054-zXqZzpwjJCCR.png|harvey:2026
63327|Tokyo Ghoul|2011|Sui Ishida|Action, Horror, Mystery, Psychological, Supernatural|8.5|J||14|144|F|Tragedy, Gore, Seinen, Philosophy, Coming of Age|bx63327-glC9cDxYBja9.png|
187189|On the Way to Meet Mom|2024|Gomyang|Adventure, Sci-Fi|8.8|K||4|53|F|Long Strip|bx187189-B5zA4zPh3UJA.jpg|
30004|Yokohama Kaidashi Kikou|1994|Hitoshi Ashinano|Sci-Fi, Slice of Life|8.6|J||14|144|F|Iyashikei, Post-Apocalyptic, Philosophy, Coming of Age, Seinen|b30004-k0YUnO94IB4x.jpg|
112275|Heaven Official's Blessing|2019|Mo Xiang Tong Xiu, STARember, Bai Meng She|Adventure, Drama, Fantasy, Romance|8.7|C|||||Tragedy, Historical|bx112275-fh0u5cH2qB5b.jpg|
30145|BECK|2000|Harold Sakuishi|Comedy, Drama, Music, Romance, Slice of Life|8.6|J||34|103|F|Coming of Age, Shounen|bx30145-ipNuwNgD5AJS.png|kodansha:2002
109285|Skip and Loafer|2018|Misaki Takamatsu|Comedy, Romance, Slice of Life|8.6|J|||||Coming of Age, School, Iyashikei, Seinen|bx109285-HmBZpzsO2zxd.jpg|kodansha:2023
118371|Medalist|2020|Ikada Tsuruma|Drama, Psychological, Sports|8.8|J|||||Seinen, Coming of Age|bx118371-3xk9VUbWnnRR.jpg|
146983|Goodbye, Eri|2022|Tatsuki Fujimoto|Drama, Psychological|8.5|J|1|1|1|F|Tragedy, Coming of Age, School|bx146983-pLf4apCkFwKL.jpg|
98842|Toilet-Bound Hanako-kun|2014|AidaIro|Action, Comedy, Drama, Mystery, Romance, Supernatural|8.5|J|||||School, Tragedy, Shounen, Gore|nx98842-Ji0v423UZ4er.jpg|
100568|The Horizon|2016|Ji-Hun Jeong|Adventure, Drama, Psychological|8.5|K||3|21|F|Post-Apocalyptic, Philosophy, Tragedy, Coming of Age, Gore|bx100568-4BC0PsdwU4bL.png|
55515|JoJo’s Bizarre Adventure: Part 8—JoJolion|2011|Hirohiko Araki|Action, Adventure, Drama, Mystery, Supernatural|8.5|J||27|110|F|Coming of Age, Super Power, Seinen, Tragedy|nx55515-HhCsfAsd7VK1.png|
86551|Made in Abyss|2012|Akihito Tsukushi|Adventure, Drama, Fantasy, Horror, Sci-Fi|8.5|J|||||Tragedy, Seinen, Gore, Philosophy|bx86551-0EzmsMZiPSu9.jpg|
33031|Pandora Hearts|2006|Jun Mochizuki|Action, Adventure, Drama, Fantasy, Mystery, Psychological, Supernatural|8.5|J||24|107|F|Tragedy, Philosophy|bx33031-LzNWgqS69qAj.jpg|
85849|ReLIFE|2013|Sou Yayoi|Comedy, Drama, Psychological, Romance, Slice of Life|8.5|J||15|238|F|School, Coming of Age, Seinen, Tragedy|nx85849-TYAa7nhwSvbx.jpg|
30745|Pluto|2003|Naoki Urasawa, Takashi Nagasaki, Makoto Tezuka|Drama, Mecha, Mystery, Psychological, Sci-Fi|8.5|J||8|65|F|Seinen, Detective, Tragedy, Philosophy, Post-Apocalyptic, Cyberpunk|bx30745-kueBpwriQkvZ.jpg|tezuka:2005 kono:2006 jmaf:2005
85189|Mob Psycho 100|2012|ONE|Action, Comedy, Drama, Psychological, Slice of Life, Supernatural|8.5|J||16|201|F|Coming of Age, Philosophy, Super Power, Shounen, School, Parody|nx85189-06aXUBq5jwce.jpg|shogakukan:2016
106929|Eleceed|2018|Jae-Ho Son, Hye-Jin Kim|Action, Comedy, Supernatural|8.5|K|||||Super Power, Long Strip|bx106929-flAUvHZDUz5v.jpg|
132144|Return of the Blossoming Blade|2021|LICO, Biga|Action, Adventure, Fantasy|8.5|K|||||Martial Arts, Historical, Long Strip|bx132144-i5B4VnG9sRgh.png|
187944|My Bias Gets on the Last Train|2024|JIXKSEE|Drama, Romance|8.6|K|||||Long Strip|bx187944-gzNbL7zeY7Ma.jpg|
105778|Chainsaw Man|2018|Tatsuki Fujimoto|Action, Comedy, Drama, Horror, Supernatural|8.4|J||24|232|F|Tragedy, Coming of Age, Gore, Shounen, Super Power, Philosophy|bx105778-euxXZEIfDY2u.png|kono:2021 harvey:2021
105398|Solo Leveling|2018|So-Ryeong Gi, Hyeon-Gun, Seong-Rak Jang|Action, Adventure, Fantasy|8.4|K||15|201|F|Super Power, Long Strip, Post-Apocalyptic, Tragedy|bx105398-b673Vt5ZSuz3.jpg|
30698|Neon Genesis Evangelion|1994|Yoshiyuki Sadamoto|Action, Drama, Mecha, Mystery, Psychological, Sci-Fi|8.5|J||14|97|F|Coming of Age, Philosophy, Tragedy, Military, Post-Apocalyptic, Seinen, Cyberpunk, Gore, School|bx30698-0niTa3yn2rNK.png|
53390|Attack on Titan|2009|Hajime Isayama|Action, Drama, Fantasy, Mystery|8.4|J||34|141|F|Philosophy, Military, Tragedy, Super Power, Post-Apocalyptic, Gore, Shounen, Coming of Age|bx53390-1RsuABC34P9D.jpg|kodansha:2011 kono:2011
74347|One-Punch Man|2012|ONE, Yuusuke Murata|Action, Comedy, Sci-Fi, Supernatural|8.4|J|||||Super Power, Parody, Seinen, Philosophy, Martial Arts|bx74347-sZpmNJ5xLwRK.jpg|
30102|Fruits Basket|1998|Natsuki Takaya|Comedy, Drama, Psychological, Romance, Supernatural|8.5|J||23|137|F|Shoujo, Tragedy, Philosophy, School, Coming of Age|bx30102-MJuQ0e0k2CgU.png|kodansha:2001
119247|Uma Musume: Cinderella Gray|2020|Pierre Sugiura, Taiyou Kuzumi|Drama, Sports|8.9|J||23|211|F|Historical, Seinen|bx119247-8ylxneez5fa8.jpg|
85611|Tokyo Ghoul:re|2014|Sui Ishida|Action, Drama, Horror, Mystery, Psychological, Supernatural|8.4|J||16|181|F|Tragedy, Seinen, Philosophy, Gore, Coming of Age|bx85611-Asb0BNP23NsJ.png|
30021|Death Note|2003|Tsugumi Ooba, Takeshi Obata|Drama, Mystery, Psychological, Supernatural, Thriller|8.4|J||12|108|F|Detective, Tragedy, Philosophy, Shounen|bx30021-FE6kmrfpuKyb.jpg|
30081|Aria|2002|Kozue Amano|Adventure, Comedy, Drama, Fantasy, Sci-Fi, Slice of Life|8.6|J||12|67|F|Iyashikei, Coming of Age, Philosophy|bx30081-oCRaPkTGq4vP.jpg|
106331|Ikoku Nikki: Diary of a Strange Land|2017|Tomoko Yamashita|Drama, Slice of Life|8.7|J||11|59|F|Josei, Coming of Age|bx106331-2AfUs43WcoCA.jpg|
41514|A Bride's Story|2008|Kaoru Mori|Drama, Romance, Slice of Life|8.5|J|||||Historical, Seinen, Iyashikei|bx41514-IHeXFwqmWivk.jpg|taisho:2014
30756|Banana Fish|1985|Akimi Yoshida|Action, Adventure, Drama, Psychological, Thriller|8.5|J||19|110|F|Tragedy, Shoujo, Coming of Age, Sexual Violence|bx30756-rlxjQWBAizHX.jpg|
100805|Here U Are|2017|DJUN|Drama, Romance, Slice of Life|8.5|C|||157|F|School|bx100805-3DCHMdZ5blWl.jpg|
177706|The Knight Only Lives Today|2024|Hyeon-Min Lee, Ga Nara, An Lee|Action, Fantasy|8.5|K|||||Martial Arts|bx177706-3r8dnAr8Prjq.jpg|
30418|Mushishi|1999|Yuki Urushibara|Drama, Fantasy, Mystery, Slice of Life, Supernatural|8.5|J||10|50|F|Seinen, Iyashikei, Philosophy, Tragedy, Historical|bx30418-8unnG2Y01lXX.jpg|kodansha:2006 jmaf:2003
126986|Jibi Eopseo|2018|Wanan|Comedy, Drama, Slice of Life, Supernatural|8.8|K|||269|F|Coming of Age, School, Tragedy, Long Strip|bx126986-hIK16AdoJhNo.jpg|
30042|Dragon Ball|1984|Akira Toriyama|Action, Adventure, Comedy, Fantasy, Sci-Fi, Supernatural|8.4|J||42|520|F|Martial Arts, Shounen, Super Power, Coming of Age, Tragedy|bx30042-4SetGiEbGc9x.jpg|
159441|Pick Me Up|2022|U-Ne Cho, Wasakbasak, Hermod|Action, Adventure, Fantasy|8.4|K|||||Isekai, Tragedy, Long Strip, Gore|bx159441-9W8201jAT9Yv.jpg|
30664|Akira|1982|Katsuhiro Ootomo|Action, Horror, Psychological, Sci-Fi|8.4|J||6|120|F|Cyberpunk, Military, Post-Apocalyptic, Tragedy, Seinen, Super Power, Gore, Philosophy, Coming of Age|bx30664-JJq9tosQvlpW.jpg|kodansha:1984
119174|The Boxer|2019|Ji-Hun Jeong|Action, Drama, Sports|8.4|K||13|133|F|Philosophy, Martial Arts, Tragedy|b119174-nFMZSHbrDDbt.png|
135129|Vagabond: Saigo no Manga-ten|2008|Takehiko Inoue|Action, Drama, Psychological|8.8|J||2|2|F|Philosophy, Seinen, Historical|b135129-rbQyUsPfUZTj.jpg|
118408|Villains Are Destined to Die|2020|Suwol, Gyeo-Eul Kwon|Drama, Fantasy, Psychological, Romance|8.4|K|||||Tragedy, Isekai, Long Strip|bx118408-zZuOINqjBZYn.jpg|
138603|The Summer Hikaru Died|2021|Mokmok Len|Horror, Mystery, Psychological, Supernatural, Thriller|8.4|J||10|160|F|Tragedy, School, Seinen|bx138603-j0gcshf7PVkN.jpg|kono:2023
44483|Space Brothers|2007|Chuuya Koyama|Sci-Fi, Slice of Life|8.6|J||46|432|F|Space, Seinen, Iyashikei|bx44483-j8urUUmaCOaD.jpg|tezuka:2014 shogakukan:2010
86099|Wind Breaker|2013|Yong-Seok Jo|Action, Comedy, Drama, Romance, Sports|8.4|K|||554|X|Coming of Age, School, Tragedy, Long Strip|bx86099-lgjjEP3wqzB8.jpg|
30651|Nausicaä of the Valley of the Wind|1982|Hayao Miyazaki|Action, Adventure, Drama, Fantasy, Sci-Fi|8.5|J||7|59|F|Post-Apocalyptic, Philosophy, Military, Tragedy|bx30651-xLufeLnDPqpn.jpg|
121565|Seasons of Blossom|2020|HONGDUCK, NEMONE|Comedy, Drama, Romance|8.5|K||12|130|F|Coming of Age, Tragedy, School, Long Strip|bx121565-JaDVhpjegXvw.jpg|
87347|Given|2013|Natsuki Kizu|Drama, Music, Romance, Slice of Life|8.4|J||9|51|F|Coming of Age, Tragedy, School|bx87347-GOCU76cl37dK.png|
99324|Welcome to Demon School! Iruma-kun|2017|Osamu Nishi|Comedy, Fantasy|8.4|J|||||School, Shounen, Isekai|nx99324-huvqo1tmm4pl.jpg|
87208|Our Dreams at Dusk: Shimanami Tasogare|2015|Yuuki Kamatani|Drama, Psychological, Slice of Life|8.4|J||4|23|F|Coming of Age, Seinen|nx87208-Ur9f4VA4M5JB.jpg|
33006|JoJo's Bizarre Adventure Part 4: Diamond is Unbreakable|1992|Hirohiko Araki|Action, Adventure, Mystery, Supernatural|8.4|J||18|174|F|Super Power, Shounen|nx33006-uFu4BInfxXNx.png|
136109|The Moon on a Rainy Night|2021|Kuzushiro|Drama, Romance, Slice of Life|8.6|J|||||School, Coming of Age, Seinen|bx136109-h4mux2toQJkD.jpg|
30904|Lone Wolf and Cub|1970|Kazuo Koike, Goseki Kojima|Action, Drama|8.5|J||28|142|F|Historical, Tragedy, Seinen, Gore|bx30904-KRN1WE3ZU3vl.jpg|
108556|SPY x FAMILY|2019|Tatsuya Endou|Action, Comedy, Slice of Life, Supernatural|8.3|J|||||School, Shounen, Super Power, Parody|bx108556-NHjkz0BNJhLx.jpg|kono:2020
94490|The Fable|2014|Katsuhisa Minami|Action, Comedy, Drama, Romance|8.4|J||22|240|F|Seinen|bx94490-rdtpGHQHOHHC.jpg|kodansha:2017
132288|Hirayasumi|2021|Keigo Shinzo|Comedy, Drama, Slice of Life|8.5|J||11|105|F|Seinen, Iyashikei, Coming of Age|bx132288-YnkpDO1wNHNM.png|
86964|Bastard|2014|Carnby Kim, Yeong-Chan Hwang|Drama, Horror, Mystery, Psychological, Romance, Thriller|8.3|K||5|94|F|Tragedy, Gore, Coming of Age, Philosophy, School, Long Strip|b86964-vTdn1Esqw3va.jpg|
30936|Homunculus|2003|Hideo Yamamoto|Drama, Horror, Mystery, Psychological, Supernatural|8.3|J||15|166|F|Philosophy, Seinen, Tragedy, Gore|bx30936-P55KMUW1sgLN.jpg|
117324|Nan Hao Shang Feng|2019|Bulangni|Comedy, Slice of Life|8.4|C|||||Long Strip, School, Parody|bx117324-97mHyfJGwpBq.jpg|
128067|SSS-Class Revival Hunter|2020|Neida, Bill K, No-A Sin|Action, Adventure, Fantasy|8.3|K|||||Philosophy, Tragedy, Long Strip, Martial Arts|bx128067-wnLBg6Cy1ncs.jpg|
85850|19 Tian|2014|Old Xian|Comedy, Romance, Slice of Life|8.4|C|||||School, Coming of Age, Long Strip|b85850-C9jxTZSRutBw.png|
136807|Look Back|2021|Tatsuki Fujimoto|Drama, Slice of Life|8.3|J|1|1|1|F|Tragedy, Shounen, Coming of Age, School, Philosophy|bx136807-KNfQQTRD4HUK.jpg|kono:2022
101563|Grandmaster of Demonic Cultivation: Mo Dao Zu Shi|2017|Luo Di Cheng Qiu, Mo Xiang Tong Xiu|Action, Adventure, Comedy, Drama, Mystery, Romance, Supernatural|8.5|C||13|259|F|Tragedy, Historical, Martial Arts, Gore|bx101563-nTBq5IEYYWbX.png|
38157|Kamisama Kiss|2008|Julietta Suzuki|Comedy, Fantasy, Romance, Supernatural|8.4|J||25|154|F|Shoujo, Coming of Age|bx38157-CCtYXzoNb2bc.jpg|
166742|The Ramparts of Ice|2018|Koucha Agasawa|Comedy, Drama, Romance, Slice of Life|8.6|J||14|117|F|Coming of Age, School|bx166742-io6yR2XeJiEh.jpg|
104241|How Do We Relationship?|2018|Tamifull|Drama, Romance, Slice of Life|8.4|J||14|141|F|Coming of Age, Josei|bx104241-221zPt7Gpr5K.png|
175946|Myst, Might, Mayhem|2024|Mad Bird, Tae-Hyeong Kim, Hanjungwollya|Action, Fantasy|8.4|K|||||Martial Arts, Gore, Long Strip|bx175946-2JKP3rRr3LMa.jpg|
85307|Bungo Stray Dogs|2012|Kafka Asagiri, Harukawa35|Action, Drama, Mystery, Supernatural|8.3|J|||||Detective, Super Power, Tragedy, Seinen, Philosophy|bx85307-23PaGq5FakEV.png|
31859|Natsume's Book of Friends|2003|Yuki Midorikawa|Drama, Supernatural|8.5|J|||||Iyashikei, Shoujo, School|bx31859-mITgIaJFBzl4.png|
106726|Shimeji Simulation|2019|Tsukumizu|Comedy, Psychological, Slice of Life|8.4|J||5|49|F|Philosophy, Post-Apocalyptic, School, Seinen|bx106726-VaixYIRrOFu8.jpg|
171729|Love Bullet|2023|inee|Action, Drama, Romance, Supernatural|8.4|J|||||Tragedy, Seinen|bx171729-kpJbHT9YSTnX.jpg|
98370|Sasaki and Miyano|2016|Shou Harusono|Comedy, Romance, Slice of Life|8.4|J|||||School, Shoujo|bx98370-kbWNfSGsNYzH.jpg|
107521|Who Made Me a Princess|2017|Plutus, Spoon|Comedy, Fantasy, Romance|8.3|K||9|135|F|Isekai, Coming of Age, Long Strip|bx107521-M4x3AUb7UGIM.png|
35744|Ping Pong|1996|Taiyou Matsumoto|Drama, Psychological, Sports|8.5|J||5|55|F|Coming of Age, Seinen, Philosophy, Tragedy, School|bx35744-JB0ACECS2Ts2.png|
111189|A Sign of Affection|2019|Suu Morishita|Romance, Slice of Life|8.3|J|||||Shoujo|bx111189-tvPJRVj5nGic.png|
86568|The Case Study of Vanitas|2015|Jun Mochizuki|Action, Drama, Fantasy, Mystery, Supernatural|8.3|J|||||Tragedy, Historical, Shounen, Philosophy|bx86568-IibEQI2zjYFl.jpg|
170400|The Stellar Swordmaster|2023|Dae-Ui Hong, Juno, Q10|Action, Adventure, Fantasy|8.3|K|||||Coming of Age|bx170400-yMIuOIboWuoO.jpg|
53900|Umineko When They Cry Episode 7: Requiem of the Golden Witch|2011|Ryukishi07, Eita Mizuno|Drama, Mystery, Psychological, Supernatural, Thriller|8.7|J||9|48|F|Tragedy, Detective, Shounen, Philosophy|nx53900-aDalkx2qmugI.png|
87217|Innocent Rouge|2015|Shinichi Sakamoto, Masakatsu Adachi|Drama, Psychological|8.4|J||12|88|F|Historical, Seinen, Gore, Sexual Violence|bx87217-IQOLV9sGf91n.jpg|
30658|Blade of the Immortal|1993|Hiroaki Samura|Action, Adventure, Supernatural|8.3|J||30|219|F|Tragedy, Martial Arts, Seinen, Historical, Gore, Philosophy, Sexual Violence|b30658-4KzCEiCDN7Yq.jpg|jmaf:1997
110473|Insomniacs After School|2019|Makoto Ojiro|Romance, Slice of Life|8.3|J||14|125|F|Coming of Age, Iyashikei, School, Seinen|bx110473-igM02JDDzQXM.jpg|
30030|Ouran High School Host Club|2002|Bisco Hatori|Comedy, Drama, Romance, Slice of Life|8.3|J||18|97|F|Shoujo, School, Coming of Age, Parody|bx30030-zBHKa3yHdtnM.png|
106130|Blue Lock|2018|Muneyuki Kaneshiro, Yuusuke Nomura|Action, Drama, Sports|8.2|J|||||Shounen|bx106130-yPNeuSu75ey1.jpg|kodansha:2021
72451|Horimiya|2011|HERO, Daisuke Hagiwara|Comedy, Romance, Slice of Life|8.2|J||17|152|F|School, Coming of Age, Shounen|bx72451-vVXtRwyttjGG.png|
132029|Dandadan|2021|Yukinobu Tatsu|Action, Comedy, Drama, Romance, Sci-Fi, Supernatural|8.2|J|||||Shounen, Super Power, School|bx132029-prGF4gePdSKv.jpg|shogakukan:2025
37482|RAINBOW: Nisha Rokubou no Shichinin|2002|George Abe, Masasumi Kakizaki|Drama, Psychological|8.4|J||22|235|F|Historical, Tragedy, Seinen, Coming of Age, Philosophy, Gore, Sexual Violence|bx37482-Y8a2wjaRzQVH.png|shogakukan:2005
33009|JoJo's Bizarre Adventure Part 6: Stone Ocean|1999|Hirohiko Araki|Action, Adventure, Drama, Supernatural|8.2|J||17|158|F|Super Power, Tragedy, Gore, Shounen, Philosophy|nx33009-jF9dqLJcZC4n.png|
108251|Umarekawattemo Mata, Watashi to Kekkon Shitekuremasu ka|2017|Miku Morinaga|Drama, Romance|8.4|J||4|25|F|Tragedy, Historical|bx108251-RnWfii06j8Xx.png|
86890|Blue Giant|2013|Shinichi Ishizuka|Drama, Music, Slice of Life|8.4|J||10|80|F|Seinen, Coming of Age, Tragedy|bx86890-hYxIiVM6rBBG.jpg|shogakukan:2016 jmaf:2017
66413|Hinamatsuri|2010|Masao Ootake|Comedy, Sci-Fi, Slice of Life, Supernatural|8.3|J||19|132|F|Super Power, Coming of Age, Seinen|bx66413-MHIcMzhhOCjd.jpg|
86717|Wotakoi: Love is Hard for Otaku|2014|Fujita|Comedy, Romance, Slice of Life|8.2|J||11|115|F|Josei, Iyashikei|bx86717-S7z7uizfTfEu.png|kono:2016
54692|Noragami: Stray God|2010|Adachitoka|Action, Adventure, Drama, Romance, Supernatural|8.2|J||27|109|F|Tragedy, Shounen|bx54692-3vWUzvrCyArN.png|
86399|That Time I Got Reincarnated as a Slime|2015|Fuse, Taiki Kawakami|Action, Adventure, Comedy, Fantasy|8.2|J|||||Isekai, Shounen|nx86399-NwbRFVh5koqc.jpg|kodansha:2022
99609|I Want to Eat Your Pancreas|2016|Yoru Sumino, Izumi Kirihara|Drama, Romance, Slice of Life|8.3|J||2|10|F|Tragedy, Coming of Age, School, Seinen|bx99609-hfnudDtTT1n5.jpg|
67707|Your Lie in April|2011|Naoshi Arakawa|Drama, Music, Romance, Slice of Life|8.3|J||11|44|F|Tragedy, School, Coming of Age|bx67707-srHFl9GBmfig.png|kodansha:2013
98544|Moriarty the Patriot|2016|Conan Doyle, Ryousuke Takeuchi, Hikaru Miyoshi|Mystery, Psychological, Thriller|8.3|J|||||Historical, Detective, Gore|bx98544-UzMzrwxRii6p.jpg|
180891|Absolute Regression|2024|JP, Jin-Hwan Park, Yeong-Hun Jang|Action, Fantasy|8.3|K|||||Martial Arts|bx180891-ZBbyOWSYI41R.jpg|
100954|Sweet Home|2017|Carnby Kim, Yeong-Chan Hwang|Drama, Horror, Psychological, Supernatural, Thriller|8.2|K||12|141|F|Post-Apocalyptic, Tragedy, Coming of Age, Gore, Philosophy|bx100954-xY0Vw2sRRo8t.png|
86569|Ace of the Diamond Act II|2015|Yuuji Terajima|Slice of Life, Sports|8.6|J||34|308|F|Shounen, School|bx86569-KC2nXAGtv0Cx.jpg|
44790|Magi: The Labyrinth of Magic|2009|Shinobu Ootaka|Action, Adventure, Drama, Fantasy|8.2|J||37|369|F|Shounen, Philosophy|bx44790-4Rzup5aNVcVC.png|shogakukan:2013
68071|Spirit Circle|2012|Satoshi Mizukami|Action, Comedy, Romance, Sci-Fi, Supernatural|8.3|J||6|46|F|Philosophy, Seinen, Tragedy|bx68071-TJlBvhc4aa8y.jpg|
86770|The Girl From the Other Side: Siúil, a Rún|2015|Nagabe|Drama, Fantasy, Mystery|8.2|J||11|53|F|Philosophy, Tragedy|bx86770-vjBM79Z1GVbs.jpg|
114998|Bungo Stray Dogs Beast|2019|Kafka Asagiri, Shiwasu Hoshikawa|Action, Drama, Mystery, Supernatural|8.5|J||4|22|F|Super Power, Detective, Tragedy|bx114998-JTCzDczl8eBD.jpg|
169272|Tune In to the Midnight Heart|2023|Masakuni Igarashi|Comedy, Romance|8.3|J|||||Shounen|bx169272-1a2RZ43tqOdw.jpg|
63031|Alice in Borderland|2010|Haro Aso|Action, Drama, Horror, Psychological, Supernatural, Thriller|8.2|J||18|87|F|Tragedy, Philosophy, Gore, Shounen, Isekai|nx63031-lE9pKD3cpmVK.jpg|
85734|Tamen De Gushi|2014|Tan Jiu|Comedy, Romance, Slice of Life|8.2|C|||||Coming of Age, School, Iyashikei, Long Strip|bx85734-yllpIVoPjADr.jpg|
33378|Kimi ni Todoke: From Me to You|2006|Karuho Shiina|Comedy, Drama, Romance, Slice of Life|8.2|J||30|127|F|Shoujo, School, Coming of Age|bx33378-G9sHqsJryoP2.jpg|kodansha:2008 kono:2008
31061|Detective Conan|1994|Goushou Aoyama|Adventure, Comedy, Mystery, Romance|8.3|J|||||Detective, Tragedy, Shounen|bx31061-SJQb7931MG7m.jpg|shogakukan:2000
172619|The Extra’s Academy Survival Guide|2023|Green Kyrin, Korita|Action, Fantasy|8.2|K|||||School, Isekai, Long Strip|bx172619-LSoXY45QAas4.jpg|
33082|Nichijou|2006|Keiichi Arawi|Comedy, Slice of Life|8.3|J|||||School, Shounen, Parody|bx33082-YrGJ9Tj3UJ3a.png|
30401|Parasyte|1989|Hitoshi Iwaaki|Action, Drama, Horror, Psychological, Sci-Fi|8.2|J||10|64|F|Seinen, Super Power, Gore, Philosophy, Tragedy|bx30401-siY6wmwnHFi6.png|kodansha:1993
67755|Saiki Kusuo no Ψ-nan|2012|Shuuichi Asou|Comedy, Slice of Life, Supernatural|8.3|J||26|290|F|Super Power, School, Shounen, Parody|bx67755-pP4eYGRHFzaM.jpg|
33285|Holyland|2000|Kouji Mori|Action, Psychological|8.2|J||18|182|F|Martial Arts, Philosophy, Coming of Age, Seinen|bx33285-yjuQDsJCNFjb.jpg|
119701|The Spark in Your Eyes|2020|MURO|Drama, Fantasy, Romance|8.3|K|||230|F|Tragedy, Long Strip|bx119701-40dFpU3TkwLt.jpg|
104045|I Want to Love You Till Your Dying Day|2018|Nachi Aono|Fantasy, Romance|8.3|J|||||Tragedy, School|bx104045-uUwe9V8nG56B.png|
47051|Barakamon|2008|Satsuki Yoshino|Comedy, Slice of Life|8.3|J||19|146|F|Iyashikei|nx47051-2Qdu2XyoAv1z.jpg|
138072|JoJo no Kimyou na Bouken: The JOJOLands|2023|Hirohiko Araki|Action, Adventure, Supernatural|8.2|J|||||Super Power, Seinen|bx138072-G9PrTnqb8CRI.jpg|
138705|Suyo Webtoon-ui Na Kang-Rim|2021|Kyung-Min Lee, Jun-Hyeok Song|Comedy, Fantasy, Romance|8.3|K|||172|F|School|bx138705-zRSNhzP4U8zx.jpg|
116353|The Devil Butler|2019|Bao Ke Ai, Ye Xiao|Action, Fantasy|8.2|C|||||Martial Arts|bx116353-DYuIigXuPwpZ.jpg|
109921|My Love Mix-Up!|2019|Wataru Hinekure, Aruko|Comedy, Romance|8.3|J||9|41|F|Shoujo, Coming of Age, School|bx109921-ZWaFGbK85hFQ.jpg|
101131|Magus of the Library|2017|Mitsu Izumi|Adventure, Fantasy|8.3|J|||||Seinen, Philosophy, Coming of Age|bx101131-u4iK3v1VvfLq.jpg|
130429|I Shall Master this Family!|2021|Mon, Roah Kim|Drama, Fantasy, Romance|8.2|K|||||Long Strip|bx130429-m3PuqOmxBgoo.png|
131640|Lost in the Cloud|2020|Pas Kim|Drama, Psychological, Slice of Life|8.3|K|||131|F|Coming of Age, School, Tragedy|bx131640-pkggtmw8VUwa.jpg|
59211|Monthly Girls' Nozaki-kun|2011|Izumi Tsubaki|Comedy, Romance|8.2|J|||||Parody, School, Shounen|nx59211-ltc4FW9inrms.jpg|
30022|Rurouni Kenshin|1994|Nobuhiro Watsuki|Action, Adventure, Romance|8.2|J||28|259|F|Historical, Shounen, Martial Arts, Tragedy|bx30022-jxTlViun1o10.jpg|
37519|Kami nomi zo Shiru Sekai|2008|Tamiki Wakaki|Comedy, Fantasy, Romance|8.2|J||26|271|F|School, Shounen|bx37519-2A9eU21x8uVG.png|
85143|Tower of God|2010|SIU|Action, Adventure, Drama, Fantasy, Mystery|8.1|K|||||Super Power, Tragedy, Martial Arts, Long Strip, Philosophy|bx85143-23oup3ETbFJk.jpg|
100994|Hell’s Paradise: Jigokuraku|2018|Yuuji Kaku|Action, Adventure, Mystery, Supernatural|8.1|J||13|127|F|Philosophy, Gore, Tragedy, Historical, Shounen, Super Power|bx100994-f6CMjiQQNVeS.png|
98416|Dr. STONE|2017|Riichirou Inagaki, Boichi|Action, Adventure, Comedy, Sci-Fi|8.1|J||27|236|F|Post-Apocalyptic, Shounen, Philosophy, Space|b98416-L44f4idEGMAX.jpg|
31325|Phoenix|1966|Osamu Tezuka|Drama, Fantasy, Romance, Sci-Fi|8.4|J||16|134|X|Philosophy, Historical, Space|bx31325-n1n3iHr1K6xH.png|
30010|xxxHOLiC|2003|CLAMP|Comedy, Drama, Mystery, Supernatural|8.2|J||19|214|F|Seinen, Philosophy, Tragedy|bx30010-NEPm8nwp7e0M.png|
74307|Blank Canvas: My So-Called Artist's Journey|2011|Akiko Higashimura|Drama, Slice of Life|8.3|J||5|34|F|Coming of Age, Josei, Tragedy|bx74307-femphzZGNGYA.png|taisho:2015 jmaf:2015
30869|Zatch Bell!|2001|Makoto Raiku|Action, Adventure, Comedy, Fantasy|8.3|J||33|324|F|Shounen, Super Power, Coming of Age|bx30869-cZHLgwIOv6Lm.jpg|shogakukan:2002
33299|Spice & Wolf|2007|Isuna Hasekura, Keito Koume|Adventure, Drama, Fantasy, Romance, Supernatural|8.3|J||16|108|F|Seinen|bx33299-nUzvmDAp3fvA.jpg|
104063|Shadows House|2018|Soumatou|Fantasy, Horror, Mystery, Slice of Life, Supernatural|8.2|J|||||Tragedy, Seinen, Historical|bx104063-Fdhg8NQ7IOG0.png|
134191|After School Lessons for Unripe Apples|2020|sunkki|Comedy, Drama, Romance, Slice of Life|8.4|K|||||School, Long Strip|bx134191-xqewmy4yDSfR.jpg|
54705|The Flowers of Evil|2009|Shuuzou Oshimi|Drama, Psychological, Romance|8.1|J||11|58|F|Coming of Age, Philosophy, Tragedy, School, Shounen, Sexual Violence|bx54705-78Th5SRaL0Ns.png|
30029|Paradise Kiss|1999|Ai Yazawa|Drama, Romance|8.2|J||5|48|F|Josei, Coming of Age, School, Sexual Violence|nx30029-yQdvHqd3GxKy.jpg|
89278|Tobaku Datenroku Kaiji: One Poker-hen|2013|Nobuyuki Fukumoto|Drama, Psychological, Thriller|8.7|J||16|155|F|Seinen, Tragedy|bx89278-2nemnSgiesJa.jpg|
110605|Leviathan|2018|Kyung-Tak Lee, Mi-Young No|Action, Adventure, Fantasy|8.2|K||9|115|F|Post-Apocalyptic, Tragedy, Gore|bx110605-GFEUCygfbntb.jpg|
30043|Eyeshield 21|2002|Riichirou Inagaki, Yuusuke Murata|Comedy, Sports|8.2|J||37|333|F|Shounen, Coming of Age|bx30043-b2SqUjwSzfIH.png|
144946|Gachiakuta|2022|Kei Urana|Action, Drama, Fantasy|8.1|J|||||Shounen, Post-Apocalyptic, Super Power, Tragedy|bx144946-cscic3n2SwdY.jpg|kodansha:2026
30583|Claymore|2001|Norihiro Yagi|Action, Adventure, Fantasy, Horror|8.1|J||27|159|F|Super Power, Gore, Tragedy|bx30583-Ysqwu8uryIUX.png|
85364|One Punch Man|2009|ONE|Action, Comedy, Sci-Fi, Supernatural|8.3|J|||||Super Power, Philosophy, Parody, Martial Arts|bx85364-O28PUKbABg8y.jpg|
30149|BLAME!|1997|Tsutomu Nihei|Action, Drama, Horror, Psychological, Sci-Fi|8.1|J||10|66|F|Seinen, Post-Apocalyptic, Cyberpunk, Tragedy, Gore|bx30149-YetcNrfacNVj.jpg|
111233|Call of the Night|2019|Kotoyama|Comedy, Psychological, Romance, Slice of Life, Supernatural|8.1|J||20|203|F|Tragedy, Shounen, Coming of Age, Detective, Gore|bx111233-bQQV6KWMBXz4.jpg|shogakukan:2022
101311|Bakemonogatari|2018|Ito Oogure, NISIOISIN|Action, Comedy, Drama, Mystery, Romance, Supernatural|8.2|J||22|193|F|Philosophy, Tragedy|bx101311-NOQuXK7eRHDm.jpg|
141013|How to Win My Husband Over|2021|Si-Ru, Nyangiwa Hyangsillyo|Drama, Fantasy, Romance|8.2|K|||||Tragedy, Isekai, Long Strip|bx141013-YZhKrs2IqxWY.png|
111075|A Stepmother’s Märchen|2019|ORKA, Nyangiwa Hyangsillyo|Drama, Fantasy, Romance|8.2|K|||||Tragedy, Long Strip|bx111075-ZSqT1Z2XASRp.jpg|
132182|Blue Box|2021|Kouji Miura|Drama, Romance, Slice of Life, Sports|8.1|J||28|251|F|School, Coming of Age, Shounen|bx132182-maXh2QzYPrqR.jpg|
111258|Bocchi the Rock!|2018|Aki Hamaji|Comedy, Music, Slice of Life|8.2|J|||||Seinen|bx111258-JWKMq8VGpdiL.jpg|
212562|Goedame Tteoreojyeodo Chulgeuneul Haeya Haneunguna|2026|CarroToon, Ssyung-Nyung, Deok-Su Baek|Drama, Fantasy, Horror, Supernatural|8.4|K|||||Long Strip, Isekai, Gore|bx212562-huzVxCEUCcfM.jpg|
149544|The Guy She Was Interested In Wasn't a Guy at All|2022|Sumiko Arai|Music, Romance|8.1|J|||||School, Josei|bx149544-466pXfETA8oP.jpg|
86036|SHIORI EXPERIENCE: Jimi na Watashi to Hen na Ojisan|2013|Yuukou Osada, Kazuya Machida|Comedy, Drama, Music|8.3|J|||||Seinen, Coming of Age|bx86036-DoupTOnfjQSg.png|
129574|1-nichi Go ni Shinu Gorilla|2021|Sui Ishida|Comedy|8.3|J|||3|F|Tragedy, Philosophy|bx129574-knBGx96XqrCR.jpg|
33731|Solanin|2005|Inio Asano|Drama, Music, Slice of Life|8.1|J||2|30|F|Coming of Age, Seinen, Tragedy|bx33731-AnTmPqTS2W8C.jpg|
69883|Assassination Classroom|2012|Yuusei Matsui|Action, Comedy, Sci-Fi, Supernatural|8.1|J||21|188|F|School, Shounen, Tragedy|bx69883-zDt4DUXkQS5N.png|kono:2014
41327|One Outs|1998|Shinobu Kaitani|Psychological, Sports|8.3|J||20|176|F|Seinen, Philosophy|bx41327-ayO3EwG9Hcgk.png|
120980|Nano Machine|2020|Geobalhan, Geumgangbulgoe, Hanjungwollya|Action, Adventure, Fantasy, Sci-Fi|8.1|K|||||Martial Arts, Gore|bx120980-RZ9WLd0o9hyo.jpg|
104677|Her Tale of Shim Chong|2017|seri, Biwan|Drama, Romance|8.3|K||7|90|F|Historical, Long Strip, Tragedy|bx104677-p6TjXRd1gsDY.jpg|
33575|The Legend of the Strongest, Kurosawa!|2003|Nobuyuki Fukumoto|Action, Comedy, Drama, Psychological|8.3|J||11|90|F|Philosophy, Seinen, Tragedy|nx33575-gfErcv5f2CL4.jpg|
98587|BEASTARS|2016|Paru Itagaki|Drama, Mystery, Psychological, Romance, Slice of Life|8.1|J||22|196|F|Coming of Age, School, Philosophy, Tragedy, Shounen|bx98587-useiMvZ0nfya.png|tezuka:2018 kodansha:2018 taisho:2018
30704|Trigun Maximum|1997|Yasuhiro Nightow|Action, Adventure, Comedy, Drama, Sci-Fi|8.3|J||14|104|F|Post-Apocalyptic, Seinen, Philosophy, Super Power, Tragedy, Gore|bx30704-l8ouaKlmym4a.jpg|
30085|Azumanga Daioh|1999|Kiyohiko Azuma|Comedy, Slice of Life|8.2|J||4|69|F|School, Shounen|n30085-EiFHtQfdeHjp.jpg|
147149|Smoking Behind the Supermarket with You|2022|Jinushi|Comedy, Romance, Slice of Life|8.1|J|||||Seinen, Iyashikei|bx147149-9DQ4upJAV2kQ.jpg|
39711|Bakuman。|2008|Tsugumi Ooba, Takeshi Obata|Comedy, Drama, Romance, Slice of Life|8.1|J||20|176|F|Shounen, Coming of Age|bx39711-tjPWXT1AW321.jpg|kono:2010
148305|Within The Villainess|2021|Nazuna Shiraume, Makiburo|Drama, Fantasy|8.3|J||6|36|F|Josei, Isekai, Tragedy|bx148305-vlTtmpq7KbiL.jpg|
85911|Tomodachi Game|2013|Mikoto Yamaguchi, Yuuki Satou|Drama, Mystery, Psychological|8.1|J||26|130|F|Tragedy, Shounen|bx85911-Z6xE67IxevPA.jpg|
30024|D.Gray-man|2004|Katsura Hoshino|Action, Adventure, Fantasy|8.1|J|||||Tragedy, Super Power, Shounen, Historical|bx30024-UUUz8xxkt8pc.jpg|
98351|Laid-Back Camp|2015|Afro|Comedy, Slice of Life|8.3|J|||||Iyashikei, Seinen|bx98351-cv6xQvSwK9GP.png|
143003|Daytime Star|2021|Godago, Chae-Eun|Drama, Romance|8.3|K|||77|F|Long Strip|bx143003-a7qgBkkS56iI.jpg|
85316|Dead Dead Demon's Dededede Destruction|2014|Inio Asano|Comedy, Drama, Sci-Fi, Slice of Life|8.1|J||12|101|F|Seinen, Military, Coming of Age, Philosophy, Tragedy, School, Post-Apocalyptic|bx85316-EGrSrwSMeOxd.jpg|shogakukan:2020 jmaf:2022
30974|Basara|1990|Yumi Tamura|Action, Adventure, Drama, Fantasy, Romance|8.3|J||27|107|F|Shoujo, Post-Apocalyptic, Coming of Age, Military, Tragedy, Philosophy|bx30974-Ck0pncZ7LEnW.png|
109501|My Love Story with Yamada-kun at Lv999|2019|Mashiro|Comedy, Drama, Romance|8.1|J|||||Shoujo|bx109501-eT3s7wv5gkrB.jpg|
33866|Black Butler|2006|Yana Toboso|Action, Fantasy, Mystery, Supernatural|8.1|J|||||Tragedy, Historical, Detective, Shounen|bx33866-3BaQrUrA7c2w.jpg|
97701|Machida-kun no Sekai|2015|Yuki Andou|Comedy, Drama, Romance, Slice of Life|8.2|J||7|28|F|Iyashikei, Shoujo, Philosophy, School|nx97701-riOfVFOVLKCk.png|tezuka:2016
108027|Hirano and Kagiura|2019|Shou Harusono|Comedy, Romance, Slice of Life|8.4|J|||||Shoujo, School|bx108027-le6EQPfpeCmY.jpg|
30660|The Rose of Versailles|1972|Riyoko Ikeda|Drama, Romance|8.3|J||10|85|F|Shoujo, Historical, Tragedy, Coming of Age, Philosophy, Military|bx30660-Icv6F3I6ZwyA.jpg|
32921|Maid-sama!|2005|Hiro Fujiwara|Comedy, Romance|8.1|J||18|99|F|Shoujo, School|bx32921-joMcvusRyZV6.jpg|
101557|The Dangers in My Heart|2018|Norio Sakurai|Comedy, Romance, Slice of Life|8.1|J||14|199|F|School, Coming of Age, Shounen|bx101557-bEJu54cmVYxx.jpg|
85165|Innocent|2013|Shinichi Sakamoto|Drama, Psychological|8.1|J||9|99|F|Historical, Seinen, Tragedy, Coming of Age, Gore, Philosophy|bx85165-owwLAkh5RdBr.png|jmaf:2021
33572|Gambling Apocalypse Kaiji|1996|Nobuyuki Fukumoto|Drama, Psychological, Thriller|8.3|J||13|158|F|Seinen|bx33572-3M5IvzI17oEm.png|kodansha:1998
105747|I Had That Same Dream Again|2017|Yoru Sumino, Izumi Kirihara|Drama, Psychological, Slice of Life, Supernatural|8.2|J||3|12|F|Philosophy, School, Seinen, Tragedy|nx105747-lCVcrqITuq92.jpg|
51498|Umineko When They Cry Episode 5: End of the Golden Witch|2010|Ryukishi07, Akitaka|Drama, Fantasy, Horror, Mystery|8.4|J||6|27|F|Detective, Tragedy, Shounen|bx51498-a5IINkuqbXvy.png|
30610|Skip Beat!|2002|Yoshiki Nakamura|Drama, Romance|8.2|J|||||Shoujo|bx30610-HHSa8X8Hupxk.png|
48200|Classmates|2007|Asumiko Nakamura|Comedy, Drama, Romance, Slice of Life|8.3|J||2|16|F|School, Coming of Age|bx48200-oQjohHAOGAr6.jpg|
78347|Welcome to the Ballroom|2011|Tomo Takeuchi|Drama, Romance, Sports|8.2|J|||||Coming of Age, Shounen|bx78347-UZ11VpwH5e0s.png|
106867|My Dearest Self With Malice Aforethought|2018|Hajime Inoryu, Shouta Itou|Drama, Horror, Mystery, Psychological, Slice of Life, Thriller|8.1|J||11|98|F|Seinen, Detective, Tragedy, Gore|nx106867-exeApKyXHJNH.jpg|
40443|Bakuon Rettou|2002|Tsutomu Takahashi|Action, Drama, Psychological|8.3|J||18|105|F|Coming of Age, Seinen, Tragedy|bx40443-sjFrtR4EETRD.jpg|
87350|Wake up, Sleeping Beauty|2014|Megumi Morino|Drama, Romance, Supernatural|8.2|J||6|26|F|Shoujo|bx87350-QsRzoijTEyjQ.jpg|
30768|Battle Angel Alita|1990|Yukito Kishiro|Action, Sci-Fi|8.1|J||9|54|F|Cyberpunk, Seinen, Tragedy, Post-Apocalyptic, Gore, Martial Arts|bx30768-CQ5ITQ2YAX7R.jpg|
55096|Silver Spoon|2011|Hiromu Arakawa|Comedy, Drama, Slice of Life|8.2|J||15|131|F|School, Coming of Age, Shounen|bx55096-xdMg0fzQY52d.png|shogakukan:2012 taisho:2012
104973|The Reason Why Raeliana Ended Up at the Duke's Mansion|2017|Go-Rae, Milcha|Fantasy, Mystery, Romance|8.1|K||9|158|F|Isekai|bx104973-5KZSV2FK9BMt.jpg|
85435|The Ancient Magus' Bride|2013|Kore Yamazaki|Drama, Fantasy, Romance, Slice of Life, Supernatural|8.1|J|||||Shounen|nx85435-GEy771ZSyuO0.jpg|
97216|The Saga of Tanya the Evil|2016|Carlo Zen, Chika Toujou|Action, Fantasy|8.2|J|||||Military, Seinen, Historical, Isekai|bx97216-hleh4PmFoUgr.png|
53571|Sunny|2010|Taiyou Matsumoto|Drama, Psychological, Slice of Life|8.2|J||6|37|F|Seinen, Tragedy|bx53571-7EjpSQ9lOosx.png|shogakukan:2015
104533|Romance 101|2018|Nam-Su|Comedy, Romance, Slice of Life|8.3|K||12|158|F||bx104533-23iv4nryrctR.jpg|
182066|The Regressed Mercenary Has a Plan|2024|Gold Haeng, Jin-Seok Park|Action, Fantasy|8.1|K||||||bx182066-kqOV7WW1DAH4.jpg|
101517|Jujutsu Kaisen|2018|Gege Akutami|Action, Drama, Supernatural|8.0|J||30|272|F|Super Power, Shounen, Tragedy, Martial Arts, Gore|bx101517-H3TdM3g5ZUe9.jpg|
86265|Kengan Ashura|2012|Yabako Sandrovich, Daromeon|Action, Sports|8.1|J||27|260|F|Martial Arts, Tragedy, Shounen|bx86265-TyETC1VA9qWd.jpg|
100991|ACT-AGE|2018|Tatsuya Matsuki, Shiro Usazaki|Drama, Psychological, Slice of Life|8.1|J||12|123|X|Coming of Age, Philosophy, Shounen|bx100991-E044nvi94bWW.png|
86279|Boarding School Juliet|2015|Yousuke Kaneda|Action, Comedy, Romance|8.1|J||16|121|F|School, Shounen|nx86279-UF065BhrwVHW.jpg|
51499|Umineko When They Cry Episode 6: Dawn of the Golden Witch|2010|Ryukishi07, Hinase Momoyama|Drama, Horror, Mystery, Supernatural|8.4|J||6|26|F|Detective, Shounen|bx51499-NJEnwTEwGBZl.png|
144866|Akane-banashi|2022|Yuuki Suenaga, Takamasa Moue|Drama|8.1|J|||||Philosophy, Coming of Age, Shounen|bx144866-ummLIg6x419I.jpg|
30375|Initial D|1995|Shuuichi Shigeno|Action, Drama, Sports|8.2|J||48|725|F|Seinen, Coming of Age, School|nx30375-YFIIOwp5kSqW.jpg|
31218|Akagi: Yami ni Oritatta Tensai|1991|Nobuyuki Fukumoto|Action, Drama, Psychological|8.4|J||36|306|F|Philosophy, Seinen|bx31218-BuD2zbvvPH5B.jpg|
30012|Bleach|2001|Tite Kubo|Action, Adventure, Supernatural|8.0|J||74|706|F|Shounen, Super Power, Coming of Age, Tragedy, Gore, Philosophy|bx30012-1epmVfTSv2rr.png|shogakukan:2004
122063|Shangri-La Frontier|2020|Ryousuke Fuji, Katarina|Action, Adventure, Comedy, Fantasy, Sci-Fi|8.1|J|||||Shounen|bx122063-j2wIvwb6yzPM.jpg|kodansha:2023
164857|Surviving the Game as a Barbarian|2023|Taesu Han, Team The Jick, MIDNIGHT STUDIO|Action, Adventure, Fantasy|8.1|K|||||Isekai|bx164857-MVeV0leMZb0m.jpg|
126399|A Home Far Away|2020|Teki Yatsuda|Drama, Romance|8.4|J||1|7|F|Tragedy, Sexual Violence|bx126399-nE4pxGQRd5tm.jpg|
30011|Naruto|1999|Masashi Kishimoto|Action, Adventure, Supernatural|8.0|J||72|700|F|Shounen, Coming of Age, Super Power, Martial Arts, Tragedy, Philosophy|nx30011-9yUF1dXWgDOx.jpg|
114027|Boy Meets Maria|2017|Kousei Eguchi|Drama, Psychological, Romance|8.1|J||1|7|F|School, Philosophy, Tragedy, Sexual Violence|bx114027-Gnc0xPTUvmrb.jpg|
52651|THE BREAKER - NEW WAVES|2010|Geuk-Jin Jeon, Jin-Hwan Park|Action, Comedy, Drama, Romance|8.1|K||20|203|F|Martial Arts|22651.jpg|
129210|Roxana|2021|Mongdang, Yoreumppit, Kin|Drama, Fantasy, Horror, Psychological, Romance|8.1|K|||||Isekai, Gore, Long Strip|bx129210-3QmLApie5gYJ.jpg|
30443|Mars|1996|Fuyumi Souryou|Drama, Psychological, Romance, Thriller|8.2|J||15|41|F|Shoujo, Coming of Age, School, Tragedy, Sexual Violence|bx30443-31PeQDDqPPva.png|
30661|Sayonara, Zetsubou-Sensei|2005|Kouji Kumeta|Comedy|8.2|J||30|301|F|Philosophy, School, Parody, Tragedy|bx30661-MqRCLWra41nS.jpg|kodansha:2007
153007|The Bugle Call: Song of War|2022|Mozuku Sora, Higoro Toumori|Action, Fantasy, Psychological|8.2|J|||||Shounen, Tragedy, Super Power, Military, Philosophy|bx153007-OvXOv4nRDmtL.jpg|
105469|Jujutsu Kaisen 0|2017|Gege Akutami|Action, Supernatural|8.0|J||1|4|F|Shounen, School, Tragedy, Super Power|bx105469-IvLF5yIf6LBC.jpg|
30735|Black Lagoon|2002|Rei Hiroe|Action, Adventure, Comedy, Drama|8.1|J|||||Seinen, Military|nx30735-P31qXacg4eOc.jpg|
30908|Soul Eater|2003|Atsushi Ookubo|Action, Adventure, Comedy, Fantasy, Supernatural|8.0|J||25|117|F|Shounen, Super Power, School, Philosophy, Coming of Age|bx30908-nk6Ct4euJelZ.jpg|
98397|Blood on the Tracks|2017|Shuuzou Oshimi|Drama, Horror, Psychological|8.0|J||17|153|F|Seinen, Tragedy, Coming of Age, Philosophy|nx98397-5b3kSYyw7ykd.jpg|
79865|Ajin: Demi-Human|2012|Gamon Sakurai, Tsuina Miura|Action, Horror, Mystery, Psychological, Supernatural|8.0|J||17|99|F|Seinen, Super Power, Gore, Philosophy, Military|b79865-rwKmISrhJJyP.jpg|
36164|My Girl|2006|Sumomo Yumeka|Drama, Slice of Life|8.2|J||5|44|F|Seinen, Iyashikei|bx36164-s0tdXewGmPd3.png|
45306|Takemitsu Zamurai|2006|Issei Eifuku, Taiyou Matsumoto|Drama, Slice of Life|8.3|J||8|84|F|Seinen, Historical|nx45306-PAK2NBgJFIHo.jpg|tezuka:2011
120440|Positively Yours|2020|Lee Jung, Gi Kang|Comedy, Drama, Romance, Slice of Life|8.1|K||8|82|F|School|bx120440-PdrYcdsMheyO.jpg|
101176|A Man and His Cat|2017|Umi Sakurai|Drama, Music, Slice of Life|8.2|J|||||Iyashikei, School|bx101176-No1SQf8YBkMk.jpg|
30106|Cardcaptor Sakura|1996|CLAMP|Adventure, Comedy, Fantasy, Mahou Shoujo, Romance|8.1|J||12|50|F|Shoujo, School|bx30106-GgFOXeyB70xj.png|
155471|I Love Amy|2022|Eonni|Drama, Romance|8.2|K||4|56|F|Long Strip, School, Tragedy|bx155471-4CpouTNo5tQs.jpg|
30915|Rookies|1998|Masanori Morita|Comedy, Drama, Sports|8.2|J||24|233|F|Coming of Age, Shounen, School|bx30915-bimfJSD4pzdl.jpg|
213942|Dungeon-eul Geurineun Hwaga|2026|O-Sot, Toothless, Chwimigeuljuui|Fantasy, Mystery, Thriller|8.3|K|||||Long Strip|bx213942-bmqafwT9feOb.jpg|
34625|The Summit of the Gods|2000|Baku Yumemakura, Jirou Taniguchi|Adventure, Drama, Mystery, Psychological, Sports|8.2|J||5|47|F|Philosophy, Seinen, Historical, Tragedy|bx34625-OrkkDW8S3r9y.png|jmaf:2001
31075|7SEEDS|2001|Yumi Tamura|Adventure, Drama, Horror, Mystery, Psychological, Romance, Sci-Fi|8.2|J||35|178|F|Josei, Post-Apocalyptic, Tragedy, Coming of Age, Gore|bx31075-0sTogC04TmSi.jpg|shogakukan:2006
30031|Love★Com|2001|Aya Nakahara|Comedy, Drama, Romance|8.1|J||17|72|F|School, Shoujo, Coming of Age|bx30031-xUpamYLeMCUl.png|
98689|King's Maker|2017|Haga, Ji-Yeong Kang|Drama, Fantasy, Romance|8.2|K||3|38|F|Coming of Age, Long Strip, Historical, Tragedy|bx98689-9wJyiqicaHlD.jpg|
46144|Umineko When They Cry Episode 4: Alliance of the Golden Witch|2009|Ryukishi07, Souichirou|Drama, Horror, Mystery, Psychological|8.3|J||6|29|F|Shounen, Detective, Tragedy|bx46144-kMickolpxaci.png|
30009|Tsubasa RESERVoir CHRoNiCLE|2003|CLAMP|Action, Adventure, Drama, Fantasy, Romance|8.1|J||28|233|F|Tragedy, Shounen, Post-Apocalyptic|bx30009-09bbURlklWWL.jpg|
106758|The Eminence in Shadow|2018|Anri Sakano, Daisuke Aizawa|Action, Comedy, Fantasy|8.0|J|||||Isekai, Parody, Shounen|bx106758-jtXpQYQqyNJv.jpg|
122060|See You in My 19th Life|2020|Hye Lee|Comedy, Drama, Romance|8.1|K||12|114|F||bx122060-ZDEmnfRw0YCb.jpg|
39699|Classmates|2006|Asumiko Nakamura|Drama, Romance, Slice of Life|8.1|J||1|6|F|Coming of Age, School|bx39699-qtuG8BilsMtO.png|
104780|Welcome to Ethics Class|2016|Shiori Amase|Drama, Psychological|8.1|J||10|56|F|Philosophy, School, Seinen, Sexual Violence|nx104780-FOjQn11oURnd.jpg|
40884|Ace of the Diamond|2006|Yuuji Terajima|Sports|8.2|J||47|418|F|Shounen|bx40884-L9caSaZHxWFG.png|kodansha:2010 shogakukan:2007
31183|Cross Game|2005|Mitsuru Adachi|Comedy, Drama, Romance, Sports|8.3|J||17|170|F|Shounen, Coming of Age, Tragedy, School|bx31183-XPsJ8LkOF3mD.jpg|shogakukan:2008
124139|Orb: On the Movements of the Earth|2020|Uoto|Drama|8.2|J||8|62|F|Historical, Seinen, Philosophy, Tragedy|bx124139-OOL1bW0HecJT.jpg|tezuka:2022
36812|Kyou kara Ore wa!!|1988|Hiroyuki Nishimori|Comedy|8.3|J||38|366|F|School, Shounen|bx36812-Cavpx8IJ0kwL.jpg|
138363|The Male Lead's Little Lion Daughter|2021|Ttona, Latine|Comedy, Drama, Fantasy, Romance|8.1|K|||||Historical, Isekai, Long Strip|bx138363-WCVXZgFuKtsH.jpg|
30214|Mobile Suit Gundam: The Origin|2001|Yoshiyuki Tomino, Hajime Yatate, Yoshikazu Yasuhiko|Action, Drama, Mecha, Sci-Fi|8.3|J||24|112|F|Military, Space, Tragedy, Coming of Age|nx30214-tGqlmMHCs3lT.jpg|
173062|Walking Home with You|2023|Mai Matsuda|Comedy, Romance, Slice of Life|8.2|J|||||School, Seinen, Iyashikei|bx173062-PH1Lix703MdU.jpg|
101177|Fly Me to the Moon|2018|Kenjirou Hata|Comedy, Romance, Slice of Life|8.0|J|||||Iyashikei, Historical, Coming of Age, Shounen, Parody|nx101177-FjjD5UWB3C3t.png|
103192|blanc|2018|Asumiko Nakamura|Drama, Romance, Slice of Life|8.4|J||2|11|F||bx103192-HO1EnnHabgCN.jpg|
98334|Blue Flag|2017|KAITO|Drama, Romance|8.0|J||8|54|F|Coming of Age, Shounen, Philosophy, School|bx98334-jyJD2etxVK1T.jpg|
38586|THE BREAKER|2007|Geuk-Jin Jeon, Jin-Hwan Park|Action, Comedy, Drama|8.0|K||10|72|F|Martial Arts, School|nx38586-F697FlJkHF9z.jpg|
143079|Touch Within the Abyss|2021|Moyori Mori|Drama, Psychological, Romance|8.3|J||1|6|F||bx143079-z0bIWJ18TOrv.jpg|
87459|My Lesbian Experience With Loneliness|2016|Kabi Nagata|Drama, Ecchi, Psychological, Slice of Life|8.0|J||1|6|F|Coming of Age, Philosophy|bx87459-KE9nHgcJhtgU.png|harvey:2018
31414|SKET DANCE|2007|Kenta Shinohara|Comedy, Drama|8.2|J||32|288|F|School, Shounen, Coming of Age, Parody, Tragedy|bx31414-tz6DO9Tns3e0.png|shogakukan:2009
174875|Eternity for You|2024|Yuama|Drama, Psychological, Romance|8.6|J|||1|F|Tragedy|bx174875-4dU2x0Rmtwqa.jpg|
108551|Don't Call it Mystery|2017|Yumi Tamura|Drama, Mystery|8.3|J|||||Philosophy, Detective, Josei, Tragedy|bx108551-g2ol2gakqllE.jpg|shogakukan:2021
58393|Sakamichi no Apollon|2007|Yuki Kodama|Drama, Music, Romance, Slice of Life|8.2|J||9|53|F|Josei, Coming of Age, Historical|bx58393-szrdyUApsPNn.png|shogakukan:2011 kono:2009
76282|Chikan Otoko|2004|Takuma Yokota|Comedy, Drama, Romance|8.1|J|||23|F|Seinen, Parody|bx76282-u4vFI3SwcaD1.jpg|
126559|Fool Night|2020|Kasumi Yasuda|Drama, Psychological, Sci-Fi, Thriller|8.1|J|||||Seinen, Post-Apocalyptic, Tragedy|bx126559-MiEb13mkdPBL.jpg|
114003|Run Away With Me, Girl|2018|Battan|Drama, Romance, Slice of Life|8.1|J||3|19|F|Josei|bx114003-NUIkHPN4ynIY.jpg|
78621|Koe no Katachi|2011|Yoshitoki Ooima|Drama|8.1|J|1||1|F|School, Shounen, Tragedy|bx78621-5EoA5Nv06Ok4.jpg|
41734|Watashitachi no Shiawase na Jikan|2008|Sumomo Yumeka, Ji-Young Gong|Drama, Music, Psychological, Romance, Slice of Life|8.0|J||1|8|F|Tragedy, Seinen, Philosophy, Sexual Violence|11734.jpg|
69325|Erased|2012|Kei Sanbe|Drama, Mystery, Psychological, Supernatural, Thriller|8.0|J||9|49|F|School, Seinen, Detective, Tragedy|bx69325-17ud19Cg0xIO.jpg|
143099|Your Eternal Lies|2021|Kkomak, Jeonhuchi|Drama, Fantasy, Mystery, Romance|8.2|K|||80|F|Long Strip|bx143099-N3sD29ifXknt.jpg|
137304|Return of the Mad Demon|2021|JP, Hi Lee, Jin-Seong Yu|Action, Fantasy|8.0|K|||||Martial Arts, Long Strip|bx137304-XZ91kOmUIMQo.png|
128963|Surviving Romance|2021|Yeon Lee|Fantasy, Horror, Supernatural|8.1|K||7|101|F|School, Isekai, Tragedy, Gore, Long Strip|bx128963-LbQG8jCTeBtj.jpg|
100932|Heesu in Class 2|2017|Lily|Romance|8.2|K||4|90|F|School, Coming of Age, Long Strip|bx100932-EIlHgt7ceNZB.png|
45547|Kiichi VS|2007|Hideki Arai|Drama, Psychological|8.5|J||11|111|F|Philosophy, Seinen, Tragedy|bx45547-sAOWG4CYBq6g.jpg|
30053|Yu Yu Hakusho|1990|Yoshihiro Togashi|Action, Comedy, Drama, Romance, Supernatural|8.0|J||19|176|F|Shounen, Super Power, Martial Arts, Coming of Age, Philosophy|bx30053-wCR6xyGzeUYo.png|shogakukan:1993
159212|Tsuihou Sareru Tabi ni Skill wo te ni Ireta Ore ga, 100 no Isekai de 2-shuume Musou|2022|Tsukasa Jinmori, Takumi Hinoura|Action, Adventure, Comedy, Fantasy, Romance|8.1|J|||||Isekai, Tragedy, Seinen|bx159212-WVbxqBQfdlU4.jpg|
101942|Heavenly Delusion|2018|Masakazu Ishiguro|Adventure, Drama, Mystery|8.0|J|||||Post-Apocalyptic, Tragedy, Seinen, Super Power|bx101942-yjslDpT6XcpK.jpg|kono:2019
78025|Magi: The Adventures of Sinbad|2013|Shinobu Ootaka, Yoshifumi Ootera|Action, Adventure, Fantasy|8.1|J||19|182|F|Tragedy, Coming of Age, Shounen|bx78025-RrI7jNnJAGnA.jpg|
105641|The Girl I Like Forgot Her Glasses|2018|Koume Fujichika|Comedy, Romance|8.0|J||12|120|F|Iyashikei, School, Shounen|bx105641-17QzwtypyRxU.jpg|
30481|Planetes|1999|Makoto Yukimura|Drama, Psychological, Sci-Fi, Slice of Life|8.0|J||4|28|F|Space, Philosophy, Seinen, Tragedy, Iyashikei|bx30481-kHrCeVC8e0wR.jpg|
31474|Devilman|1972|Gou Nagai|Action, Adventure, Drama, Fantasy, Horror|8.0|J||5|53|F|Tragedy, Gore, Philosophy, Shounen|bx31474-R4x7qkjUfBw6.jpg|
120385|Log-in Murim|2020|Cheol-byeok Jang, Zero-BIG|Action, Adventure, Fantasy|8.0|K|||||Martial Arts|bx120385-4JYGuOR6cn72.jpg|
100109|The Witch and the Beast|2016|Kousuke Satake|Action, Adventure, Drama, Fantasy|8.1|J|||||Seinen, Gore|nx100109-NRfquo8rl5Gb.jpg|
30731|Eden: It's an Endless World!|1997|Hiroki Endo|Action, Drama, Psychological, Sci-Fi|8.0|J||18|131|F|Tragedy, Seinen, Post-Apocalyptic, Philosophy, Gore, Cyberpunk, Military, Coming of Age|bx30731-I2lMIZYDECe2.jpg|
102989|Summertime Rendering|2017|Yasuki Tanaka|Action, Drama, Mystery, Supernatural, Thriller|8.0|J||13|139|F|Shounen, Gore, Tragedy|nx102989-m8Dy8aSLcHLS.png|
85617|Seaside Stranger: Harukaze no Étranger|2014|Kanna Kii|Comedy, Drama, Romance, Slice of Life|8.1|J|||||Iyashikei|nx85617-sO7sJy6A2brd.jpg|
87216|Demon Slayer: Kimetsu no Yaiba|2016|Koyoharu Gotouge|Action, Adventure, Drama, Supernatural|7.9|J||23|207|F|Shounen, Tragedy, Gore, Historical|bx87216-c9bSNVD10UuD.png|tezuka:2021
30868|Karakuri Circus|1997|Kazuhiro Fujita|Adventure, Mystery|8.3|J||43|425|F|Shounen, Martial Arts|nx30868-XGCo1uKIecx3.jpg|
155485|Dungeon Odyssey|2022|Min-U Son, Glump|Action, Fantasy|8.0|K||||||bx155485-YlWPkBFvWG3v.jpg|
168843|Little Mushroom|2023|Jinze Yuchi, Yi'er Jin, Maomao Tou|Drama, Romance, Sci-Fi|8.5|C|||||Post-Apocalyptic, Military, Long Strip|b168843-k8r2I9zLc9ks.jpg|
135083|WIND BREAKER|2021|Satoru Nii|Action, Comedy, Drama|8.0|J|||||Shounen, Martial Arts, Coming of Age, School|bx135083-TQbNFWKGJJHW.jpg|
87423|The Promised Neverland|2016|Kaiu Shirai, Posuka Demizu|Drama, Fantasy, Horror, Mystery, Psychological, Thriller|7.9|J||20|181|F|Coming of Age, Shounen, Gore, Philosophy|bx87423-gPNtu8QbGped.jpg|shogakukan:2017 kono:2018
147997|You and I Are Polar Opposites|2022|Koucha Agasawa|Comedy, Drama, Romance, Slice of Life|8.0|J||8|76|F|Iyashikei, Coming of Age, School, Shounen|bx147997-QSf3nuWPkYcE.jpg|
87170|Fire Punch|2016|Tatsuki Fujimoto|Action, Drama, Mystery, Psychological, Supernatural, Thriller|7.9|J||8|83|F|Post-Apocalyptic, Tragedy, Philosophy, Super Power, Gore, Coming of Age, Sexual Violence|bx87170-nyuwcN7rU4pc.jpg|
86481|Tsuredure Children|2012|Toshiya Wakabayashi|Comedy, Romance, Slice of Life|8.0|J||12|212|F|School, Shounen, Coming of Age|bx86481-drBTspZ1CIwo.jpg|
46922|School Babysitters|2009|Hari Tokeino|Comedy, Drama, Romance, Slice of Life|8.2|J|||||Shoujo, School, Iyashikei, Tragedy|nx46922-tdLvDn26ha2n.jpg|
40552|Lucifer and the Biscuit Hammer|2005|Satoshi Mizukami|Action, Comedy, Drama, Psychological, Supernatural|8.0|J||10|65|F|Coming of Age, Tragedy, Super Power, Martial Arts, Seinen, Philosophy|bx40552-cf6WGOEu9qyA.png|
125828|Sakamoto Days|2020|Yuuto  Suzuki|Action, Comedy|7.9|J||31|284|F|Shounen, Gore, Tragedy|bx125828-p78Z8SflkfmO.jpg|
97337|your name.|2016|Ranmaru Kotone, Makoto Shinkai|Drama, Romance, Supernatural|8.0|J||3|9|F|School, Tragedy, Coming of Age|bx97337-aotf0vw3Ta1F.jpg|
30436|Uzumaki: Spiral into Horror|1998|Junji Itou|Drama, Horror, Mystery, Psychological, Romance, Supernatural|7.9|J||3|20|F|Tragedy, Seinen, Gore, Philosophy|bx30436-Opk9ZubMPuDU.jpg|
32924|Historie|2003|Hitoshi Iwaaki|Adventure, Drama, Psychological|8.1|J|||||Historical, Seinen|bx32924-LIMg9fDPBi28.png|tezuka:2012 kodansha:2025 jmaf:2010
168656|The Dawn to Come|2023|Gi Kang, Ji-Hye U|Drama, Romance|8.1|K|||69|F|Long Strip|bx168656-rtY138UiCyc2.jpg|
37760|Hanma Baki|2005|Keisuke Itagaki|Action, Drama, Sports|8.1|J||37|314|F|Martial Arts, Shounen, Gore|bx37760-FZlKe8a4yWN2.png|
188249|Lord of Mysteries|2025|Chun Ba, Yuanyan de Qiqiu, Ai Qianshui de Wuzei|Action, Drama, Fantasy, Horror, Mystery, Thriller|8.4|C|||||Detective, Isekai, Historical, Long Strip|bx188249-Z9pRMdXVc4dh.png|
168984|Phantom Busters|2023|Neoshoco|Comedy, Drama, Slice of Life, Supernatural|8.1|J|||||School, Super Power, Shounen, Coming of Age|bx168984-i88j0nZipAxO.jpg|
96518|Bokutachi ga Yarimashita|2015|Muneyuki Kaneshiro, Hikaru Araki|Action, Comedy, Drama, Psychological, Romance, Slice of Life, Thriller|8.0|J||9|87|F|Seinen, Tragedy, Coming of Age, Philosophy, School|bx96518-9yAgOYCSJhMj.jpg|
169355|Kagurabachi|2023|Takeru Hokazono|Action, Drama, Fantasy|7.9|J|||||Shounen, Gore, Tragedy|bx169355-5pqzh1Wb4NOQ.png|
182516|The Hunter's Gonna Lay Low|2024|Magma, Ligong, Baek-Sam|Action, Drama, Romance, Sci-Fi, Supernatural|8.2|K|||||Super Power, Post-Apocalyptic, Long Strip|bx182516-6mHjKAiLH1eS.jpg|
30092|Sailor Moon|1991|Naoko Takeuchi|Drama, Fantasy, Mahou Shoujo, Romance|8.0|J||18|61|F|Shoujo, Coming of Age, Tragedy, Space, Super Power, Philosophy|bx30092-tjzz7ymlFfQu.png|kodansha:1993
142320|She Loves to Cook, and She Loves to Eat|2021|Sakaomi Yuzaki|Slice of Life|8.2|J|||||Josei|bx142320-qgMBM9ZdYlls.png|
86720|Helck|2014|Nanaki Nanao|Action, Adventure, Comedy, Fantasy|8.0|J||12|117|F|Tragedy, Shounen, Post-Apocalyptic|nx86720-hMyIB05OrKRC.jpg|
109398|Your Letter|2018|Hyeon-A Cho|Adventure, Drama, Mystery|8.1|K||1|10|F|School, Coming of Age, Long Strip|bx109398-TWU0uibNYdc7.jpg|
101233|The Way of the Househusband|2018|Kousuke Oono|Comedy, Slice of Life|7.9|J|||||Parody, Seinen, Iyashikei|nx101233-ipG2rYitNxyd.jpg|
35651|CROWS|1990|Hiroshi Takahashi|Action|8.1|J||26|101|F|Shounen, School, Martial Arts, Coming of Age|bx35651-sHp8kXGHwBZH.png|
108952|PIGPEN|2019|Carnby Kim, Beom-Sik Cheon|Drama, Horror, Mystery, Psychological, Thriller|8.0|K|||68|F|Tragedy, Gore|bx108952-wHZSxlOQxmxQ.jpg|
54294|Ao Haru Ride|2011|Io Sakisaka|Comedy, Drama, Romance, Slice of Life|7.9|J||13|53|F|Shoujo, School, Coming of Age|nx54294-Nabu5Ag0L2ay.jpg|
30838|Angel Densetsu|1993|Norihiro Yagi|Action, Comedy, Romance|8.0|J||15|89|F|Shounen, School, Parody, Tragedy|nx30838-Tr5B9b3gKbxf.jpg|
126297|Teenage Mercenary|2020|YC, Rakyeon|Action, Drama|7.9|K|||||Military, School, Martial Arts, Long Strip|bx126297-SPiM7QtUnJ4P.jpg|
37776|A Certain Scientific Railgun|2007|Kazuma Kamachi, Motoi Fuyukawa|Action, Comedy, Sci-Fi|8.1|J||21|180|F|Shounen, Super Power, School, Tragedy|nx37776-4DWOI7BlCEPq.jpg|
56704|Descending Stories: Showa Genroku Rakugo Shinju|2010|Haruko Kumota|Drama|8.3|J||10|32|F|Josei, Tragedy, Historical|bx56704-ZofbsbuLTByN.jpg|tezuka:2017 jmaf:2013
33573|Tobaku Hakairoku Kaiji|2000|Nobuyuki Fukumoto|Drama, Psychological, Thriller|8.3|J||13|134|F|Seinen|bx33573-hkqZOuUPGi2b.png|
47904|Princess Jellyfish|2008|Akiko Higashimura|Comedy, Drama, Romance, Slice of Life|8.0|J||17|94|F|Josei|nx47904-8UyJdg7HR52D.jpg|kodansha:2010
133795|Trapped|2019|Haemuri|Fantasy, Mystery, Psychological, Romance|8.1|K||12|203|F|Tragedy|bx133795-1myFqLT2oX59.png|
97830|To Your Eternity|2016|Yoshitoki Ooima|Adventure, Drama, Fantasy, Psychological, Supernatural|7.9|J||25|202|F|Tragedy, Coming of Age, Philosophy, Shounen, Gore|bx97830-Xl76R9pzLWOE.jpg|kodansha:2019
113981|Teito Seihai Kitan: Fate/type Redline|2019|Ryouji Hirano, Keikenchi, Type-Moon|Action, Comedy, Fantasy, Supernatural|8.1|J|||||Isekai, Historical, Military, Tragedy, Gore, Seinen|bx113981-ekewYcS9nTdJ.jpg|
163824|Revenge of the Baskerville Bloodhound|2023|San-Chaek Lee, Seol Arang, Lego Balbasseo|Action, Fantasy|7.9|K|||||Long Strip|bx163824-KiablxybJD6i.jpg|
149332|The Swordmaster's Son|2022|COBY, AZI, Je-Won Lee|Action, Adventure, Fantasy|7.9|K||||||bx149332-adkSyOFY3c5U.jpg|
99923|Spirit Fingers|2015|Gyeong-Chal Han|Comedy, Romance, Slice of Life|8.3|K||9|167|F|Coming of Age|bx99923-UeJr0giIJ1qp.jpg|
149756|Our Secret Alliance|2022|Cakenyam|Drama, Romance|8.1|K||5|75|F|School, Long Strip|bx149756-Dd9rGQZ3Jxai.jpg|
136220|Doom Breaker|2021|Cheong-Dam|Action, Fantasy|7.9|K||||||bx136220-u9sewv3u02mN.jpg|
103270|Our Dining Table|2015|Ori Mita|Romance, Slice of Life|8.1|J||1|8|F||nx103270-vTQTNVtcl1G6.jpg|
30320|Gakuen Alice|2002|Tachibana Higuchi|Comedy, Drama, Fantasy, Mystery, Romance, Supernatural|8.1|J||31|180|F|Tragedy, Shoujo, School, Super Power|bx30320-YHT3CjKwSH9j.jpg|
31600|Black Jack|1973|Osamu Tezuka|Drama|8.1|J||25|243|F|Tragedy, Shounen, Philosophy|nx31600-CCA5TUKJBQJh.jpg|kodansha:1977
47910|Yomawari Sensei|2004|Osamu Mizutani, Seiki Tsuchida|Drama, Psychological|8.1|J||9|45|F|School, Tragedy, Philosophy, Seinen|bx47910-AbjEJsv4Gps9.jpg|
72001|Chang Ge Xing|2011|Da Xia|Action, Adventure, Drama|8.1|C|||||Historical, Philosophy, Martial Arts|bx72001-ovt706Sru0FP.jpg|
65573|orange|2012|Ichigo Takano|Drama, Psychological, Romance, Sci-Fi, Supernatural|7.9|J||7|39|F|Shoujo, School, Tragedy|nx65573-PwRU3hisff0g.jpg|
31320|The Ravages of Time|2001|Mou Chan|Action, Adventure, Drama|8.1|C|||||Historical, Military, Tragedy, Philosophy, Martial Arts|bx31320-34hlJNSVlvbb.jpg|
123777|This Monster Wants to Eat Me|2020|Sai Naekawa|Drama, Horror, Psychological, Romance, Supernatural|8.0|J|||||Tragedy, Seinen, School|bx123777-sdb3Fts3FlVH.jpg|
146238|Re-Living My Life with a Boyfriend Who Doesn't Remember Me|2022|Gin Shirakawa, Eiko Mutsuhana|Comedy, Fantasy, Mystery, Romance|8.3|J|||||Shoujo, School|bx146238-FR7QP9PlSecP.jpg|kodansha:2026
85413|Yugami-kun ni wa Tomodachi ga Inai|2012|Jun Sakura|Comedy, Slice of Life|8.0|J||16|81|F|School, Coming of Age, Shounen|bx85413-AVnB0Oev1PDi.png|
156303|Home Office Romance|2022|Kintetsu Yamada|Comedy, Romance|8.0|J||1|21|F|Seinen|bx156303-AYybIaJF9vFo.jpg|
31408|The World Is Mine|1997|Hideki Arai|Adventure, Psychological|8.0|J||14|163|F|Philosophy, Seinen, Gore, Tragedy|bx31408-EnQkVthINjOI.png|
194727|A Regressor's Tale of Cultivation|2025|Mu-Hyeon Kim, Eomcheongnan|Action, Adventure, Fantasy|8.1|K|||||Martial Arts, Isekai, Long Strip|bx194727-QJfroi5vkpIr.jpg|
142894|My In-Laws are Obsessed with Me|2021|Seungu, Yun-Seol Han|Drama, Fantasy, Romance|8.0|K|||||Long Strip|bx142894-SRinclU1kzu9.jpg|
32895|Forest of Piano|1998|Makoto Isshiki|Drama, Music|8.2|J||26|242|F|Seinen|bx32895-UuiBOroOpyu2.png|jmaf:2008
31461|Sanctuary|1990|Yoshiyuki Okamura, Ryouichi Ikegami|Action, Drama, Thriller|8.0|J||12|108|F|Seinen, Tragedy|bx31461-G2omJg02hNbb.jpg|
180752|Ichi the Witch|2024|Osamu Nishi, Shiro Usazaki|Action, Adventure, Comedy, Fantasy|7.9|J|||||Shounen|bx180752-13CVO310XiEs.jpg|
33042|SoreMachi: And Yet the Town Moves|2005|Masakazu Ishiguro|Comedy, Mystery, Slice of Life|8.2|J||16|138|F|Seinen, School, Coming of Age, Detective|bx33042-attisLelnHUD.jpg|jmaf:2013
85533|Teasing Master Takagi-san|2012|Souichirou Yamamoto|Comedy, Romance, Slice of Life|7.9|J||20|190|F|School, Shounen|bx85533-lrXvNT9iH9sY.jpg|shogakukan:2020
30348|Genshiken|2002|Shimoku Kio|Comedy, Drama, Romance, Slice of Life|8.0|J||9|55|F|Seinen, Parody|bx30348-EFGs961WVp0n.png|
172729|They Are Still Being Shaken This Morning|2024|Eiji Masuda|Comedy, Romance|8.0|J|||||Shounen|bx172729-1owQQ5lhCBog.jpg|
107987|Whisper Me a Love Song|2019|Eku Takeshima|Drama, Music, Romance|7.9|J|||||School|bx107987-p5l7uOOecd3I.jpg|
146139|Maybe Meant to Be|2022|Kkultarae, Damcho|Comedy, Drama, Romance|7.9|K|||132|F|Long Strip|bx146139-wyY4cGEYK8Kf.jpg|
118269|Soulmate|2020|Wenzhi Lizi, Ke Ran Bing|Comedy, Drama, Romance, Slice of Life|8.1|C|||41|F|School, Long Strip|bx118269-EDtI7KeGpewU.jpg|
30267|HELLSING|1997|Kouta Hirano|Action, Horror, Supernatural|7.9|J||10|92|F|Seinen, Gore, Historical|bx30267-w3NHbBONJ4bN.jpg|
99140|My Solo Exchange Diary|2016|Kabi Nagata|Drama, Psychological, Slice of Life|8.0|J||2|28|F|Coming of Age|nx99140-8O9nxn9LVeK5.jpg|
115000|Unholy Blood|2020|Li-Na Lim|Action, Drama, Romance, Supernatural|7.9|K||8|93|F|Tragedy, Super Power, Detective, Long Strip|bx115000-O6LBH4sOEU5w.jpg|
85296|Requiem of the Rose King|2013|Aya Kanno|Action, Drama, Supernatural|8.0|J||17|78|F|Historical, Tragedy, Shoujo, Philosophy, Sexual Violence|bx85296-jPSdIR16W6VT.png|
154159|The Broken Ring: This Marriage Will Fail Anyway|2022|Chokam, Cheong-Gwa, Cha-Cha Kim|Drama, Fantasy, Psychological, Romance|8.0|C|||||Long Strip, Tragedy, Sexual Violence|bx154159-gppMB0osgXMa.jpg|
60315|Last Game|2011|Shinobu Amano|Comedy, Romance|7.9|J||11|66|F|Shoujo, Coming of Age|bx60315-eE0nNEZpmi2e.jpg|
56736|House of the Sun|2010|Taamo|Drama, Romance, Slice of Life|7.9|J||13|70|F|Coming of Age, Shoujo, Iyashikei, Tragedy|nx56736-qYpc12PAQMxi.jpg|
88867|BE BLUES!: Ao ni Nare|2011|Motoyuki Tanaka|Drama, Slice of Life, Sports|8.2|J||49|489|F|School, Shounen, Coming of Age|bx88867-0c5FpUlvsJy2.png|shogakukan:2014
201773|Haimiya Is Scary Cute|2025|Sumu Kamiyama|Comedy, Romance, Slice of Life|7.9|J|||||School, Shounen|bx201773-ecGmhCRhfu05.jpg|
114328|I Hear the Sunspot: Limit|2016|Yuki Fumino|Drama, Romance, Slice of Life|8.2|J||3|19|F|School|bx114328-6AvJEVMsupux.png|
159142|Firefly Wedding|2023|Oreco Tachibana|Drama, Romance|7.9|J||13|79|F|Tragedy, Josei, Historical|bx159142-S9GSi03mT8Qa.jpg|
130158|Murderous Lewellyn’s Candlelit Dinner|2020|Ri-Teo Yeong, Muk-Bu, Sumnagi|Drama, Mystery, Romance, Thriller|8.2|K||6|90|F|Tragedy, Long Strip|bx130158-zJ54zQRByZjz.jpg|
96754|Taisho Girl Fairy Tale|2015|Sana Kirioka|Drama, Romance, Slice of Life|8.0|J||5|42|F|Historical, Coming of Age, Shounen|nx96754-HHNc0SKT38aC.png|
113488|Weak Hero|2018|Seopass, Jin-Seok Kim|Action, Drama|7.9|K||19|268|F|School, Tragedy, Long Strip|bx113488-0ghq0eEnftk0.jpg|
30729|Emma|2001|Kaoru Mori|Romance, Slice of Life|8.0|J||10|72|F|Historical, Seinen|nx30729-oBQFQX1m4QXK.jpg|jmaf:2005
30419|Nodame Cantabile|2001|Tomoko Ninomiya|Comedy, Music, Romance, Slice of Life|8.1|J||25|152|F|Josei, Coming of Age|bx30419-lT7p72ItXPNK.jpg|kodansha:2004
44236|LOVE SO LIFE|2008|Kaede Kouchi|Romance, Slice of Life|8.0|J||17|111|F|Shoujo, Iyashikei|bx44236-MaTi4D6Pc6kh.jpg|
85235|School-Live!|2012|Norimitsu Kaihou, Sadoru Chiba|Horror, Mystery, Psychological, Slice of Life, Supernatural|7.9|J||12|78|F|Post-Apocalyptic, Coming of Age, Tragedy, School, Seinen|nx85235-yKMehnSXaoTv.jpg|
60079|The Sound of Magic: Annarasumanara|2010|Il-Kwon Ha|Drama, Psychological, Slice of Life, Supernatural|7.9|K||3|28|F|Philosophy, Coming of Age, School, Tragedy, Long Strip|bx60079-m0IndfC9eHAJ.png|
143031|I Want to End This Love Game|2021|Yuuki Doumoto|Comedy, Romance|7.9|J|||||Iyashikei, School, Shounen, Coming of Age|bx143031-TP062dcP0V8C.jpg|
189051|What a Bountiful Harvest, Demon Lord!|2025|Hyeon-Min Lee, Gang-Hyeon Yeo, Baek-Gyeong Mun|Comedy, Fantasy|8.0|K|||||Isekai, Long Strip|bx189051-ORxxDJZvMHxj.jpg|
34571|Snow White with the Red Hair|2006|Sorata Akizuki|Drama, Fantasy, Romance|7.9|J|||||Shoujo, Historical|bx34571-uRvqh90mPuGS.jpg|
85486|My Hero Academia|2014|Kouhei Horikoshi|Action, Adventure, Comedy, Drama, Fantasy|7.8|J||42|432|F|Super Power, Shounen, School, Coming of Age, Tragedy|bx85486-INqnYx8gL3eX.jpg|harvey:2019
119363|Player|2020|Jong-Seok Park, Hyeon-Jun Oh|Action, Adventure, Comedy, Fantasy|7.9|K|||264|F|Isekai, Super Power|bx119363-ogH6cjF0JW2x.jpg|
153513|Tyrant of the Tower Defense Game|2022|Hajeong, Gyong, Eun-Garam Ryu|Action, Fantasy|7.9|K|||||Military, Tragedy|bx153513-dzG6p5H2wrN2.jpg|
125116|Wistoria: Wand and Sword|2020|Fujino Oomori, Toshi Aoi|Action, Adventure, Comedy, Drama, Fantasy|7.9|J|||||School, Shounen, Tragedy|bx125116-ZfCpel1WOdmF.jpg|
31149|Fist of the North Star|1983|Yoshiyuki Okamura, Tetsuo Hara|Action, Drama, Sci-Fi|7.9|J||27|245|F|Martial Arts, Post-Apocalyptic, Shounen, Tragedy, Gore, Philosophy|bx31149-TOwqxOlY1Zs0.jpg|
99549|Karakai Jouzu no (Moto) Takagi-san|2017|Souichirou Yamamoto, Mifumi Inaba|Comedy, Romance, Slice of Life|7.9|J||23|314|F|Iyashikei, Shounen|bx99549-mrZIpNsPFsCm.png|
68105|Kase-san and...|2010|Hiromi Takashima|Romance, Slice of Life|7.9|J||5|25|F|Coming of Age, Shoujo, School|bx68105-BzzbeASA2vGP.jpg|
141756|Please Bully Me, Miss Villainess!|2021|Can Ye, Duan S, Chise|Comedy, Fantasy, Romance|8.0|C|||||Long Strip, Isekai, School|bx141756-vIDusikh4O38.png|
154361|Debut or Die!|2022|Jang Jin, So-Heun, Deok-Su Baek|Drama, Fantasy, Music|8.1|K||||||bx154361-exmdrQ6zZJdR.jpg|
56144|The Daily Lives of High School Boys|2009|Yasunobu Yamauchi|Comedy, Slice of Life|8.0|J||7|138|F|Shounen, School|nx56144-9XxJWQTZFoJW.jpg|
140495|Tamon’s B-Side|2021|Yuki Shiwasu|Comedy, Romance|8.0|J|||||Shoujo|bx140495-KShvq9a2Qto1.jpg|
188781|Ctrl+Alt+Resign|2025|Si-Mok U, Ha-An Lee|Comedy, Romance|8.0|K|||||Long Strip|bx188781-Dg2ZgRhzIZ8X.jpg|
132165|Kill the Villainess|2021|Wol-Saeng Sa, Haegi|Drama, Fantasy, Romance|7.9|K||7|102|F|Isekai, Long Strip, Sexual Violence|bx132165-vbmIhwI4JjeZ.jpg|
34423|Ōoku: The Inner Chambers|2004|Fumi Yoshinaga|Drama, Romance, Slice of Life|8.1|J||19|79|F|Tragedy, Historical, Shoujo, Sexual Violence|bx34423-ovDKLTkD94KF.png|tezuka:2009 jmaf:2006
113350|Pirouette into My Heart|2019|ShuiBian Jing, Liu Zang Tang|Romance, Sports|8.1|C||3|161|F|Coming of Age|bx113350-8dSb0i5DjScf.jpg|
33064|Kiichi!!|2001|Hideki Arai|Drama, Psychological|8.0|J||9|87|F|Coming of Age, Tragedy, Seinen, Philosophy|bx33064-TaMTZVD59ThX.jpg|
99757|Smile Down the Runway|2017|Kotoba Inoya|Drama, Slice of Life|8.0|J||22|194|F|Shounen, Coming of Age|bx99757-daVTRPuOz1LM.png|
150170|Ending Maker|2022|DOES, Chwiryong|Action, Adventure, Comedy, Fantasy, Romance|7.9|K|||||Isekai, Martial Arts|bx150170-90fcXGkCcfZ1.png|
170399|Tower Dungeon|2023|Tsutomu Nihei|Action, Adventure, Fantasy|7.9|J|||||Shounen|bx170399-YYy0AhHxo8xt.jpg|
120535|Until I Meet My Husband|2020|Ryousuke Nanasaki, Yoshi Tsukizuki|Drama, Romance, Slice of Life|8.1|J||1|7|F|Coming of Age, School|bx120535-LdeNosNfcl1t.png|
30928|Pokémon Adventures|1997|Hidenori Kusaka, Satoshi Yamamoto, Mato|Action, Adventure, Comedy, Drama, Fantasy|7.9|J|||||Coming of Age, Super Power, Detective|bx30928-RPsTlrXezNsv.jpg|
86310|Fire Force|2015|Atsushi Ookubo|Action, Drama, Sci-Fi, Supernatural|7.8|J||34|305|F|Super Power, Shounen, Post-Apocalyptic, Tragedy, Military|nx86310-OraykJ8bRNTr.jpg|
107462|The Demon Girl Next Door|2014|Izumo Itou|Comedy, Mahou Shoujo, Slice of Life|8.1|J|||||Seinen, Super Power|bx107462-aNPsVx2SY1tz.jpg|
85922|I Hear the Sunspot|2013|Yuki Fumino|Drama, Slice of Life|7.9|J||1|6|F||nx85922-dZEAWJCZ4Ofe.jpg|
143516|Make the Exorcist Fall in Love|2021|Aruma Arima, Masuku Fukayama|Action, Comedy, Drama, Romance, Supernatural|7.9|J|||||Coming of Age, Tragedy, Shounen, Gore, Philosophy|bx143516-kIK4iJpcCH30.jpg|
111593|10 Years That I Loved You the Most|2018|EUN, Wu Yi Ning Si|Drama, Romance|8.1|C|||72|F|Tragedy|bx111593-5w8OXLib51hs.png|
85199|Attack on Titan: No Regrets|2013|Konkichi, Gan Sunaaku, Hikaru Suruga|Action, Drama, Fantasy, Supernatural|7.9|J||2|11|F|Tragedy, Military, Post-Apocalyptic|bx85199-IzuYa59zXTBN.jpg|
30018|Kodocha: Sana's Stage|1994|Miho Obana|Comedy, Drama, Romance, Slice of Life|8.1|J||10|54|F|Coming of Age, Shoujo, School, Tragedy|bx30018-CGc1QqCON72q.jpg|kodansha:1998
44568|Clover|2007|Tetsuhiro Hirakawa|Action, Comedy, Slice of Life|8.1|J||43|401|F|Shounen, Coming of Age|bx44568-5TSVZlJLcfab.png|
38070|Sengoku Youko|2007|Satoshi Mizukami|Action, Adventure, Romance|8.0|J||17|100|F|Shounen|bx38070-B4idVk9AU7tx.jpg|
148082|I Made Friends with the Second Prettiest Girl in My Class|2022|Rin Ono, Takata|Comedy, Romance|7.9|J|||||Seinen, School|bx148082-kW0qmds2laKs.jpg|
122337|The Angel Next Door Spoils Me Rotten|2022|Wan Shibata, Saeki-san, Suzu Yuuki|Comedy, Romance, Slice of Life|7.9|J|||||Shounen, Iyashikei, School|bx122337-vy8L0b1ySIQr.jpg|
166658|The Top Dungeon Farmer|2023|Hyeong Im, Ha-Gyeon Lee, sdcknight|Fantasy|7.9|K|||||Long Strip|bx166658-jbtqReVgxdqH.jpg|
54308|No. 6|2011|Atsuko Asano, Hinoki Kino|Action, Drama, Mystery, Sci-Fi|7.9|J||9|35|F|Tragedy, Shoujo, Cyberpunk|bx54308-TFkomc9h3mcL.png|
45805|Dusk Maiden of Amnesia|2008|Maybe|Horror, Mystery, Romance, Supernatural|7.9|J||10|54|F|School, Tragedy, Coming of Age|bx45805-GaLIeACbsnGy.png|
159436|Mother's Contract Marriage|2022|Hye-Yeon Chu, Siya|Fantasy, Romance|8.0|K|||||Long Strip|bx159436-1esx0xmTH0DE.png|
31014|H2|1992|Mitsuru Adachi|Comedy, Drama, Romance, Sports|8.2|J||34|338|F|School, Shounen, Coming of Age|bx31014-ocfm8Nj3Ihl9.jpg|
30705|Lunar Legend Tsukihime|2003|Shounen Sasaki, Type-Moon, Kinoko Nasu|Action, Horror, Romance, Supernatural|7.9|J||10|75|F|Seinen, Super Power, School, Gore, Sexual Violence|bx30705-SoAVZ3WsyoB5.jpg|
159925|Kono Koi wo Hoshi ni wa Negawanai|2023|Shinoa|Drama, Romance|8.1|J||5|27|F|Josei|bx159925-1SnVY04JmOwE.png|
87154|Something About Us|2014|Yeon-Ji Lee|Comedy, Drama, Romance|7.9|K||5|117|F||bx87154-stXqOdG7q94J.jpg|
86640|GOSU|2015|Gi-Un Ryu, Jeong-Hu Mun|Action, Adventure, Comedy, Supernatural|7.9|K||16|233|F|Martial Arts, Super Power|b86640-CkvGMkcKAoa3.png|
31013|Touch|1981|Mitsuru Adachi|Comedy, Drama, Romance, Slice of Life, Sports|8.1|J||26|257|F|Coming of Age, School, Shounen, Tragedy|bx31013-Suolsv3rhJnA.jpg|shogakukan:1982
38652|Zankoku na Kami ga Shihai Suru|1993|Moto Hagio|Drama, Psychological|8.1|J||17|86|F|Josei, Tragedy, Philosophy, School, Detective, Sexual Violence|nx38652-t6UR6mDJUCf4.jpg|tezuka:1997
86848|Lookism|2014|Tae-Jun Park|Action, Comedy, Drama, Supernatural|7.8|K|||||Martial Arts, Coming of Age, School, Long Strip|bx86848-4CSItSclJUvi.jpg|
123573|Lout of Count’s Family|2020|Byeollarae, PAN4, Ryeo-Han Yu|Action, Adventure, Comedy, Fantasy|7.8|K|||||Isekai, Super Power, Long Strip|bx123573-LKoCKwRouEMW.png|
159930|The Infinite Mage|2022|kiraz, Themis, Chi-U Kim|Action, Adventure, Drama, Fantasy|7.8|K|||||School|bx159930-qK1P4BNQL0zG.jpg|
112981|Kubo Won't Let Me Be Invisible|2019|Nene Yukimori|Comedy, Romance, Slice of Life|7.8|J||12|158|F|Iyashikei, School, Seinen, Coming of Age|bx112981-lI95vW7wk8Nv.jpg|
41593|Yuru Yuri|2008|Namori|Comedy, Slice of Life|8.1|J|||||School|bx41593-F0bPs2QLOuzL.jpg|
133038|The Villainess Flips the Script!|2021|Ga-Rin, KEN|Fantasy, Romance|7.9|K|||122|F|Long Strip|bx133038-4RTK2cAjylQr.jpg|
147586|The Perks of Being an S-Class Heroine|2022|Guru, Rin-Bi Lee|Action, Fantasy, Romance|7.9|K|||||Isekai, Long Strip|bx147586-o0X6nvbFXcBb.jpg|
56769|The Kawai Complex Guide to Manors and Hostel Behavior|2010|Ruri Miyahara|Comedy, Romance, Slice of Life|7.9|J||11|94|F|Seinen, School|nx56769-7FMZrGANeIcv.jpg|
30688|Maison Ikkoku|1980|Rumiko Takahashi|Comedy, Drama, Romance, Slice of Life|8.0|J||15|162|F|Seinen, Tragedy, Coming of Age|bx30688-vhFGM9jUcGrU.png|
151512|My Blasted Reincarnated Life|2022|Kiki, Jeong-Yeol Park, Mokma|Action, Fantasy|7.8|K|||81|F||bx151512-q0Xddr1JNKNq.png|
158706|The Perks of Being a Villainess|2022|Do-Hyang Min, Yoteh, Mango Kim|Fantasy, Romance|7.9|K||||||bx158706-rGGTXRjqJQgu.jpg|
135325|The Lazy Lord Masters the Sword|2021|doip, Deung-Byeol Lee, Do-Mun Do|Action, Adventure, Fantasy|7.8|K|||||Coming of Age|bx135325-YAhEGWro8zFK.jpg|
30020|Hikaru no Go|1998|Yumi Hotta, Takeshi Obata|Comedy, Drama, Psychological, Sports, Supernatural|7.9|J||23|197|F|Coming of Age, Shounen|bx30020-5NZUzVqJPD2L.png|tezuka:2003 shogakukan:1999
47465|Memories of Emanon|2006|Shinji Kajio, Kenji Tsuruta|Drama, Sci-Fi, Supernatural|7.8|J||1|9|F|Philosophy, Seinen, Historical|bx47465-YAPfE2a7LSFB.png|
54457|Puella Magi Madoka Magica|2011|Magica Quartet, Hanokage|Drama, Fantasy, Horror, Mahou Shoujo|7.9|J||3|12|F|Seinen, Tragedy, Philosophy|bx54457-qnru2gBhb202.jpg|
112579|My Broken Mariko|2019|Waka Hirako|Drama, Psychological|7.8|J||1|6|F|Tragedy, Josei, Coming of Age, Philosophy, Sexual Violence|bx112579-STxOi2dwQmTZ.png|
31649|LIAR GAME|2005|Shinobu Kaitani|Drama, Psychological|7.8|J||19|201|F|Seinen|bx31649-zKUMKIrXO8u5.jpg|
110095|A Business Proposal|2018|Deulkkae, NARAK, Haehwa|Comedy, Drama, Romance|7.9|K||10|124|F|Long Strip|bx110095-UXbHXPcRxFyp.jpg|
146267|My Wife Is from a thousand Years ago|2022|Ting Yi, Zhu Dajia Dou You Laopo, Hua Hai Mei Kai|Comedy, Fantasy, Romance, Slice of Life|7.9|C|||456|F||bx146267-m1Ijqd82Vyer.jpg|
110159|Ponkotsu Ponko|2019|Keita Yatera|Comedy, Sci-Fi, Slice of Life|8.0|J||10|79|F|Iyashikei, Seinen, Philosophy|bx110159-lLa3913cWK5x.jpg|
43702|My Little Monster|2008|Robico|Comedy, Romance, Slice of Life|7.8|J||13|69|F|School, Shoujo, Coming of Age|nx43702-poPxKDtUeBWj.jpg|
106176|Otherside Picnic|2018|Eita Mizuno, Iori Miyazawa|Action, Fantasy, Horror, Mystery, Sci-Fi, Supernatural|8.0|J||||||nx106176-vxOwscw23Ve6.jpg|
138222|Level Up with the Gods|2021|O-Hyeon, Heugain|Action, Fantasy|7.8|K|||||Post-Apocalyptic|bx138222-PyVZk5MOWP07.png|
133797|Secret Lady|2021|BANANA, Angato|Fantasy, Romance|7.9|K|||||Long Strip, Tragedy|bx133797-R7xbGOuFUeoq.jpg|
121991|Viral Hit|2019|Tae-Jun Park, Jeong-Hyeon Kim|Action, Comedy|7.8|K|||222|F|Martial Arts, Coming of Age, School|b121991-hwrVszteyodi.jpg|
138711|Snow Fairy|2021|Tomo Serizawa|Romance|8.2|J||1|7|F||bx138711-QrK7JOqy88zU.jpg|
100801|Rainbows After Storms|2017|Ruka Kobachi|Comedy, Romance, Slice of Life|7.9|J||13|162|F|School|nx100801-94JFvdg8Sk9c.jpg|
100557|One Room of Happiness|2016|Hakuri|Drama, Psychological, Slice of Life|7.8|J||11|69|F|Tragedy, Philosophy, Detective, Sexual Violence|nx100557-55nghYjyfP4i.jpg|
122344|The Magical Revolution of the Reincarnated Princess and the Genius Young Lady|2020|Piero Karasu, Harutsugu Nadaka|Action, Drama, Fantasy, Romance|7.9|J||9|54|F||bx122344-NUecmoX09FTw.jpg|
164263|Fall in Love, You False Angels|2023|Coco Uzuki|Comedy, Romance|7.9|J|||||Shoujo, School|bx164263-p51ceirxyl85.jpg|kodansha:2025
30585|Wandering Son|2002|Takako Shimura|Drama, Romance, Slice of Life|7.9|J||15|123|F|Coming of Age, School|bx30585-rW9bQFhgyTFK.jpg|
154258|Lucky Me: I Secretly Cultivated for 1,000 Years|2022|Shui Bu Xing De Nengneng, Ru Bao, Ren Wo Xiao|Action, Comedy, Fantasy|7.9|C|||||Martial Arts, Isekai|b154258-UirlUQqaOwVR.jpg|
31211|Me and the Devil Blues: The Unreal Life of Robert Johnson|2003|Akira Hiramoto|Drama, Horror, Music, Mystery, Psychological|7.9|J|||||Seinen, Historical|bx31211-MAdPLaCv8R72.jpg|
66933|My Love Story!!|2011|Kazune Kawahara, Aruko|Comedy, Romance|7.9|J||14|56|F|Shoujo|bx66933-mMQbhh7WTCEs.png|kodansha:2013 shogakukan:2015 kono:2013
181542|Seasons of Lovesome|2024|HONGDUCK, NEMONE|Drama, Romance|8.2|K|||||Coming of Age|bx181542-FeByRBZv7IOo.jpg|
85898|Tanaka-kun is Always Listless|2013|Nozomi Uda|Comedy, Slice of Life|7.9|J||13|140|F|School, Iyashikei, Shounen|bx85898-X1sgRWZXXr5P.jpg|
111489|Whale Star: The Gyeongseong Mermaid|2019|Yun-Hui Na|Drama, Romance|8.2|K||6|106|F|Tragedy, Historical, Long Strip|bx111489-Iq4gDGx49eua.jpg|
111970|Goodbye, My Rose Garden|2018|Dr. Pepperco|Drama, Romance, Slice of Life|7.9|J||3|18|F|Historical, Shoujo|bx111970-hpmPgZprtvI4.jpg|
98305|Akebi-chan no Sailor Fuku|2016|Hiro|Slice of Life|7.9|J|||||School, Iyashikei, Coming of Age, Seinen|b98305-QJMqe1psQ5CU.jpg|
167422|Welcome to Demon School! Iruma-kun: IruMafia Edition|2023|Osamu Nishi, hiromono|Action, Comedy|8.2|J|||||Shounen, Detective|bx167422-ftim3QXOI7by.jpg|
102259|A Good Day to be a Dog|2017|Hye Lee|Comedy, Drama, Romance, Supernatural|7.9|K||9|92|F|School, Long Strip|bx102259-xZvVOcfzXF6r.jpg|
100758|Shiver: Junji Ito Selected Stories|2015|Junji Itou|Horror, Mystery, Supernatural|7.9|J||1|10|F|Gore, Seinen, Philosophy, Tragedy|bx100758-CTwmGUy9rGuP.jpg|
85702|Konosuba: God's Blessing on This Wonderful World!|2014|Masahito Watari, Natsume Akatsuki|Adventure, Comedy, Fantasy, Romance|7.9|J|||||Isekai, Parody|nx85702-bViMuf2lzC0f.jpg|
155465|Merry Marbling|2022|Pengki|Romance, Slice of Life|8.3|K|||141|F|Coming of Age, School|bx155465-o1aolF5uilug.jpg|
85697|New Game!|2013|Shoutarou Tokunou|Comedy, Slice of Life|7.9|J||13|181|F|Seinen|bx85697-INZQiwnVZbmV.png|
127993|The Superhuman Era|2019|Seobi|Action, Fantasy, Supernatural|7.9|K|||||Super Power, Tragedy|bx127993-cX4z3a4fAhdf.png|
136943|Love, That's an Understatement|2021|Fujimomo|Comedy, Romance|7.9|J|||||Shoujo, School|bx136943-X9vwb5Nc7Bq8.jpg|
85247|Twin Star Exorcists|2013|Yoshiaki Sukeno|Action, Comedy, Drama, Fantasy, Romance, Supernatural|7.8|J||35|142|F|Shounen, Tragedy|bx85247-ViNailSUKZVn.jpg|
40010|Beelzebub|2009|Ryuuhei Tamura|Action, Comedy, Supernatural|7.8|J||28|252|F|Shounen, School|nx40010-Szo3Nu7Y0wKj.png|
131128|Concubine Walkthrough|2020|Bong Bong|Drama, Fantasy, Mystery, Romance|8.2|K|||130|F|Isekai, Historical|bx131128-rPSQx4490NzI.jpg|
86206|Hitoribocchi no Marumaru Seikatsu|2013|Katsuwo|Comedy, Slice of Life|7.9|J||8|101|F|School, Seinen|bx86206-lZSETOTultoG.jpg|
126135|Bibliomania|2016|Macchiro, Junpei Fujita|Adventure, Drama, Fantasy, Horror, Psychological, Supernatural|7.8|J||1|12|F|Post-Apocalyptic, Philosophy, Tragedy, Seinen|bx126135-63wqdasXoXsD.jpg|
170894|The 100th Regression of the Max-Level Player|2023|Yeoun, Deokpeu, King Soda|Action, Adventure, Fantasy, Supernatural|7.8|K||||||bx170894-oS4T4u9WqHoj.png|
153432|The Reaper|2022|Mok-In, INKYO, U-Gak|Action, Adventure, Drama, Fantasy|7.8|K|||||Martial Arts|bx153432-flZLVek7Ei1Z.png|
116382|The Villainess Turns the Hourglass|2020|Ttaelkkam, BABARA, Sansobi|Drama, Fantasy, Psychological, Romance|7.8|K|||125|F|Super Power, Coming of Age, Long Strip|bx116382-EPyB5KDY9UEo.png|
114542|Your Throne|2020|Sam|Drama, Fantasy, Psychological, Romance, Thriller|7.8|K|||||Super Power, Tragedy, Philosophy, Long Strip|bx114542-3fUNOX8DqS5e.jpg|
120502|In the Clear Moonlit Dusk|2020|Mika Yamamori|Romance, Slice of Life|7.8|J||12|45|F|Shoujo, School, Iyashikei|bx120502-hcoa5cQG0RD1.jpg|
129791|Ooh La La|2020|Je-Min|Comedy, Romance, Slice of Life|8.1|K|||70|F|Long Strip|bx129791-Bbweo9GoVTSB.jpg|
108946|Cherry Magic! Thirty Years of Virginity Can Make You a Wizard?!|2018|Yuu Toyota|Comedy, Romance, Slice of Life, Supernatural|8.0|J||17|||Super Power|bx108946-k6lCipn5y6Kp.jpg|
86044|Sweetness and Lightning|2013|Gido Amagakure|Comedy, Slice of Life|7.9|J||12|78|F|Iyashikei, Seinen, Tragedy|nx86044-PUh2PtV1ympX.jpg|
76258|Flying Witch|2012|Chihiro Ishizuka|Slice of Life, Supernatural|7.9|J|||||Iyashikei|bx76258-iHRY5gdGQ5HY.png|
35655|Children of the Sea|2005|Daisuke Igarashi|Drama, Mystery, Supernatural|7.9|J||5|43|F|Philosophy, Seinen|bx35655-E4xz7VxEkmGo.jpg|jmaf:2009
101072|Wonder Cat Kyuu-chan|2018|Sasami Nitori|Comedy, Slice of Life|8.0|J||8|878|F|Iyashikei|bx101072-sKehB1RIfXXV.jpg|
145268|Junji Ito Story Collection|2011|Junji Itou|Drama, Horror, Psychological, Supernatural|8.1|J||11|119|F|Gore|bx145268-AMaV3LpD2o9S.jpg|
112621|I Can't Say No to the Lonely Girl|2019|Kashikaze|Drama, Romance|7.8|J||6|37|F|School|bx112621-0YZhPSwgfLPm.jpg|
109302|Adachi and Shimamura|2019|Moke Yuzuhara, Hitoma Iruma|Romance, Slice of Life|7.9|J|||||Coming of Age, School|bx109302-Wu5cxE0LNgPV.jpg|
51467|Stargazing Dog|2008|Takashi Murakami|Drama, Slice of Life|7.9|J||1|4|F|Seinen, Tragedy|bx51467-RusjQiRfJxfr.jpg|
93006|My Brother's Husband|2014|Gengoroh Tagame|Comedy, Drama, Slice of Life|8.0|J||4|28|F|Coming of Age, Seinen|bx93006-YBiDuJHiFDXL.jpg|eisner:2018 jmaf:2015
100094|Chichi to Hige-Gorilla to Watashi|2011|Sadaji Koike|Comedy, Slice of Life|8.2|J||7|98|F|Iyashikei, Seinen|nx100094-m0coN7T8j2wV.jpg|
70761|Wolf Children: Ame & Yuki|2012|Mamoru Hosoda, Yuu|Drama, Fantasy, Romance, Slice of Life|8.0|J||3|16|F|Seinen, Coming of Age, Tragedy|bx70761-1h6FuW6NN9Dh.jpg|
30463|Welcome to the N.H.K.|2004|Tatsuhiko Takimoto, Kenji Ooiwa|Comedy, Drama, Psychological, Romance|7.8|J||8|40|F|Tragedy, Philosophy, Shounen|nx30463-Afj2EI0I5NW5.jpg|
201009|The Patron of Villains|2025|Namisa, Jogen, Bomhanbangul|Action, Fantasy|7.8|K|||||Isekai, Long Strip|bx201009-jTY2arWw21sc.jpg|
54903|GANGSTA.|2011|Kohske|Action, Drama|7.8|J|||||Seinen, Gore|nx54903-baYFVNmwM28v.jpg|
97700|CITY|2016|Keiichi Arawi|Comedy, Slice of Life|8.0|J||15|210|F|Seinen|nx97700-Gvj77EXtkMLd.jpg|
85139|My Monster Secret: Actually, I Am…|2013|Eiji Masuda|Comedy, Fantasy, Romance, Supernatural|7.8|J||22|276|F|School, Shounen|bx85139-vBIvJiRLeyE4.jpg|
125095|Love Tractor|2020|Hmmyongyong, Aengmon|Romance|8.1|K|||80|F||bx125095-EuptPABhvERC.jpg|
118695|I’m in Love with the Villainess|2020|Shimo Aono, Inori.|Comedy, Drama, Fantasy, Romance|7.8|J|||||Isekai, School|bx118695-Unba5wNGUWae.jpg|
151460|Absolute Sword Sense|2022|Gimdurumi, T.I, Hanjungwollya|Action, Fantasy|7.8|K|||||Martial Arts|bx151460-Cb2CXwN2ZElE.jpg|
110140|It Takes Two Tomorrow, Too|2019|Suzuyuki|Comedy, Romance, Slice of Life|7.8|J||5|92|F|Seinen, Iyashikei|bx110140-xIPsNP9JvrPa.jpg|
140951|Killer Crush|2021|Eresemo|Action, Comedy, Drama, Romance|8.1|K|||94|F||bx140951-4riYV4NiV6f6.png|
85887|Ookami Shounen wa Kyou mo Uso wo Kasaneru|2014|namo|Drama, Romance|7.8|J||5|34|F|Seinen|bx85887-hRhYV86pTahS.png|
85198|Kasane|2013|Daruma Matsuura|Drama, Horror, Psychological, Supernatural, Thriller|7.8|J||14|126|F|Tragedy, Coming of Age, Seinen, Philosophy, Sexual Violence|nx85198-OB2axp07LQJd.jpg|
113340|Death's Game|2019|Won-Sik Lee, Ggulchan|Drama, Fantasy, Psychological, Supernatural, Thriller|7.9|K||6|66|F|Tragedy|b113340-aZWKNEWBgFax.jpg|
127217|Lullaby of the Dawn|2020|Ichika Yuno|Drama, Fantasy, Romance, Supernatural|8.1|J||||||bx127217-ffOAIQkMNmvD.png|
114329|I Hear the Sunspot: Theory of Happiness|2015|Yuki Fumino|Drama, Romance, Slice of Life|8.0|J||1|7|F|School, Coming of Age|bx114329-g0z7l6UdxoXa.png|
31009|Honey and Clover|2000|Chica Umino|Comedy, Drama, Romance, Slice of Life|7.9|J||10|75|F|Coming of Age, Josei, Philosophy|bx31009-cPLchnB2J5Qp.jpg|kodansha:2003 kono:2006
30027|X|1992|CLAMP|Action, Drama, Fantasy, Supernatural|7.9|J|||||Tragedy, Gore, Shoujo, Super Power, Philosophy, Post-Apocalyptic, Cyberpunk|bx30027-UBGLYGgWKzTT.jpg|
187427|The Villain's Survival Route|2025|Seo-ssi, Momong, Gap-Song Ji|Drama, Fantasy|7.8|K|||||Isekai, School, Long Strip|bx187427-7A225QIPaIU3.png|
108196|My Home Hero|2017|Naoki Yamakawa, Masashi Asaki|Action, Drama, Thriller|7.8|J||26|224|F|Seinen, Tragedy, Detective|bx108196-VwVFnsrLZVKw.png|
191203|Osoraku Kanojo wa Ore no Aniki wo Neratteru|2025|Maruno Ise|Comedy, Romance|7.8|J|||||School|bx191203-WKfUJ9rlqz7A.jpg|
30649|GUNSLINGER GIRL|2002|Yuu Aida|Action, Drama, Psychological, Sci-Fi|7.9|J||15|100|F|Tragedy, Seinen|bx30649-lRs0R7yOhGtA.jpg|
138577|After God|2021|Sumi Eno|Action, Supernatural|7.8|J|||||Seinen, Philosophy, Tragedy, Gore|bx138577-Rev53Zj2JbNC.png|
169904|Tsumiki Ogami's Not-So-Ordinary Life|2023|Miyu Morishita|Comedy, Romance, Supernatural|7.8|J|||||School, Shounen|bx169904-6gvkXMNpq66N.jpg|
55250|The Voynich Hotel|2006|Sayman Dowman|Comedy, Horror, Mystery, Romance, Slice of Life, Supernatural|7.8|J||3|68|F|Seinen|nx55250-B1fzMkTrEV9J.jpg|
86123|Black Clover|2015|Yuuki Tabata|Action, Comedy, Drama, Fantasy|7.7|J||38|392|F|Shounen, Super Power|bx86123-Ill8uBdtvWrR.png|
117195|[Oshi no Ko]|2020|Aka Akasaka, Mengo Yokoyari|Drama, Mystery, Psychological, Supernatural|7.7|J||16|171|F|Tragedy, Seinen, Detective|bx117195-r3kf8eF0xkDJ.png|
97852|Komi Can't Communicate|2016|Tomohito Oda|Comedy, Romance, Slice of Life|7.7|J||37|537|F|School, Coming of Age, Shounen|bx97852-M7vlc2OGR2gp.jpg|shogakukan:2021
101700|A Condition Called Love|2017|Megumi Morino|Drama, Romance|7.8|J||19|78|F|Shoujo, Coming of Age, School|nx101700-Qut7CCYTPF1F.jpg|kodansha:2021
174790|Learning to Love My Cat-like Classmate|2023|Akinoko|Comedy, Romance, Slice of Life|7.8|J|||||School|bx174790-7wZ1sDAhcofd.jpg|
31297|Iryuu: Team Medical Dragon|2002|Akira Nagai, Tarou Nogizaka|Drama, Psychological|8.1|J||25|210|F|Seinen|bx31297-JVjRJSd8BbSg.png|shogakukan:2004
38300|Baby Steps|2007|Hikaru Katsuki|Romance, Sports|7.9|J||47|464|F|Shounen|bx38300-TXX5KLxitjb1.jpg|kodansha:2014
30770|Battle Angel Alita: Last Order|2001|Yukito Kishiro|Action, Adventure, Sci-Fi|7.9|J||19|124|F|Cyberpunk, Martial Arts, Seinen, Post-Apocalyptic|bx30770-LkQ1FCwWIO9H.jpg|
99183|Senryuu Shoujo|2016|Masakuni Igarashi|Comedy, Romance, Slice of Life|7.8|J||13|188|F|School, Shounen|nx99183-9uHOUloJ2CpS.jpg|
170688|Killer Peter|2023|Jeong-Hyeon Kim, Li-Na Lim|Action, Comedy, Drama|7.8|K||||||bx170688-tie6n1X1sZ4h.jpg|
87020|Go with the Clouds, North-by-Northwest|2016|Aki Irie|Adventure, Mystery, Slice of Life|7.9|J|||||Detective, Seinen, Iyashikei, Super Power|nx87020-LBFqdsNgN4mh.jpg|
168727|Spacewalking With You|2023|Inuhiko Doronoda|Comedy, Drama, Slice of Life|8.2|J|||||Seinen|bx168727-NKDsjdSrWcW1.jpg|taisho:2024 kono:2025
100230|The Quintessential Quintuplets|2017|Negi Haruba|Comedy, Drama, Romance|7.7|J||14|122|F|Coming of Age, School, Shounen|nx100230-TA0RQ9d7RVas.jpg|kodansha:2019
107098|Record of Ragnarok|2017|Takumi Fukui, Shinya Umemura, Azychika|Action, Drama, Fantasy, Supernatural|7.7|J|||||Historical, Seinen, Super Power, Gore|nx107098-zjO64Bc3Nrm5.jpg|
104140|Love Me for Who I Am|2018|Ei Tozaki|Comedy, Drama, Romance|7.8|J||5|28|F|Coming of Age, Seinen|bx104140-ELvT0r7pOsBS.jpg|
127440|I Got Blackmailed by the Green Tea Bitch in Class|2020|Xian Jun|Drama, Romance|7.9|C|||||School, Long Strip|bx127440-8YJovKhClR4d.jpg|
113326|Robber X Lover|2019|Pengki|Comedy, Romance|7.9|K|||105|F|Coming of Age|bx113326-ePvxPF0dh2EK.jpg|
87259|Re:ZERO -Starting Life in Another World- Chapter 3: Truth of Zero|2015|Daichi Matsuse, Tappei Nagatsuki|Action, Adventure, Comedy, Drama, Fantasy, Romance|8.0|J||11|55|F|Seinen, Isekai|nx87259-yJMWileGmcl5.jpg|
147587|Marriage of Convenience|2022|Ant Studio, Hanheun, KEN|Drama, Fantasy, Romance|7.8|K|||141|F||bx147587-ecBZHgnWa6T7.png|
104271|Father, Unrivaled|2017|Gyeong-Chan No, Hyeon-Seok Lee|Action, Adventure, Drama, Fantasy|7.8|K|||296|F|Martial Arts, Long Strip|bx104271-x6qshziGKhGc.png|
180121|Selfish Romance|2024|Gyogyo Park|Romance|8.0|K||||||bx180121-s9O7KgFbXyFj.jpg|
137280|I’m the Max-Level Newbie|2021|WAN.Z, Swing Bat, Maslow|Action, Fantasy|7.7|K|||||Long Strip|bx137280-juUL79K7f9s7.png|
126693|Choujin X|2021|Sui Ishida|Action, Drama, Fantasy, Psychological|7.7|J|||||Super Power, Seinen, Gore, Coming of Age|bx126693-hEqUWtBfUHyc.jpg|
33868|Shigurui|2003|Takayuki Yamaguchi, Norio Nanjou|Action, Drama, Horror, Psychological|7.8|J||15|84|F|Tragedy, Gore, Philosophy, Historical, Seinen|bx33868-vxzm7DjflTrx.jpg|
136087|The Ember Knight|2021|Hwan-Daeng|Action, Fantasy|7.8|K|||||Tragedy|bx136087-w8AhHWC9F85U.jpg|
91203|Out|2012|Tatsuya Iguchi, Makoto Mizuta|Action, Adventure, Slice of Life|7.8|J|||||Seinen, Gore|bx91203-CYKw5DdNDjny.png|
184347|Bad Born Blood|2024|Bak-Sae Ho, D-Park, Baeksugwijok|Action, Drama, Sci-Fi|7.8|K|||||Cyberpunk, Military, Gore, Long Strip|bx184347-lDVGEttgQHbY.jpg|
174515|Nebula's Civilization|2023|Wirae, Beomgwin|Adventure, Fantasy|7.8|K|||||Philosophy|bx174515-Ujnhdtynaedo.png|
85475|Rikudo|2014|Toshimitsu Matsubara|Action, Drama, Sports|7.8|J||23|241|F|Seinen, Tragedy|bx85475-qOw2DyE0VBuJ.png|
114972|Boys Run The Riot|2020|Keito Gaku|Drama, Psychological, Slice of Life|7.8|J||4|38|F|Coming of Age, School, Seinen|bx114972-etsbS09Ll5A9.jpg|
30442|Tekkonkinkreet: Black & White|1993|Taiyou Matsumoto|Action, Drama, Psychological, Supernatural|7.9|J||3|33|F|Seinen, Coming of Age, Philosophy|bx30442-gaStD2soQRQk.png|eisner:2008
98777|Kase-san and Yamada|2017|Hiromi Takashima|Romance, Slice of Life|7.9|J|||||Shoujo|bx98777-VTc0WwZmoOcM.jpg|
96842|The Legend of Zelda: Twilight Princess|2016|Akira Himekawa|Action, Adventure, Fantasy|8.0|J||11|58|F||nx96842-gTB8CygGvG4n.jpg|
144957|The World After the Fall|2022|S-Cynan, Eondedeu Gamja, Singsyong|Action, Adventure, Fantasy|7.7|K|||||Tragedy|bx144957-h0qIwRwxOEdg.jpg|
145531|The Color of the End: Mission in the Apocalypse|2022|Haruo Iwamune|Mystery, Sci-Fi|7.8|J|||||Post-Apocalyptic, Seinen, Tragedy, Philosophy, Iyashikei|bx145531-g7JDuXsJxrLe.jpg|
86300|Tomo-chan is a Girl!|2015|Fumita Yanagida|Comedy, Romance, Slice of Life|7.7|J||8|961|F|School, Shounen|nx86300-VQWRaxoTXciF.jpg|
105097|Mieruko-chan|2018|Tomoki Izumi|Comedy, Horror, Slice of Life, Supernatural|7.7|J|||||Seinen, School|bx105097-nMpc8bjBeuXE.jpg|
109957|Second Life Ranker|2019|Nong Nong, Do-Yeon Sa|Action, Adventure, Fantasy|7.7|K|||||Long Strip|bx109957-EgJWdR7l9TBG.jpg|
117460|Overgeared|2020|Dong-Wook Lee, Team Argo, Sae-Nal Park|Action, Adventure, Comedy, Fantasy|7.7|K|||||Long Strip|bx117460-hUdgIZ5fXy9I.jpg|
105790|Destroy All Humans. They Can't Be Regenerated. A Magic: The Gathering Manga|2018|Katsura Ise, Takuma Yokota, Wizards of the Coast|Comedy, Romance, Slice of Life|7.8|J||18|71|F|Shounen, Historical, School|bx105790-4A7VRpXGD97P.jpg|
47552|Non Non Biyori|2009|Atto, Borupikka, Hijiki|Comedy, Slice of Life|8.0|J||16|126|F|Iyashikei, Seinen, School|bx47552-5l9EzBcMPMgf.png|
112197|Medical Hwansaeng|2019|Kidari Studio, Yu-In|Action, Drama, Fantasy, Slice of Life|7.8|K|||148|F||bx112197-XU4bF5n9YW1e.png|
164599|Not Your Typical Reincarnation Story|2023|DOYOSAY, Ajin, Lemon Gaeguri|Drama, Fantasy, Romance|7.8|K|||115|F|Isekai, Tragedy|bx164599-2EwBPn119ZPX.jpg|
87151|Colette Decides to Die|2013|Alto Yukimura|Adventure, Comedy, Drama, Fantasy, Romance|7.9|J||20|133|F|Shoujo|bx87151-FF9qHyZuo7y8.jpg|
87471|Rascal Does Not Dream of Bunny Girl Senpai|2015|Hajime Kamoshida, Tsugumi Nanamiya|Comedy, Drama, Mystery, Psychological, Romance, Slice of Life, Supernatural|7.8|J||2|20|F|Seinen, School|nx87471-ZFV3DUDdYZGH.jpg|
126107|Uncanny Charm|2020|Com|Comedy, Drama, Fantasy, Romance, Supernatural|8.1|K|||108|F||bx126107-ZziwSTOwoHnK.jpg|
110393|That's My Atypical Girl|2018|Souhachi Hagimoto, Renji Morita|Drama, Psychological, Romance, Slice of Life|7.8|J||12|123|F|Seinen, Philosophy|bx110393-8q9LFHpp63Gu.jpg|
137614|The Credits Roll into the Sea|2020|John Tarachine|Comedy, Drama, Slice of Life|7.9|J||9|42|F|Shoujo|bx137614-N816f4TDUHtF.jpg|kono:2022
109455|After-school Hanako-kun|2018|AidaIro|Comedy, Slice of Life, Supernatural|8.0|J|||||School, Parody|bx109455-MKm5VwHsUkDl.jpg|
86898|Interviews with Monster Girls|2014|Petosu|Comedy, Fantasy, Supernatural|7.8|J||11|78|F|School, Coming of Age, Seinen|bx86898-lIrpjlQqzVhc.png|
43271|House of Five Leaves|2005|Natsume Ono|Action, Drama|8.0|J||8|59|F|Historical, Seinen, Detective, Tragedy|bx43271-1WBjF6HFJDrw.png|
112518|King's Maker: Triple Crown|2019|Haga, Ji-Yeong Kang|Drama, Fantasy, Romance|8.0|K|||152|F|Historical|bx112518-WMpnrSOlK6v7.jpg|
106531|My Happy Marriage|2018|Rito Kousaka, Akumi Agitogi|Drama, Romance, Supernatural|7.8|J|||||Historical, Shoujo, Super Power, Tragedy|bx106531-p9oVP8uulD9s.jpg|
114605|Latna Saga: Survival of a Sword King|2019|Gyeong-Bae Im, Sun-Gyu Gwon|Action, Adventure, Fantasy|7.7|K|||||Isekai|bx114605-MYUWMsdjry6m.jpg|
186963|Our Guild's Idol|2025|Kkobo|Drama, Romance|8.0|K|||||Long Strip|bx186963-tvrJneeK0edX.png|
87296|Cardcaptor Sakura: Clear Card|2016|Norio Yamakawa, CLAMP|Adventure, Comedy, Fantasy, Mahou Shoujo, Romance|7.9|J||16|88|F|Shoujo, Coming of Age, School|nx87296-4HLEXxFNZyKg.jpg|
150440|RuriDragon|2022|Masaoki Shindou|Comedy, Slice of Life, Supernatural|7.7|J|||||Coming of Age, School, Iyashikei, Shounen, Super Power|bx150440-QdBFoMh4YHsK.jpg|
31216|Neighborhood Story|1995|Ai Yazawa|Comedy, Drama, Romance, Slice of Life|7.9|J||7|34|F|Shoujo, Coming of Age, School|bx31216-3n5n6gxWelpl.png|
99346|I Want to Hold Aono-kun so Badly I Could Die|2016|Umi Shiina|Horror, Psychological, Romance, Supernatural|7.9|J||14|82|F|Seinen, Tragedy, Sexual Violence|bx99346-qClpYHcJCEAI.png|
87510|Sleepy Princess in the Demon Castle|2016|Kagiji Kumanomata|Comedy, Fantasy, Slice of Life|7.8|J||||||nx87510-dk6sBEdrJXq2.jpg|
30017|Kare Kano: His and Her Circumstances|1995|Masami Tsuda|Comedy, Drama, Psychological, Romance|7.8|J||21|109|F|Coming of Age, School, Shoujo, Tragedy, Sexual Violence|bx30017-6IEZDkZJthuJ.jpg|
48570|Ultra Heaven|2001|Keiichi Koike|Drama, Psychological, Sci-Fi|7.8|J||3|25|F|Seinen|bx48570-5ghiJBJ4IVjY.jpg|
142568|Takopi's Original Sin|2021|Taizan 5|Drama, Psychological, Sci-Fi|7.7|J||2|16|F|Tragedy, Coming of Age, Shounen|bx142568-xPC5wQPxTV1s.jpg|
86707|Tales of Demons and Gods|2015|Fabiao De Woniu, Jiang Ruo Tai|Action, Adventure, Fantasy, Romance|7.7|C|||||Martial Arts, Super Power, Coming of Age|bx86707-QD3UyAOHUEaT.jpg|
152128|The Novel's Extra|2022|Seul-Gi Park, Ju-Hui O, Gap-Song Ji|Action, Adventure, Drama, Fantasy|7.7|K|||||Isekai, Super Power, School|bx152128-hk1Dq8zlEPVn.png|
34453|Shoulder-a-Coffin Kuro|2004|Satoko Kiyuzuki|Adventure, Fantasy, Slice of Life|8.1|J||7|82|F|Seinen, Iyashikei, Philosophy|bx34453-ttFvX6Xhx5bC.png|
31469|Glass no Kamen|1975|Suzue Miuchi|Drama, Romance|8.0|J|||||Shoujo, Coming of Age, Tragedy|bx31469-xYQ8kWQynM7n.png|
199496|FOG LAND|2025|POGO|Action, Drama, Supernatural|7.9|K|||||Super Power, Long Strip, Gore|bx199496-6L3U7A9ySCry.jpg|
114791|Undead Unluck|2020|Yoshifumi Tozuka|Action, Comedy, Sci-Fi, Supernatural|7.7|J||27|244|F|Super Power, Shounen, Tragedy, Gore, Martial Arts|bx114791-Rj07uWUnsgLY.jpg|
202986|Too Many Heroes for the Demon Lord|2025|Seon-Ung Yun, Gojae, Mirip|Action, Fantasy|7.8|K||||||bx202986-0wn84aV9jlHq.jpg|
114898|I Think I Turned My Childhood Friend Into a Girl|2019|Azusa Banjou|Comedy, Romance|7.8|J|||||Shoujo, School|bx114898-quAtt09RdK2J.jpg|
158672|A Witch’s Life in Mongol|2021|Tomato Soup|Adventure, Drama|8.0|J|||||Historical, Josei, Military, Tragedy|bx158672-tNjdPlvwwln9.jpg|kono:2023
30047|Reborn!|2004|Akira Amano|Action, Comedy|7.7|J||42|411|F|Shounen, Super Power, School|bx30047-Gr8KL98hzzYT.jpg|
117540|Beware the Villainess!|2020|Yeolmae, Blue Canna, Ppongttamatseukeuryuba|Comedy, Drama, Fantasy, Romance|7.7|K|||144|F|Isekai, Long Strip, Parody|bx117540-RRDXqQJbhWTv.jpg|
105263|Dai Dark|2019|Q Hayashida|Action, Comedy, Horror, Sci-Fi|7.7|J|||||Space, Gore, Shounen|bx105263-r8PwuxORXWFP.png|
138928|How I Attended an All-Guy's Mixer|2020|Nana Aokawa|Comedy, Romance|7.9|J|||||Shoujo|bx138928-uUsf7B6xMxCQ.jpg|
164581|A Love Yet to Bloom|2023|Kon Fukaumi|Drama, Slice of Life|7.9|J|||||School|bx164581-3eb38bxcLucC.jpg|
105577|Giji Harem|2018|Yuu Saitou|Comedy, Romance, Slice of Life|7.7|J||6|157|F|School, Iyashikei, Parody, Shounen|bx105577-rPJMdZLpfU7E.jpg|
86284|Queen's Quality|2015|Kyousuke Motomi|Drama, Romance, Supernatural|7.9|J||25|108|F|Shoujo, Tragedy, Philosophy|bx86284-NYFc0pOjoQkn.png|
160651|Futarijime Romantic|2023|Chihiro Kanisawa|Comedy, Romance|7.9|J||4|14|F|Shoujo, School|bx160651-ojzZ9L6lGG9E.jpg|
87442|Astra Lost in Space|2016|Kenta Shinohara|Action, Adventure, Drama, Mystery, Sci-Fi|7.8|J||5|53|F|Space, Coming of Age, Shounen, Tragedy|bx87442-hLlQTsu1hXC0.png|taisho:2019
123868|Ring My Bell|2019|Yeongol|Comedy, Romance, Slice of Life|7.9|K|||66|F|Long Strip|bx123868-z8swDG9leb1Z.png|
116843|Bring the Love|2019|Zestkyo|Comedy, Drama, Romance|8.1|K|||172|F||bx116843-qhHpdRwZQNc1.jpg|
183367|The Count's Secret Maid|2024|MIDNIGHT STUDIO, Ju-A Baek|Drama, Romance|7.9|K|||||Long Strip|bx183367-D8gFprtk9395.jpg|
44720|Like The Beast|2007|Kotetsuko Yamamoto|Action, Comedy, Drama, Romance, Slice of Life|8.0|J||||||bx44720-bfLhGs0hcQs8.png|
148091|Barbarian Quest|2022|Morando, Baeksugwijok|Action, Adventure, Fantasy|7.8|K|||100|F|Philosophy|bx148091-lGjvoZUXAtq5.jpg|
86579|The Morose Mononokean|2013|Kiri Wazawa|Comedy, Fantasy, Supernatural|8.0|J||18|93|F|School|bx86579-VPozep4uNIC3.jpg|
158108|Pink Candy Kiss|2022|Ami Uozumi|Drama, Romance|7.9|J|||||Josei|bx158108-9IrZ4h3LIOhW.png|
33258|A Distant Neighborhood|1998|Jirou Taniguchi|Drama, Psychological, Slice of Life|7.8|J||2|16|F|Seinen, Philosophy|b33258-HnyIADjqkyeB.jpg|jmaf:1999
31032|Doraemon|1969|F. Fujio Fujiko|Adventure, Comedy, Sci-Fi|8.0|J||45|821|F|School|bx31032-EnHYnoLVqlWG.jpg|tezuka:1997 shogakukan:1981
44721|D-Frag!|2008|Tomoya Haruno|Comedy|7.8|J|||||School, Parody|nx44721-dekFBiCC9oEh.jpg|
132364|My Girlfriend's Child|2021|Mamoru Aoi|Drama, Romance, Slice of Life|8.0|J||10|41|F|Shoujo, Coming of Age|bx132364-VmK8DBh76sl4.png|kodansha:2023
98561|Fools: Original|2016|Yeong-Ha, Sseu-Dam Park|Drama, Romance, Slice of Life|7.9|K||4|73|F|School|bx98561-GlIvLcXEJ64R.jpg|
176740|Centuria|2024|Tooru Kuramori|Action, Adventure, Drama, Fantasy|7.7|J|||||Tragedy, Super Power, Shounen|bx176740-KD68EumxZV95.jpg|
160454|To Be an Actor|2022|Hae-Ma Kim, Du-Si, Go-Gwang|Drama|7.9|K|||140|F||bx160454-mWkT98KbFrse.jpg|
57231|Daytime Shooting Star|2011|Mika Yamamori|Comedy, Drama, Romance, Slice of Life|7.7|J||12|86|F|Shoujo, School, Coming of Age|bx57231-EBobSNzMi3iV.jpg|
104233|Rainy Day Serenade|2014|Haruka Kawachi|Comedy, Drama, Romance, Supernatural|7.9|J||14|73|F|Historical, Josei|bx104233-MPvyQqzG6jbm.jpg|
110539|One Room Angel|2017|Harada|Romance, Supernatural|7.9|J||1|8|F|Tragedy|bx110539-yp9g6P8ExxID.jpg|
104203|The Summer With You|2018|Nagisa Furuya|Drama, Romance, Slice of Life|7.9|J||||||bx104203-qsB4MQyWAXtz.png|
130229|Shotgun Boy|2021|Carnby Kim, Pil Hong|Action, Horror, Psychological, Supernatural, Thriller|7.7|K|||69|F|School, Long Strip|bx130229-w8eYyQnAaPh8.jpg|
144006|My Reason To Die|2021|YUJU|Drama, Romance|7.8|K||7|107|F|Tragedy, School, Martial Arts, Long Strip|bx144006-C3rOsjVarFyk.png|
161477|Zenbu Kowashite Jigoku de Aishite|2023|Tamotsu Kuwabara|Drama, Psychological, Romance|7.8|J|||||School, Coming of Age|bx161477-keQWQuZ2uP6B.jpg|
31101|Akumetsu|2002|Yoshiaki Tabata, Yuuki Yogo|Action, Drama, Psychological, Thriller|7.7|J||18|162|F|Military|bx31101-PM1OISCsgy4S.jpg|
103822|Unintentional Love Story|2018|Pibi|Drama, Romance|8.0|K||6|58|F||bx103822-xFB3k5pcFyhK.jpg|
107321|Wandance|2019|coffee|Drama, Sports|7.8|J|||||Seinen, School|bx107321-hvcjkamwpFm5.jpg|
136204|Descended from Divinity|2021|ZAINO, Cheol-Bum, Altoran|Action, Fantasy|7.7|K|||||Isekai|bx136204-D4ON9gggIHeX.jpg|
208208|The Shepherd Wizard|2026|Team Kkulppal, Hudeusae, Je-Tae Yu|Action, Fantasy|7.8|K||||||bx208208-azuHfUiSOUSZ.jpg|
181531|As the Heart Leads|2024|CHT, Octopuschu, Tilda Kim|Fantasy, Romance|8.0|K||||||bx181531-mNOKBJqXvJA8.jpg|
125624|Even If You Slit My Mouth|2020|Akari Kajimoto|Comedy, Drama, Romance, Slice of Life, Supernatural|7.7|J||11|90|F|Shounen, Coming of Age|bx125624-lPTCkSEPiqeS.jpg|
106098|Miss Not-So Sidekick|2017|Ellianyang, YumYum|Comedy, Fantasy, Romance|7.8|K|||||Isekai, Long Strip|bx106098-02U4aAvJaXTj.jpg|
101607|Nora to Zassou|2018|Keigo Shinzo|Drama, Mystery, Slice of Life|7.9|J||4|26|F|Coming of Age, Seinen, Tragedy|bx101607-MKbX35JrKWWt.png|
78151|World Trigger|2013|Daisuke Ashihara|Action, Sci-Fi|7.7|J|||||Shounen, Super Power, Military, Space|bx78151-o2g4GiqaiPyO.jpg|
85616|Seaside Stranger: Umibe no Étranger|2013|Kanna Kii|Drama, Romance, Slice of Life|7.7|J||1|4|F||bx85616-e5nBblyp3ukG.png|
112544|Kowloon Generic Romance|2019|Jun Mayuzuki|Drama, Mystery, Romance, Sci-Fi, Slice of Life|7.7|J||12|108|F|Seinen|bx112544-vDV8R4aykMTG.jpg|
112218|Re:ZERO -Starting Life in Another World- Chapter 4: The Sanctuary and the Witch of Greed|2019|Tappei Nagatsuki, Haruno Atori, Yuu Aikawa|Action, Adventure, Comedy, Drama, Fantasy, Romance|8.1|J|||||Seinen, Isekai|bx112218-OmiP0ZRC3T92.jpg|
163002|Love in the Palm of His Hand|2023|Teku Rin|Comedy, Romance, Slice of Life|8.2|J||||||bx163002-ILsJjUAIQEZm.jpg|
97812|Toki Doki|2016|Naoshi Komi|Drama, Music, Romance|7.7|J|1||1|F|Tragedy, Coming of Age, School|bx97812-ApW0c5hDLFvX.png|
107518|Heavenly Demon Reborn!|2018|Gom-guk, Il-Hwang|Action, Adventure, Fantasy|7.7|K|||252|F|Martial Arts|bx107518-mIYnC1TQIe4P.png|
31131|Freesia|2001|Jiro Matsumoto|Action, Drama, Psychological|7.7|J||12|84|F|Seinen, Tragedy, Philosophy, Gore, Sexual Violence|bx31131-xZFKnHNqyvGP.jpg|
130300|Father, I Don't Want this Marriage|2021|Yu-Ri, Roal, Hee-Su Hong|Comedy, Drama, Fantasy, Romance|7.7|K||8|131|F|Isekai|bx130300-nlYyyPzECCjI.jpg|
101255|Lovesick Ellie|2015|Fujimomo|Comedy, Romance|7.8|J||13|50|F|Shoujo, School|nx101255-wH1NOx5QnBv6.jpg|
53627|Yowamushi Pedal|2008|Wataru Watanabe|Comedy, Drama, Sports|7.9|J|||||Shounen|bx53627-fHXEQ3eT0zPN.png|
35255|Dengeki Daisy|2007|Kyousuke Motomi|Comedy, Drama, Romance|7.7|J||16|80|F|Shoujo, School, Tragedy|bx35255-30ZO1gj8HOON.png|
139640|Like Mother, Like Daughter|2021|Dam Lee|Horror, Psychological, Thriller|8.0|K|||||School, Tragedy, Coming of Age|bx139640-06BwudBIp6JK.png|
100704|Life Lessons with Uramichi Oniisan|2017|Gaku Kuze|Comedy, Slice of Life|7.8|J|||||Philosophy, Josei|nx100704-SvsVEqI3rZ8z.jpg|
177373|Love by Mistake|2024|Lü Lü Lü Jiang, Qiao Yao|Drama, Romance|8.0|C|||||Long Strip|bx177373-pQFnXwlyEwEE.jpg|
43897|Giant Killing|2007|Masaya Tsunamoto, Tsujitomo|Comedy, Drama, Sports|7.9|J|||||Seinen|bx43897-nWNzhEW9ibIf.jpg|kodansha:2010
125025|Josee, the Tiger and the Fish|2020|Seiko Tanabe, Nao Emoto|Drama, Romance, Slice of Life|7.9|J||2|11|F|Josei, Tragedy, Coming of Age|bx125025-LDtfMwr15lNX.jpg|
129345|My Food Looks Very Cute|2020|Xi Ling Luobo, Hei Gezi L|Comedy, Fantasy, Romance|8.0|C|||||Long Strip|bx129345-jJmMZFvmUiGD.jpg|
100293|The Duke of Death and His Maid|2017|Inoue|Comedy, Romance, Supernatural|7.7|J||16|240|F|Shounen|nx100293-g9sQdBMt41HK.jpg|
147567|The Crown Princess Scandal|2021|KITROW, Jeong-Hyeon|Comedy, Drama, Fantasy, Romance|8.1|K|||89|F|Historical, Tragedy|bx147567-NTtvfs9GdOvr.jpg|
30676|InuYasha|1996|Rumiko Takahashi|Adventure, Comedy, Drama, Fantasy|7.7|J||56|558|F|Shounen, Historical, Isekai|bx30676-kQTOiNRyKwqL.jpg|shogakukan:2001
86639|After the Rain|2014|Jun Mayuzuki|Drama, Romance, Slice of Life|7.7|J||10|83|F|Coming of Age, Seinen|bx86639-ox749qrCTq7K.jpg|shogakukan:2017
41652|Kuroko's Basketball|2008|Tadatoshi Fujimaki|Comedy, Sports|7.7|J||30|276|F|School, Shounen, Super Power|bx41652-GXnIbmI4lUoM.png|
110720|Getting to Know Grace|2019|Seorim, Mokma|Drama, Psychological|7.9|K|||46|F|School, Tragedy, Long Strip, Historical|bx110720-3AWKWesIaKSZ.jpg|
155877|Wild West Murim|2022|Han-Gil Jeong, Cup Ramen|Action, Adventure, Drama, Fantasy|7.9|K|||||Martial Arts|bx155877-PUc5p4lKSZsS.png|
103687|Yuusha Goikkou no Kaerimichi|2018|Ryouji Hirano|Adventure, Drama, Fantasy|7.8|J|1||1|F|Tragedy, Shounen|103687-uLLcfSr9SFxv.png|
128435|Happily Ever Afterwards|2020|Jeong-Seo, Do-Tol Hwang |Fantasy, Romance|7.8|K|||89|F|Long Strip, Isekai|bx128435-bkFlnq0QuOZI.jpg|
85934|Overlord|2014|Kugane Maruyama, Fugin Miyama, Oshio Satoshi|Action, Adventure, Comedy, Fantasy, Supernatural|7.7|J||19|83|F|Shounen, Isekai|bx85934-QbxLx34J8D4o.png|
109608|Dark Gathering|2019|Kenichi Kondou|Adventure, Horror, Supernatural|7.8|J|||||Shounen, Gore|bx109608-djHaTTP69uWV.jpg|
126284|For Better or For Worse|2020|Eunren, Hui-Da No|Fantasy, Romance|7.8|K|||134|F|Long Strip|bx126284-PFyZqBUDOV8l.jpg|
43290|No Longer Human|2009|Usamaru Furuya, Osamu Dazai|Drama, Psychological, Slice of Life|7.7|J||3|12|F|Seinen, Tragedy, Philosophy|bx43290-Xcx293VdnG8d.jpg|
142287|I Am The Fated Villain|2021|Liu Mang, Mu Tou Ren, Tian Ming Fan Pai|Action, Adventure, Drama, Fantasy|7.7|C|||||Martial Arts, Isekai|bx142287-nlT7oSUzHnNv.jpg|
74319|Puella Magi Madoka Magica: The Different Story|2012|Magica Quartet, Hanokage|Action, Drama, Fantasy, Horror, Mahou Shoujo|7.9|J||3|12|F|Tragedy, Philosophy, Seinen|bx74319-yijaiPt0dySJ.jpg|
71629|Hyouka|2012|Honobu Yonezawa, Task Ohna|Mystery, Slice of Life|7.8|J|||||School, Shounen, Detective|bx71629-b1McvLSvE9X9.jpg|
101521|The Faraway Paladin|2017|Mutsumi Okubashi, Kanata Yanagino|Action, Adventure, Fantasy|7.7|J|||||Tragedy, Coming of Age, Philosophy, Isekai|b101521-5pQUbwJxVCbU.jpg|
155108|Kemutai Hanashi|2021|Fumiya Hayashi|Drama, Slice of Life|8.2|J|||||Iyashikei, Josei|bx155108-3kPxkV1CSUJy.jpg|
86243|Tsubaki-chou Lonely Planet|2015|Mika Yamamori|Comedy, Drama, Romance, Slice of Life|7.7|J||14|85|F|Shoujo, Coming of Age, School|nx86243-VNz7YlbNI6ao.jpg|
194302|#Gal x Gal Yuri|2025|Inoue|Comedy, Romance, Slice of Life|7.8|J|||||School|bx194302-jSUwTlRD655h.jpg|
164222|Chronicles of the Demon Faction|2023|FORCE STUDIO, codezero|Action, Fantasy|7.7|K|||||Martial Arts|bx164222-9wzDZENmjYtc.jpg|
86623|Hakumei & Mikochi: Tiny Little Life in the Woods|2011|Takuto Kashiki|Fantasy, Slice of Life|7.9|J|||||Iyashikei, Seinen|nx86623-baRrhwWxPIs1.jpg|
33281|Barefoot Gen|1973|Keiji Nakazawa|Drama|7.9|J||10|54|F|Tragedy, Historical, Gore, Philosophy, Coming of Age, Shounen|bx33281-2NXB8uHRxpI3.png|
116401|365 Days to the Wedding|2020|Tamiki Wakaki|Romance, Slice of Life|7.7|J||11|110|F|Seinen|bx116401-PdVZJ3G432Qj.png|
31741|Worst|2001|Hiroshi Takahashi|Action, Comedy, Drama|7.9|J||33|131|F|Shounen, School, Coming of Age|bx31741-7LLF2YLnSef2.jpg|
136320|The Tunnel to Summer, the Exit of Goodbyes: Ultramarine|2020|Mei Hachimoku , Koudon|Drama, Romance, Supernatural|8.1|J||4|17|F|Tragedy|bx136320-I5ntbLS4pxJh.jpg|
117802|One Piece: Ace’s Story—The Manga|2020|Eiichirou Oda, Shou Hinata, Tatsuya Hamazaki|Action, Adventure, Comedy, Fantasy|7.8|J||2|6|F|Shounen|bx117802-CsCjUyuG4lSB.jpg|
174233|The Witch and the Mercenary|2024|Makoto Miyagi, Kaeru Chouhoukiteki|Action, Adventure, Drama, Fantasy|7.8|J||||||b174233-VVAJkWx1XwCh.jpg|
30054|Yu-Gi-Oh!|1996|Kazuki Takahashi|Action, Adventure, Comedy, Drama, Fantasy, Mystery|7.7|J||38|343|F|Shounen, School|bx30054-HwrRlsJYePNF.jpg|
208654|My Possession Became a Ghost Story|2026|Wolhet, Seoltanghuru|Fantasy, Horror, Mystery, Romance, Supernatural, Thriller|7.9|K|||||Long Strip|bx208654-GbIRJXaiVNmy.png|
74501|Hi Score Girl|2010|Rensuke Oshikiri|Comedy, Drama, Romance|7.8|J||10|70|F|Coming of Age, Seinen|bx74501-u7UW8upHlC4S.jpg|
112524|BLUE GIANT SUPREME|2016|Shinichi Ishizuka|Drama, Music, Slice of Life|8.1|J||11|88|F||bx112524-qsoMZT2ifWl9.jpg|
30923|From Far Away|1991|Kyouko Hikawa|Adventure, Fantasy, Romance|7.9|J||14|61|F|Shoujo, Isekai, Martial Arts|bx30923-jNYRWiCeTitU.png|
176854|Akumade Amai Watashi no Kanojo|2024|Haru Yatosaki|Comedy, Romance|7.8|J||4|44|F||bx176854-dIwd2kEozCLT.jpg|
128965|'Til Debt Do Us Part|2020|Flavie, Green Jang|Drama, Romance|7.8|K|||72|F|Long Strip|bx128965-Rji5krqeWGuE.png|
104617|Uncle from Another World|2018|Shindeiru Hotondo|Action, Adventure, Comedy, Fantasy, Slice of Life|7.7|J|||||Isekai, Parody, Tragedy, Seinen|bx104617-AufjqmXt82m0.jpg|
31668|Give My Regards to Black Jack|2002|Shuuhou Sato|Drama, Psychological|8.0|J||13|127|F|Seinen, Philosophy|b31668-u4LJzRLkpx6s.jpg|
107327|Fight Class 3|2016|2hakkk|Action, Slice of Life, Sports|7.8|K|||||Martial Arts, School|bx107327-sSTGn5SyOtWI.png|
100080|ONIMAI: I'm Now Your Sister!|2017|Nekotofu|Comedy, Slice of Life|7.7|J|||||Iyashikei, School|nx100080-OywzGKBBclq0.jpg|
86182|Fate/stay night [Heaven's Feel]|2015|Type-Moon, Task Ohna|Action, Drama, Fantasy|8.0|J|||||Seinen, Tragedy, Super Power|bx86182-Fh9yKirTQWmF.jpg|
108919|Doughnuts Under a Crescent Moon|2019|Shio Usui|Drama, Romance|7.7|J||4|20|F||bx108919-NSKHxpPmsC9k.png|
41425|Baki the Grappler|1991|Keisuke Itagaki|Action, Sports|7.7|J||42|371|F|Martial Arts, Gore, Shounen|bx41425-h4goOXcXI7yY.png|
137168|Becoming the Monarch|2020|doip, 2631, Soulpung|Action, Adventure, Fantasy|7.7|K|||146|F|Military, Tragedy|bx137168-rrbeYeWrI08D.jpg|
166352|Bride of Ignat|2023|Moyori Mori|Fantasy|8.0|J||||||b166352-npVKvgZKeQof.jpg|
143719|Dealing with Mikadono Sisters Is a Breeze|2021|Aya Hirakawa|Comedy, Romance|7.7|J|||||Coming of Age, School, Martial Arts, Shounen|bx143719-u5c2HrIY4ITW.jpg|
148473|Uma Musume: Pretty Derby - Star Blossom|2023|Cygames, Shin Hotani|Sports|8.1|J|||||Tragedy|bx148473-DhMKmU7H2UvH.jpg|
33102|GIRL FRIENDS|2006|Milk Morinaga|Drama, Romance|7.7|J||5|44|F|Coming of Age, School|bx33102-wPnSm6VVgpX9.jpg|
107790|No Longer Human|2017|Junji Itou, Osamu Dazai|Drama, Horror, Psychological|7.7|J||3|24|F|Tragedy, Philosophy, Seinen, Sexual Violence|bx107790-t9grmWstxxSP.jpg|
86436|Koimonogatari: Love Stories|2013|Tohru Tagura|Drama, Slice of Life|7.9|J|||||School|bx86436-WO4OjJFreMJc.png|
128791|Global Examination|2020|Su Li Mu, Bai Meng She|Horror, Mystery, Romance|8.1|C|||||Military|bx128791-afGInrLD5d2n.jpg|
186608|Byeorisamsyap|2019|Heon-Ho Jung|Comedy, Drama, Romance, Slice of Life|8.1|K|||||School|bx186608-cFkNqlAFA4UT.jpg|
110530|I Can't Believe I Slept With You!|2019|Miyako Miyahara|Comedy, Romance, Slice of Life|7.7|J||3|20|F|Seinen|bx110530-PHUI83QuJzXv.jpg|
100470|Witch of Mine|2016|Hae-Yun, Mas (II)|Fantasy, Mystery, Romance, Supernatural|7.8|K||4|63|F|Tragedy, Long Strip|bx100470-d0yPpy3IgXde.jpg|
118960|Great Pretender|2020|Ryouta Kosawa, Daichi Marui|Action, Comedy, Drama|7.9|J|||||Seinen|bx118960-CUVzAh6Nq8d5.jpg|
31766|The Music of Marie|1999|Usamaru Furuya|Fantasy, Psychological, Romance, Sci-Fi|7.8|J||2|17|F|Philosophy, Seinen, Tragedy|bx31766-o6wKm6ISH7TR.jpg|
127886|The Other World's Books Depend on the Bean Counter|2020|Kazuki Irodori, Wakatsu Yatsuki|Fantasy, Romance, Slice of Life|7.9|J|||||Isekai|bx127886-Wi3nuR95vmMt.png|
100584|Sewayaki Kitsune no Senko-san|2017|Rimukoro|Comedy, Fantasy, Slice of Life, Supernatural|7.7|J|||||Iyashikei, Seinen|bx100584-iILKKO98BEeB.jpg|
86753|Fate/strange Fake|2015|Shizuki Morii, Type-Moon, Ryougo Narita|Action, Drama, Fantasy, Supernatural|7.9|J|||||Super Power, Seinen|bx86753-U39qnzjrfCLH.jpg|
103807|Rojika to Rakkasei|2017|Isanami|Adventure, Comedy, Fantasy, Psychological, Slice of Life|7.9|J||3|28|F|Post-Apocalyptic, Tragedy, Seinen|nx103807-JYRfDgzeRWg0.jpg|
132926|How I Met My Soulmate|2021|Anashin|Romance|7.7|J|||||Shoujo|bx132926-4sqVPGUGkFvY.jpg|
111212|Rebuild World|2019|Kirihito Ayamura, Nafuse|Action, Adventure, Sci-Fi|7.7|J|||||Post-Apocalyptic, Seinen|bx111212-DkjhJls7U2rl.jpg|
142254|Another Typical Fantasy Romance|2021|Wolhet|Fantasy, Romance|7.8|K|||||Iyashikei|bx142254-4aYei7ziogt9.jpg|
30670|Bokurano: Ours|2003|Mohiro Kitou|Drama, Mecha, Psychological, Sci-Fi|7.7|J||11|66|F|Tragedy, Philosophy, Seinen, Military, Gore, Sexual Violence|bx30670-pDFNVLQRGfAj.jpg|jmaf:2010
156031|Choking on Love|2022|Keiko Iwashita|Drama, Music, Romance|7.7|J|||||Shoujo|bx156031-l7pm6Ki7YI7c.jpg|
104540|Yume no Hashibashi|2018|Yumi Sudou|Drama, Romance, Slice of Life|7.9|J||2|10|F|Tragedy, Josei, Historical|bx104540-W0JvTU6HQWhw.jpg|
30057|Hana-Kimi: For You in Full Blossom|1996|Hisaya Nakajo|Comedy, Drama, Romance, Slice of Life|7.8|J||23|148|F|Shoujo, School|bx30057-j84ueZYLxdoC.jpg|
41243|In This Corner of the World|2007|Fumiyo Kouno|Drama|7.9|J||3|48|F|Tragedy, Historical, Seinen|bx41243-adYxm7V2tJK7.png|jmaf:2009
98889|Maiko-san Chi no Makanai-san|2016|Aiko Koyama|Slice of Life|7.9|J||30|327|F|Iyashikei|nx98889-2BTZn3yhLfvN.jpg|
100052|The Summer of You|2016|Nagisa Furuya|Drama, Romance, Slice of Life|7.7|J||1|5|F|School|bx100052-uWZ00zuCir12.png|
69291|Rainbow Days|2011|Minami Mizuno|Comedy, Romance, Slice of Life|7.7|J||16|80|F|School, Shoujo, Coming of Age|bx69291-yQARtQPdSsb6.png|
124964|Onna no Sono no Hoshi|2020|Yama Wayama|Comedy, Slice of Life|8.0|J|||||School, Josei|bx124964-XQqHduHgf6IV.png|kono:2021
182000|The Otherworldly Genius Method Actor|2024|Jungseongmanyeo, Haega, Jangtan|Drama, Supernatural|7.8|K|||||Long Strip|bx182000-RJD0xmqnswQw.jpg|
86462|Our Precious Conversations|2015|Robico|Comedy, Drama, Romance, Slice of Life|7.7|J||7|37|F|Shoujo, School|nx86462-IEMdeTewuzdH.jpg|kodansha:2020
85747|Winter Woods|2014|cosmos, VAN.J|Drama, Fantasy, Psychological, Romance|7.9|K||7|128|F||bx85747-kRWrrVJZq8k2.jpg|
134635|Infinite Leveling: Murim|2020|Jin-U Kim, Gonbung|Action, Adventure, Comedy, Fantasy|7.7|K|||||Martial Arts|b134635-iybRMnRnktOQ.jpg|
129956|A Man's Man|2020|Haneulso, DOGADO, Tae-Gung Kim|Drama|7.8|K||||||bx129956-43qWyfyWysew.png|
101642|A Nordic Noble and His Eagle Wife's Hunting Life in a Snowy Land|2018|Shikayo Shirabaka, Mashimesa Emoto|Romance, Slice of Life|7.9|J||10|100|F|Iyashikei, Josei|bx101642-J91TG8UUNJD1.jpg|
110804|Ascendance of a Bookworm ~I'll do anything to become a librarian!~ Part 2 I'll even join the temple to read books!|2018|Suzuka, Miya Kazuki|Fantasy, Slice of Life|7.9|J||13|80|F|Isekai, Shoujo|bx110804-BDS7xCQIb3w1.jpg|
39546|Capeta|2003|Masahito Soda, Kuro Toriyama|Comedy, Drama, Sports|8.0|J||32|119|F|Shounen, Coming of Age|bx39546-7GtyI8TKeCRO.png|kodansha:2005
112378|She Is Also Cute Today|2019|Ghost|Comedy, Slice of Life|7.7|C|||125|F|School, Parody, Long Strip|bx112378-ufgyCtdJMXkw.png|
119301|Kaichou wa Maid-sama!: Marriage|2018|Hiro Fujiwara|Comedy, Romance|7.9|J||1|7|F|Shoujo|bx119301-Gy7Hwa41mmsX.jpg|
66903|Emanon Wanderer|2012|Shinji Kajio, Kenji Tsuruta|Adventure, Psychological, Sci-Fi, Slice of Life, Supernatural|7.7|J||3|37|X|Seinen, Philosophy, Coming of Age|bx66903-EVTKYXNCZR82.jpg|
79835|Is the Order a Rabbit?|2011|Koi|Comedy, Slice of Life|8.0|J|||||School, Coming of Age, Seinen, Iyashikei|bx79835-aifv01x3OwGN.jpg|
107416|Doukyuusei: Gold Ring & Silver Ring|2016|Asumiko Nakamura|Romance, Slice of Life|8.0|J||1|2|F||n107416-clXAs1Tya2Ad.jpg|
85814|Re:ZERO -Starting Life in Another World- Chapter 2: A Week at the Mansion|2014|Tappei Nagatsuki, Makoto Fuugetsu|Action, Adventure, Comedy, Drama, Fantasy, Romance|7.8|J||5|31|F|Seinen, Isekai|nx85814-2GgK1VJ8OQwu.jpg|
54801|Ohana Holoholo|2008|Shino Torino|Drama, Slice of Life|7.9|J||6|42|F|Josei|bx54801-pnEpNyfjJPhD.png|
103854|Light and Shadow|2016|Hee Won, Hyang Ryu|Drama, Fantasy, Romance|7.7|K|||103|F|Tragedy, Long Strip, Sexual Violence|nx103854-kqOb6lSugEam.jpg|
180395|Phantom Whispers|2024|Mun-Gyeong Kim|Mystery, Thriller|8.1|K|||||Long Strip, Gore|bx180395-iYJ0QzNri8rf.png|
135378|High Elf with a Long Life|2021|Kou Narita, Rarutori|Adventure, Fantasy, Slice of Life|7.8|J|||||Isekai|bx135378-1mz0KTTDC0Rk.jpg|
85141|The God of High School|2011|Yong-Je Park|Action, Adventure, Fantasy|7.6|K|||569|F|Martial Arts, Super Power, Tragedy, Post-Apocalyptic, Space|bx85141-qHR957V3FVco.png|
122993|Odoriba ni Skirt ga Naru|2020|Yuu Utatane|Romance|7.9|J||6|31|F|School|bx122993-nN4zX8LqGrox.jpg|
30160|School Rumble|2002|Jin Kobayashi|Comedy, Romance, Slice of Life|7.8|J||22|345|F|School|bx30160-aeVOoazhC4xg.jpg|
188735|Miss Pendleton|2025|Kkomak, Hye-Min Yu|Drama, Romance|8.0|K|||||Long Strip, Historical|bx188735-dDkbLo1fVoGR.jpg|
134556|Little Rabbit and the Big Bad Leopard|2021|Mok-In, Sa-Dam, Yasingmeongneunjung|Fantasy, Romance|7.7|K|||206|F|Long Strip|bx134556-8j1BH1dRLWG8.jpg|
99737|Crashout Schoolgirl and Degen Teacher|2017|Sora Mizuki|Comedy, Drama, Romance, Slice of Life|7.7|J||20|139|F|Shoujo, School|nx99737-fmQITnDd3cUU.jpg|
138726|Rebirth Of The Ultimate Master|2021|Di Shui, Jie Ke Nuo Wei, Tai Yi Sheng Shui|Action, Adventure, Comedy, Fantasy|7.7|C|||||Martial Arts|bx138726-ysRy6zaQMWT8.jpg|
126722|The Anemone Feels the Heat|2020|Ren Sakuragi|Drama, Romance|7.7|J||9|52|F|School, Seinen|bx126722-hZFtLHZFYsFT.png|
154474|Cheolsu Saves the World|2022|Suseon, Gajjagwahakja|Drama, Sci-Fi|7.9|K|||69|F|Tragedy, Philosophy, Space|bx154474-KaRsVo2z07pI.png|
133837|Demon X Angel Can't Get Along!|2020|Fei Luo Mao|Comedy, Fantasy, Romance|7.8|C||||||bx133837-8qVbpvPp2USW.jpg|
120537|SCHOOL ZONE GIRLS|2018|Ningiyau|Comedy, Romance, Slice of Life|7.8|J|||||School|bx120537-QatZduqRRvZp.jpg|
115387|Villainess in Love|2019|RSueopeum, Ha-Ron Lee|Comedy, Drama, Fantasy, Romance|7.7|K||6|105|F|Long Strip, Isekai, Military|bx115387-21vh9yIOZm7Q.jpg|
121276|The First Night With the Duke|2020|Teava, MSG, Do-Tol Hwang |Comedy, Drama, Fantasy, Romance|7.7|K||7|102|F|Isekai, Long Strip|bx121276-vU49iB6CFhFk.jpg|
139741|I’m Really Not the Devil’s Lackey|2021|MR.Zhen Zhan, Xu Jia, Jiehuo Wan|Action, Fantasy, Horror|7.7|C|||||Philosophy, Isekai, Gore|bx139741-mdZXMdlObZFy.png|
121819|Toilet-bound Hanako-kun, Vol. 0|2019|AidaIro|Action, Drama, Romance, Supernatural|7.8|J||1|4|F|School|bx121819-SNMYlrKtcYxo.jpg|
163923|ST✰R: Strike it Rich|2023|Yabako Sandrovich, Maam|Action, Sports|7.7|J|||||Martial Arts|b163923-e22pT1gepB0N.jpg|
70345|Dr. Frost|2011|Jong-bum Lee|Drama, Psychological, Thriller|7.8|K||18|264|F||40345.jpg|
69625|Kagerou Daze|2012|Jin, Mahiro Satou|Comedy, Romance, Sci-Fi, Supernatural|7.7|J||13|70|F|Super Power, Tragedy, School|bx69625-bA0S0IfW96kw.jpg|
187994|A Lovely Meal|2025|Suma|Drama, Romance, Slice of Life, Supernatural|7.9|K|||||Coming of Age|b187994-UmsFwK8w349l.jpg|
150378|Gokurakugai|2022|Yuto Sano|Action, Fantasy, Supernatural|7.6|J|||||Shounen, Tragedy|bx150378-cClKErwmvgsv.jpg|
101265|Ran the Peerless Beauty|2017|Ammitsu|Comedy, Romance, Slice of Life|7.8|J||10|41|F|Shoujo, Coming of Age|nx101265-199h4UFWmOXO.jpg|
114531|Play it Cool, Guys|2019|Kokone Nata|Comedy, Slice of Life|7.8|J|||||Josei, Iyashikei|bx114531-cm5unPcUbE7V.jpg|
43492|Blue Exorcist|2009|Kazue Katou|Action, Supernatural|7.6|J|||||Shounen, School, Tragedy, Gore|nx43492-2mvXJnP6Feqq.png|
147468|The Delinquent and the Transfer Student|2020|Fujichika|Comedy, Romance|7.8|J||3|22|F|Seinen, Historical, School|bx147468-iI7jWn7RrCMF.jpg|
102043|BL Metamorphosis|2017|Kaori Tsurutani|Slice of Life|7.8|J||5|52|F|Josei, Iyashikei, Coming of Age|bx102043-MWTXr00zXihy.jpg|kono:2019
31047|Saint Seiya: THE LOST CANVAS - Meiou Shinwa|2006|Masami Kurumada, Shiori Teshirogi|Action, Adventure|7.9|J||25|224|F|Shounen|bx31047-BHs8MnYsOxOC.jpg|
151909|I See You, Aizawa-san!|2022|Doroshii Odoroo|Comedy, Horror, Romance, Supernatural|7.8|J||||||bx151909-chB5Q7maROQJ.jpg|
100755|The Shape of Your Love|2017|Nodeok Park|Romance|7.9|K|||86|F|School|bx100755-oTfXZmSjkZoe.jpg|
168002|Sleeping on Paper Boats|2023|Teki Yatsuda|Drama, Psychological, Romance|8.0|J||2|18|F|Historical|bx168002-HG2sa0V45kqP.jpg|
183376|Chronicles of a Doomed Prodigy|2024|JP, Seung-Ki Yoon, Cheongsiso|Action, Adventure, Fantasy|7.7|K|||||Martial Arts|bx183376-Cw3VnZAItw2a.jpg|
97865|Super Secret|2015|eon|Comedy, Drama, Romance, Supernatural|7.8|K||4|141|F||bx97865-449EaRa3Myy4.jpg|
76814|Hibari no Asa|2011|Tomoko Yamashita|Drama, Psychological, Slice of Life|7.8|J||2|14|F|Josei, Tragedy, Coming of Age, Philosophy, School|nx76814-23IjQM31Y6SW.jpg|
173343|Girl meets Rock!|2024|Kuwahali, Tetsuo Ideuchi|Music, Slice of Life|7.8|J|||||Coming of Age, School, Shounen|bx173343-XQK7jg0aS87k.jpg|
59983|Noblesse|2007|Jae-Ho Son, Gwang-Su Lee|Action, Adventure, Comedy, Supernatural|7.6|K|||544|F|Super Power, School, Long Strip|bx59983-cfSjrRxuAlAD.png|
99458|Life - The Road That Leads To You|2016|Miya Tokokura|Drama, Romance, Slice of Life|8.0|J||1|6|F||nx99458-80cEFGjiWkFy.jpg|
85464|Puella Magi Madoka Magica: The Movie -Rebellion-|2013|Gen Urobuchi, Hanokage, Magica Quartet|Drama, Mahou Shoujo, Psychological|8.0|J||3|9|F|Tragedy|bx85464-eXfpCFGhkhoC.jpg|
135356|The Fable: The Second Contact|2021|Katsuhisa Minami|Action, Comedy, Drama|7.8|J||9|86|F|Seinen|bx135356-MKW65VronZr7.jpg|
117918|Mystical|2020|VAN.J|Drama, Fantasy, Romance, Supernatural|8.0|K||5|94|F||bx117918-7ir5FSCUIwC0.jpg|
129672|SK∞|2021|Kazuto Koujima, Hiroko Utsumi|Action, Comedy, Sports|7.8|J||||||bx129672-3xQHefkcpheP.jpg|
30128|Pet Shop of Horrors|1995|Matsuri Akino|Comedy, Fantasy, Horror, Mystery, Supernatural|7.7|J||10|41|F|Josei, Detective, Philosophy, Tragedy, Gore|bx30128-eMobdFp80cVV.jpg|
103180|Mob Psycho 100: Reigen|2018|ONE|Comedy, Supernatural|7.8|J||1|7|F|Super Power, School, Shounen|bx103180-aTMoIJks2To5.jpg|
123409|Jianle Dongxi de Lang|2020|Wei Ma|Comedy, Slice of Life|7.8|C||||||bx123409-9Xyt6Dig1SE8.png|
183343|Belladonna no Koibito|2024|Ruu 1mm|Fantasy, Romance, Supernatural|8.0|J|1||1|F|Shoujo|bx183343-GRwgxSzZgkgQ.jpg|
31506|Sand Chronicles|2003|Hinako Ashihara|Comedy, Drama, Romance, Slice of Life|7.8|J||10|22|F|Shoujo, Tragedy, Coming of Age|bx31506-rcaneDALwrqC.png|shogakukan:2004
118570|Senpai is an Otokonoko|2019|Pom|Comedy, Drama, Romance|7.7|J||10|100|F|Coming of Age, Josei, School, Long Strip|bx118570-lg267C3iQL9K.jpg|
40179|A Journal Of My Father|1994|Jirou Taniguchi|Slice of Life|7.9|J||1|12|F|Seinen, Historical, Tragedy|bx40179-kykBd2eg0iRq.jpg|
103204|An Observation Log of My Fiancée Who Calls Herself a Villainess|2018|Natsume Hasumi, Shiki|Comedy, Fantasy, Romance|7.7|J||6|37|F|Isekai, Shoujo|bx103204-dWBPh2ls3n3w.jpg|
165751|Dysfunctional Family Theory|2022|Mayo Tsurukame|Comedy, Drama, Romance, Slice of Life|7.9|J||2|13|F||bx165751-0qRMr2rw07gQ.jpg|
120545|Zense Coupling|2018|Waka Kakitsubata|Comedy, Romance, Slice of Life|7.8|J||7|62|F|School, Josei|bx120545-TCUt0PXrq25W.png|
92954|My Youth Romantic Comedy Is Wrong, As I Expected @ comic|2012|Io Naomichi, Wataru Watari|Comedy, Romance|7.9|J||22|118|F|School, Seinen|nx92954-NUofvwQFTtAY.png|
50242|Good Luck Girl!|2008|Yoshiaki Sukeno|Adventure, Comedy, Fantasy, Supernatural|7.8|J||16|82|F|Parody, Shounen|nx50242-NAzOA8spHDYG.jpg|
43419|A Drifting Life|1995|Yoshihiro Tatsumi|Comedy, Drama, Romance, Slice of Life|7.9|J||2|48|F|Historical, Tragedy|bx43419-Z59ZgPkpknVn.png|tezuka:2009 eisner:2010
108050|Reverend Insanity|2018|Ran Hui Wenhua, Gu Zhenren|Adventure, Drama, Fantasy, Psychological, Supernatural|7.7|C|||96|X|Super Power, Tragedy, Philosophy, Martial Arts|b108050-ZGWnOokjiHG7.jpg|
87027|Hellper|2011|Sakk|Action, Drama, Fantasy|7.7|K||18|189|F|Tragedy, Philosophy, Gore|bx87027-Du4UUCEtVwA1.png|
146314|I See Your Face, Turned Away|2022|Rumi Ichinohe|Drama, Romance|7.8|J||6|30|F|Shoujo, School|bx146314-xguY3EhGfv8I.jpg|kodansha:2024
178379|Blink Master of the Magic Academy|2024|Yu Seo, Milhi Eun|Action, Adventure, Fantasy|7.6|K|||||Isekai|bx178379-dokda9kEw3Ns.jpg|
135822|Our Youth|2020|Hi-Nun|Drama, Romance|8.1|K|||70|F|School, Coming of Age|bx135822-S39F1gstrE7Z.jpg|
150836|The Academy's Undercover Professor|2022|Tana, WAG, sayren|Action, Adventure, Fantasy|7.6|K|||168|F|School|bx150836-RbhplaCkc2dy.jpg|
156477|I Stole the First Ranker’s Soul|2022|Yu-Dam, I-Jeong, Sulpurenamu|Action, Comedy, Fantasy, Romance|7.7|K|||100|F||bx156477-uM3wUBlYEaap.png|
163408|Muse on Fame|2022|Dada Park|Drama, Romance|7.9|K|||96|F||b163408-tfQ8BqLyyutu.png|
128882|Jungle Juice|2020|Hyeong-Eun, JUDER|Action, Fantasy, Sci-Fi|7.6|K|||||Long Strip|bx128882-UxgmKbYEjuEz.jpg|
204974|Murim Psychopath|2025|Eon Kim, Beomgyu Song, Gonbung|Action, Fantasy|7.7|K|||||Gore, Martial Arts, Long Strip|bx204974-SZoqdyhxoLRH.jpg|
73913|Feng Shen Ji|2010|Jianhe Zheng, Zhihui Deng|Action, Fantasy, Supernatural|7.7|C|||38|F|Super Power, Historical, Martial Arts|bx73913-PG7AL3qV591d.png|
113055|The Remarried Empress|2019|Hieori, Sumpul, Alpha Tart|Drama, Fantasy, Romance|7.6|K|||||Long Strip|bx113055-pGB4A5nzhFdF.jpg|
173329|Foam of the Sea|2023|Latte|Drama, Fantasy, Romance|7.9|K|||60|F||bx173329-d7xV1Z9kWvhc.png|
104596|Devil Number 4|2018|Jang Jin, Umbi|Fantasy, Mystery, Romance, Supernatural|7.7|K||8|120|F|Long Strip|bx104596-SaepQtyPtHcB.jpg|
142201|My Secret Crush|2021|Xiao Guo, Juzhi, Zhu Yi|Romance, Slice of Life|7.9|C||8|140|F||bx142201-4e7rBewYCwH2.jpg|
97871|Out of Control|2013|Bboong|Comedy, Drama, Romance, Slice of Life|7.7|K|||85|F|School, Tragedy, Long Strip|bx97871-XIOsfeGH6wES.jpg|
107720|Her Summon|2018|Jin-Jun Park|Action, Adventure, Comedy, Fantasy, Mystery|7.6|K|||62|F|Isekai, Parody|bx107720-nIiuP9q4R1Uh.jpg|
107918|Doctor Elise: The Royal Lady with the Lamp|2017|Yu-In, mini|Comedy, Fantasy, Romance|7.6|K||10|156|F|Isekai|bx107918-dScBgkOyp8Rv.jpg|
114427|Once More|2019|Han Xu|Drama, Romance|7.9|C||3|170|F|School|bx114427-NwfuvWkYrBCB.jpg|
109384|Cong Huang Yan Kai Shi|2019|Azha Liang|Comedy, Drama, Romance, Slice of Life|7.8|C||2|66|F||bx109384-GJHvD8YJSVDC.png|
211413|Aridorok|2026|Jandirolppang|Comedy, Drama, Romance|7.8|K|||||School, Long Strip|bx211413-m8Ht9WXUW3SG.jpg|
80027|About Death|2012|Sini, Heon-Ho Jung|Drama, Psychological, Supernatural|7.7|K||3|32|F|Philosophy|bx80027-RtAvQ2CGx3I9.jpg|
180890|Shadow of the Supreme|2024|Dubu, Yong-Gi Min, Bi-ram U|Action, Adventure, Fantasy|7.6|K|||||Martial Arts, Long Strip|bx180890-GRVR4m4ImzQN.jpg|
85869|The Legendary Moonlight Sculptor|2015|Do-Gyeong Lee, Grimza, Jeong-Yeol Park|Action, Adventure, Fantasy, Romance|7.6|K||||||b85869-MgqRdF3H3wek.png|
166154|The Player Hides His Past|2023|Gaechaban, Binukki, Bedes|Action, Fantasy|7.6|K||||||bx166154-m65LKgDdfe8p.jpg|
30105|Kekkaishi|2004|Yellow Tanabe|Action, Adventure, Fantasy, Romance, Supernatural|7.7|J||35|345|F|Shounen|bx30105-OWIRmv3niW9c.png|shogakukan:2006
30339|Cromartie High School|2000|Eiji Nonaka|Comedy|7.8|J||17|335|F|Parody, School|bx30339-kIi3Q3rHfn3w.jpg|kodansha:2002
132093|Hero Killer|2021|Kkulbeol, Beolkkul|Action, Drama, Supernatural|7.6|K|||||Super Power, Tragedy, Martial Arts, Gore|bx132093-GLS3FWShrQPV.jpg|
104283|The Makeup Remover|2018|Yeon Lee|Drama|7.7|K||7|129|F|Long Strip|bx104283-pqgwi8y746gl.jpg|
159636|Cheongchungyesirok|2022|Han-Seo|Comedy, Romance|7.7|K|||135|F||bx159636-B0qqhOyZBG3X.jpg|
117581|Flirting with The Villain's Dad|2020|Dalseul, Via|Comedy, Fantasy, Romance|7.6|K||13|159|F|Isekai|bx117581-t1gXRKBUAfJB.jpg|
158766|Reborn Rich|2022|JP, Byeong-Gwan Kim, San-Gyeong|Drama|7.7|K|||||Long Strip|bx158766-QqP974PrKarG.jpg|
186610|Trapped at Home With the Male Leads|2024|Choba, ROSAC, Ji-A Kim|Fantasy, Romance|7.8|K||||||bx186610-yRydagMJBlRa.png|
138655|Author of My Own Destiny|2021|Pu-Rik, Chokam, Jeok-Bal|Drama, Fantasy, Romance|7.6|K|||||Isekai|bx138655-To2KsL5SUilz.jpg|
157073|Netkama PUNCH!!!|2022|Mijjo, Gongben, CHIMA|Comedy, Drama, Romance|7.8|K|||81|F||bx157073-KCWWKtzIsnte.jpg|
214315|Until No Demon Remains|2026|San-Chaek Lee, Salty Dog, U-Sol Yeon|Action, Fantasy|7.8|K||||||bx214315-OsaF41X6tIvB.jpg|
98569|An Uncomfortable Truth|2016|EErun|Drama, Mystery, Psychological|7.7|K|||74|F|Tragedy, School|98569-DHvGrt3RrRXH.png|
34258|With the Light: Raising an Autistic Child|2000|Keiko Tobe|Drama, Psychological, Slice of Life|7.9|J||15|93|F|Josei, Coming of Age, School|bx34258-3T2xz3eVIs36.jpg|jmaf:2004
155967|Yongsa High: Dungeon Raiders|2022|Mun-Sik, Jutama|Action, Drama, Fantasy|7.6|K|||||Long Strip|bx155967-UYbp88lyVXfS.jpg|
145551|Marry My Husband|2021|LICO, Seongsojak|Drama, Fantasy, Romance|7.6|K|||68|F|Tragedy, Long Strip|bx145551-enTAK5JQfcCr.jpg|
145538|The Crow's Prince|2022|Wolhet, Anna, Silvestar|Fantasy, Romance|7.6|K|||107|F|Isekai|bx145538-BJPvlJi94fUE.jpg|
196510|Welcome to Rose Manor|2025|Team Mogu, Da-Ran Lee|Drama, Fantasy, Mystery, Romance, Supernatural|7.9|K|||67|F|Historical, Long Strip|bx196510-RCesyOZxSI5O.jpg|
111140|Mom, I'm Sorry|2019|MiTi, Gugu|Comedy, Drama, Supernatural|7.7|K|||102|F|Tragedy|bx111140-8DFuajKhr81o.png|
93433|Perfect World|2014|Rie Aruga|Drama, Romance, Slice of Life|7.6|J||12|59|F|Josei|bx93433-m98G6v1DRvtH.png|kodansha:2019
112234|Nina the Starry Bride|2019|Rikachi|Drama, Fantasy, Romance|7.7|J|||||Josei|bx112234-ZojSdGmqnzgk.jpg|kodansha:2022
73915|Feng Shen Ji II|2011|Jianhe Zheng, Zhihui Deng|Action, Fantasy, Supernatural|7.8|C|||64|F||bx73915-0Un44W9KsQLq.jpg|
30429|Sugar Sugar Rune|2003|Moyoco Anno|Comedy, Drama, Fantasy, Mahou Shoujo, Romance|7.7|J||8|46|F|Shoujo, School, Coming of Age|bx30429-ZlNyuIqu5750.png|kodansha:2005
38947|Saint Young Men|2006|Hikaru Nakamura|Comedy, Slice of Life, Supernatural|7.6|J|||||Seinen, Parody|bx38947-GvJLDxcKeP1b.png|tezuka:2009 kono:2009
116084|Way To Be The Evil Emperor|2019|Shidai Man Wang|Action, Adventure, Comedy, Drama, Fantasy|7.6|C|||||Isekai|b116084-TWyeefwV178N.png|
30079|Red River|1995|Chie Shinohara|Action, Adventure, Drama, Fantasy, Romance|7.6|J||28|99|F|Historical, Shoujo, Isekai, Tragedy|bx30079-7EBm14wL7QlD.jpg|shogakukan:2000
136189|Straight Girl Trap|2020|Qu Bing Xiancao Dong, 42 Du Na Tie|Drama, Romance, Slice of Life|7.8|C|||134|F|Long Strip|bx136189-iffIRyVHfJbY.png|
37747|Ushio and Tora|1990|Kazuhiro Fujita|Comedy, Supernatural|7.7|J||33|313|F|Shounen|bx37747-vNjKGKR9BBmy.jpg|shogakukan:1991
35711|Firefighter! Daigo of Fire Company M|1995|Masahito Soda|Action, Drama|7.9|J||20|182|F|Tragedy|bx35711-ge8N6kFOW8gO.jpg|shogakukan:1996 jmaf:1998
104728|Lily|2016|PIKAPI|Comedy, Drama, Romance, Slice of Life|7.7|C|||926|F|Martial Arts, Coming of Age|bx104728-LPvCCO4K4lVL.png|
162236|My Dearest Nemesis|2023|Xian Jun|Drama, Romance|7.8|C||2|42|F|Long Strip|bx162236-uR5lzkgyBsOf.jpg|
106789|Double|2019|Ayako Noda|Drama, Psychological|7.8|J||||||bx106789-YdHtsa3ZI3FV.jpg|jmaf:2020
31605|Altair: A Record of Battles|2007|Kotono Katou|Adventure, Drama, Fantasy|7.6|J||27|165|F|Historical, Military, Shounen|bx31605-lccFdOrjrudB.png|kodansha:2017
154526|Xiao Gu Niang|2022|Tracy Hu|Drama, Romance, Slice of Life|7.9|C|||118|F|Long Strip|bx154526-scK81hCma6Hc.jpg|
136499|All Hail The Sect Leader|2021|Hei Fa Shi Li, Jiang Hu Zai Jian|Action, Adventure, Comedy, Fantasy|7.6|C|||||Isekai|bx136499-OFtjS1mJXKZ1.jpg|
100851|Love Like Cherry Blossoms|2016|Yuanqi Gongchang, Han Xu|Comedy, Drama, Romance, Slice of Life|7.8|C||5|90|F|School|nx100851-gEl077Qxs0pX.png|
124156|Engraved on My Heart|2020|Azha Liang|Comedy, Drama, Romance|7.8|C||2|41|F||b124156-JzgroDGautHq.jpg|
101408|Principles of Heavens: Zen’s Cultivation of Immortality|2015|Ran Zai Gongzuoshi, Enci Jietuo|Action, Adventure, Fantasy|7.5|C|||1311|F|Martial Arts|bx101408-Ym79QPjdXk8F.jpg|
34305|The Poe Clan|1972|Moto Hagio|Drama, Mystery, Supernatural|7.7|J||5|26|F|Shoujo, Historical, Tragedy|bx34305-ul28wvP0lhjv.jpg|shogakukan:1975
129341|My Delicious Dream Boy|2020|Xiyuer|Romance, Slice of Life, Supernatural|7.7|C|||108|F||bx129341-dbvHIUy2dL4C.jpg|
86600|DAYS|2013|Tsuyoshi Yasuda|Comedy, Drama, Slice of Life, Sports|7.6|J||42|376|F|Shounen, School|bx86600-22xv3IewBq4T.jpg|kodansha:2016
132907|Don’t Say You Love Me|2021|Xiyuer|Fantasy, Romance, Slice of Life|7.7|C|||161|F|School|bx132907-A07n2cSJQv14.jpg|
136652|Erha He Tade Baimao Shizun|2021|Zhu Dian, Xuan, Tusi Mao Bing|Action, Adventure, Fantasy, Supernatural|7.8|C|||72|F|Tragedy, Long Strip, Historical|bx136652-hDnqWIUGGVaY.jpg|
34018|Himitsu: Top Secret|1999|Reiko Shimizu|Drama, Mystery, Psychological, Sci-Fi|7.7|J||12|22|F|Shoujo, Tragedy, Detective|bx34018-hx96FMDb5J9t.jpg|jmaf:2011
132954|Salt Friend|2020|Jing Jian|Comedy, Slice of Life|7.7|C|||||School|bx132954-BgvVmKUY2kq2.jpg|
154074|The King and Me|2022|Wen Yuan|Drama, Fantasy, Romance, Supernatural|7.8|C|||||Historical, Tragedy|bx154074-xdQNUVHuYtOx.png|
30393|The Kindaichi Case Files|1992|Shin Kibayashi, Youzaburou Kanari, Fumiya Satou|Drama, Mystery, Psychological, Supernatural|7.7|J||27|219|F|Detective, Seinen|bx30393-1OQNCv5LIsx8.jpg|kodansha:1995
74711|Feng Shen Ji III|2012|Jianhe Zheng, Zhihui Deng|Action, Fantasy, Supernatural|7.7|C|||80|F|Martial Arts|bx74711-mhOQjwLb0DFQ.jpg|
111434|Genshin Impact|2018|miHoYo|Fantasy|7.5|C|||||Super Power|bx111434-RTiHLXeDb2un.jpg|
125291|Lord of the Mysteries|2020|V, Ai Qianshui de Wuzei|Action, Drama, Fantasy, Mystery, Thriller|7.5|C|||65|F|Detective|b125291-5UbQcPd0JwiV.png|
46668|Animal Land|2009|Makoto Raiku|Action, Adventure, Comedy, Fantasy|7.7|J||14|56|F|Tragedy, Shounen|bx46668-wZJ4kixEtNID.jpg|kodansha:2013
145205|Off to an Invincible Start|2021|Gan Zi, Hai Bu, Mu Yang Sheng|Action, Comedy, Fantasy|7.6|C|||118|X|Isekai|bx145205-4fLkIeUxFDpJ.jpg|
111743|Captivated, By You|2019|Yama Wayama|Comedy, Slice of Life|7.6|J||1|8|F|School, Seinen|bx111743-wYJMZ4CQXeEK.jpg|tezuka:2020
165934|Ting Xing|2023|Qu Bing Xiancao Dong, Zang Yue|Drama, Romance|7.7|C|||138|F|Long Strip|bx165934-YiqSyBNwNeNx.jpg|
35380|Hyouge Mono|2005|Yoshihiro Yamada|Comedy, Drama, Slice of Life|7.7|J||25|273|F|Historical, Philosophy, Seinen|bx35380-9zOqmtKg9fOA.jpg|tezuka:2010
102988|Tokyo Revengers|2017|Ken Wakui|Action, Drama, Romance, Supernatural|7.4|J||31|279|F|Tragedy, Shounen|bx102988-OoVJxQCH6fbR.jpg|kodansha:2020
30796|Dr. Slump|1980|Akira Toriyama|Adventure, Comedy, Sci-Fi, Slice of Life|7.5|J||18|236|F|Shounen, Parody, Super Power, Space|bx30796-PFF4n7Y2spz9.png|shogakukan:1981
30304|Urusei Yatsura|1978|Rumiko Takahashi|Comedy, Ecchi, Romance, Sci-Fi, Slice of Life, Supernatural|7.5|J||34|366|F|Shounen|bx30304-jAQt0fJkMgUd.jpg|shogakukan:1980
44440|I Am a Hero|2009|Kengo Hanazawa|Action, Horror, Psychological|7.4|J||22|265|F|Seinen, Post-Apocalyptic, Gore, Tragedy|bx44440-oLFibAj4TvM7.jpg|shogakukan:2012
30407|Life|2002|Keiko Suenobu|Drama, Psychological, Slice of Life|7.5|J||20|80|F|Coming of Age, Shoujo, School|nx30407-BG6p3nsCLVpy.jpg|kodansha:2006
41977|Bambino!|2004|Tetsuji Sekiya|Drama, Slice of Life|7.6|J||15|164|F|Seinen|bx41977-j893G9nLsaLs.jpg|shogakukan:2007
120746|Tokyo These Days|2019|Taiyou Matsumoto|Drama, Psychological, Slice of Life|7.6|J||3|24|F|Seinen, Philosophy|b120746-oVpyTPJSCwzx.jpg|eisner:2025
30411|Kitchen Princess|2004|Miyuki Kobayashi, Natsumi Andou|Comedy, Drama, Romance|7.5|J||10|53|F|School, Shoujo|bx30411-HlUzOGkHK9k9.jpg|kodansha:2006
40978|Major|1994|Takuya Mitsuda|Comedy, Drama, Sports|7.6|J||78|747|F|Coming of Age, Shounen, Tragedy|bx40978-Po9kFRHLoIe4.png|shogakukan:1995
98227|ORIGIN|2016|Boichi|Action, Drama, Ecchi, Sci-Fi|7.4|J||10|87|F|Philosophy, Seinen|bx98227-XDFoJgLq70xL.jpg|jmaf:2019
46032|Papa told me|1987|Nanae Haruno|Slice of Life|7.6|J||27|149|F|Josei, Iyashikei|b46032-Irkz5Ql94Xf8.jpg|shogakukan:1989
41701|Shutohel|2008|Yuu Itou|Action, Drama|7.5|J||14|90|F|Historical, Isekai, Gore, Seinen, Military|n41701-6dKWslPc4gP5.jpg|tezuka:2012
50647|Thermae Romae|2008|Mari Yamazaki|Comedy, Slice of Life|7.5|J||6|38|F|Historical, Seinen|bx50647-7F4g9j1fgbH1.jpg|tezuka:2010 taisho:2010
33104|Helter Skelter: Fashion Unfriendly|1995|Kyouko Okazaki|Drama, Horror, Psychological|7.4|J||1|9|F|Josei, Tragedy, Philosophy, Sexual Violence|bx33104-sS7Ren2oas2M.jpg|tezuka:2004 jmaf:2003
156553|Versus|2022|ONE, Kyoutarou Azuma, bose|Action, Adventure, Fantasy|7.4|J|||||Isekai, Shounen, Post-Apocalyptic|b156553-A4LuBaKiHN06.jpg|kodansha:2025
31735|DMC: Detroit Metal City|2005|Kiminori Wakasugi|Comedy, Music|7.5|J||10|121|F|Parody, Seinen|bx31735-MUqCL9aMPzgA.png|kono:2007
33153|Q.E.D.: Shoumei Shuuryou|1997|Motohiro Katou|Mystery|7.6|J||50|99|F|Detective, Shounen, Tragedy, Historical, School|bx33153-EbW5X9t7vktt.png|kodansha:2009
41493|JIN|2000|Motoka Murakami|Drama, Romance, Supernatural|7.5|J||20|137|F|Historical, Seinen|bx41493-mAdWjbBnHEPd.jpg|tezuka:2011
51040|Showa: A History of Japan|1989|Shigeru Mizuki|Drama|7.5|J||8|119|F|Historical|b51040-SfP5vGNOndrU.jpg|eisner:2015
31298|Golgo 13|1968|Takao Saitou, Saitou Production, Kazuo Koike|Action, Adventure, Drama, Mystery, Thriller|7.4|J|||||Seinen, Historical|nx31298-Cik2Ff9Ip3MD.jpg|tezuka:2019 shogakukan:1975
31207|To Terra...|1976|Keiko Takemiya|Adventure, Drama, Sci-Fi|7.4|J||5|28|F|Space, Philosophy, Super Power, Tragedy, Shounen|b31207-I30K2hnYm3bs.png|shogakukan:1979
30016|Love Hina|1998|Ken Akamatsu|Comedy, Ecchi, Romance|7.3|J||14|123|F|Shounen|bx30016-Oa2a7uJ7bHDd.jpg|kodansha:2001
45279|Onward Towards Our Noble Deaths|1973|Shigeru Mizuki|Drama, Psychological|7.4|J||1|14|F|Military, Historical, Tragedy, Seinen|b45279-ksWwMb6VdS2c.jpg|eisner:2012
50315|Piece|2008|Hinako Ashihara|Drama, Mystery, Romance|7.4|J||10|21|F|Shoujo, Tragedy, School|bx50315-OJuFHi0vT0Ek.jpg|shogakukan:2012
44689|Hidamari no Ki|1981|Osamu Tezuka|Drama, Slice of Life|7.5|J||11|62|F|Historical, Seinen|bx44689-qomVR58hyHnS.jpg|shogakukan:1983
162799|Cosmos|2023|Ryuuhei Tamura|Action, Comedy, Drama, Sci-Fi|7.3|J|||||Super Power, Seinen, School|bx162799-BV5ihIw9qOoa.jpg|shogakukan:2025
101831|Ao no Orchestra|2017|Makoto Akui|Drama, Music|7.3|J|||||School, Seinen|bx101831-0tsq2z822evw.jpg|shogakukan:2022
45037|Saturn Apartments|2005|Hisae Iwaoka|Drama, Sci-Fi, Slice of Life|7.3|J||7|64|F|Coming of Age, Space, Seinen, Iyashikei|bx45037-eCkyhgqivlUI.png|jmaf:2011
30776|Galaxy Express 999|1996|Leiji Matsumoto|Adventure, Fantasy, Sci-Fi|7.4|J||7|46|F||b30776-C5fSWIBwWjkY.jpg|shogakukan:1977
30076|Baby & Me|1991|Marimo Ragawa|Comedy, Drama, Slice of Life|7.4|J||18|108|F|Shoujo|bx30076-t7ZNsdjosv98.jpg|shogakukan:1994
32970|Moyasimon: Tales of Agriculture|2004|Masayuki Ishikawa|Comedy, Drama, Slice of Life|7.3|J||13|159|F|School, Seinen|bx32970-w7N6zirKS7Ql.jpg|tezuka:2008
34945|Silver Fang – The Shooting Star Gin –|1983|Yoshihiro Takahashi|Action, Adventure, Drama|7.3|J||18|164|F|Shounen, Coming of Age, Gore|bx34945-Ji8i8xAbXS1e.jpg|shogakukan:1986
106961|Not Your Idol|2018|Aoi Makino|Drama, Psychological|7.2|J|||||Shoujo, Tragedy, School, Sexual Violence|nx106961-ZpsKvLI5PgL0.jpg|kono:2020
42427|Sabu to Ichi Torimono Hikae|1966|Shoutarou Ishinomori|Action, Drama, Mystery|7.1|J||17|83|F|Seinen, Historical, Tragedy|bx42427-RbEOS4yNcxbH.jpg|shogakukan:1967
40798|Mitsume ga Tooru|1974|Osamu Tezuka|Adventure, Drama, Sci-Fi, Supernatural|6.9|J||13|77|F|Shounen|b40798-PqPOdiQ6PBYU.jpg|kodansha:1977
103633|Mizu wa Umi ni Mukatte Nagareru|2018|Rettou Tajima|Drama, Romance, Slice of Life|7.1|J||3|24|F|Coming of Age, Shounen|bx103633-iMeNKDu2beeg.jpg|tezuka:2020
110236|Nyx no Lantern|2015|Kan Takahama|Romance, Slice of Life, Supernatural|7.0|J||6|50|F|Historical|bx110236-562RNKQBOA26.jpg|tezuka:2020 jmaf:2018
31072|Kaze Hikaru|1997|Taeko Watanabe|Action, Drama, Romance|7.1|J||45|245|F|Shoujo, Coming of Age, Historical|bx31072-WHkobdHvJCfB.jpg|shogakukan:2002
45530|Chibi Maruko-chan|1986|Momoko Sakura, Botan Kohagi|Comedy, Slice of Life|6.9|J|||||Shoujo, School, Historical|bx45530-Z6E7GMhy5HlD.png|kodansha:1989
30653|Yakitate!! Japan|2002|Takashi Hashiguchi|Comedy, Drama, Fantasy|7.1|J||26|242|F|Parody, Shounen|bx30653-7WUDXYmT1QTx.png|shogakukan:2003
48752|They Were 11!|1975|Moto Hagio|Drama, Mystery, Sci-Fi|7.1|J||1|4|F|Shoujo, Space|bx48752-dUxu94oTFdyK.jpg|shogakukan:1975
34031|Shana Ou Yoshitsune|2000|Hirofumi Sawada|Action, Adventure|6.8|J||22|85|F|Historical|b34031-IfZN7afZvWCH.jpg|kodansha:2004
57587|KING GOLF|2008|Ken Sasaki|Action, Comedy, Sports|7.0|J|||||Shounen|bx57587-vylM4fVL7Wq3.png|shogakukan:2010
115110|Sunny Sunny Ann!|2011|Miki Yamamoto|Slice of Life|6.9|J||1|5|F|Seinen|bx115110-vk1LnUDmaSNb.jpg|tezuka:2013
120638|The Darwin Incident|2020|Shun Umezawa|Sci-Fi|7.1|J|||||Philosophy, Seinen|bx120638-cWwWsAGL3t9d.jpg|taisho:2022 jmaf:2022
91301|Tokyo Tarareba Girls|2014|Akiko Higashimura|Comedy, Romance|7.1|J||9|49|F|Josei|bx91301-JbuqS0ZSEIf3.jpg|eisner:2019
38593|Yamikin Ushijima-kun|2004|Shouhei Manabe|Drama, Psychological|7.1|J||46|493|F|Tragedy, Seinen|bx38593-awJo5dAgEuqj.png|shogakukan:2010
156118|Tamaki & Amane|2022|Fumi Yoshinaga|Drama, Romance|6.9|J||1|6|F|Josei, Historical|bx156118-5IESf0oQA5TY.jpg|kono:2025
31487|Town of Evening Calm, Country of Cherry Blossoms|2003|Fumiyo Kouno|Drama, Slice of Life|7.1|J||1|3|F|Historical, Tragedy, Seinen|bx31487-jbvE9DvgzArT.jpg|tezuka:2005 jmaf:2004
44700|Real Clothes|2006|Satoru Makimura|Drama, Romance, Slice of Life|7.0|J||13|102|F|Josei|nx44700-du9UlMtoWZqF.png|jmaf:2008
30191|Zipang|2001|Kaiji Kawaguchi|Action, Drama, Sci-Fi|7.0|J||43|422|F|Military, Seinen, Historical|bx30191-q5RdeIA88D9r.png|kodansha:2002
30201|Mobile Police Patlabor|1988|Masami Yuuki|Action, Adventure, Comedy, Drama, Mecha, Sci-Fi|7.0|J||22|269|F|Shounen|nx30201-iNTIsTRTrx4R.png|shogakukan:1990
149781|Onnanoko ga Iru Basho wa|2021|Ebine Yamaji|Drama, Slice of Life|6.6|J||1|5|F|Seinen|bx149781-tjHR49Cwhxrl.jpg|tezuka:2023
40007|Disappearance Diary|2004|Hideo Azuma|Comedy, Drama, Slice of Life|7.0|J||1|30|F|Seinen|bx40007-bUJQ7Pod5MNX.png|tezuka:2006 jmaf:2005
30970|The Drifting Classroom|1972|Kazuo Umezu|Horror, Mystery, Sci-Fi|7.1|J||11|44|F|School, Post-Apocalyptic, Gore, Tragedy, Shounen, Isekai|bx30970-tWIRsf2Sk6U0.jpg|shogakukan:1974
43358|Gaku: Minna no Yama|2003|Shinichi Ishizuka|Drama, Slice of Life|6.9|J||18|159|F|Seinen|bx43358-0lYWA7N5tG4c.png|shogakukan:2008 taisho:2008 jmaf:2012
31100|Ironfist Chinmi|1984|Takeshi Maekawa|Action, Adventure, Comedy|6.8|J||35|162|F|Martial Arts, Shounen, Historical|bx31100-H26Ve4yzGUNv.png|kodansha:1987
42523|F|1986|Noboru Rokuda|Comedy, Drama, Sports|6.9|J||28|328|F|Seinen, Tragedy, Sexual Violence|bx42523-7b7jWn4tywqh.jpg|shogakukan:1990
105277|Little Miss P|2017|Ken Koyama|Slice of Life|6.4|J||4|32|F|Seinen, Historical|nx105277-DWm8ip0XbaiS.jpg|tezuka:2019
84779|Kiss Him, Not Me|2013|Junko|Comedy, Romance|7.1|J||14|60|F|School, Coming of Age, Shoujo|bx84779-OGPZmhnLURIq.jpg|kodansha:2016
94401|Sekai de Ichiban Yasashii Ongaku|1992|Mari Ozawa|Romance, Slice of Life|6.7|J||16|84|F|Josei, Tragedy|bx94401-YcHNMXeslmZV.png|kodansha:1995
141646|Draw This, Then Die!|2021|Minoru Toyoda|Comedy, Slice of Life|6.9|J|||||Shounen, School|bx141646-FL0Y3WGRZvgq.jpg|shogakukan:2024 taisho:2023
114078|Robo Sapiens: Tales of Tomorrow|2018|Toranosuke Shimada|Mecha, Mystery, Psychological, Sci-Fi|6.8|J||2|13|F|Philosophy, Seinen|bx114078-yDumzVjbljlA.jpg|jmaf:2020
49315|Inazuma Eleven|2008|Tenya Yabuno, Level-5|Action, Comedy, Fantasy, Sports|6.9|J||10|42|F||bx49315-2AqZShRMXyfx.png|kodansha:2010
33474|Kirarin☆Revolution|2004|An Nakahara|Comedy, Music, Romance|6.8|J||14||F|Shoujo|bx33474-0KpB2t7XLH4t.png|shogakukan:2006
104997|Peleliu: Rakuen no Guernica|2016|Kazuyoshi Takeda|Action, Drama, Slice of Life|6.7|J||11|87|F|Historical, Gore, Tragedy, Military|n104997-FjEe2pOVMSf1.jpg|tezuka:2026
48843|Her|2009|Tomoko Yamashita|Slice of Life|6.8|J||1|8|F|Josei|bx48843-ldwIisCY64uj.jpg|kono:2011
34623|Hyakki Yakou Shou|1994|Ichiko Ima|Horror, Mystery, Supernatural|6.9|J|||||Josei|bx34623-PdYiV1hpkWo5.jpg|jmaf:2006
121817|Natsume Arata no Kekkon|2019|Tarou Nogizaka|Drama, Mystery, Psychological, Thriller|7.0|J||12|106|F|Philosophy, Tragedy, Seinen|bx121817-hNf2o0LVWape.png|shogakukan:2024
178073|Alice, All the Way to Outer Space|2024|Kiko Urino|Drama, Slice of Life|6.8|J|||||Seinen, Space, School|bx178073-EuhfjJfD5oP3.jpg|taisho:2025
169260|Hon Nara Uru Hodo|2023|Ao Kojima|Slice of Life|6.7|J||||||bx169260-UbaEncLx9w2N.jpg|tezuka:2026 kono:2026
90749|Azumi|2008|Yuu Koyama|Action, Drama|6.4|J||18|125|F|Historical, Seinen|90749-bFyixHjGhlYa.jpg|shogakukan:1997
30598|Fairy Tail|2006|Hiro Mashima|Action, Adventure, Comedy, Ecchi, Fantasy|7.1|J||63|549|F|Shounen, Super Power|bx30598-UOCymo2vPcWe.png|kodansha:2009
93363|Goshiki no Fune|2013|Yasumi Tsuhara, Youko Kondou|Drama, Psychological, Slice of Life|6.3|J||1|8|F|Historical, Seinen|n93363-0FzbHEfaP7se.png|jmaf:2014
30209|Antique Bakery|1999|Fumi Yoshinaga|Comedy, Slice of Life|6.8|J||4|23|F|Shoujo|bx30209-9xlMrZgu0T3Z.png|kodansha:2002
42843|Hi Izuru Tokoro no Tenshi|1980|Ryouko Yamagishi|Action, Drama, Mystery, Romance|6.7|J||11|50|F|Shoujo, Historical|bx42843-j54uQjEgAvCE.jpg|kodansha:1983
30409|Guru Guru Pon-chan|1997|Satomi Ikezawa|Comedy, Romance, Supernatural|6.2|J||9|37|F|Shoujo|bx30409-7VbKQAAYfhoj.png|kodansha:2000
100317|Gold Kingdom and Water Kingdom|2014|Nao Iwamoto|Adventure, Fantasy, Romance|6.8|J||1|8|F|Josei|bx100317-Q57FwLpk0y9I.jpg|kono:2017
86818|Sayonara Sorcier|2012|Hozumi|Drama|6.9|J||2|12|F|Josei, Historical|bx86818-7SpTNpayjGbx.jpg|kono:2014
35422|Yasha|1996|Akimi Yoshida|Action, Drama, Mystery|6.8|J||12|72|F|Shoujo, Tragedy, Super Power|bx35422-YWLbASL3HEOH.jpg|shogakukan:2001
33160|What's Michael?|1984|Makoto Kobayashi|Comedy, Slice of Life|6.4|J||9|172|F|Seinen|bx33160-uciVNTeP5E3u.jpg|kodansha:1986
95339|Chuukan Kanriroku Tonegawa|2015|Tensei Hagiwara, Tomohiro Hashimoto, Tomoki Miyoshi|Comedy, Drama, Psychological|6.5|J||10|85|F|Seinen, Parody|bx95339-kuNzMI3FQPDH.png|kono:2017
86830|Mitsuami no Kamisama|2011|Machiko Kyou|Drama, Slice of Life|6.8|J||1|20|F|Philosophy, Tragedy, Post-Apocalyptic, Seinen, Iyashikei|bx86830-AMUzrvIBiyYp.png|tezuka:2014
91171|YO-KAI WATCH|2012|Noriyuki Konishi|Action, Supernatural|6.4|J||23|264|F||bx91171-S6t5zJY9xrce.png|kodansha:2014
30083|Ceres: Celestial Legend|1996|Yuu Watase|Drama, Fantasy, Mystery, Romance, Sci-Fi|6.9|J||14|83|F|Shoujo|bx30083-tfXOnJzIcN3f.jpg|shogakukan:1997
34579|Bara no Tame ni|1992|Akemi Yoshimura|Comedy, Drama, Romance, Slice of Life|6.5|J||16|64|F|Shoujo|4579.jpg|shogakukan:1993
40354|Wangan Midnight|1990|Michiharu Kusunoki|Action, Drama, Sports|6.8|J||42|550|F|Seinen|bx40354-MXZepk6CPrz7.png|kodansha:1999
64169|Nobunaga Concerto|2009|Ayumi Ishii|Action, Drama, Romance|6.6|J||24|147|F|Shounen, Historical|bx64169-d0hH8SbJWYIu.png|shogakukan:2011
113893|Yuria-sensei no Akai Ito|2018|Kiwa Irie |Drama, Slice of Life|6.7|J||11|63|F|Josei, Coming of Age|bx113893-d4F7pox2LZt7.png|tezuka:2023 kodansha:2021
95224|Land|2014|Kazumi Yamashita|Drama, Horror, Supernatural|6.8|J||11|75|F|Tragedy, Seinen|bx95224-2SrAP3nPkCQq.png|tezuka:2021
31658|Dororo|1967|Osamu Tezuka|Action, Adventure, Drama, Fantasy|7.0|J||4|19|F|Coming of Age, Historical, Shounen|bx31658-xZFgMcIzhbB4.png|eisner:2009
104012|Sanju Mariko|2016|Yuki Ozawa|Romance, Slice of Life|6.5|J||16|84|F|Philosophy, Josei|nx104012-oN2bwUmcC0nB.jpg|kodansha:2018
33965|Area 88|1979|Kaoru Shintani|Action, Drama, Mystery|6.3|J||23|172|F|Military|bx33965-MQiWavgJWOin.png|shogakukan:1984
66013|Ichikawa Haruko Sakuhinshuu|2009|Haruko Ichikawa|Drama, Mystery, Psychological, Sci-Fi, Slice of Life, Supernatural|6.9|J||2|9|F|Seinen, Space, Tragedy|nx66013-WfUf0mKZ2mJJ.jpg|tezuka:2010
98737|Plinivs|2013|Mari Yamazaki, Miki Tori|Comedy, Drama|6.5|J||12|84|F|Historical, Seinen|bx98737-7InrS5yJWgGG.jpg|tezuka:2024
162084|The Days of Diamond|2023|Oohashi Hirai|Drama, Psychological, Sports|6.7|J|||||Coming of Age, Seinen|bx162084-ujVCJrPPIkPX.jpg|kono:2024
31343|Sexy Voice and Robo|2000|Iou Kuroda|Comedy, Drama, Mystery, Slice of Life|6.3|J||2|15|X||1343.jpg|jmaf:2002
105801|Since I Could Die Tomorrow|2018|Sumako Kari|Drama, Slice of Life|6.3|J||4|21|F|Josei|bx105801-F1oKdb6fH61h.jpg|jmaf:2020
30962|Cheeky Angel|1999|Hiroyuki Nishimori|Comedy, Romance, Supernatural|6.6|J||20|199|F|Shounen|bx30962-0WTw0LU2miqj.png|shogakukan:2000
203246|999-goushitsu|2025|Nan Nanga|Sci-Fi, Supernatural|6.7|J|||||Seinen|bx203246-ophen2KkRnGw.jpg|kono:2027
39280|Wata no Kuni Hoshi|1978|Yumiko Ooshima|Fantasy, Psychological, Romance, Slice of Life|6.3|J||7|30|F|Shoujo, Philosophy|bx39280-8Ftx4M2QwdLM.jpg|kodansha:1979
42418|Kanojo wa Uso wo Aishisugiteru|2009|Kotomi Aoki|Drama, Romance|6.4|J||22|94|F|Shoujo|bx42418-OwdoUo9NUaAh.png|shogakukan:2013
38582|81diver|2006|Yokusaru Shibata|Comedy, Drama, Ecchi, Romance|6.4|J||35|375|F|Seinen|bx38582-dVB35fLZc49Q.png|kono:2008
32156|Kaguya Hime|1993|Reiko Shimizu|Adventure, Drama, Romance, Sci-Fi|6.4|J||27|120|F|Shoujo, Sexual Violence|b32156-qr4CuttuLsZa.jpg|shogakukan:2001
31015|Miyuki|1980|Mitsuru Adachi|Comedy, Drama, Romance|6.3|J||12|95|F|Shounen, School, Coming of Age|1015.jpg|shogakukan:1982
31503|Project ARMS|1997|Ryouji Minagawa|Action, Drama, Sci-Fi|6.4|J||22|241|F|Shounen|bx31503-hBnnHqANh0Eo.png|shogakukan:1998
30853|Yawara!|1986|Naoki Urasawa|Comedy, Romance, Sports|6.8|J||29|331|F|Coming of Age, Martial Arts, Seinen|bx30853-kif2buZKAOf0.jpg|shogakukan:1989
30475|Peach Girl|1997|Miwa Ueda|Drama, Romance|6.8|J||18|72|F|Shoujo|bx30475-hdPDZBjXHGfM.jpg|kodansha:1999
53115|Those Snow White Notes|2010|Marimo Ragawa|Drama, Music|6.5|J||31|123|F|Shounen|bx53115-lCtuyjt3lQbN.png|kodansha:2012
30229|Dragon Head|1994|Minetarou Mochizuki|Action, Adventure, Horror, Mystery, Psychological, Sci-Fi, Thriller|6.9|J||10|89|F|Tragedy, Seinen, Post-Apocalyptic|bx30229-2t2cNFxSXCeM.jpg|tezuka:2000 kodansha:1997
35630|The Black Swindler|2004|Kuromaru, Takeshi Natsuhara|Action, Drama|6.6|J||20|219|F|Seinen|bx35630-MmagAtb1N6uO.png|shogakukan:2007
120860|Shakunetsu Kabaddi|2015|Hajime Musashino|Sports|6.4|J||31|293|F|Shounen|bx120860-03Es8GKj3yFT.jpg|shogakukan:2024
38820|Oishinbo|1983|Tetsu Kariya, Akira Hanasaki|Drama, Slice of Life|6.3|J||||||bx38820-wWb99ry9W4ya.png|shogakukan:1986
67563|Terra Formars|2011|Yuu Sasuga, Kenichi Tachibana|Action, Adventure, Horror, Sci-Fi|6.9|J|||||Super Power, Tragedy, Seinen, Martial Arts, Space, Military, Gore|bx67563-AJqT7kcdBZqT.png|kono:2013
33992|Remina|2004|Junji Itou|Horror, Psychological, Sci-Fi|6.9|J||1|7|F|Tragedy, Space, Seinen, Post-Apocalyptic|bx33992-rKmmZbGfXqMZ.png|eisner:2021
33928|HEAT|1999|Yoshiyuki Okamura, Ryouichi Ikegami|Action, Drama|6.5|J||17|134|F|Seinen|bx33928-67wXgd3d5w0T.png|shogakukan:2001
31929|Old Boy|1996|Marley Caribu, Nobuaki Minegishi|Action, Drama, Mystery, Psychological|6.8|J||8|80|F|School|bx31929-uUQt7FMaLPwM.jpg|eisner:2007
33116|Black Bird|2006|Kanoko Sakurakouji|Action, Drama, Mystery, Romance, Supernatural|6.8|J||18|84|F|Shoujo|bx33116-FOUhAgGvymO9.png|shogakukan:2008
74485|The Seven Deadly Sins|2012|Nakaba Suzuki|Action, Adventure, Fantasy|6.9|J||41|367|F|Shounen, Super Power, Tragedy, Martial Arts|nx74485-mFbj0sQEcBur.jpg|kodansha:2015
43463|Missions of Love|2009|Ema Tooyama|Comedy, Romance|6.7|J||19|83|F|Shoujo|nx43463-d433IofXBnVN.jpg|kodansha:2012
128666|The Elusive Samurai|2021|Yuusei Matsui|Action, Adventure|6.6|J||27|239|F|Shounen, Historical, Tragedy, Gore, Sexual Violence|bx128666-Yueia5QuuSOB.jpg|shogakukan:2023
"""


def _tytul(wiersz):
    nr, name, year, autorzy, genres, rating, region, raz, volumes, chapters, stan, tags, okladka, nagrody = wiersz.split("|")
    lista = lambda x: [v for v in x.split(", ") if v]
    return {"id": "anilist:" + nr, "kind": "manga", "name": name, "year": year, "director": lista(autorzy), "genres": lista(genres), "rating": rating,
            "region": region, "oneshot": bool(raz), "volumes": int(volumes or 0), "chapters": int(chapters or 0), "status": stan, "tags": lista(tags),
            "poster": OKLADKI + okladka, "lists": {k: int(v) for k, v in (x.split(":") for x in nagrody.split())}}


BAZA = {t["id"]: t for t in map(_tytul, _MANGI.splitlines())}

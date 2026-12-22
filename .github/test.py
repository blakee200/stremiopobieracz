import os,sys,shutil,time,tempfile
from pathlib import Path
sys.path.insert(0,sys.argv[1]);T=Path(tempfile.mkdtemp())
import biblioteka as b, napisy
b.CINEMETA="http://127.0.0.1:9911"
def f(p,n=10):
    p=T/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b"x"*n);return p
b.otworz(T/"cfg/biblioteka.json");F,S=T/"F",T/"S"
i=f("F/Inception (2010)/Inception (2010).mkv");d=f("S/Dark/Season 01/Dark S01E01.mkv");f("S/千と千尋/Season 01/千と千尋 S01E01.mkv")
tag=f("F/Cos [imdbid-tt0245429]/cos.mkv");n=f("F/Inny/inny.mkv");(T/"F/Inny/inny.nfo").write_text('<movie><uniqueid default="true" type="imdb">tt0062622</uniqueid></movie>')
b.przeglad([F,S]);I={"kind":"movie","id":"tt1375666"};D={"kind":"series","id":"tt5753856","season":1,"episode":1}
assert b.ma(I) and b.ma(D) and not b.ma({**D,"episode":2}) and b.ma({"kind":"movie","id":"tt0245429"}) and b.ma({"kind":"movie","id":"tt0062622"})
assert not b.ma({"kind":"movie","id":"tt5753856"}) and not b.ma({"kind":"movie","id":""})
assert len(b.spis()["items"])==5, b.spis()
# pobranie o nazwie nie do rozpoznania
x=f("F/Ocean - 12 (2004)/Ocean - 12 (2004).mkv");b.dodaj(x,{"kind":"movie","id":"tt9999998","title":"Ocean - 12","year":"2004"},{"quality":"720p"})
assert b.ma({"kind":"movie","id":"tt9999998"});b.przeglad([F,S]);assert b.ma({"kind":"movie","id":"tt9999998"})
# zapis i odczyt
b.otworz(T/"cfg/biblioteka.json");assert b.ma(I) and b.DANE["opisy"]["tt1375666"]["poster"]
# odlaczony dysk zostaje, usuniety plik znika
os.rename(S,T/"S2");b.przeglad([F,S]);assert not b.ma(D) and any(w["name"]=="Dark" for w in b.spis()["items"])
assert not b.pozycja("series|tt5753856")["files"][0]["there"];os.rename(T/"S2",S);assert b.ma(D)
os.remove(i);assert not b.ma(I);b.przeglad([F,S]);assert not any(w["name"]=="Inception" for w in b.spis()["items"])
# reczna poprawka przetrwa przeglad, takze usuniecie dopasowania
k=b.popraw("series|tt5753856","");assert k=="series|dark|",k;b.przeglad([F,S]);assert not b.ma(D);b.popraw(k,"tt5753856");assert b.ma(D)
# bez internetu
b.CINEMETA="http://127.0.0.1:1";f("F/Nowy (2020)/Nowy (2020).mkv");b.przeglad([F,S]);assert b.STAN["blad"] and b.ma(D) and any(w["name"]=="Nowy" for w in b.spis()["items"])
# obce pliki i uszkodzony zapis
assert not b.pokaz(str(T/"cfg/biblioteka.json"))
(T/"cfg/biblioteka.json").write_text("{zle");b.otworz(T/"cfg/biblioteka.json");assert b.spis()["items"]==[]
assert b.pod(str(F/"a"/"b"),str(F)) and not b.pod(str(T/"F2"/"b"),str(F))
print("OK")

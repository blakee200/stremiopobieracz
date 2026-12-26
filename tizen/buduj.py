"""Pliki, z których telewizor Samsung aktualizuje się przez internet, oraz paczka do pierwszej instalacji.

Uruchom po każdej zmianie samsung_strona.py (z podniesionym NUMER): python tizen/buduj.py
Z „--sprawdz” tylko mówi, czy pliki są aktualne.
"""
import json
import sys
from pathlib import Path

TU = Path(__file__).resolve().parent
sys.path.insert(0, str(TU.parent))
import samsung  # noqa: E402

pliki = {"app.json": json.dumps(samsung.aplikacja(), ensure_ascii=False).encode(), "wersja.json": json.dumps(samsung.wersja()).encode(), "Komado.wgt": samsung.paczka()}
if "--sprawdz" in sys.argv:
    # paczka zależy od wersji zlib, więc porównujemy tylko kod
    zle = [n for n in ("app.json", "wersja.json") if not (TU / n).exists() or (TU / n).read_bytes() != pliki[n]]
    sys.exit(f"Nieaktualne: {', '.join(zle)}. Podnieś NUMER i uruchom tizen/buduj.py." if zle else 0)
for n, b in pliki.items():
    (TU / n).write_bytes(b)
    print(n, len(b))

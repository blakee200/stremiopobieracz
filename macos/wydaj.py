"""Wydanie: wydaj.py Komado.zip — kładzie obok gotowy plik i wersja.json. Oba razem w main to nowa wersja dla wszystkich Maców.
Najpierw podnieś CFBundleVersion i CFBundleShortVersionString w Info.plist i zbuduj plik w workflow „Mac”."""
import hashlib
import io
import json
import plistlib
import sys
import zipfile
from pathlib import Path

TU = Path(__file__).resolve().parent
b = Path(sys.argv[1]).read_bytes()
moj = plistlib.loads((TU / "Info.plist").read_bytes())
jego = plistlib.loads(zipfile.ZipFile(io.BytesIO(b)).read("Komado.app/Contents/Info.plist"))
if any(moj[k] != jego[k] for k in ("CFBundleVersion", "CFBundleShortVersionString", "CFBundleIdentifier")):
    sys.exit("Ten plik zbudowano z innej wersji Info.plist.")
(TU / "Komado.zip").write_bytes(b)
w = {"code": int(jego["CFBundleVersion"]), "name": jego["CFBundleShortVersionString"], "sha256": hashlib.sha256(b).hexdigest()}
(TU / "wersja.json").write_text(json.dumps(w) + "\n", "utf-8")
print(w)

#!/bin/bash
# Podpisuje aplikację z przebiegu „Android TV” stałym kluczem: podpisz.sh plik.apk folder_z_kluczem
# Bez tego samego klucza dekoder nie zainstaluje nowej wersji na starej. Klucz nie może trafić do repozytorium.
set -e
cd "$(dirname "$0")"
[ -f "$2/komado.jks" ] || { echo "Nie ma klucza w $2"; exit 1; }
apksigner sign --ks "$2/komado.jks" --ks-pass "file:$2/haslo.txt" --ks-key-alias komado --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true --out Komado.apk "$1"
rm -f Komado.apk.idsig
apksigner verify --print-certs Komado.apk

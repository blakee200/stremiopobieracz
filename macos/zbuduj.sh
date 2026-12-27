#!/bin/bash
# Buduje Komado.app na oba rodzaje procesorów: zbuduj.sh folder [numer]. TESTY=1 dodaje sterowanie dla test_mac.py.
set -euo pipefail
cd "$(dirname "$0")"
app="$1/Komado.app"; tmp="$(mktemp -d)"
rm -rf "$app"; mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
for a in arm64 x86_64; do
  swiftc -swift-version 5 -O -whole-module-optimization -module-name Komado -target "$a-apple-macos13.0" ${TESTY:+-D TESTY} Komado/*.swift -o "$tmp/$a"
done
lipo -create "$tmp/arm64" "$tmp/x86_64" -output "$app/Contents/MacOS/Komado"
strip -x "$app/Contents/MacOS/Komado"
cp Info.plist "$app/Contents/"; cp Komado.icns "$app/Contents/Resources/"
[ -n "${2:-}" ] && plutil -replace CFBundleVersion -string "$2" "$app/Contents/Info.plist"
# podpis bez konta Apple: procesory Apple nie uruchamiają programów bez żadnego podpisu
codesign --force --sign - "$app"
rm -rf "$tmp"

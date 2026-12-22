#!/bin/bash
cd "$(dirname "$0")" || exit 1
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
  echo "Brakuje Pythona 3.9+. Zainstaluj go z https://www.python.org/downloads/ i uruchom ten plik ponownie."
  read -r -p "Naciśnij Enter, aby zamknąć."
  exit 1
fi
# caffeinate: Mac nie zaśnie podczas pobierania
exec caffeinate -i python3 stremio_picker.py

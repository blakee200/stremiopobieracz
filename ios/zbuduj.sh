#!/bin/bash
# Buduje Komado.app na iPada: zbuduj.sh folder iphoneos|iphonesimulator. TESTY=1 dodaje sterowanie dla test_ipad.py.
set -euo pipefail
cd "$(dirname "$0")"
app="$1/Komado.app"; sdk="$2"; tmp="$(mktemp -d)"; vlc="${VLC:-/tmp/vlckit}"
# VLCKit (LGPL) prosto od VideoLAN, ta sama wersja co w CocoaPods
if [ ! -d "$vlc/MobileVLCKit.xcframework" ]; then
  adres=https://download.videolan.org/pub/cocoapods/prod/MobileVLCKit-3.0-20260922-1512.tar.xz
  suma=c649c4c47bd065b3a5511746361b5a9066a34033f2df9cbc9454409c0f363b52
  curl -fsSL --retry 3 -o "$tmp/vlc.tar.xz" "$adres"
  echo "$suma  $tmp/vlc.tar.xz" | shasum -a 256 -c
  mkdir -p "$vlc" "$tmp/vlc"; tar -xf "$tmp/vlc.tar.xz" -C "$tmp/vlc"
  mv "$(find "$tmp/vlc" -name MobileVLCKit.xcframework -type d | head -1)" "$vlc/"
fi
if [ "$sdk" = iphoneos ]; then cel=arm64-apple-ios16.0; platforma=iPhoneOS; kawalek="$(ls -d "$vlc"/MobileVLCKit.xcframework/ios-* | grep -v simulator)"
else cel=arm64-apple-ios16.0-simulator; platforma=iPhoneSimulator; kawalek="$(ls -d "$vlc"/MobileVLCKit.xcframework/ios-*simulator)"; fi
rm -rf "$app"; mkdir -p "$app/Frameworks"
# symulator bierze uprawnienia z samego programu, a bez nazwy aplikacji nie ma tam pobierania w tle
upr="$tmp/upr.plist"; dodatki=()
if [ "$sdk" = iphonesimulator ]; then
  plutil -create xml1 "$upr"; plutil -insert application-identifier -string KOMADOTEST.pl.komado.ipad "$upr"
  dodatki=(-Xlinker -sectcreate -Xlinker __TEXT -Xlinker __entitlements -Xlinker "$upr")
fi
xcrun --sdk "$sdk" swiftc -swift-version 5 -O -whole-module-optimization -parse-as-library -module-name Komado -target "$cel" ${TESTY:+-D TESTY} \
  ${dodatki[@]+"${dodatki[@]}"} -F "$kawalek" -framework MobileVLCKit -Xlinker -rpath -Xlinker @executable_path/Frameworks Komado/*.swift -o "$app/Komado"
if [ "$sdk" = iphoneos ]; then strip -x "$app/Komado"; fi
ditto "$kawalek/MobileVLCKit.framework" "$app/Frameworks/MobileVLCKit.framework"
rm -rf "$app/Frameworks/MobileVLCKit.framework/"{Headers,PrivateHeaders,Modules}
if [ "$(lipo -archs "$app/Frameworks/MobileVLCKit.framework/MobileVLCKit")" != arm64 ]; then
  lipo "$app/Frameworks/MobileVLCKit.framework/MobileVLCKit" -thin arm64 -output "$tmp/v"; mv "$tmp/v" "$app/Frameworks/MobileVLCKit.framework/MobileVLCKit"
fi
# ikona
z="$tmp/Z.xcassets/AppIcon.appiconset"; mkdir -p "$z"; cp ikona.png "$z/"
echo '{"images":[{"filename":"ikona.png","idiom":"universal","platform":"ios","size":"1024x1024"}],"info":{"author":"xcode","version":1}}' > "$z/Contents.json"
xcrun actool "$tmp/Z.xcassets" --compile "$app" --platform "$sdk" --minimum-deployment-target 16.0 --app-icon AppIcon --target-device ipad --output-partial-info-plist "$tmp/ikona.plist" >/dev/null
cp Info.plist "$app/Info.plist"
/usr/libexec/PlistBuddy -c "Merge $tmp/ikona.plist" "$app/Info.plist"
# to, co zwykle dopisuje Xcode
for kv in "DTPlatformName $sdk" "DTSDKName $sdk$(xcrun --sdk "$sdk" --show-sdk-version)" "DTPlatformVersion $(xcrun --sdk "$sdk" --show-sdk-version)" "DTXcode $(xcodebuild -version | awk 'NR==1{split($2,a,".");printf "%02d%d%d",a[1],a[2],a[3]}')"; do
  plutil -insert "${kv%% *}" -string "${kv#* }" "$app/Info.plist"
done
plutil -insert CFBundleSupportedPlatforms -json "[\"$platforma\"]" "$app/Info.plist"
plutil -convert binary1 "$app/Info.plist"
printf 'APPL????' > "$app/PkgInfo"
# podpis tymczasowy; prawdziwy, z kontem właściciela iPada, robi Sideloadly
codesign --force --sign - "$app/Frameworks/MobileVLCKit.framework"
codesign --force --sign - "$app"
if [ "$sdk" = iphoneos ]; then
  mkdir "$tmp/Payload"; ditto "$app" "$tmp/Payload/Komado.app"
  (cd "$tmp" && zip -qry9 Komado.ipa Payload); mv "$tmp/Komado.ipa" "$1/Komado.ipa"
fi
rm -rf "$tmp"

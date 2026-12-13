#!/usr/bin/env bash
set -euo pipefail

# Decode and inspect the MIUI Camera APK with apktool.
# Usage:
#   ./tools/inspect_camera_apk.sh [path/to/SuryaMiuiCamera.apk] [output_dir]
#
# Defaults:
#   apk: system/priv-app/SuryaMiuiCamera/SuryaMiuiCamera.apk (repo root)
#   out: /tmp/micam-apktool-report

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APK_DEFAULT_PRIV="$ROOT/system/priv-app/SuryaMiuiCamera/SuryaMiuiCamera.apk"
APK_DEFAULT_APP="$ROOT/system/app/SuryaMiuiCamera/SuryaMiuiCamera.apk"
if [ -n "${1:-}" ]; then
  APK="$1"
elif [ -f "$APK_DEFAULT_PRIV" ]; then
  APK="$APK_DEFAULT_PRIV"
else
  APK="$APK_DEFAULT_APP"
fi
OUT="${2:-/tmp/micam-apktool-report}"
DECODE_DIR="${OUT}/decoded"

if ! command -v apktool >/dev/null 2>&1; then
  echo "error: apktool not found in PATH" >&2
  exit 1
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "error: python3 not found in PATH" >&2
  exit 1
fi
if [ ! -f "$APK" ]; then
  echo "error: APK not found: $APK" >&2
  exit 1
fi

mkdir -p "$OUT"
rm -rf "$DECODE_DIR"

echo "== apktool version =="
apktool --version

echo "== decode =="
apktool d -f -o "$DECODE_DIR" "$APK"

cp "$DECODE_DIR/AndroidManifest.xml" "$OUT/AndroidManifest.xml"
cp "$DECODE_DIR/apktool.yml" "$OUT/apktool.yml"

echo "== manifest summary =="
python3 - "$DECODE_DIR/AndroidManifest.xml" <<'PY'
import sys, xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1]).getroot()
def a(el, name):
    return el.get('{http://schemas.android.com/apk/res/android}' + name)
print('package:', root.get('package'))
print('sharedUserId:', a(root, 'sharedUserId'))
for el in root.findall('uses-sdk'):
    print('uses-sdk minSdkVersion:', a(el, 'minSdkVersion'))
    print('uses-sdk targetSdkVersion:', a(el, 'targetSdkVersion'))
app = root.find('application')
if app is not None:
    print('application.name:', a(app, 'name'))
    print('application.label:', a(app, 'label'))
    print('application.icon:', a(app, 'icon'))
    print('application.extractNativeLibs:', a(app, 'extractNativeLibs'))
    print('application.requestLegacyExternalStorage:', a(app, 'requestLegacyExternalStorage'))
print('\n[uses-permission]')
for el in root.findall('uses-permission'):
    print(a(el, 'name'))
print('\n[uses-library]')
if app is not None:
    for el in app.findall('uses-library'):
        print(a(el, 'name'), 'required=' + str(a(el, 'required')))
print('\n[provider authorities]')
if app is not None:
    for el in app.findall('provider'):
        print(a(el, 'name'), 'authorities=' + str(a(el, 'authorities')), 'exported=' + str(a(el, 'exported')))
PY

echo "== MIUI/Xiaomi smali references =="
{
  echo "## Lmiui/"
  grep -RhoE 'Lmiui/[^;]+' "$DECODE_DIR"/smali* 2>/dev/null | sort -u | head -160 || true
  echo
  echo "## Lcom/miui/ Lcom/xiaomi/"
  grep -RhoE 'Lcom/(miui|xiaomi)/[^;]+' "$DECODE_DIR"/smali* 2>/dev/null | sort -u | head -160 || true
  echo
  echo "## System properties"
  grep -RhoE 'ro\.(miui|mi|product|build|vendor)\.[a-zA-Z0-9_.]+' "$DECODE_DIR"/smali* 2>/dev/null | sort -u | head -160 || true
  echo
  echo "## loadLibrary call sites"
  grep -Rln 'Ljava/lang/System;->loadLibrary(Ljava/lang/String;)V' "$DECODE_DIR"/smali* 2>/dev/null | head -80 || true
} | tee "$OUT/smali-miui-refs.txt"

echo "== native libs in apk =="
find "$DECODE_DIR/lib" -maxdepth 2 -type f 2>/dev/null | sort | tee "$OUT/apk-libs.txt" || true

echo
echo "Report written to: $OUT"
echo "  - AndroidManifest.xml"
echo "  - apktool.yml"
echo "  - smali-miui-refs.txt"
echo "  - apk-libs.txt"

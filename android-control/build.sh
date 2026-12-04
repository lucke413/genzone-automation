#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP="$ROOT/android-control"
WORK="$ROOT/build/android-control"
SDK="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
test -n "$SDK"
PLATFORM="$SDK/platforms/android-35/android.jar"
BT="$SDK/build-tools/35.0.0"
if [ ! -x "$BT/aapt2" ]; then BT="$(find "$SDK/build-tools" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)"; fi
test -f "$PLATFORM"
test -x "$BT/aapt2"
rm -rf "$WORK"; mkdir -p "$WORK/res" "$WORK/generated" "$WORK/classes" "$WORK/dex" "$WORK/out"
cp -R "$APP/src/main/res/." "$WORK/res/"
python3 -c 'from PIL import Image' || python3 -m pip install --disable-pip-version-check 'Pillow>=10,<13'
python3 "$APP/build_icons.py" "$ROOT" "$WORK/res"
"$BT/aapt2" compile --dir "$WORK/res" -o "$WORK/compiled.zip"
"$BT/aapt2" link -I "$PLATFORM" --manifest "$APP/src/main/AndroidManifest.xml" --java "$WORK/generated" --min-sdk-version 26 --target-sdk-version 35 -o "$WORK/resources.apk" "$WORK/compiled.zip"
find "$APP/src/main/java" "$WORK/generated" -name '*.java' -print0 | xargs -0 javac -source 8 -target 8 -classpath "$PLATFORM" -d "$WORK/classes"
jar cf "$WORK/classes.jar" -C "$WORK/classes" .
"$BT/d8" --lib "$PLATFORM" --min-api 26 --output "$WORK/dex" "$WORK/classes.jar"
python3 - "$WORK" <<'PY'
from pathlib import Path
from zipfile import ZipFile,ZIP_STORED
import sys,shutil
w=Path(sys.argv[1]);shutil.copy(w/"resources.apk",w/"unsigned.apk")
with ZipFile(w/"unsigned.apk","a",compression=ZIP_STORED) as z:
    for f in sorted((w/"dex").glob("classes*.dex")):z.write(f,f.name)
PY
"$BT/zipalign" -f -p 4 "$WORK/unsigned.apk" "$WORK/aligned.apk"
# First installation test signature. Optional persistent user-controlled signing key
# is supplied ONLY via Actions secrets, never published or stored in the repository.
if [ -n "${GENZONE_ANDROID_SIGNING_B64:-}" ] && [ -n "${GENZONE_ANDROID_SIGNING_PASSWORD:-}" ]; then
  printf '%s' "$GENZONE_ANDROID_SIGNING_B64" | base64 -d > "$WORK/signing.jks"
  export APK_SIGN_PASSWORD="$GENZONE_ANDROID_SIGNING_PASSWORD"
else
  export APK_SIGN_PASSWORD=android
  keytool -genkeypair -noprompt -keystore "$WORK/signing.jks" -storepass android -keypass android -alias genzone -dname "CN=GENZONE Control Test, O=GENZONE Studio" -keyalg RSA -keysize 2048 -validity 3650
fi
"$BT/apksigner" sign --ks "$WORK/signing.jks" --ks-key-alias genzone --ks-pass env:APK_SIGN_PASSWORD --key-pass env:APK_SIGN_PASSWORD --out "$WORK/out/GENZONE-Control-1.0.apk" "$WORK/aligned.apk"
rm -f "$WORK/signing.jks"
"$BT/apksigner" verify --verbose --print-certs "$WORK/out/GENZONE-Control-1.0.apk"
"$BT/zipalign" -c -p 4 "$WORK/out/GENZONE-Control-1.0.apk"
"$BT/aapt2" dump badging "$WORK/out/GENZONE-Control-1.0.apk" | head -30
python3 - "$WORK/out/GENZONE-Control-1.0.apk" <<'PY'
from zipfile import ZipFile
from pathlib import Path
import sys,hashlib
p=Path(sys.argv[1])
with ZipFile(p) as z:
    assert z.testzip() is None
    assert {"classes.dex","AndroidManifest.xml","resources.arsc"}<=set(z.namelist())
    for n in z.namelist():
        assert not n.endswith((".jks",".keystore",".pem"))
p.with_suffix(".apk.sha256").write_text(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name+"\n")
print("GENZONE ANDROID APK VERIFIED:",p.stat().st_size,"bytes")
PY

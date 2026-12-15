#!/usr/bin/env bash
set -euo pipefail
mkdir -p evidence
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
sdkmanager --list_installed > evidence/sdk-packages.txt
java -version > evidence/java-version.txt 2>&1
adb version > evidence/adb-version.txt
emulator -version > evidence/emulator-version.txt 2>&1
echo no | avdmanager create avd --force --name dexora-ci --package 'system-images;android-35;default;x86_64'
emulator -avd dexora-ci -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -wipe-data -gpu swiftshader_indirect > evidence/emulator.log 2>&1 &
emu_pid=$!
cleanup() {
  adb -s emulator-5554 logcat -d > evidence/logcat.txt 2>&1 || true
  adb -s emulator-5554 emu kill || true
  kill "$emu_pid" 2>/dev/null || true
}
trap cleanup EXIT
timeout 180 adb -s emulator-5554 wait-for-device
booted=0
for i in $(seq 1 120); do
  if [ "$(adb -s emulator-5554 shell getprop sys.boot_completed | tr -d '\r')" = "1" ]; then booted=1; break; fi
  sleep 5
done
test "$booted" = 1
adb -s emulator-5554 shell input keyevent 82
adb -s emulator-5554 shell settings put system font_scale 1.0
adb -s emulator-5554 shell settings put global window_animation_scale 0
adb -s emulator-5554 shell settings put global transition_animation_scale 0
adb -s emulator-5554 shell settings put global animator_duration_scale 0
python3 -m dexora.pipeline --sdk "$ANDROID_HOME" --apktool-jar "$RUNNER_TEMP/dexora-tools/apktool.jar" --output out-ci --emulator emulator-5554 2>&1 | tee evidence/pipeline.log

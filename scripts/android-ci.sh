#!/usr/bin/env bash
set -euo pipefail
set -x
mkdir -p evidence
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
sdkmanager --list_installed | tee evidence/sdk-packages.txt
java -version 2>&1 | tee evidence/java-version.txt
adb version 2>&1 | tee evidence/adb-version.txt
emulator -version 2>&1 | tee evidence/emulator-version.txt
avdmanager create avd --force --name dexora-ci --package 'system-images;android-35;default;x86_64' <<< no
emulator -avd dexora-ci -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -wipe-data -gpu swiftshader_indirect > evidence/emulator.log 2>&1 &
emu_pid=$!
cleanup() {
  timeout 30 adb -s emulator-5554 logcat -d > evidence/logcat.txt 2>&1 || true
  tail -80 evidence/emulator.log || true
  timeout 10 adb -s emulator-5554 emu kill || true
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

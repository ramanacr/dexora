#!/usr/bin/env bash
set -euo pipefail
echo "JAVA_HOME=$JAVA_HOME_17_X64" >> "$GITHUB_ENV"
echo "$JAVA_HOME_17_X64/bin" >> "$GITHUB_PATH"
export JAVA_HOME="$JAVA_HOME_17_X64"
export PATH="$JAVA_HOME/bin:$PATH"
sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-/usr/local/lib/android/sdk}}"
mkdir -p "$sdk"
export ANDROID_HOME="$sdk" ANDROID_SDK_ROOT="$sdk"
echo "ANDROID_HOME=$sdk" >> "$GITHUB_ENV"
echo "ANDROID_SDK_ROOT=$sdk" >> "$GITHUB_ENV"
cli="$sdk/cmdline-tools/latest/bin"
if [ ! -x "$cli/sdkmanager" ]; then
  cli="$(find "$sdk/cmdline-tools" -path '*/bin/sdkmanager' -type f 2>/dev/null | sort -V | tail -1 || true)"
  cli="${cli%/sdkmanager}"
fi
if [ -z "$cli" ] || [ ! -x "$cli/sdkmanager" ]; then
  zip="$RUNNER_TEMP/android-commandline.zip"
  curl --fail --location --retry 3 --output "$zip" https://dl.google.com/android/repository/commandlinetools-linux-15859902_latest.zip
  echo "4e4c464f145a7512b57d088ac6c278c03c9eea610886b35a5e0804e74eedf583  $zip" | sha256sum --check
  mkdir -p "$sdk/cmdline-tools"
  unzip -q "$zip" -d "$RUNNER_TEMP/dexora-cli"
  mv "$RUNNER_TEMP/dexora-cli/cmdline-tools" "$sdk/cmdline-tools/dexora-15859902"
  cli="$sdk/cmdline-tools/dexora-15859902/bin"
fi
echo "$cli" >> "$GITHUB_PATH"
packages=("platforms;android-35" "build-tools;35.0.0")
if [ "${1:-static}" = runtime ]; then
  packages+=("platform-tools" "emulator" "system-images;android-35;default;x86_64")
fi
"$cli/sdkmanager" --sdk_root="$sdk" "${packages[@]}"
mkdir -p evidence
"$cli/sdkmanager" --sdk_root="$sdk" --list_installed | tee evidence/sdk-packages.txt
mkdir -p "$RUNNER_TEMP/dexora-tools"
jar="$RUNNER_TEMP/dexora-tools/apktool.jar"
curl --fail --location --retry 3 --output "$jar" https://github.com/iBotPeaches/Apktool/releases/download/v2.12.1/apktool_2.12.1.jar
echo "66cf4524a4a45a7f56567d08b2c9b6ec237bcdd78cee69fd4a59c8a0243aeafa  $jar" | sha256sum --check

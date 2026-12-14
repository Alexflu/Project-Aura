# Android voice-companion preview 0.2.3

An Android 11+ client for local wake listening and on-demand voice calls through
the current Windows Aura conversation. Read the [phone setup and test guide](../docs/android-companion.md)
for requirements, pairing, privacy and remaining reliability tests. The desktop
must remain awake on the same LAN; Ethernet on the PC is supported.

## Build

Use JDK 17, Gradle 8.13, Android SDK platform 35 and build-tools 35.0.0.
The project pins Android Gradle Plugin 8.13.2, Vosk Android 0.3.75, JNA 5.18.1
and WebRTC Android 150.7871.04. Model and WebRTC archives are hash-checked.

```powershell
python tools/build_android.py --java-home C:/Tools/jdk17 --sdk-root C:/Tools/AndroidSdk --gradle C:/Tools/gradle-8.13/bin/gradle.bat --prepare-model
```

This creates a development signing key under ignored artifacts/android-tools
and writes the APK and checksum under artifacts/android. The key, local SDK
settings, model ZIP, caches and build products are excluded from Git. Preserve
your signing key privately for compatible updates to your own builds.
The script builds and runs lint; it does not install on a phone or alter global
Java/Android settings. Published preview APKs are development-signed.

Device-independent Java checks:

```powershell
javac -d artifacts/android-java-tests android/app/src/main/java/org/projectaura/companion/WakeGate.java android/tests/WakeGateTest.java
java -cp artifacts/android-java-tests org.projectaura.companion.WakeGateTest
javac -d artifacts/android-java-tests android/app/src/main/java/org/projectaura/companion/PairingAddress.java android/tests/PairingAddressTest.java
java -cp artifacts/android-java-tests org.projectaura.companion.PairingAddressTest
```

Original application code is MIT-licensed. Third-party texts are preserved in
app/src/main/assets/third-party: Vosk and its English model use Apache 2.0;
JNA's Apache 2.0 option is selected, alongside its bundled native-code notices.
WebRTC wrapper and upstream dependency notices are included. No personal profile,
paired-device credential or account token belongs in an APK or source contribution.

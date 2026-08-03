# Mobile screen recording starters

This directory contains starter files and guidance for recording screens on mobile devices (Android and iOS) using approaches that are practical from a Python-centric workflow.

Summary of what's included:

- tools/android_adb_recorder.py — Host-side Python helper that uses adb + Android's screenrecord to capture an attached Android device's screen and pull the file to the host.
- mobile/kivy_prototype/main.py — A small Kivy app skeleton that demonstrates where native bindings (pyjnius / pyobjus) would be called to integrate platform recording APIs. This is a prototype skeleton — actual native code or plugins are required to perform real recording on-device.

Notes and next steps

- Android (recommended quick path): Use the provided tools/android_adb_recorder.py from your host machine (macOS/Linux/Windows with adb installed) to record an attached Android device. This does not require building an Android app on-device.
- Native mobile apps: For production or in-app recording, implement Android using MediaProjection (Kotlin/Java) and iOS using ReplayKit (Swift/Obj-C). The README below includes links and guidance.
- Cross-platform UI: Consider Flutter or React Native with native plugins to call the device APIs for recording.

See the files in this commit for usage details.

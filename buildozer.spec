[app]
# (str) Title of your application
title = Emmy Recorder

# (str) Package name
package.name = emmyrecorder

# (str) Package domain (needed for android/ios packaging)
package.domain = org.example

# (str) Source code where the main.py is located (relative path)
source.dir = .

# (list) Source file extensions to include
source.include_exts = py,png,jpg,kv,xml

# (str) Application versioning (method 1)
version = 0.1

# (list) Application requirements
requirements = python3,kivy,pyjnius

# (str) Supported orientation (one of landscape, portrait or all)
orientation = portrait

# (list) Permissions
android.permissions = RECORD_AUDIO, FOREGROUND_SERVICE

# (int) Android API to use
android.minapi = 21

# (str) Kivy entry point (default main.py)
# Since our Kivy prototype is in mobile/kivy_prototype/main.py, set the entrypoint accordingly
# You can copy or symlink the file to main.py or change the entrypoint below.
# entrypoint = mobile/kivy_prototype/main.py

[buildozer]
log_level = 2

[app:android]
# Additional Java sources to include (uncomment and set if you add java sources under mobile/android_src)
# android.add_src = mobile/android_src

# (str) Android arch
android.arch = armeabi-v7a,arm64-v8a

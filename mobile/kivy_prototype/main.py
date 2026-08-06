"""
mobile/kivy_prototype/main.py — Kivy prototype with pyjnius glue for Android

This updates the previous skeleton to implement actual pyjnius calls on Android:
- start_recording_native() will attempt to start the native MainActivity (com.example.screenrecorder.MainActivity)
  which requests MediaProjection permission and starts a foreground recording service.
- stop_recording_native() will attempt to stop the ScreenRecordService by creating an Intent
  with the service class and calling stopService.

Notes / build requirements
- When packaging the Kivy app for Android you must include pyjnius in requirements (buildozer):
    requirements = kivy,pyjnius
  and add permissions:
    android.permissions = RECORD_AUDIO, FOREGROUND_SERVICE

- The native Kotlin files I added (mobile/android/...) are a separate sample; to use them inside the
  same APK you must include equivalent Java/Kotlin sources in the final Android build and ensure
  the package name matches (com.example.screenrecorder). A typical path with buildozer is to add
  Java sources via android.add_src or include an AAR/Gradle module. Converting the Kotlin sample
  to Java or packaging it as an Android library may simplify inclusion.

"""

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.clock import Clock
from kivy.core.window import Window
import threading
import time

# Try to detect Android environment and import pyjnius if available
ANDROID = False
try:
    from jnius import autoclass, cast
    # Try to autoclass PythonActivity to confirm environment
    PythonActivity = autoclass('org.kivy.android.PythonActivity')
    ANDROID = True
except Exception:
    # Not running on Android, or pyjnius not available
    ANDROID = False


class RecorderState:
    def __init__(self):
        self.recording = False
        self.start_time = None


REC = RecorderState()


def start_recording_native(filename=None):
    """
    Start native recording on Android by launching the native MainActivity that requests
    MediaProjection permission and starts the ScreenRecordService.

    On Android this will call the class com.example.screenrecorder.MainActivity. Ensure
    that the native classes are packaged with the APK and the package name matches.
    """
    if not ANDROID:
        print("[kivy_prototype] start_recording_native: not running on Android or pyjnius not available")
        return

    try:
        # Acquire current Activity
        activity = PythonActivity.mActivity
        # Get Java class for the native MainActivity we added in mobile/android sample
        MainActivityClass = autoclass('com.example.screenrecorder.MainActivity')
        Intent = autoclass('android.content.Intent')

        intent = Intent(activity, MainActivityClass)
        # If you want to pass extras, use intent.putExtra(key, value)
        activity.startActivity(intent)
        print('[kivy_prototype] Launched native MainActivity to request MediaProjection')
    except Exception as e:
        print('[kivy_prototype] Failed to start native MainActivity:', e)


def stop_recording_native():
    """
    Stop the native ScreenRecordService by calling stopService with an Intent targeted at the
    service class com.example.screenrecorder.ScreenRecordService. The service must be implemented
    to stop recording and cleanly finalize the file when stopped.
    """
    if not ANDROID:
        print("[kivy_prototype] stop_recording_native: not running on Android or pyjnius not available")
        return

    try:
        activity = PythonActivity.mActivity
        ScreenRecordService = autoclass('com.example.screenrecorder.ScreenRecordService')
        Intent = autoclass('android.content.Intent')
        svc_intent = Intent(activity, ScreenRecordService)
        stopped = activity.stopService(svc_intent)
        print('[kivy_prototype] stopService returned:', stopped)
    except Exception as e:
        print('[kivy_prototype] Failed to stop native ScreenRecordService:', e)


class MainLayout(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation='vertical', padding=12, spacing=12, **kwargs)
        self.label = Label(text='Kivy Screen Recorder Prototype', size_hint=(1, 0.2))
        self.add_widget(self.label)

        btn_layout = BoxLayout(size_hint=(1, 0.2), spacing=8)
        self.start_btn = Button(text='Start Recording', background_color=(0, 0.6, 0, 1))
        self.stop_btn = Button(text='Stop Recording', background_color=(0.6, 0, 0, 1), disabled=True)
        btn_layout.add_widget(self.start_btn)
        btn_layout.add_widget(self.stop_btn)
        self.add_widget(btn_layout)

        self.status = Label(text='Idle', size_hint=(1, 0.2))
        self.add_widget(self.status)

        self.start_btn.bind(on_release=self.on_start)
        self.stop_btn.bind(on_release=self.on_stop)

        # periodic UI update
        Clock.schedule_interval(self.update_ui, 0.5)

    def on_start(self, *args):
        if REC.recording:
            return
        REC.recording = True
        REC.start_time = time.time()
        self.start_btn.disabled = True
        self.stop_btn.disabled = False
        self.status.text = 'Starting recording...'

        # Start native recorder in a background thread to avoid blocking the UI
        t = threading.Thread(target=self._start_native_thread, daemon=True)
        t.start()

    def _start_native_thread(self):
        ts = time.strftime('%Y%m%d_%H%M%S')
        filename = f'screen_{ts}.mp4'
        try:
            start_recording_native(filename=filename)
            # In real integration, you may wait for a callback or poll for status
            # Here we simulate a short startup time
            time.sleep(0.5)
            print('Recording started (native flow initiated)')
        except Exception as e:
            print('Failed to start native recording:', e)
            REC.recording = False
            REC.start_time = None

    def on_stop(self, *args):
        if not REC.recording:
            return
        self.stop_btn.disabled = True
        self.status.text = 'Stopping recording...'
        t = threading.Thread(target=self._stop_native_thread, daemon=True)
        t.start()

    def _stop_native_thread(self):
        try:
            stop_recording_native()
            # Simulate finalization time
            time.sleep(0.5)
            print('Recording stopped (native flow initiated)')
        except Exception as e:
            print('Failed to stop native recording:', e)
        finally:
            REC.recording = False
            REC.start_time = None
            # Re-enable buttons on main thread
            def _enable():
                self.start_btn.disabled = False
                self.stop_btn.disabled = True
                self.status.text = 'Idle'
            Clock.schedule_once(lambda dt: _enable())

    def update_ui(self, dt):
        if REC.recording and REC.start_time:
            elapsed = int(time.time() - REC.start_time)
            self.status.text = f'Recording — {elapsed}s'
        # else: status updated elsewhere


class KivyRecorderApp(App):
    def build(self):
        Window.clearcolor = (1, 1, 1, 1)
        return MainLayout()


if __name__ == '__main__':
    KivyRecorderApp().run()

#!/usr/bin/env python3
"""
tools/android_adb_recorder.py

Host-side helper to record the screen of a connected Android device using adb + the device's built-in screenrecord tool.

Requirements:
- adb on your PATH (Android platform-tools)
- A connected Android device with Developer Options and USB debugging enabled

Features:
- Choose target device by serial (optional when only one device connected)
- Optional duration (seconds). If provided, the script attempts to stop the device recorder after the duration.
- Pulls the recorded file from the device to the host and names it with a timestamp
- Optionally keeps or removes the remote file on the device

Example usage:
  python tools/android_adb_recorder.py --duration 30 --output recordings/
  python tools/android_adb_recorder.py --device emulator-5554 --duration 60

Notes:
- The script attempts to use the device's "screenrecord --time-limit" if available. If not, it will start screenrecord and stop it by finding its PID and sending SIGINT (kill -2).
- Some devices and Android versions behave differently; check device logs if recording doesn't stop as expected.

"""

import argparse
import datetime
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time


def check_adb():
    adb = shutil.which("adb")
    if not adb:
        print("Error: adb not found on PATH. Install Android platform-tools and ensure adb is available.")
        sys.exit(2)
    return adb


def list_devices(adb):
    try:
        p = subprocess.run([adb, "devices"], capture_output=True, text=True, check=True)
    except subprocess.CalledProcessError as e:
        print("Error running adb devices:", e)
        return []

    devices = []
    for line in p.stdout.splitlines()[1:]:
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            devices.append(parts[0])
    return devices


def remote_record_cmd(adb, device, remote_path, use_time_limit=None):
    base = [adb]
    if device:
        base += ["-s", device]
    cmd = base + ["shell", "screenrecord"]
    # If use_time_limit is a positive int, try to append it with --time-limit
    if use_time_limit:
        cmd += ["--time-limit", str(use_time_limit)]
    cmd += [remote_path]
    return cmd


def start_device_record(adb, device, remote_path, duration=None):
    # Try to use --time-limit first if duration provided
    if duration:
        cmd = remote_record_cmd(adb, device, remote_path, use_time_limit=duration)
        try:
            print("Starting recording with --time-limit on device (if supported)...")
            p = subprocess.Popen(cmd)
            return p, True  # used_time_limit
        except FileNotFoundError:
            print("adb not found")
            raise
        except Exception:
            # Fall through to attempt no-time-limit approach
            print("Device may not support --time-limit; falling back to manual control.")

    # Start without time limit; we'll stop it later by killing the process on device
    cmd = remote_record_cmd(adb, device, remote_path, use_time_limit=None)
    print("Starting screenrecord on device (no time limit)...")
    p = subprocess.Popen(cmd)
    return p, False


def stop_device_record(adb, device):
    # Try to find pid of screenrecord and send SIGINT (2)
    base = [adb]
    if device:
        base += ["-s", device]
    try:
        # pidof may not exist; capture errors silently
        pid_proc = subprocess.run(base + ["shell", "pidof screenrecord"], capture_output=True, text=True)
        pid = pid_proc.stdout.strip()
        if pid:
            print(f"Stopping screenrecord on device (pid={pid})...")
            subprocess.run(base + ["shell", "kill -2 {}".format(pid)])
            return True
        else:
            # Fallback: try pkill
            print("pidof didn't return a pid; trying pkill screenrecord")
            subprocess.run(base + ["shell", "pkill screenrecord"], capture_output=True)
            return True
    except Exception as e:
        print("Error trying to stop recording on device:", e)
        return False


def pull_remote_file(adb, device, remote_path, local_path):
    base = [adb]
    if device:
        base += ["-s", device]
    print(f"Pulling {remote_path} -> {local_path}")
    try:
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        p = subprocess.run(base + ["pull", remote_path, local_path], capture_output=True, text=True)
        if p.returncode != 0:
            print("adb pull failed:", p.stderr)
            return False
        return True
    except Exception as e:
        print("Error pulling file:", e)
        return False


def remove_remote_file(adb, device, remote_path):
    base = [adb]
    if device:
        base += ["-s", device]
    try:
        subprocess.run(base + ["shell", "rm -f {}".format(remote_path)])
    except Exception as e:
        print("Warning: failed to remove remote file:", e)


def timestamp_str():
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")


def main():
    parser = argparse.ArgumentParser(description="Record Android device screen via adb + screenrecord")
    parser.add_argument("--device", help="adb device serial (optional)")
    parser.add_argument("--duration", type=int, help="Duration in seconds to record (optional)")
    parser.add_argument("--output", default="recordings", help="Local output directory")
    parser.add_argument("--remote-dir", default="/sdcard/Movies", help="Remote directory on device to store the temporary recording")
    parser.add_argument("--keep-remote", action="store_true", help="Keep the recording file on device after pulling it")
    parser.add_argument("--filename", help="Local filename (overrides timestamp naming). Should include .mp4")
    args = parser.parse_args()

    adb = check_adb()

    devices = list_devices(adb)
    if not devices:
        print("No connected devices found. Connect a device and enable USB debugging.")
        sys.exit(3)

    device = args.device
    if not device:
        if len(devices) == 1:
            device = devices[0]
            print(f"Using connected device: {device}")
        else:
            print("Multiple devices connected. Pick one with --device. Connected devices:")
            for d in devices:
                print("  ", d)
            sys.exit(4)

    # create remote path and local path
    remote_dir = args.remote_dir.rstrip('/')
    remote_basename = args.filename if args.filename else f"screen_{timestamp_str()}.mp4"
    remote_path = f"{remote_dir}/{remote_basename}"

    local_dir = args.output
    os.makedirs(local_dir, exist_ok=True)
    local_path = os.path.join(local_dir, os.path.basename(remote_basename))

    # Ensure remote dir exists
    base = [adb]
    if device:
        base += ["-s", device]
    try:
        subprocess.run(base + ["shell", "mkdir -p {}".format(remote_dir)], check=True)
    except Exception as e:
        print("Warning: could not create remote directory:", e)

    proc, used_time_limit = start_device_record(adb, device, remote_path, duration=args.duration)

    try:
        if args.duration and used_time_limit:
            # If we started screenrecord with --time-limit, just wait for it to finish
            proc.wait()
        elif args.duration and not used_time_limit:
            # Start a timer to stop recording after duration
            def timer_stop():
                time.sleep(args.duration)
                stopped = stop_device_record(adb, device)
                if not stopped:
                    print("Tried to stop the device recorder but failed; you may need to stop it manually on the device.")

            t = threading.Thread(target=timer_stop, daemon=True)
            t.start()
            proc.wait()
        else:
            # No duration: wait until user interrupts (Ctrl-C)
            print("Recording... Press Ctrl-C to stop and pull the file to host.")
            proc.wait()
    except KeyboardInterrupt:
        print("Interrupted by user; stopping recording...")
        stop_device_record(adb, device)
        # give it a moment
        time.sleep(1)
    except Exception as e:
        print("Error during recording:", e)
        stop_device_record(adb, device)

    # Pull file
    success = pull_remote_file(adb, device, remote_path, local_path)
    if success:
        print(f"Saved recording to: {local_path}")
        if not args.keep_remote:
            remove_remote_file(adb, device, remote_path)
    else:
        print("Failed to pull recording from device. Check device storage and adb logs.")


if __name__ == '__main__':
    main()

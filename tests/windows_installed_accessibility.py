"""Opt-in Windows acceptance test for the installed executable and portable NVDA."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import time

import win32con
import win32gui
import win32process
from pywinauto import Application
from pywinauto.keyboard import send_keys


def window_for(pid, title, timeout=45):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        found = []
        def inspect(hwnd, _):
            if win32process.GetWindowThreadProcessId(hwnd)[1] == pid:
                if win32gui.GetWindowText(hwnd) == title:
                    found.append(hwnd)
        win32gui.EnumWindows(inspect, None)
        if found:
            return found[0]
        time.sleep(.2)
    raise AssertionError(f'Did not find fixture window {title}')


def run(executable, nvda):
    # Do not replace a user's running screen reader.
    if subprocess.run([nvda, '--check-running'], timeout=15).returncode == 0:
        raise RuntimeError('NVDA is already running in this session')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        env = dict(os.environ, LOCALAPPDATA=tmp, JARVIS_DATA_DIR=str(root/'data'),
                   JARVIS_WORKSPACE=str(root/'workspace'), JARVIS_PROVIDER='local')
        profile = root/'reader'
        profile.mkdir()
        (profile/'nvda.ini').write_text(
            '[general]\nlanguage=en\nshowWelcomeDialogAtStartup=False\naskToExit=False\n'
            'playStartAndExitSounds=False\n[speechViewer]\nshowSpeechViewerAtStartup=True\n'
            '[speech]\nsynth=silence\n[mouse]\nenableMouseTracking=False\n'
            '[update]\nautoCheck=False\naskedAllowUsageStats=True\nallowUsageStats=False\n',
            encoding='utf-8')
        app = subprocess.Popen([executable], cwd=tmp, env=env)
        try:
            hwnd = window_for(app.pid, 'JARVIS')
            native = Application(backend='win32').connect(handle=hwnd).window(handle=hwnd)
            reader = subprocess.Popen([nvda, '--no-logging', '--disable-addons',
                                       '--no-sr-flag', '--config-path', str(profile)])
            try:
                viewer = window_for(reader.pid, 'NVDA Speech Viewer')
                frame = Application(backend='win32').connect(handle=viewer).window(handle=viewer)
                transcript = frame.child_window(class_name_re='(?i)(edit|richedit.*)', found_index=0)
                native.set_focus()
                def keys(sequence):
                    if win32gui.GetForegroundWindow() != hwnd:
                        raise RuntimeError('Test window lost focus')
                    send_keys(sequence, pause=.08)
                def announced(phrase, action):
                    start = len(transcript.window_text())
                    action()
                    for _ in range(65):
                        if phrase.casefold() in transcript.window_text()[start:].casefold():
                            return
                        time.sleep(.2)
                    raise AssertionError('Missing screen-reader announcement: '+phrase)
                announced('Find a page', lambda: keys('^k'))
                keys('Configuration')
                announced('Configuration', lambda: keys('{ENTER}'))
                announced('Voice input language', lambda: keys('{TAB}'))
                print('NVDA announced the page search, destination and language selector.')
            finally:
                if reader.poll() is None:
                    subprocess.run([nvda, '--quit'], timeout=15)
                    reader.wait(timeout=20)
            win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
            assert app.wait(timeout=30) == 0
        finally:
            if app.poll() is None:
                app.terminate()
                app.wait(timeout=10)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('nvda', type=Path)
    args = parser.parse_args()
    run(args.executable.resolve(strict=True), args.nvda.resolve(strict=True))

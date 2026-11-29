"""Find the local browser used by PNG exports and browser integration tests."""
import os
from pathlib import Path
import platform
import shutil
import sys


def browser_blocked():
    # Chromium's macOS startup registers with AppKit, even in headless mode.
    # The restricted worker denies that operation and macOS shows a crash alert.
    return sys.platform == 'darwin' and os.environ.get('CODEX_SANDBOX') == 'seatbelt'


def browser_unavailable():
    if browser_blocked():
        return 'Run browser exports and tests outside the restricted macOS worker.'
    return 'Install Chrome, Chromium, or Chrome Headless Shell for browser exports and tests.'


def browser_executable():
    if browser_blocked():
        return None
    for name in ('chrome-headless-shell', 'headless_shell'):
        executable = shutil.which(name)
        if executable:
            return executable
    if sys.platform == 'darwin':
        cache = Path.home() / 'Library/Caches/ms-playwright'
        arch = 'arm64' if platform.machine() == 'arm64' else 'x64'
        shells = cache.glob(f'chromium_headless_shell-*/chrome-headless-shell-mac-{arch}/chrome-headless-shell')
        for path in sorted(shells, key=lambda item: (len(item.parts[-3]), item.parts[-3]), reverse=True):
            if shutil.which(str(path)):
                return str(path)
    return next((executable for name in ('chromium', 'google-chrome', 'chromium-browser',
                 '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
                 if (executable := shutil.which(name))), None)

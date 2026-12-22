import os
import subprocess
import winreg
from pathlib import Path

import pywintypes
import win32api
import win32file
from win32com.shell import shell, shellcon


def search_bases():
    yield Path.home() / 'Documents'
    try:
        yield Path(shell.SHGetFolderPath(0, shellcon.CSIDL_PERSONAL, None, 0))
    except (pywintypes.error, pywintypes.com_error):
        pass
    for name in ('OneDrive', 'OneDriveConsumer', 'OneDriveCommercial'):
        if os.getenv(name):
            yield Path(os.environ[name]) / 'Documents'
    for drive in win32api.GetLogicalDriveStrings().split('\0'):
        if drive and win32file.GetDriveType(drive) == win32file.DRIVE_FIXED:
            yield Path(drive)
    for product in ('WeChat', 'Weixin'):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf'Software\Tencent\{product}') as key:
                value, _ = winreg.QueryValueEx(key, 'FileSavePath')
            if isinstance(value, str):
                yield Path(os.path.expandvars(value))
        except OSError:
            pass
    if os.getenv('APPDATA'):
        config = Path(os.environ['APPDATA']) / 'Tencent' / 'xwechat' / 'config'
        for settings in config.glob('*.ini'):
            try:
                if settings.stat().st_size <= 4096:
                    yield Path(settings.read_text(encoding='utf-8-sig').strip().strip('"'))
            except (OSError, UnicodeError):
                continue


def discover_folders(bases=None):
    roots = set()
    for base in search_bases() if bases is None else bases:
        if not base.is_absolute() or base.drive.startswith('\\'):
            continue
        for name, subdir in (('xwechat_files', 'msg'), ('WeChat Files', 'FileStorage')):
            root = base if base.name.casefold() == name.casefold() else base / name
            roots.add((root, subdir))
    found = set()
    for root, subdir in roots:
        for folder in root.glob('*/' + subdir):
            if folder.is_dir():
                found.add(folder)
    return sorted(found)


def result_path(item):
    if item.path:
        return item.path.absolute()
    if item.kind == '聊天' and Path(item.source).is_absolute():
        return Path(item.source)
    return None


def reveal_file(path):
    if not path.is_file():
        if not path.parent.is_dir():
            raise FileNotFoundError(f'原目录已移动或无法访问。\n{path.parent}')
        os.startfile(path.parent)
        return
    explorer = Path(win32api.GetWindowsDirectory()) / 'explorer.exe'
    subprocess.Popen([explorer, '/select,', path])

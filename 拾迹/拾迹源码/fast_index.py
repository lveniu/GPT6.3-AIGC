import hashlib
import json
import os
import sqlite3
import stat
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import win32crypt
import win32event
import win32file


@dataclass(slots=True)
class Entry:
    path: Path
    stamp: datetime
    modified: int
    size: int
    key: bytes
    kind: str | None
    ext: str
    checked: bool
    content: object = None


class Catalog:
    def __init__(self, location=None):
        self.location = location or Path(os.environ['LOCALAPPDATA']) / 'ShijiSearch' / 'index-v1.sqlite'
        self.watch = None
        self.root = None
        self.entries = []
        self.cache = {}
        self.pending = {}
        self.saved_at = time.monotonic()
        self.complete = False
        self.count = 0
        self.dat_count = 0
        self.ignored = 0
        self.persist = False
        self.previous = {}
        self.reset_stats()

    def reset_stats(self):
        self.reused = self.recognized = self.probed = self.saved_frames = 0

    @staticmethod
    def directory_key(root):
        return hashlib.sha256(os.fsencode(str(root.absolute()))).digest()

    def saved_choice(self, root):
        if not self.location.exists():
            return False
        with closing(sqlite3.connect(self.location, timeout=1)) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='preferences'").fetchone():
                return False
            return db.execute('SELECT 1 FROM preferences WHERE root=?', (self.directory_key(root),)).fetchone() is not None

    def set_choice(self, root, enabled):
        self.location.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.location, timeout=1)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS preferences(root BLOB PRIMARY KEY) WITHOUT ROWID')
            statement = 'INSERT OR IGNORE INTO preferences VALUES(?)' if enabled else 'DELETE FROM preferences WHERE root=?'
            db.execute(statement, (self.directory_key(root),))

    def reset(self):
        if self.watch is not None:
            win32file.FindCloseChangeNotification(self.watch)
            self.watch = None
        self.complete = False
        self.entries.clear()
        self.cache.clear()
        self.pending.clear()
        self.previous.clear()

    def erase(self):
        self.reset()
        if self.location.exists():
            self.location.unlink()

    def prepare(self, root, persist, issues):
        root = root.absolute()
        self.reset_stats()
        if self.root == root and self.persist == persist and self.complete and self.watch is not None:
            if win32event.WaitForSingleObject(self.watch, 0) == win32event.WAIT_TIMEOUT:
                return True
        retained = {}
        if self.root == root:
            retained.update(self.previous)
            retained.update((entry.key,entry.content) for entry in self.entries if entry.content is not None)
        self.reset()
        self.previous = retained
        self.root, self.persist = root, persist
        self.count = self.ignored = self.dat_count = 0
        self.bucket = self.directory_key(root)
        try:
            self.watch = win32file.FindFirstChangeNotification(str(root), True, 0x5f)
        except Exception:
            self.watch = None
        if self.location.exists():
            try:
                with closing(sqlite3.connect(self.location, timeout=1)) as db:
                    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='files'").fetchone():
                        return False
                    query = 'SELECT id, ext, body FROM files WHERE root=?' if persist else 'SELECT id, ext, NULL FROM files WHERE root=? AND ext IS NOT NULL'
                    self.cache = {key:(ext, body) for key, ext, body in db.execute(query, (self.bucket,))}
            except sqlite3.Error as error:
                issues.append(f'本地索引读取失败，本次重新检查 · {error}')
        return False

    def flush(self, issues, force=False, batch=None):
        records = self.pending if batch is None else batch
        if not records or (not force and len(records)<1024 and time.monotonic()-self.saved_at < 3):
            return
        try:
            self.location.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(self.location, timeout=1)) as db, db:
                db.execute('CREATE TABLE IF NOT EXISTS files(root BLOB, id BLOB, ext TEXT, body BLOB, PRIMARY KEY(root,id)) WITHOUT ROWID')
                db.executemany('INSERT INTO files VALUES(?,?,?,?) ON CONFLICT(root,id) DO UPDATE SET ext=excluded.ext, body=coalesce(excluded.body, files.body)',
                               ((self.bucket,key,ext,body) for key,(ext,body) in records.items()))
        except (OSError,sqlite3.Error) as error:
            issues.append(f'本地索引保存失败 · {error}')
        records.clear()
        self.saved_at = time.monotonic()

    def scan(self, types, stop, issues, notify):
        stack = [self.root]
        previous = time.monotonic()
        initial_errors = len(issues)
        while stack and not stop.is_set():
            parent = stack.pop()
            children = []
            try:
                with os.scandir(parent) as listing:
                    for child in listing:
                        if stop.is_set():
                            return
                        try:
                            info = child.stat(follow_symlinks=False)
                            if info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                                continue
                            if child.is_dir(follow_symlinks=False):
                                if not child.name.startswith('拾迹导出_'):
                                    children.append(Path(child.path))
                                continue
                            self.count += 1
                            if time.monotonic()-previous > .18:
                                notify('status', f'更新目录索引  ·  已检查 {self.count:,} 个文件')
                                previous = time.monotonic()
                            ext = os.path.splitext(child.name)[1].lower()
                            if ext not in types and ext not in ('', '.dat'):
                                continue
                            encoded = os.fsencode(child.path) + f'|{info.st_mtime_ns}|{info.st_birthtime_ns}|{info.st_size}'.encode()
                            key = hashlib.blake2b(encoded, digest_size=16).digest()
                            checked = ext in types
                            if ext == '.dat':
                                self.dat_count += 1
                            if not checked and key in self.cache:
                                cached_ext = self.cache[key][0]
                                if cached_ext == '-':
                                    self.ignored += int(ext == '.dat')
                                    continue
                                if cached_ext in types:
                                    checked, ext = True, cached_ext
                            entry = Entry(Path(child.path), datetime.fromtimestamp(info.st_mtime), info.st_mtime_ns,
                                          info.st_size, key, types.get(ext), ext, checked)
                            entry.content = self.previous.pop(key, None)
                            if entry.content is not None and self.persist and not self.cache.get(key, (None,None))[1]:
                                self.remember(entry, entry.content, issues)
                            self.entries.append(entry)
                            yield entry
                        except (OSError, ValueError, OverflowError) as error:
                            issues.append(f'{child.path} · {error}')
            except OSError as error:
                issues.append(f'{parent} · {error}')
            stack.extend(sorted(children, key=lambda path: path.name.lower() in ('file','video')))
        self.complete = not stop.is_set() and len(issues)==initial_errors
        if self.complete:
            self.previous.clear()

    def probe(self, waiting, detect, stop, issues, notify):
        def probe_one(entry):
            if stop.is_set():
                return None
            try:
                return detect(entry.path, entry.modified, entry.size)
            except OSError as error:
                return error

        found, batch = [], {}
        with ThreadPoolExecutor(max_workers=6, thread_name_prefix='file-probe') as pool:
            for number, (entry, outcome) in enumerate(zip(waiting, pool.map(probe_one, waiting, buffersize=24)), 1):
                if outcome is None or stop.is_set():
                    break
                if isinstance(outcome, OSError):
                    issues.append(f'{entry.path} · {outcome}')
                    continue
                entry.kind, entry.ext = outcome
                self.probed += 1
                entry.checked = True
                if entry.kind:
                    found.append(entry)
                else:
                    self.ignored += int(entry.ext == '.dat')
                batch[entry.key] = (entry.ext if entry.kind else '-', None)
                if number % 256 == 0:
                    notify('status', f'后台检查媒体格式  ·  {number:,} / {len(waiting):,}  ·  回车可换词')
                    self.flush(issues, batch=batch)
        self.flush(issues, True, batch)
        return found

    def cached(self, entry):
        if entry.content is None and self.persist:
            body = self.cache.get(entry.key, (None, None))[1]
            if body:
                try:
                    entry.content = json.loads(zlib.decompress(win32crypt.CryptUnprotectData(body, None, None, None, 1)[1]))
                except Exception:
                    self.cache.pop(entry.key, None)
        return entry.content

    def remember(self, entry, content, issues):
        if entry.kind == '文档' and len(content)>1_000_000:
            return
        entry.content = content
        if not self.persist:
            return
        try:
            packed = zlib.compress(json.dumps(content, ensure_ascii=False).encode(), 1)
            encrypted = win32crypt.CryptProtectData(packed, None, None, None, None, 1)
            hint = entry.ext if entry.path.suffix.lower() in ('', '.dat') else None
            self.pending[entry.key] = (hint, encrypted)
            self.flush(issues)
        except Exception as error:
            issues.append(f'内容索引加密失败 · {error}')

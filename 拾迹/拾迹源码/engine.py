import bisect
import csv
import io
import json
import os
import re
import shutil
import threading
import time
import unicodedata
import zipfile
from collections import defaultdict
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree

from blake3 import blake3
from rapidfuzz import fuzz
from fast_index import Catalog


TYPES = {
    '图片': 'png jpg jpeg webp gif tif tiff bmp',
    '视频': 'mp4 mov avi mkv webm m4v wmv flv',
    '文档': 'txt md csv json jsonl log srt vtt pdf docx xlsx pptx doc xls ppt rtf odt ods odp zip rar 7z',
}
EXT = {'.' + suffix: kind for kind, names in TYPES.items() for suffix in names.split()}
STAMP = re.compile(r'(?:19|20)\d\d[-/.年]\d{1,2}[-/.月]\d{1,2}日?[ T]+\d{1,2}:\d\d(?::\d\d)?')
LIMIT = 32 * 1024 ** 2


def norm(value):
    return re.sub(r'[\W_]+', '', unicodedata.normalize('NFKC', value).casefold())


def terms(query):
    keys = [norm(part) for part in query.split() if norm(part)]
    if not keys:
        raise ValueError('请输入有文字或数字的关键词')
    return keys


def match(keys, text, threshold):
    clean = norm(text)
    score, position = 100, None
    for key in keys:
        index = clean.find(key)
        if index < 0:
            if len(key) < 3 or threshold == 100:
                return None
            hit = fuzz.partial_ratio_alignment(key, clean, score_cutoff=threshold)
            if not hit or hit.dest_end - hit.dest_start < len(key) * .7:
                return None
            score, index = min(score, round(hit.score)), hit.dest_start
        if position is None:
            position = index
    if len(text) < 230:
        return score, text
    offset = 0
    for token in re.finditer(r'[^\W_]+', text):
        length = len(norm(token.group()))
        if offset + length > position:
            center = token.start() + position - offset
            return score, text[max(0, center - 60):center + 155]
        offset += length
    return score, text[:220]


def when(raw):
    value = str(raw).strip()
    try:
        if re.fullmatch(r'\d{10}(?:\.\d+)?|\d{13}', value):
            return datetime.fromtimestamp(float(value) / (1000 if len(value) == 13 else 1))
        if not STAMP.search(value):
            return None
        value = re.sub(r'[/年月.]', '-', value.replace('日', ''), count=2)
        try:
            result = datetime.fromisoformat(value)
            return result.astimezone().replace(tzinfo=None) if result.tzinfo else result
        except ValueError:
            return datetime.strptime(value.replace('T', ' '), '%Y-%m-%d %H:%M:%S' if value.count(':') == 2 else '%Y-%m-%d %H:%M')
    except (ValueError, OSError, OverflowError):
        return None


def show_time(stamp):
    return stamp.strftime('%Y-%m-%d %H:%M:%S') if stamp else ''


def read_text(path):
    if path.stat().st_size > 128 * 1024 ** 2:
        raise ValueError('文本超过 128 MB，请分批导入')
    data = path.read_bytes()
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        return data.decode('utf-16')
    try:
        return data.decode('utf-8-sig')
    except UnicodeError:
        return data.decode('gb18030')


@dataclass
class Message:
    room: str
    sender: str
    body: str
    stamp: datetime | None = None
    attachment: str = ''

    def line(self):
        return '  '.join(filter(None, (show_time(self.stamp), self.sender, self.body, self.attachment)))


def messages(raw, suffix, default):
    if suffix not in ('.csv', '.json', '.jsonl'):
        pending = None
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            stamp = STAMP.search(line)
            if stamp and stamp.start() < 48:
                if pending:
                    yield pending
                name = line[:stamp.start()].strip(' []【】:-：')
                tail = line[stamp.end():].lstrip(' ]】:-：')
                parts = re.split('[:：]', tail, maxsplit=1)
                if not name and len(parts) == 2 and len(parts[0]) < 32:
                    name, tail = parts
                pending = Message(default, name, tail, when(stamp.group()))
            elif pending:
                pending.body += ('\n' if pending.body else '') + line
            else:
                yield Message(default, '', line)
        if pending:
            yield pending
        return
    if suffix == '.csv':
        rows = csv.DictReader(io.StringIO(raw))
    elif suffix == '.jsonl':
        rows = (json.loads(line) for line in raw.splitlines() if line.strip())
    else:
        rows = json.loads(raw)
        if isinstance(rows, dict):
            rows = rows.get('messages', rows.get('data', [rows]))
    for item in rows:
        if isinstance(item, str):
            yield Message(default, '', item)
            continue
        if not isinstance(item, dict):
            raise ValueError('聊天内容需要是消息列表')
        fields = {norm(str(key)): str(value).strip() for key, value in item.items() if value is not None}

        def pick(names, fallback=''):
            return next((fields[key] for key in names.split() if fields.get(key)), fallback)

        body = pick('内容 消息 消息内容 聊天内容 正文 text content message strcontent body msg')
        attachment = pick('附件 附件路径 文件名 文件路径 attachment filename filepath path media src')
        if body or attachment:
            yield Message(pick('会话 群名 群聊 聊天对象 联系人 chat room conversation talker session chatid', default),
                          pick('发送人 发送者 发言人 昵称 sender from nickname sendername displayname'), body,
                          when(pick('时间 发送时间 消息时间 日期 time datetime timestamp createtime formattedtime')), attachment)


def document(path):
    suffix = path.suffix.lower()
    if suffix in '.txt .md .csv .json .jsonl .log .srt .vtt'.split():
        return read_text(path)
    if suffix == '.pdf':
        from pypdf import PdfReader
        return '\n'.join(page.extract_text() or '' for page in PdfReader(str(path)).pages)
    patterns = {'.docx': r'word/(document|header\d+|footer\d+)\.xml', '.pptx': r'ppt/slides/slide\d+\.xml',
                '.xlsx': r'xl/(sharedStrings|worksheets/sheet\d+)\.xml', '.odt': 'content.xml', '.ods': 'content.xml', '.odp': 'content.xml'}
    if suffix not in patterns:
        return None
    with zipfile.ZipFile(path) as archive:
        parts = [part for part in archive.infolist() if re.fullmatch(patterns[suffix], part.filename)]
        if sum(part.file_size for part in parts) > LIMIT * 2:
            raise ValueError('文档正文展开后超过 64 MB')
        return ' '.join(value for part in parts for value in ElementTree.fromstring(archive.read(part)).itertext())


def detect(path, modified, size):
    suffix = path.suffix.lower()
    if suffix not in ('.dat', ''):
        return EXT.get(suffix), suffix
    with path.open('rb') as stream:
        header = stream.read(16)
    for marker, ext in ((b'\xff\xd8\xff', '.jpg'), (b'\x89PNG\r\n', '.png'), (b'GIF8', '.gif')):
        if header.startswith(marker):
            return '图片', ext
    if header[8:12] == b'WEBP':
        return '图片', '.webp'
    if header[4:8] == b'ftyp':
        return '视频', '.mp4'
    return (None, '.dat') if suffix == '.dat' else (None, '')


@lru_cache(maxsize=1)
def recognizer():
    import cv2
    from rapidocr_onnxruntime import RapidOCR, utils
    original = utils.SessionOptions

    def options():
        session = original()
        session.intra_op_num_threads = 2
        session.add_session_config_entry('session.intra_op.allow_spinning', '0')
        return session

    cv2.setNumThreads(1)
    utils.SessionOptions = options
    try:
        return RapidOCR()
    finally:
        utils.SessionOptions = original


model_lock = threading.Lock()


def frames(path, kind, positions):
    from PIL import Image, ImageOps
    if kind == '图片':
        with Image.open(path) as picture:
            picture.thumbnail((1600, 1600))
            yield 0, ImageOps.exif_transpose(picture).convert('RGB')
        return
    import cv2
    video = cv2.VideoCapture(str(path), cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS, 2]) if hasattr(cv2,'CAP_PROP_N_THREADS') else None
    if video is None or not video.isOpened():
        video = cv2.VideoCapture(str(path))
    try:
        total = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
        for fraction in positions:
            index = int(max(0, total - 1) * fraction)
            video.set(cv2.CAP_PROP_POS_FRAMES, index)
            valid, frame = video.read()
            if valid:
                yield index, Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    finally:
        video.release()


@dataclass(slots=True)
class FrameText:
    lock: threading.Lock = field(default_factory=threading.Lock)
    text: str | None = None


class FrameCache:
    def __init__(self):
        self.entries = {}
        self.lock = threading.Lock()
        self.saved = 0

    def read(self, pixels, model, stop):
        key = pixels.shape, blake3(memoryview(pixels).cast('B')).digest()
        with self.lock:
            entry = self.entries.setdefault(key, FrameText())
        with entry.lock:
            if stop.is_set():
                return None
            if entry.text is None:
                rows, _ = model(pixels[:, :, ::-1].copy())
                entry.text = ' '.join(row[1] for row in rows or [])
            else:
                with self.lock:
                    self.saved += 1
            return entry.text


def recognize(path, kind, stop, frame_cache):
    import numpy as np
    with model_lock:
        model = recognizer()
    texts = []
    for index, frame in frames(path, kind, (.05, .27, .5, .73, .95)):
        if stop.is_set():
            return None
        frame.thumbnail((1280, 1280))
        text = frame_cache.read(np.asarray(frame), model, stop)
        if text is None:
            return None
        if not texts or texts[-1][1] != text:
            texts.append((index, text))
    if not texts:
        raise ValueError('没有读到画面')
    return texts


@dataclass
class Result:
    kind: str
    title: str
    time: datetime | None
    why: str
    detail: str
    score: int
    path: Path | None = None
    ext: str = ''
    original: str = ''
    source: str = ''
    frame: int | None = None


def search(config, stop, notify):
    keys = terms(config['query'])
    cutoff = config['threshold']
    results, issues, anchors = [], [], []
    refs = defaultdict(list)
    hidden, name_only, examined = 0, 0, 0

    def inside(stamp):
        if not stamp:
            return not (config['start'] or config['end'])
        return (not config['start'] or stamp.date() >= config['start']) and (not config['end'] or stamp.date() <= config['end'])

    def add(result):
        results.append(result)
        notify('hit', result)

    for source in config['chats']:
        if stop.is_set():
            break
        rooms = defaultdict(list)
        try:
            if isinstance(source, Path):
                text, suffix, name = read_text(source), source.suffix.lower(), source.stem
            else:
                text, suffix, name = source, '.txt', '粘贴的聊天'
            for message in messages(text, suffix, name):
                rooms[message.room].append(message)
            if not rooms:
                raise ValueError('没有识别到消息，请检查列名或格式')
        except Exception as error:
            issues.append(f'{source if isinstance(source, Path) else "粘贴的聊天"} · {error}')
            continue
        for room, records in rooms.items():
            for index, entry in enumerate(records):
                if stop.is_set():
                    break
                if not inside(entry.stamp):
                    continue
                found = match(keys, ' '.join((entry.sender, entry.body, entry.attachment)), cutoff)
                if not found:
                    continue
                context = records[max(0, index-3):index+4]
                detail = '\n\n'.join(('▶  ' if other is entry else '    ') + other.line() for other in context)
                add(Result('聊天', room + (' · ' + entry.sender if entry.sender else ''), entry.stamp, '聊天文字', detail, found[0],
                           original=entry.line(), source=str(source) if isinstance(source, Path) else name))
                evidence = f'{room}  ·  {entry.line()[:240]}'
                if entry.stamp and config['minutes']:
                    anchors.append((entry.stamp, evidence))
                for other in context:
                    if other is not entry and other.stamp and entry.stamp and abs((other.stamp-entry.stamp).total_seconds()) > 600:
                        continue
                    names = [other.attachment] if other.attachment else []
                    names.extend(re.findall(r'[^\s<>:"：/\\|?*【】\[\]，。]+\.[A-Za-z0-9]{2,5}\b', other.body))
                    for filename in names:
                        refs[Path(filename).name.casefold()].append(evidence + '\n附件线索  ' + other.line()[:240])
    anchors.sort()
    times = [point[0] for point in anchors]
    root = config['folder']
    if not root or stop.is_set():
        if 'catalog' in config:
            config['catalog'].reset_stats()
        return results, issues, hidden, name_only, examined
    catalog = config.get('catalog') or Catalog()
    warm = catalog.prepare(root, config.get('persist', False), issues)
    source_paths = {source.absolute() for source in config['chats'] if isinstance(source, Path)}
    waiting, pending = [], []
    check_dat = config.get('dat', False)

    def finish(entry, hit, reason, frame_no=None):
        path, stamp, ext, kind = entry.path, entry.stamp, entry.ext, entry.kind
        if hit:
            add(Result(kind, path.name, stamp, reason, hit[1], hit[0], path, ext, frame=frame_no))
        elif path.name.casefold() in refs:
            add(Result(kind, path.name, stamp, '同名候选', '\n\n'.join(refs[path.name.casefold()][:3]), 0, path, ext))
        elif times:
            pos = bisect.bisect_left(times, stamp)
            nearest, evidence = min(anchors[max(0,pos-1):pos+1], key=lambda item: abs((stamp-item[0]).total_seconds()))
            seconds = abs((stamp-nearest).total_seconds())
            if seconds <= 60 * config['minutes']:
                add(Result(kind, path.name, stamp, '时间候选', f'文件修改时间与消息相差约 {seconds:.0f} 秒，可能来自其他会话。\n\n{evidence}', 0, path, ext))

    def content_hit(entry, content):
        nonlocal name_only
        if entry.kind == '文档':
            if not content or not content.strip():
                name_only += 1
            finish(entry, match(keys, content, cutoff) if content else None, '文档正文')
            return
        hit, frame_no, reason = None, None, ''
        for frame, text in content:
            candidate = match(keys, text, cutoff)
            if candidate and (not hit or candidate[0] > hit[0]):
                hit, frame_no = candidate, frame
                reason = '图片文字' if entry.kind == '图片' else f'视频第 {frame+1} 帧'
        finish(entry, hit, reason, frame_no)

    def quick(entry):
        nonlocal name_only
        hit = match(keys, entry.path.name, cutoff)
        if not hit and ((entry.kind=='文档' and config['docs']) or entry.kind in config['ocr']):
            if entry.kind=='文档' and entry.size > LIMIT:
                name_only += 1
            else:
                content = catalog.cached(entry)
                if content is not None:
                    catalog.reused += 1
                    content_hit(entry, content)
                else:
                    pending.append(entry)
                return
        finish(entry, hit, '文件名')

    entries = catalog.entries if warm else catalog.scan(EXT, stop, issues, notify)
    for entry in entries:
        if stop.is_set():
            break
        if entry.checked and not entry.kind:
            continue
        if not check_dat and entry.path.suffix.lower()=='.dat':
            continue
        if not inside(entry.stamp) or (source_paths and entry.path in source_paths):
            continue
        if not entry.checked:
            waiting.append(entry)
        else:
            quick(entry)
    examined = catalog.count
    notify('status', f'快速匹配完成  ·  复用 {catalog.reused:,} 项  ·  待识别 {len(pending):,} 项  ·  待检查格式 {len(waiting):,} 项')
    pending.sort(key=lambda item: (item.kind!='文档', -item.modified))
    scheduled = completed = 0
    parallelism = min(3, max(1, (os.cpu_count() or 2)//2))
    active = {}
    frame_cache = FrameCache()
    started = time.monotonic()

    def extract(entry):
        if stop.is_set():
            return None
        if entry.kind == '文档':
            return document(entry.path) or ''
        return recognize(entry.path, entry.kind, stop, frame_cache)

    with ThreadPoolExecutor(max_workers=parallelism+1) as worker:
        probes = worker.submit(catalog.probe, waiting, detect, stop, issues, notify) if waiting and not stop.is_set() else None
        try:
            while active or probes is not None or (scheduled < len(pending) and not stop.is_set()):
                if probes is not None and probes.done():
                    for entry in probes.result():
                        if stop.is_set():
                            break
                        quick(entry)
                    probes = None
                while not stop.is_set() and len(active)<parallelism and scheduled<len(pending):
                    entry = pending[scheduled]
                    scheduled += 1
                    active[worker.submit(extract, entry)] = entry
                if not active and probes is None:
                    break
                tasks = list(active)
                if probes is not None:
                    tasks.append(probes)
                done, _ = wait(tasks, return_when=FIRST_COMPLETED)
                for future in done:
                    if future is probes:
                        continue
                    entry = active.pop(future)
                    completed += 1
                    try:
                        content = future.result()
                    except Exception as error:
                        issues.append(f'{entry.path} · {error}')
                        finish(entry, None, '')
                        continue
                    if content is not None:
                        catalog.remember(entry, content, issues)
                        catalog.recognized += 1
                        content_hit(entry, content)
                if active or completed:
                    seconds = time.monotonic()-started
                    notify('status', f'复用 {catalog.reused:,} 项  ·  新处理 {completed:,}/{len(pending):,}  ·  省识字 {frame_cache.saved:,} 帧  ·  格式 {catalog.probed:,}/{len(waiting):,}  ·  {seconds:.0f} 秒  ·  找到 {len(results):,} 项')
        finally:
            catalog.saved_frames = frame_cache.saved
            catalog.flush(issues, True)
    hidden = catalog.ignored if check_dat else catalog.dat_count
    if not stop.is_set() and catalog.complete:
        catalog.entries = [entry for entry in catalog.entries if entry.kind or not entry.checked]
    if 'catalog' not in config:
        catalog.reset()
    return results, issues, hidden, name_only, examined


def export(items, target):
    directory = target / datetime.now().strftime('拾迹导出_%Y%m%d_%H%M%S_%f')
    directory.mkdir()
    errors, chats, count = [], [], 0
    with (directory / '匹配清单.csv').open('x', encoding='utf-8-sig', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(['类别', '名称或会话', '时间', '匹配依据', '文字相似度', '命中内容或线索', '来源', '导出位置'])
        for number, result in enumerate(items, 1):
            if result.path:
                dest = directory / result.kind / f'{number:04d}_{result.path.stem[:105]}{result.ext}'
                try:
                    dest.parent.mkdir(exist_ok=True)
                    shutil.copy2(result.path, dest)
                except OSError as error:
                    errors.append(f'{result.title} · {error}')
                    if dest.exists():
                        dest.unlink()
                    continue
            else:
                dest = directory / '聊天记录.txt'
                chats.append(f'【{result.title}】\n{result.original}')
            values = (result.kind, result.title, show_time(result.time), result.why, str(result.score) if result.score else '',
                      result.original or result.detail, str(result.path or result.source), str(dest.relative_to(directory)))
            writer.writerow(["'" + value if value.lstrip().startswith(('=', '+', '-', '@')) else value for value in values])
            count += 1
    if chats:
        (directory / '聊天记录.txt').write_text('\n\n'.join(chats), encoding='utf-8-sig')
    if errors:
        (directory / '未能复制.txt').write_text('\n'.join(errors), encoding='utf-8-sig')
    return directory, count, errors

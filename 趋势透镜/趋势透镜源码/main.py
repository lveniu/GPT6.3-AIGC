import argparse
import base64
import json
import logging
import os
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

from ingest import MAX_FILE, describe
from reports import export
from store import ASSETS, Store, dump

DEFAULT_HOME = Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'TrendLens'
STATIC = {'/': ('index.html', 'text/html'), '/app.css': ('app.css', 'text/css'),
          '/app.js': ('app.js', 'text/javascript')}


def endpoint(store, route, body):
    if route == '/library':
        return store.library()
    if route == '/query':
        return store.query(body)
    if route == '/save':
        store.query(body['options'])
        store.save(body['name'], body['options'])
        return store.library()
    if route == '/remove':
        store.db.execute('DELETE FROM presets WHERE title=?', [body['name']])
        return store.library()
    if route == '/export':
        return export(store.query(body['options']), body['kind'])
    if route == '/original':
        return store.original(body['dataset'], body['rev'])[1]
    if route in ('/describe', '/preview', '/commit'):
        name = Path(body['filename']).name
        data = base64.b64decode(body['data'], validate=True)
        if route == '/describe':
            return describe(name, data, body.get('sheet', ''), int(body.get('header', 1)))[0]
        return store.import_file(name, data, body['title'], body['mapping'], body.get('dataset', ''),
                                 body.get('expected', 0), route == '/commit')
    raise ValueError('无法识别的请求。')


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def valid(self):
        host = self.headers.get('Host')
        return (host == self.server.host and self.headers.get('Origin', 'http://' + host) == 'http://' + host
                and self.headers.get('Sec-Fetch-Site', 'none') in ('same-origin', 'none'))

    def send(self, data, mime='application/json; charset=utf-8', status=200):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self.valid():
            return self.send_error(403)
        if self.path == '/alive':
            self.server.last = time.monotonic()
            return self.send(b'TrendLens/1', 'text/plain')
        if self.path not in STATIC:
            return self.send_error(404)
        filename, mime = STATIC[self.path]
        self.send((ASSETS / 'static' / filename).read_bytes(), mime+'; charset=utf-8')

    def do_POST(self):
        if not self.valid() or self.headers.get_content_type() != 'application/json':
            return self.send_error(403)
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= MAX_FILE * 2:
                return self.send_error(413)
            self.connection.settimeout(30)
            body = json.loads(self.rfile.read(size))
            with self.server.lock:
                self.server.last = time.monotonic()
                if self.path == '/quit':
                    self.server.exit_requested = True
                    result = {}
                else:
                    result = endpoint(self.server.store, self.path, body)
                if not isinstance(result, bytes):
                    return self.send(dump(result).encode())
                self.send(result, 'application/octet-stream')
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception as error:
            logging.exception('请求失败：%s', self.path)
            self.send(dump({'error': str(error) or '文件读取失败，请检查格式。'}).encode(), status=400)


def batch(store, job, directory):
    if 'file' in job:
        file = directory / job['file']
        if file.stat().st_size > MAX_FILE:
            raise ValueError('文件过大。')
        result = store.import_file(file.name, file.read_bytes(), job.get('title', file.stem), job.get('mapping', {}),
                                   job.get('dataset', ''), job.get('expected', 0), job.get('commit') is True)
        if not job.get('commit'):
            return result
        job = {**job, 'dataset': result['dataset']}
        if 'out' not in job:
            return result
    options = {}
    if 'preset' in job:
        presets = {row['title']: row['options'] for row in store.library()['presets']}
        options = presets[job['preset']]
    if 'dataset' in job:
        options = {**options, 'dataset': job['dataset']}
    analysis = store.query({**options, **job.get('options', {})})
    out = directory / job['out']
    content = export(analysis, out.suffix.lower()[1:])
    with out.open('wb' if job.get('overwrite') is True else 'xb') as output:
        output.write(content)
    return {'out': str(out), 'count': len(analysis['rows']), 'version': analysis['version']['rev']}


def serve(store, args, state):
    with ThreadingHTTPServer(('127.0.0.1', args.port), Handler) as server:
        server.host = '127.0.0.1:' + str(server.server_port)
        server.timeout = 1
        server.lock = threading.Lock()
        server.store = store
        server.exit_requested = False
        server.last = time.monotonic()
        url = 'http://' + server.host
        state.write_text(str(server.server_port), encoding='ascii')
        if sys.stdout:
            print(url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            while not server.exit_requested and (args.no_browser or time.monotonic() - server.last < 180):
                server.handle_request()
        finally:
            with server.lock:
                state.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--home', type=Path, default=DEFAULT_HOME)
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--port', type=int, default=0)
    parser.add_argument('--batch', type=Path)
    args = parser.parse_args()
    args.home.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=args.home / 'error.log', encoding='utf-8', level=logging.ERROR)
    state = args.home / 'session.port'
    if state.exists() and not args.batch and not args.no_browser:
        try:
            url = f'http://127.0.0.1:{int(state.read_text())}'
            with urlopen(url + '/alive', timeout=2) as response:
                if response.read(16) == b'TrendLens/1':
                    webbrowser.open(url)
                    return
        except (ValueError, OSError):
            pass
    store = Store(args.home)
    try:
        if args.batch:
            jobs = json.loads(args.batch.read_text('utf-8-sig'))
            results = [batch(store, item, args.batch.parent) for item in jobs]
            args.batch.with_suffix('.results.json').write_text(dump(results), 'utf-8')
            if sys.stdout:
                print(dump(results))
        else:
            serve(store, args, state)
    finally:
        store.db.close()


if __name__ == '__main__':
    try:
        main()
    except Exception as failure:
        logging.exception('运行失败')
        if sys.stderr is None and '--batch' not in sys.argv and '--no-browser' not in sys.argv:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, str(failure), '趋势透镜 · 启动失败', 16)
        raise SystemExit(1)

"""One local dashboard per launch. No file paths or videos leave the computer."""
import json
import os
import secrets
import re
import shutil
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from engine import Detector
from compat import Copies

ROOT = Path(__file__).resolve().parent


VIDEO_DIR = (ROOT.parent if ROOT.name == 'runtime' else ROOT) / 'videos'


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, data, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; "
                         "frame-ancestors 'none'; style-src 'self' 'unsafe-inline'; "
                         "media-src 'self'; font-src 'self' data:; img-src 'self' data:")
        self.end_headers()
        try:
            self.wfile.write(data)
        except ConnectionError:
            pass  # Window closed while this frame was running.

    def send_video(self, path, head):
        # Let the browser seek within large clips without buffering the whole file.
        try:
            source = path.open('rb')
        except OSError:
            return self.send_error(404)
        with source:
            size = os.fstat(source.fileno()).st_size
            start, end = 0, size - 1
            requested = self.headers.get('Range')
            if requested:
                match = re.fullmatch(r'bytes=([0-9]{0,20})-([0-9]{0,20})', requested)
                if match and any(match.groups()):
                    left, right = match.groups()
                    if left:
                        start = int(left)
                        if right:
                            end = min(int(right), end)
                    else:
                        start = max(0, size - int(right))
                else:
                    start = size
                if start > end:
                    self.send_response(416)
                    self.send_header('Content-Range', f'bytes */{size}')
                    self.end_headers()
                    return
            self.send_response(206 if requested else 200)
            self.send_header('Content-Type', 'video/mp4')
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
            if requested:
                self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
            remaining = end - start + 1
            self.send_header('Content-Length', str(remaining))
            self.end_headers()
            if head:
                return
            source.seek(start)
            try:
                while remaining:
                    block = source.read(min(remaining, 256 * 1024))
                    if not block:
                        break
                    self.wfile.write(block)
                    remaining -= len(block)
            except ConnectionError:
                pass  # Seeking and looping can cancel a pending read.

    def do_HEAD(self):
        self.do_GET(head=True)

    def do_GET(self, head=False):
        if self.headers.get('Host') != self.server.host:
            return self.send_error(404)
        if self.path in self.server.videos:
            return self.send_video(self.server.videos[self.path], head)
        file = self.server.assets.get(self.path)
        if not file or head:
            return self.send_error(404)
        self.respond(*file)

    def do_POST(self):
        if (self.headers.get('Host') != self.server.host
                or self.headers.get('Origin') != 'http://' + self.server.host
                or not self.path.startswith(self.server.prefix)):
            return self.send_error(403)
        route = self.path[len(self.server.prefix):]
        if re.fullmatch(r'convert/[123]\.mp4', route):
            original = self.server.videos.get(self.server.prefix + route[8:])
            if original is None:
                return self.send_error(404)
            status = self.server.copies.request(original)
            if status['state'] == 'ready':
                filename = status['key'] + '.mp4'
                self.server.videos[self.server.prefix+'cache/'+filename] = self.server.copies.root/filename
                status['url'] = 'cache/'+filename
            return self.respond(json.dumps(status).encode(), 'application/json')
        if route == 'closed':
            self.server.last = time.monotonic() - 85
            return self.respond(b'ok', 'text/plain')
        if route == 'ping':
            self.server.last = time.monotonic()
            return self.respond(b'ok', 'text/plain')
        if route != 'detect' or self.headers.get('Content-Length') != str(Detector.frame_bytes):
            return self.send_error(400)
        self.connection.settimeout(5)
        frame = self.rfile.read(Detector.frame_bytes)
        if len(frame) != Detector.frame_bytes:
            return self.send_error(400)
        self.server.last = time.monotonic()
        try:
            people = self.server.detect(frame)
        except Exception:
            return self.send_error(500)
        self.respond(json.dumps(people).encode(), 'application/json')


def browser():
    for vendor, exe in [('Microsoft/Edge', 'msedge'), ('Google/Chrome', 'chrome')]:
        for location in ['ProgramFiles(x86)', 'ProgramFiles', 'LOCALAPPDATA']:
            path = Path(os.environ.get(location, '')) / vendor / 'Application' / (exe + '.exe')
            if path.is_file():
                return str(path)
    if shutil.which('chromium'):
        return shutil.which('chromium')
    raise RuntimeError('Cần Microsoft Edge hoặc Google Chrome để mở giao diện.')


def main():
    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        server.host = '127.0.0.1:' + str(server.server_port)
        server.prefix = '/' + secrets.token_urlsafe(24) + '/'
        server.videos = {server.prefix + f'{i}.mp4': VIDEO_DIR / f'{i}.mp4' for i in (1, 2, 3)}
        server.assets = {}
        for filename, mime in [('index.html','text/html'), ('app.js','text/javascript'), ('app.css','text/css')]:
            route = server.prefix + ('' if filename == 'index.html' else filename)
            server.assets[route] = ((ROOT/'dashboard/dist'/filename).read_bytes(), mime + '; charset=utf-8')
        server.copies = Copies()
        server.detect = Detector()
        url = 'http://' + server.host + server.prefix
        if '--test-server' in sys.argv:
            print(url, flush=True)
        else:
            profile = Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'SAR-Windows' / 'Browser'
            subprocess.Popen([browser(), '--app=' + url, '--user-data-dir=' + str(profile),
                              '--no-first-run', '--no-default-browser-check', '--start-maximized'])
        server.timeout = 1
        server.last = time.monotonic()
        while time.monotonic() - server.last < 90:
            server.handle_request()
        server.copies.stop.set()


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        if sys.platform != 'win32' or sys.stderr is not None:
            raise
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, str(exc), 'SAR', 16)

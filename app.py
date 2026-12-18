"""One local dashboard per launch. No file paths or videos leave the computer."""
import json
import os
import secrets
import shutil
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from engine import Detector

ROOT = Path(__file__).resolve().parent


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
                         "media-src blob:; font-src 'self' data:; img-src 'self' data:")
        self.end_headers()
        try:
            self.wfile.write(data)
        except ConnectionError:
            pass  # Window closed while this frame was running.

    def do_GET(self):
        file = self.server.assets.get(self.path)
        if not file or self.headers.get('Host') != self.server.host:
            return self.send_error(404)
        self.respond(*file)

    def do_POST(self):
        if (self.headers.get('Host') != self.server.host
                or self.headers.get('Origin') != 'http://' + self.server.host
                or not self.path.startswith(self.server.prefix)):
            return self.send_error(403)
        route = self.path[len(self.server.prefix):]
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
        server.assets = {}
        for filename, mime in [('index.html','text/html'), ('app.js','text/javascript'), ('app.css','text/css')]:
            route = server.prefix + ('' if filename == 'index.html' else filename)
            server.assets[route] = ((ROOT/'dashboard/dist'/filename).read_bytes(), mime + '; charset=utf-8')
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


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        if sys.platform != 'win32' or sys.stderr is not None:
            raise
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, str(exc), 'SAR', 16)

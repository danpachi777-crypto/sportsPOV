#!/usr/bin/env python3
"""Capture the local Three.js film with a temporary, headless Chrome profile."""
import argparse
import json
import mimetypes
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
import subprocess
import tempfile
import threading
from time import monotonic
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'Web'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frames', help='Comma-separated zero-based frame numbers (0–833)')
    parser.add_argument('--width', type=int, default=1080)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--samples', type=int, default=4)
    parser.add_argument('--poster', action='store_true')
    parser.add_argument('--dir', type=Path, help='Project-relative or absolute output directory')
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--timeout', type=float, default=150, help='Maximum idle seconds')
    args = parser.parse_args()
    try:
        frames = list(dict.fromkeys(map(int, args.frames.split(',')))) if args.frames else list(range(834))
    except ValueError:
        parser.error('Use --frames 0,31,200,701')
    if args.poster:
        frames = [701]
    if min(frames) < 0 or max(frames) > 833 or args.width < 1 or args.samples < 1:
        parser.error('Expected a frame in 0–833 and positive width and sample count')
    directory = ROOT / (args.dir or ('QA' if args.poster else 'QA/Frames'))
    directory.mkdir(parents=True, exist_ok=True)
    files = {i: directory / ('post.png' if args.poster else f'{i:04d}.jpg') for i in frames}
    if args.resume:
        frames = [i for i in frames if not files[i].is_file() or not files[i].stat().st_size]
    if not frames:
        print('Already complete.')
        return
    route = '/' + secrets.token_urlsafe(24) + '/'
    config = dict(frames=frames, width=args.width, height=round(args.width*16/9),
                  quality='live' if args.live else 'film', samples=args.samples,
                  route=route, poster=args.poster)
    page = (ROOT / 'Scripts/capture.html').read_text().replace('@CONFIG@', json.dumps(config)).encode()
    done = threading.Event()
    start = active = monotonic()
    count = 0
    error = ''

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(WEB), **kw)

        def log_message(self, *a):
            pass

        def do_HEAD(self):
            self.send_error(405)

        def do_GET(self):
            if self.headers.get('Host') != host:
                return self.send_error(403)
            path = unquote(urlsplit(self.path).path)
            if path == '/capture.html':
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(page)))
                self.send_header('Content-Security-Policy', "default-src 'self' blob: data:; script-src 'self' 'unsafe-inline'")
                self.end_headers()
                self.wfile.write(page)
                return
            file = Path(self.translate_path(self.path)).resolve()
            if not file.is_relative_to(WEB) or not file.is_file():
                return self.send_error(404)
            super().do_GET()

        def do_POST(self):
            nonlocal active, count, error
            if (self.headers.get('Host') != host or self.headers.get('Origin') != origin
                    or not self.path.startswith(route) or done.is_set()):
                return self.send_error(403)
            action = self.path[len(route):]
            expected = count < len(frames) and action == f'frame/{frames[count]}'
            if not expected and action not in ('log', 'error', 'done'):
                return self.send_error(400)
            length = int(self.headers.get('Content-Length', '0'))
            if length < 1 or length > (64000000 if expected else 128000):
                return self.send_error(413)
            data = self.rfile.read(length)
            try:
                if len(data) != length:
                    raise ValueError('Incomplete image')
                if expected:
                    if not data.startswith(b'\x89PNG' if args.poster else b'\xff\xd8'):
                        raise ValueError('Invalid image')
                    dest = files[frames[count]]
                    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as tmp:
                        tmp.write(data)
                    Path(tmp.name).replace(dest)
                    count += 1
                    if count == 1 or count % 30 == 0 or count == len(frames):
                        print(f'{count}/{len(frames)}  {dest.name}  {monotonic()-start:.1f}s', flush=True)
                elif action == 'log':
                    print(data.decode(errors='replace'), flush=True)
                elif action == 'error':
                    error = data.decode(errors='replace') or 'JavaScript error'
                elif count != len(frames):
                    error = 'Unexpected end of capture'
                active = monotonic()
                self.send_response(204)
                self.end_headers()
            except Exception as exc:
                error = str(exc)
            if error or action == 'done':
                done.set()

    mimetypes.add_type('text/javascript', '.js')
    print(f"{config['quality']} {args.width}x{config['height']} samples={args.samples} -> {directory}", flush=True)
    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server, tempfile.TemporaryDirectory(prefix='GoalThree-') as profile:
        host = f'127.0.0.1:{server.server_port}'
        origin = 'http://' + host
        threading.Thread(target=server.serve_forever, daemon=True).start()
        log = Path(profile) / 'chrome.log'
        flags = ['--headless', '--enable-gpu', '--use-angle=metal', '--enable-webgl',
                 '--no-first-run', '--no-default-browser-check', '--disable-background-timer-throttling',
                 '--disable-renderer-backgrounding', '--mute-audio', '--disable-background-networking',
                 '--disable-component-update', '--disable-sync', '--disable-extensions',
                 '--disable-dev-shm-usage', '--user-data-dir=' + profile]
        with log.open('wb') as stderr:
            child = subprocess.Popen([CHROME, *flags, origin + '/capture.html'], stderr=stderr)
            try:
                while not done.wait(.2):
                    if child.poll() is not None or monotonic() - active > args.timeout:
                        error = 'Chrome stopped or timed out'
                        break
            finally:
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(8)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        child.wait()
                server.shutdown()
        if error:
            raise SystemExit(error + '\n' + log.read_text(errors='replace')[-1800:])


if __name__ == '__main__':
    main()

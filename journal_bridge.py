"""Loopback-only journal bridge. Python 3.11+, no third-party dependencies."""
import argparse
import ctypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import struct
import threading
import time
import uuid
from urllib.parse import urlsplit, parse_qs

from journal_decoder import JournalDecoder, EVIDENCE_IDS
from journal_memory import ReadError, UnsupportedBuild

ROOT = Path(__file__).resolve().parent
PORT = 8765
BRIDGE_VERSION = '2.02.00'
EXTRA_COMMANDS = {'!aw': 'male-symbol', '!as': 'footprints', '!am': 'mist'}


class State:
    def __init__(self, demo_mode=False):
        self.lock = threading.Lock()
        self.instance = uuid.uuid4().hex
        self.demo_mode = demo_mode
        self.session_key = None
        self.generation = 0
        self.updated = time.monotonic()
        self.last_good = None
        self.control_token = uuid.uuid4().hex
        self.extras = {key: 'default' for key in EXTRA_COMMANDS.values()}
        self.overlay_seen = None
        self.value = self.waiting('Start Phasmophobia and load a contract.')

    def waiting(self, note):
        return {'schema': 1, 'available': False, 'session': None, 'demo': self.demo_mode,
                'evidence': {}, 'difficulty': None, 'note': note}

    def publish(self, sample=None, note=''):
        with self.lock:
            if sample is None:
                # A failed snapshot during a click/scene update is temporary.
                # Keep the previous valid sample briefly instead of flashing
                # the entire overlay back to unmarked several times a second.
                if self.last_good is None or time.monotonic() - self.last_good > 1.5:
                    self.value = self.waiting(note)
            else:
                if sample['session_key'] != self.session_key:
                    self.session_key = sample['session_key']
                    self.generation += 1
                    self.extras = {key: 'default' for key in EXTRA_COMMANDS.values()}
                self.last_good = time.monotonic()
                self.value = {'schema': 1, 'available': True,
                              'session': f'{self.instance}-{self.generation}',
                              'difficulty': sample.get('difficulty'),
                              'evidence': sample['evidence'].copy(), 'demo': self.demo_mode,
                              'note': 'DEMO ONLY: simulated journal selections' if self.demo_mode else 'Journal connected'}
            self.updated = time.monotonic()

    def command(self, command):
        with self.lock:
            if command == '!re':
                self.extras = {key: 'default' for key in EXTRA_COMMANDS.values()}
            elif command in EXTRA_COMMANDS:
                key = EXTRA_COMMANDS[command]
                states = ['default', 'found', 'rejected'] if command == '!as' else ['default', 'found']
                self.extras[key] = states[(states.index(self.extras[key]) + 1) % len(states)]
            else:
                raise ValueError('Use !aw, !as, !am or !re. Evidence follows your journal.')

    def snapshot(self, overlay=False):
        with self.lock:
            now = time.monotonic()
            if overlay:
                self.overlay_seen = now
            result = (self.waiting('Journal reader has stopped updating.')
                      if now - self.updated > 3 else dict(self.value))
            result.update(bridge_version=BRIDGE_VERSION, extra_states=self.extras.copy(),
                          overlay_last_seen_seconds=None if self.overlay_seen is None else round(now - self.overlay_seen, 1))
            return result


def make_handler(state):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def allowed(self):
            # Only our loopback host and the widget origin may read journal
            # selections. Never serve arbitrary disk paths.
            host = self.headers.get('Host', '')
            valid_hosts = {f'127.0.0.1:{self.server.server_port}',
                           f'localhost:{self.server.server_port}'}
            origin = self.headers.get('Origin')
            valid_origins = {'https://streamelements.com',
                             f'http://127.0.0.1:{self.server.server_port}',
                             f'http://localhost:{self.server.server_port}'}
            return host in valid_hosts and (not origin or origin in valid_origins)

        def reply(self, code, body=b'', mime='text/plain; charset=utf-8'):
            self.send_response(code)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Vary', 'Origin')
            if self.allowed() and self.headers.get('Origin'):
                self.send_header('Access-Control-Allow-Origin', self.headers['Origin'])
                self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
                self.send_header('Access-Control-Allow-Private-Network', 'true')
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self):
            self.reply(204 if self.allowed() else 403)

        def do_POST(self):
            local_origins = {f'http://127.0.0.1:{self.server.server_port}', f'http://localhost:{self.server.server_port}'}
            if (not self.allowed() or self.headers.get('Origin') not in local_origins or
                    self.headers.get('X-Phasmo-Control') != state.control_token):
                self.reply(403, b'Use the local controls page.'); return
            if urlsplit(self.path).path != '/command':
                self.reply(404, b'Not found.'); return
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 1024: raise ValueError('Invalid command length.')
                payload = json.loads(self.rfile.read(length))
                command = payload.get('command')
                if not isinstance(command, str): raise ValueError('Command must be text.')
                state.command(command.strip().lower())
            except (ValueError, AttributeError) as ex:
                self.reply(400, json.dumps({'error': str(ex)}).encode(), 'application/json'); return
            self.reply(200, json.dumps(state.snapshot()).encode(), 'application/json')

        def do_GET(self):
            if not self.allowed():
                self.reply(403, b'Origin or host not permitted.')
                return
            url = urlsplit(self.path)
            path = url.path
            if path == '/state':
                self.reply(200, json.dumps(state.snapshot(overlay=parse_qs(url.query).get('client') == ['overlay'])).encode(), 'application/json')
                return
            files = {'/': 'index.html', '/overlay': 'index.html',
                     '/widget.css': 'widget.css', '/widget.js': 'widget.js',
                     '/local_widget.js': 'local_widget.js',
                     '/controls': 'controls.html'}
            name = files.get(path)
            if not name:
                self.reply(404, b'Not found.')
                return
            mime = ('text/css' if name.endswith('.css') else
                    'application/javascript' if name.endswith('.js') else 'text/html')
            body = (ROOT / 'overlay' / name).read_bytes()
            if name == 'controls.html':
                body = body.replace(b'__CONTROL_TOKEN__', state.control_token.encode())
            self.reply(200, body, mime + '; charset=utf-8')
    return Handler


def read_game(state, stop):
    from journal_memory import attach
    profile = json.loads((ROOT / 'build_profile.json').read_text())
    memory = decoder = None
    last_note = None
    try:
        while not stop.is_set():
            try:
                if memory and not memory.alive():
                    memory.close()
                    memory = decoder = None
                if memory is None:
                    memory, base = attach(profile)
                    decoder = JournalDecoder(memory, base, profile)
                sample = decoder.sample()
                state.publish(sample)
                note = 'Connected: journal selections are being mirrored.'
            except UnsupportedBuild as ex:
                state.publish(note=str(ex))
                print(str(ex), flush=True)
                return
            except (ReadError, OSError, ValueError, struct.error) as ex:
                state.publish(note=str(ex))
                note = str(ex)
            if note != last_note:
                print(note, flush=True)
                last_note = note
            stop.wait(.25 if memory else 2)
    except Exception as ex:
        state.publish(note=f'Reader stopped: {type(ex).__name__}: {ex}')
        print(state.snapshot()['note'], flush=True)
    finally:
        if memory:
            memory.close()


def demo(state, stop):
    print('DEMO ONLY: cycling simulated selections, no game attachment.', flush=True)
    while not stop.is_set():
        for value in ('default', 'found', 'rejected'):
            state.publish({'session_key': ('demo',), 'evidence': {
                key: value if key == 'emf-5' else 'default'
                for key in EVIDENCE_IDS.values()}, 'difficulty': 'Professional'})
            if stop.wait(2):
                return


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--demo', action='store_true')
    args = parser.parse_args()
    if not args.demo and (os.name != 'nt' or ctypes.sizeof(ctypes.c_void_p) != 8):
        raise SystemExit('Live reading requires Windows and 64-bit Python 3.11 or newer.')
    state, stop = State(demo_mode=args.demo), threading.Event()
    try:
        server = ThreadingHTTPServer(('127.0.0.1', PORT), make_handler(state))
    except OSError as ex:
        raise SystemExit(f'Cannot start on port {PORT}. Close the other bridge instance. {ex}')
    server.daemon_threads = True
    threading.Thread(target=demo if args.demo else read_game, args=(state, stop), daemon=True).start()
    print(f'PhasJournal v{BRIDGE_VERSION}: http://127.0.0.1:{PORT}/controls', flush=True)
    print('Leave this window open. Ctrl+C stops the bridge.', flush=True)
    try:
        server.serve_forever(poll_interval=.25)
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        server.server_close()


if __name__ == '__main__':
    main()

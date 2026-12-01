#!/usr/bin/env python3
"""Offline Dutch learning MUD; HTTP restricted to the local loopback interface."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote, urlparse
from datetime import datetime, timezone
import json
import os
import re
import shutil
import webbrowser
from threading import Lock

ROOT = Path(__file__).resolve().parent
SAVES = ROOT / 'saves'
BACKUPS = SAVES / 'backups'
LOCK = Lock()
SLOT_RE = re.compile(r'^[a-z0-9_-]{1,35}$')
MAX_BYTES = 8 * 1024 * 1024

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def _slot(self):
        path = urlparse(self.path).path
        if not path.startswith('/api/saves/'):
            return None
        slot = unquote(path[len('/api/saves/'):])
        return slot if SLOT_RE.fullmatch(slot) else None

    def _reply(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode('utf8')
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if urlparse(self.path).path == '/api/characters':
            characters=[]
            if SAVES.is_dir():
                for file in sorted(SAVES.glob('*.json')):
                    if not SLOT_RE.fullmatch(file.stem):
                        continue
                    try:
                        env=json.loads(file.read_text(encoding='utf8'))
                        if env.get('format')!='de-taalreiziger-save' or env.get('version')!=6:
                            continue
                        state=env.get('state',{})
                        name=state.get('profile',{}).get('name') or file.stem
                        if not isinstance(name,str):name=file.stem
                        characters.append({'id':file.stem,'name':name[:60]})
                    except (OSError,ValueError,AttributeError,TypeError):
                        continue
            self._reply(200, {'characters':characters});return
        if urlparse(self.path).path.startswith('/api/saves/'):
            slot = self._slot()
            if slot is None:
                self._reply(400, {'error':'invalid slot'}); return
            target = SAVES / f'{slot}.json'
            if not target.is_file():
                self._reply(404, {'error':'save not found'}); return
            try:
                data = json.loads(target.read_text(encoding='utf8'))
                self._reply(200, data)
            except (OSError, ValueError):
                self._reply(500, {'error':'cannot read save'})
            return
        super().do_GET()

    def do_PUT(self):
        slot = self._slot()
        if slot is None:
            self._reply(400, {'error':'invalid slot'}); return
        try:
            size = int(self.headers.get('Content-Length','0'))
        except ValueError:
            size = 0
        if size<1 or size>MAX_BYTES:
            self._reply(413, {'error':'invalid save size'}); return
        try:
            data=json.loads(self.rfile.read(size))
            if (not isinstance(data,dict) or data.get('format')!='de-taalreiziger-save'
                or data.get('version')!=6 or not isinstance(data.get('state'),dict)
                or not isinstance(data['state'].get('room'),str)):
                self._reply(400, {'error':'invalid save structure'}); return
            SAVES.mkdir(exist_ok=True)
            BACKUPS.mkdir(exist_ok=True)
            target = SAVES / f'{slot}.json'
            with LOCK:
                if target.exists():
                    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
                    shutil.copy2(target, BACKUPS / f'{slot}_{stamp}.json')
                tmp = SAVES / f'.{slot}.{os.getpid()}.tmp'
                try:
                    with tmp.open('w',encoding='utf8') as out:
                        json.dump(data,out,ensure_ascii=False,indent=2)
                        out.flush();os.fsync(out.fileno())
                    os.replace(tmp,target)
                finally:
                    tmp.unlink(missing_ok=True)
                old=sorted(BACKUPS.glob(f'{slot}_*.json'))
                for file in old[:-10]: file.unlink()
            self._reply(200, {'ok':True, 'path':f'saves/{slot}.json'})
        except (OSError,ValueError,TypeError) as err:
            self._reply(500, {'error':str(err)})

if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
    print('De Taalreiziger: http://127.0.0.1:8765')
    print('Bewaarbestanden: '+str(SAVES))
    print('Stop met Ctrl+C. Alleen bereikbaar op je eigen computer.')
    webbrowser.open('http://127.0.0.1:8765')
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()

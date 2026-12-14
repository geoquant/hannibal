"""Serve only reviewed atlas assets on loopback. No inference or write endpoints."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = {name: mime for mime, names in {
    'text/html; charset=utf-8': ['index.html', 'expedition.html', 'camp.html'],
    'text/css': ['atlas.css', 'expedition.css', 'camp.css'],
    'text/javascript': ['atlas.js', 'expedition.js', 'camp.js', 'mountain.js'],
    'image/webp': ['data/relief.webp', 'data/highlands.webp'] + [f'data/views/{p}-{s}.webp' for p in range(4) for s in range(6)],
    'image/png': ['data/depth.png', 'data/alpine-grid.png'],
    'application/json': ['data/' + name + '.json' for name in ('routes', 'passages', 'trial', 'visibility', 'offsets', 'review', 'camps', 'vicinity', 'camp-readings')]
                        + [f'data/views/{p}-{s}.json' for p in range(4) for s in range(6)],
}.items() for name in names}


class Atlas(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.partition('?')[0]
        name = 'index.html' if path == '/' else path[1:]
        if name not in FILES:
            return self.send_error(404)
        data = (ROOT / name).read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', FILES[name])
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Content-Security-Policy', "default-src 'self'; object-src 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)


if __name__ == '__main__':
    print('Hannibal · http://127.0.0.1:8218')
    ThreadingHTTPServer(('127.0.0.1', 8218), Atlas).serve_forever()

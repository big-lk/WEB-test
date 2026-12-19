"""Local recorded-response transport for real UI tests; never imports API code/.env.
Use a TEST-/PREVIEW-/SIMTEST- session. It replays saved AI responses by turn and
records that this is a replay. It does not generate or interpret new user input.
"""
import argparse
import copy
import json
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / 'public'


def replay_response(record, turn, source):
    row = next(t for t in record['turns'] if t['t'] == turn)
    if 'saved_response' in row:
        result = copy.deepcopy(row['saved_response'])
        result.setdefault('meta', {})['engine'] = 'recorded_replay'
        result['meta']['replay'] = {'source': source, 'turn': turn,
            'criteriaIds': 'preserved-from-recording',
            'renderOnly': row.get('render_only', False),
            'sourceRevision': row.get('source_revision'),
            'limits': row.get('limits', '')}
        return result
    criteria = []
    for i, text in enumerate(row['cards']):
        title, sep, meaning = text.partition('｜')
        if not sep:
            title, sep, meaning = text.partition('|')
        criteria.append({'id': f'replay-c{i}', 'title': title.strip(), 'meaning': meaning.strip(),
                         'priority': '維持', 'delegationState': 'CO_DECIDE',
                         'source': 'AI_INFERENCE' if 'AI' in meaning else 'USER_TURN',
                         'evidenceTurns': [turn], 'focus': i == 0})
    return {'dialogue': row['ai'], 'analysis': {'summary': '保存された応答の回放', 'criteria': criteria},
            'meta': {'engine': 'recorded_replay', 'dialogueModel': row.get('model', 'recorded'),
                     'analysisModel': 'recorded-unverified', 'arc6': row.get('arc6'),
                     'replay': {'source': source, 'turn': turn, 'criteriaIds': 'synthetic-for-display-test'}}}


class Handler(SimpleHTTPRequestHandler):
    record = None
    source = ''
    requests = []

    def json_response(self, code, value):
        body = json.dumps(value, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path in ('/aitest/', '/aitest/index.html'):
            # Local replay only: ensure edited development assets are actually
            # fetched on reload rather than silently using the morning cache.
            html = (PUBLIC / 'aitest/index.html').read_text()
            for name in ('app.js', 'styles.css'):
                stamp = (PUBLIC / 'aitest' / name).stat().st_mtime_ns
                html = re.sub(r'(' + re.escape(name) + r'\?[^" ]+)', lambda m: m[1] + '&replayCache=' + str(stamp), html)
            body = html.encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path in ('/api/aitest/health', '/api/health'):
            return self.json_response(200, {'ok': True, 'configured': True,
                'dialogueModel': 'RECORDED-REPLAY', 'analysisModel': 'RECORDED-REPLAY'})
        if path == '/_replay/requests':
            return self.json_response(200, self.requests)
        if path == '/_replay/inputs':
            return self.json_response(200, [t['user'] for t in self.record['turns']])
        return super().do_GET()

    def do_POST(self):
        if urlsplit(self.path).path not in ('/api/aitest/turn', '/api/turn'):
            return self.json_response(404, {'error': 'replay endpoint only'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 <= size <= 200000:
                raise ValueError('request too large')
            body = json.loads(self.rfile.read(size))
            if not re.match(r'^(TEST|PREVIEW|SIMTEST)-', str(body.get('sessionId', '')), re.I):
                return self.json_response(403, {'error': 'development session required'})
            self.requests.append({'turn': body.get('turn'), 'prepare': body.get('prepare'),
                                  'arc6': body.get('arc6'), 'arc6Variant': body.get('arc6Variant'),
                                  't3Pick': body.get('t3Pick'), 'condition': body.get('condition')})
            if body.get('prepare') == 'define':
                return self.json_response(200, {'prepare': True, 'meta': {'replay': True}})
            turn = int(body.get('turn', 0))
            if turn not in range(1, 7):
                raise ValueError('turn must be 1..6')
            return self.json_response(200, replay_response(self.record, turn, self.source))
        except (ValueError, KeyError, StopIteration) as exc:
            return self.json_response(400, {'error': str(exc)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recording', type=Path)
    parser.add_argument('--run-key', required=True)
    parser.add_argument('--port', type=int, default=8767)
    args = parser.parse_args()
    data = json.loads(args.recording.read_text())
    Handler.record = data.get('runs', data)[args.run_key]
    if len(Handler.record['turns']) != 6:
        raise ValueError('replay requires a completed six-turn record')
    Handler.source = args.recording.name + ':' + args.run_key
    server = ThreadingHTTPServer(('127.0.0.1', args.port), partial(Handler, directory=str(PUBLIC)))
    print(f'RECORDED REPLAY ONLY: http://127.0.0.1:{args.port}/aitest/ ; no model/.env access', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()

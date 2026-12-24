import json
import os
import re
import socket
from pathlib import Path
import subprocess
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
FIX = json.loads((ROOT / 'tests/fixtures/slack.json').read_text())

class FakeSlack(BaseHTTPRequestHandler):
    def log_message(self, *args):
        return

    def reply(self, body, status=200, headers=None):
        data = json.dumps(body).encode()
        self.send_response(status)
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        params = parse_qs(self.rfile.read(int(self.headers['Content-Length'])).decode())
        with self.server.lock:
            self.server.posts.append(params)
            self.server.post_content_types.append(self.headers.get('Content-Type'))
            ts = str(100000000 + len(self.server.posts)) + '.000000'
        if self.server.mode == 'post_rate':
            self.reply({}, 429, {'Retry-After': '0'})
            return
        if self.server.mode == 'post_fail':
            self.reply({}, 500)
        else:
            self.reply({'ok': True, 'ts': FIX['token'] if self.server.mode == 'bad_ts' else ts, 'channel': params['channel'][0]})

    def do_GET(self):
        path = urlparse(self.path)
        with self.server.lock:
            self.server.calls += 1
        if path.path.endswith('auth.test'):
            if self.server.mode == 'redirect':
                self.reply({}, 302, {'Location': f'http://127.0.0.1:{self.server.server_port}/redirected'})
                return
            if self.server.mode in ('auth_rate', 'auth_rate_once') and (self.server.mode == 'auth_rate' or self.server.calls == 1):
                self.reply({}, 429, {'Retry-After': '0'})
                return
            team = 'T0WRONG' if self.server.mode == 'identity' else FIX['team']
            self.reply({'ok': True, 'team_id': team, 'user_id': FIX['sender'], 'bot_id': FIX['sender_bot']})
            return
        params = parse_qs(path.query)
        with self.server.lock:
            self.server.poll_channels.append(params.get('channel'))
            self.server.polls += 1
            poll = self.server.polls
            post = self.server.posts[int(params['ts'][0].split('.')[0]) - 100000001]
        if self.server.mode == 'first_page_reply' and 'cursor' in params:
            self.reply({}, 429, {'Retry-After': '1'})
            return
        if self.server.mode == 'rate' and poll == 1:
            self.reply({}, 429, {'Retry-After': '1'})
            return
        messages = []
        if self.server.mode != 'timeout':
            if self.server.mode == 'concurrent':
                time.sleep(0.1)
            text = post['text'][0]
            answer = 'answer A' if 'question A' in text else 'answer B' if 'question B' in text else 'answer'
            if self.server.mode == 'token_echo':
                answer = f"{FIX['token']} and {FIX['token']}"
            rid = re.search(r'\[mg-ops ask-lari ([0-9a-f]{32})\]', text).group(1)
            root = params['ts'][0]
            def message(n, user, bot, body):
                return {'ts': f'{100000100 + n}.000000', 'thread_ts': root, 'type': 'message', 'user': user, 'bot_id': bot, 'text': body}
            marker = f'[mg-ops final {rid}] '
            messages = [
                message(0, FIX['lari'], FIX['lari_bot'], 'progress'),
                message(1, FIX['lari'], FIX['lari_bot'], f'[mg-ops interim {rid}] wait'),
                message(2, FIX['lari'], FIX['lari_bot'], '[mg-ops final ' + '0' * 32 + '] wrong id'),
                message(3, FIX['lari'], 'B0OTHER', marker + 'wrong bot'),
                message(4, 'U0OTHER', FIX['lari_bot'], marker + 'wrong user'),
                dict(message(5, FIX['lari'], FIX['lari_bot'], marker + 'wrong thread'), thread_ts='100000999.000000'),
                dict(message(6, FIX['lari'], FIX['lari_bot'], marker + 'bad timestamp'), ts='invalid'),
                message(7, FIX['lari'], FIX['lari_bot'], marker[:-1] + 'no space'),
                message(8, FIX['lari'], FIX['lari_bot'], ' ' + marker + 'leading space'),
                message(9, FIX['lari'], FIX['lari_bot'], 'prefix ' + marker + 'anchored'),
                message(10, FIX['lari'], FIX['lari_bot'], marker + answer),
            ]
        if self.server.mode == 'first_page_reply':
            self.reply({'ok': True, 'messages': messages, 'response_metadata': {'next_cursor': 'next'}})
            return
        if self.server.mode == 'pagination' and 'cursor' not in params:
            self.reply({'ok': True, 'messages': messages[:1], 'has_more': False, 'response_metadata': {'next_cursor': 'next'}})
            return
        self.reply({'ok': True, 'messages': messages, 'has_more': False})

class OpsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), FakeSlack)
        self.server.lock = threading.Lock()
        self.server.poll_channels = []
        self.server.posts = []
        self.server.post_content_types = []
        self.server.calls = self.server.polls = 0
        self.server.mode = 'success'
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.config = Path(self.temp.name) / 'config'
        self.config.write_text('\n'.join(f'MG_OPS_SLACK_{key}={FIX[value]}' for key, value in [('BOT_TOKEN','token'), ('SENDER_USER_ID','sender'), ('CHANNEL_ID','channel'), ('WORKSPACE_ID','team'), ('LARI_USER_ID','lari'), ('LARI_BOT_ID','lari_bot')]))
        self.config.chmod(0o600)
        self.env = dict(os.environ, MG_OPS_CONFIG=str(self.config), MG_OPS_SLACK_ALLOW_TEST_API='1', HTTP_PROXY='http://127.0.0.1:1', http_proxy='http://127.0.0.1:1', NO_PROXY='', no_proxy='', MG_OPS_SLACK_API_BASE=f'http://127.0.0.1:{self.server.server_port}')

    def tearDown(self):
        self.assertTrue(all(channel == [FIX['channel']] for channel in self.server.poll_channels))
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp.cleanup()

    def run_ops(self, *args):
        result = subprocess.run([str(ROOT / 'bin/mg-ops'), 'ask', 'lari', *args], env=self.env, text=True, capture_output=True, timeout=10)
        self.assertNotIn(FIX['token'], result.stdout + result.stderr)
        return result

    def test_success_and_scope(self):
        result = self.run_ops('--json', 'question')
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data['reply'], 'answer')
        self.assertEqual(len(self.server.posts), 1)
        self.assertEqual(self.server.post_content_types, ['application/x-www-form-urlencoded'])
        post = self.server.posts[0]
        self.assertEqual(post['channel'], [FIX['channel']])
        self.assertIn('<@' + FIX['lari'] + '>', post['text'][0])
        self.assertEqual(post['text'][0], f"<@{FIX['lari']}> [mg-ops ask-lari {data['request_id']}] question")
        self.assertNotIn(socket.gethostname(), post['text'][0])
        self.assertNotIn(os.getcwd(), post['text'][0])
        self.assertNotIn('project:', post['text'][0])
        self.assertNotEqual(self.run_ops('--channel', 'other', 'question').returncode, 0)
        self.assertEqual(len(self.server.posts), 1)

    def test_project_and_help(self):
        result = self.run_ops('--project', 'sample-1', 'question')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(self.server.posts[0]['text'][0], r'^<@[^>]+> \[mg-ops ask-lari [0-9a-f]{32}\] question\nproject: sample-1$')
        for label in ('', '../path', 'two words'):
            self.assertEqual(self.run_ops('--project', label, 'question').returncode, 1)
        help_result = self.run_ops('--help')
        self.assertIn('never automatically resend', help_result.stdout)
        self.assertIn('manual SSH fallback', help_result.stdout)

    def test_test_api_restrictions_and_bad_timestamp(self):
        self.env['MG_OPS_SLACK_API_BASE'] = 'http://example.invalid'
        self.assertEqual(self.run_ops('question').returncode, 1)
        self.assertEqual(self.server.calls, 0)
        self.env['MG_OPS_SLACK_API_BASE'] = f'http://127.0.0.1:{self.server.server_port}'
        self.config.write_text(self.config.read_text().replace(FIX['token'], 'xoxb-notfixture'))
        self.assertEqual(self.run_ops('question').returncode, 1)
        self.assertEqual(self.server.calls, 0)
        self.config.write_text(self.config.read_text().replace('xoxb-notfixture', FIX['token']))
        self.server.mode = 'bad_ts'
        result = self.run_ops('--json', 'question')
        data = json.loads(result.stdout)
        self.assertEqual((result.returncode, data['status'], data['outcome']), (3, 'unknown', 'unknown'))
        self.assertNotIn(FIX['token'], result.stdout + result.stderr)

    def test_pagination(self):
        self.server.mode = 'pagination'
        result = self.run_ops('--json', 'question')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['reply'], 'answer')
        self.assertEqual(self.server.polls, 2)

    def test_reply_redacts_token(self):
        self.server.mode = 'token_echo'
        for args in ((), ('--json',)):
            result = self.run_ops(*args, 'question')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.count('[REDACTED]'), 2)
            self.assertNotIn(FIX['token'], result.stdout)

    def test_reply_on_first_page_stops_pagination(self):
        self.server.mode = 'first_page_reply'
        result = self.run_ops('--json', '--timeout', '0.2', 'question')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['reply'], 'answer')
        self.assertEqual(self.server.polls, 1)

    def test_concurrent(self):
        self.server.mode = 'concurrent'
        second = Path(self.temp.name) / 'second'
        second.write_text(self.config.read_text())
        second.chmod(0o600)
        env2 = dict(self.env, MG_OPS_CONFIG=str(second))
        processes = [subprocess.Popen([str(ROOT / 'bin/mg-ops'), 'ask', 'lari', '--json', 'question', label], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for label, env in [('A', self.env), ('B', env2)]]
        results = [p.communicate(timeout=10) for p in processes]
        for p, (out, err) in zip(processes, results):
            self.assertEqual(p.returncode, 0, err)
            self.assertNotIn(FIX['token'], out + err)
        data = [json.loads(out) for out, _ in results]
        self.assertEqual([x['reply'] for x in data], ['answer A', 'answer B'])
        self.assertNotEqual(data[0]['request_id'], data[1]['request_id'])

    def test_timeout(self):
        self.server.mode = 'timeout'
        start = time.monotonic()
        result = self.run_ops('--json', '--timeout', '0.2', '--poll-interval', '0.03', 'question')
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)['status'], 'timeout')
        self.assertEqual(json.loads(result.stdout)['outcome'], 'unknown')
        self.assertGreaterEqual(time.monotonic() - start, 0.2)
        self.assertEqual(len(self.server.posts), 1)
        result = self.run_ops('--timeout', '0.1', '--poll-interval', '0.03', 'question')
        self.assertIn('outcome unknown', result.stderr)
        self.assertIn('Verify before retry or manual SSH fallback', result.stderr)
        self.assertEqual(len(self.server.posts), 2)

    def test_redirect_and_invalid_arguments(self):
        self.server.mode = 'redirect'
        result = self.run_ops('question')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.server.calls, 1)
        self.assertEqual(len(self.server.posts), 0)
        result = self.run_ops('question', '--' + FIX['token'])
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr, 'mg-ops: invalid arguments\n')

    def test_rate_limit(self):
        self.server.mode = 'rate'
        start = time.monotonic()
        result = self.run_ops('--timeout', '3', 'question')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertGreaterEqual(time.monotonic() - start, 1)
        self.assertEqual(len(self.server.posts), 1)

    def test_post_failure(self):
        self.server.mode = 'post_fail'
        self.assertEqual(self.run_ops('question').returncode, 3)
        self.assertEqual(len(self.server.posts), 1)

    def test_post_rate_limit_is_bounded(self):
        self.server.mode = 'post_rate'
        result = self.run_ops('question')
        self.assertEqual(result.returncode, 1)
        self.assertIn('chat.postMessage: rate limit exceeded; Retry-After: 0 seconds', result.stderr)
        self.assertEqual(len(self.server.posts), 1)

    def test_auth_rate_limit(self):
        self.server.mode = 'auth_rate_once'
        self.assertEqual(self.run_ops('question').returncode, 0)
        self.server.mode = 'auth_rate'
        self.server.calls = 0
        self.assertEqual(self.run_ops('question').returncode, 1)
        self.assertEqual(self.server.calls, 3)

    def test_invalid_config_encoding(self):
        self.config.write_bytes(b'\xff')
        result = self.run_ops('question')
        self.assertEqual(result.returncode, 1)
        self.assertIn('cannot read config', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def test_identity(self):
        self.server.mode = 'identity'
        self.assertEqual(self.run_ops('question').returncode, 1)
        self.assertEqual(len(self.server.posts), 0)

    def test_permissions(self):
        for mode in (0o644, 0o400):
            self.config.chmod(mode)
            self.assertEqual(self.run_ops('question').returncode, 1)
        self.assertEqual(self.server.calls, 0)

if __name__ == '__main__':
    unittest.main()

"""py4d_fork's post to llama-server (scripts/pc/py4d_fork.py, connect_retry_post): the request on the wire is the one
fork_probe._make_http_post sends; a failure of connect() (nothing sent, e.g. WinError 10055 WSAENOBUFS when a ban arm's one request a
reply token has used up the client's sockets) is retried with backoff; a failure once the request bytes went out is raised as before,
never sent again (the channel's planner may have taken tokens). CPU only, a fake server on 127.0.0.1."""
import errno
import http.client
import http.server
import json
import threading
import unittest
import urllib.error
from unittest import mock

from scripts.pc import py4d_fork as F
from tools.igc import fork_probe, tir4b as T

BODY = dict(prompt=[1, 2, 3], n_predict=1, seed=7, mip_id='cx-1#0#4', cache_prompt=True)


class Fake(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(('127.0.0.1', 0), Handler)
        self.seen, self.modes = [], []
        threading.Thread(target=self.serve_forever, daemon=True).start()

    @property
    def url(self):
        return f'http://127.0.0.1:{self.server_address[1]}'


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        s = self.server
        data = self.rfile.read(int(self.headers['Content-Length']))
        s.seen.append(dict(method=self.command, path=self.path, headers=list(self.headers.items()), body=data))
        mode = s.modes.pop(0) if s.modes else 'ok'
        if mode == 'drop':   # the request was read, then the socket closes with no reply
            self.close_connection = True
            self.wfile.flush()
            self.connection.shutdown(2)
            return
        if mode == 'ok':
            code, out = 200, json.dumps(dict(content='x', seed=json.loads(data).get('seed'))).encode()
        elif mode == 'full':
            code, out = 500, b'{"error":{"message":"Context size has been exceeded."}}'
        elif mode == 'format':
            code, out = 500, b'{"error":{"message":"does not match the expected Content-only format"}}'
        else:
            code, out = 400, b'bad'
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(out)))
        self.end_headers()
        self.wfile.write(out)


class FailConnect:
    """http.client.HTTPConnection.connect patched: the first `n` calls raise `err`, then the real connect."""

    def __init__(self, n, err):
        self.n, self.err, self.calls = n, err, 0
        self.real = http.client.HTTPConnection.connect

    def __enter__(self):
        outer = self

        def connect(conn):
            outer.calls += 1
            if outer.calls <= outer.n:
                raise outer.err
            return outer.real(conn)
        self.p = mock.patch.object(http.client.HTTPConnection, 'connect', connect)
        self.p.start()
        return self

    def __exit__(self, *a):
        self.p.stop()


def nobufs():
    return OSError(errno.ENOBUFS, 'An operation on a socket could not be performed because the system lacked sufficient buffer space')


class Post(unittest.TestCase):
    def setUp(self):
        self.srv = Fake()
        self.waits, self.logs = [], []

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def new(self, post_waiting=T.post_waiting):
        return F.connect_retry_post(self.srv.url, post_waiting, sleep=self.waits.append, log=self.logs.append)

    def test_the_wire_and_the_result_are_the_old_posts(self):
        old = fork_probe._make_http_post(self.srv.url)(dict(BODY))
        new = self.new()(dict(BODY))
        self.assertEqual(old, new)
        a, b = self.srv.seen
        self.assertEqual(a, b)   # method, path, every header in order, body bytes
        self.assertIn(('Connection', 'close'), b['headers'])
        self.assertEqual(json.loads(b['body']), BODY)

    def test_connect_fails_then_one_request_is_served(self):
        with FailConnect(3, nobufs()) as fc:
            got = self.new()(dict(BODY))
        self.assertEqual(got, dict(content='x', seed=7))
        self.assertEqual(fc.calls, 4)
        self.assertEqual(len(self.srv.seen), 1)
        self.assertEqual(json.loads(self.srv.seen[0]['body']), BODY)
        self.assertEqual(self.waits, [1, 2, 4])
        self.assertEqual(len(self.logs), 3)
        self.assertTrue(all('cx-1#0#4' in m and 'seed 7' in m for m in self.logs))

    def test_the_old_post_dies_on_the_same_failure(self):
        # the bug as it was: one failed connect stops the run (URLError WinError 10055 at 22/38 answers)
        with FailConnect(1, nobufs()):
            with self.assertRaises(urllib.error.URLError):
                fork_probe._make_http_post(self.srv.url)(dict(BODY))
        self.assertEqual(self.srv.seen, [])

    def test_the_tries_run_out(self):
        with FailConnect(100, nobufs()) as fc:
            with self.assertRaises(urllib.error.URLError) as cm:
                self.new()(dict(BODY))
        self.assertIsInstance(cm.exception.reason, OSError)
        self.assertEqual(fc.calls, len(F.CONNECT_WAITS) + 1)
        self.assertEqual(self.waits, list(F.CONNECT_WAITS))
        self.assertEqual(self.srv.seen, [])

    def test_refused_is_raised_until_the_server_has_answered(self):
        post = self.new()
        with FailConnect(1, ConnectionRefusedError(errno.ECONNREFUSED, 'refused')):
            with self.assertRaises(urllib.error.URLError):
                post(dict(BODY))
        self.assertEqual(self.waits, [])
        post(dict(BODY))   # the server answers once: from now on a refusal is load, not a dead server
        with FailConnect(2, ConnectionRefusedError(errno.ECONNREFUSED, 'refused')):
            self.assertEqual(post(dict(BODY)), dict(content='x', seed=7))
        self.assertEqual(self.waits, [1, 2])
        self.assertEqual(len(self.srv.seen), 2)

    def test_a_failure_after_the_request_went_out_is_raised_and_never_sent_again(self):
        errs = []
        for post in (fork_probe._make_http_post(self.srv.url), self.new()):
            self.srv.modes.append('drop')
            with self.assertRaises(Exception) as cm:
                post(dict(BODY))
            errs.append(type(cm.exception))
        self.assertEqual(errs[0], errs[1])
        self.assertEqual(len(self.srv.seen), 2)   # one request each, none sent again
        self.assertEqual(self.waits, [])

    def test_a_failure_while_sending_is_raised_as_urllib_did(self):
        with mock.patch.object(http.client.HTTPConnection, 'send', side_effect=ConnectionResetError(errno.ECONNRESET, 'reset')):
            with self.assertRaises(urllib.error.URLError):
                self.new()(dict(BODY))
        self.assertEqual(self.waits, [])

    def test_the_500_paths_of_post_waiting(self):
        slept = []

        def waiting(send, body):
            return T.post_waiting(send, body, sleep=slept.append)
        post = self.new(waiting)
        self.srv.modes += ['full', 'ok']
        self.assertEqual(post(dict(BODY)), dict(content='x', seed=7))
        self.assertEqual(slept, [30])
        self.srv.modes += ['format', 'ok']
        self.assertEqual(post(dict(BODY)), dict(content='x', seed=8))   # the seed moved by one, as post_waiting does
        self.srv.modes += ['other']
        with self.assertRaises(urllib.error.HTTPError) as cm:
            post(dict(BODY))
        self.assertEqual(cm.exception.code, 400)
        self.assertEqual(self.waits, [])


if __name__ == '__main__':
    unittest.main()

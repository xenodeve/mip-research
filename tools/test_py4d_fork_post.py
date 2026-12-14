"""py4d_fork's post to llama-server (scripts/pc/py4d_fork.py, connect_retry_post): the request on the wire is the one
fork_probe._make_http_post sends. Two policies, chosen by the frozen tree the fork runs on (PB-41, 2026-12-15):
  - a tree whose tir4b has http_send (Post on a tree with http_send): its rule, one source for the fork and for tir4b's own runs: sent
    again after the tree's SEND_WAITS when connect() failed or when the write of the request raised a ConnectionError (WinError 10053
    / 10054, a broken pipe: the server never read the whole body, so its handler never ran), never once the request was written whole;
  - an older tree (Post): today's policy unchanged: a failure of connect() (nothing sent, e.g. WinError 10055 WSAENOBUFS when a ban
    arm's one request a reply token has used up the client's sockets) is retried with backoff; a failure once the request bytes went
    out is raised, never sent again.
CPU only, a fake server on 127.0.0.1."""
import errno
import http.client
import http.server
import json
import threading
import types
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
    """A frozen tree whose tir4b has no http_send (run-02fd0be and older): today's policy, unchanged."""

    def setUp(self):
        self.srv = Fake()
        self.waits, self.logs = [], []

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def new(self, post_waiting=T.post_waiting):
        return F.connect_retry_post(self.srv.url, post_waiting, sleep=self.waits.append, log=self.logs.append, http_send=None)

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

    def test_on_a_tree_without_http_send_a_failure_while_sending_is_raised_as_urllib_did(self):
        # the old policy, kept for an older frozen tree; on a tree with http_send it is flipped (PostOnTreeSend, a write abort resent)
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


class PostOnTreeSend(unittest.TestCase):
    """A frozen tree whose tir4b has http_send (PB-41's fix): the fork path posts through it, so the rule has one source."""

    def setUp(self):
        from tools.test_pb41_send_retry import FailWrite, aborted   # here, not at the top: that module imports this one
        self.FailWrite, self.aborted = FailWrite, aborted
        self.srv = Fake()
        self.waits, self.logs = [], []

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def new(self, post_waiting=T.post_waiting):
        return F.connect_retry_post(self.srv.url, post_waiting, sleep=self.waits.append, log=self.logs.append, http_send=T.http_send)

    def test_the_wire_and_the_result_are_the_old_posts(self):
        old = fork_probe._make_http_post(self.srv.url)(dict(BODY))
        new = self.new()(dict(BODY))
        self.assertEqual(old, new)
        a, b = self.srv.seen
        self.assertEqual(a, b)
        self.assertEqual(self.waits, [])

    def test_a_write_abort_is_sent_again_with_the_same_body(self):
        # PB-41's case (WinError 10053 in the write): the server never read the whole body, so its handler never ran
        with self.FailWrite(2, self.aborted()) as fw:
            got = self.new()(dict(BODY))
        self.assertEqual(got, dict(content='x', seed=7))
        self.assertEqual(fw.calls, 2)
        self.assertEqual(len(self.srv.seen), 1)
        self.assertEqual(json.loads(self.srv.seen[0]['body']), BODY)   # the same body, the same seed
        self.assertEqual(self.waits, list(T.SEND_WAITS[:2]))
        self.assertEqual(len(self.logs), 2)
        self.assertTrue(all('cx-1#0#4' in m and 'seed 7' in m for m in self.logs))

    def test_a_write_reset_is_sent_again(self):
        # the flip of Post.test_on_a_tree_without_http_send_a_failure_while_sending_is_raised_as_urllib_did
        with self.FailWrite(1, ConnectionResetError(errno.ECONNRESET, 'reset')):
            self.assertEqual(self.new()(dict(BODY)), dict(content='x', seed=7))
        self.assertEqual(len(self.srv.seen), 1)
        self.assertEqual(self.waits, [T.SEND_WAITS[0]])

    def test_an_error_while_reading_the_reply_is_not_sent_again(self):
        self.srv.modes.append('drop')   # the server read the whole request, then closed with no reply
        with self.assertRaises(Exception) as cm:
            self.new()(dict(BODY))
        self.assertIsInstance(cm.exception, ConnectionError)   # raised raw, as urlopen raised it
        self.assertEqual(len(self.srv.seen), 1)
        self.assertEqual(self.waits, [])

    def test_refused_before_any_answer_is_raised_at_once(self):
        with FailConnect(1, ConnectionRefusedError(errno.ECONNREFUSED, 'refused')):
            with self.assertRaises(urllib.error.URLError):
                self.new()(dict(BODY))
        self.assertEqual(self.waits, [])
        self.assertEqual(self.srv.seen, [])

    def test_a_connect_failure_is_sent_again(self):
        with FailConnect(3, nobufs()) as fc:
            got = self.new()(dict(BODY))
        self.assertEqual(got, dict(content='x', seed=7))
        self.assertEqual(fc.calls, 4)
        self.assertEqual(self.waits, list(T.SEND_WAITS[:3]))
        self.assertTrue(all('cx-1#0#4' in m and 'seed 7' in m for m in self.logs))

    def test_a_connect_time_out_is_raised_at_once(self):
        # inherited from http_send (the fallback retries it): a time-out is never retried
        with FailConnect(1, TimeoutError('timed out')):
            with self.assertRaises(urllib.error.URLError):
                self.new()(dict(BODY))
        self.assertEqual(self.waits, [])

    def test_the_tries_run_out_on_the_trees_waits(self):
        with self.FailWrite(100, self.aborted()) as fw:
            with self.assertRaises(urllib.error.URLError):
                self.new()(dict(BODY))
        self.assertEqual(fw.calls, len(T.SEND_WAITS) + 1)
        self.assertEqual(self.waits, list(T.SEND_WAITS))
        self.assertEqual(self.srv.seen, [])

    def test_the_500_paths_of_post_waiting(self):
        slept = []
        post = self.new(lambda send, body: T.post_waiting(send, body, sleep=slept.append))
        self.srv.modes += ['full', 'ok', 'format', 'ok']
        self.assertEqual(post(dict(BODY)), dict(content='x', seed=7))
        self.assertEqual(post(dict(BODY)), dict(content='x', seed=8))
        self.assertEqual(slept, [30])
        self.assertEqual(self.waits, [])


class TreePost(unittest.TestCase):
    """py4d_fork.tree_post: what `run` posts through, chosen from the frozen tree's tir4b (http_send when it has one)."""

    def setUp(self):
        from tools.test_pb41_send_retry import FailWrite, aborted
        self.FailWrite, self.aborted = FailWrite, aborted
        self.srv = Fake()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def test_a_tree_with_http_send_resends_a_write_abort(self):
        tree = types.SimpleNamespace(post_waiting=T.post_waiting, http_send=T.http_send)
        with mock.patch('time.sleep'), self.FailWrite(1, self.aborted()):
            self.assertEqual(F.tree_post(tree, self.srv.url, log=lambda m: None)(dict(BODY)), dict(content='x', seed=7))
        self.assertEqual(len(self.srv.seen), 1)

    def test_a_tree_without_http_send_keeps_the_old_policy(self):
        tree = types.SimpleNamespace(post_waiting=T.post_waiting)   # run-02fd0be's tir4b has no http_send
        with mock.patch('time.sleep'), self.FailWrite(1, self.aborted()):
            with self.assertRaises(urllib.error.URLError):
                F.tree_post(tree, self.srv.url, log=lambda m: None)(dict(BODY))
        self.assertEqual(self.srv.seen, [])


if __name__ == '__main__':
    unittest.main()

"""PB-41: tir4b's post to llama-server (tir4b.http_send). The request on the wire is the one urllib sent before (fork_probe's post is
the same urlopen); a connect that failed, or a write of the request that raised a ConnectionError (WinError 10053, the abort that
stopped fresh-1211's c01 at 18 of 90), is sent again after SEND_WAITS with the same body and seed; a failure once the request was
written whole is raised and never sent again (under --channel the planner may have taken its tokens); a time-out and an HTTP error
are not retried here (post_waiting reads the 500s). CPU only, a fake server on 127.0.0.1."""
import errno
import http.client
import unittest
import urllib.error
from unittest import mock

from tools.igc import fork_probe, tir4b as T
from tools.test_py4d_fork_post import BODY, Fake, FailConnect, nobufs


def aborted():
    e = ConnectionAbortedError(errno.ECONNABORTED, 'An established connection was aborted by the software in your host machine')
    e.winerror = 10053
    return e


class FailWrite:
    """http.client.HTTPConnection.send patched: the first `n` requests raise `err` at their first write, then the real send."""

    def __init__(self, n, err):
        self.n, self.err, self.calls = n, err, 0
        self.real = http.client.HTTPConnection.send

    def __enter__(self):
        outer = self

        def send(conn, data):
            if not getattr(conn, '_pb41_failed', False) and outer.calls < outer.n:
                outer.calls += 1
                conn._pb41_failed = True
                raise outer.err
            return outer.real(conn, data)
        self.p = mock.patch.object(http.client.HTTPConnection, 'send', send)
        self.p.start()
        return self

    def __exit__(self, *a):
        self.p.stop()


class HttpSend(unittest.TestCase):
    def setUp(self):
        self.srv = Fake()
        self.waits, self.logs = [], []

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def new(self):
        return T.http_send(self.srv.url, sleep=self.waits.append, log=self.logs.append)

    def test_the_wire_and_the_result_are_the_old_posts(self):
        old = fork_probe._make_http_post(self.srv.url)(dict(BODY))   # the urlopen tir4b's send() made before PB-41
        new = self.new()(dict(BODY))
        self.assertEqual(old, new)
        a, b = self.srv.seen
        self.assertEqual(a, b)   # method, path, every header in order, body bytes
        self.assertEqual(self.waits, [])

    def test_the_old_post_dies_on_a_write_abort(self):
        with FailWrite(1, aborted()):
            with self.assertRaises(urllib.error.URLError):
                fork_probe._make_http_post(self.srv.url)(dict(BODY))
        self.assertEqual(self.srv.seen, [])

    def test_a_write_abort_is_sent_again_with_the_same_body(self):
        for err in (aborted(), ConnectionResetError(errno.ECONNRESET, 'reset'), BrokenPipeError(errno.EPIPE, 'pipe')):
            self.srv.seen.clear()
            self.waits.clear()
            self.logs.clear()
            with FailWrite(2, err) as fw:
                got = self.new()(dict(BODY))
            self.assertEqual(got, dict(content='x', seed=7))
            self.assertEqual(fw.calls, 2)
            self.assertEqual(len(self.srv.seen), 1)   # the server took one request: the two that failed never reached it whole
            self.assertEqual(self.srv.seen[0]['body'], T.json.dumps(BODY).encode('utf-8'))
            self.assertEqual(self.waits, list(T.SEND_WAITS[:2]))
            self.assertEqual(len(self.logs), 2)
            self.assertTrue(all('cx-1#0#4' in m and 'seed 7' in m and 'the write of the request' in m for m in self.logs))

    def test_a_connect_failure_is_sent_again(self):
        with FailConnect(3, nobufs()) as fc:
            got = self.new()(dict(BODY))
        self.assertEqual(got, dict(content='x', seed=7))
        self.assertEqual(fc.calls, 4)
        self.assertEqual(len(self.srv.seen), 1)
        self.assertEqual(self.waits, list(T.SEND_WAITS[:3]))

    def test_the_tries_run_out(self):
        with FailWrite(100, aborted()) as fw:
            with self.assertRaises(urllib.error.URLError) as cm:
                self.new()(dict(BODY))
        self.assertIsInstance(cm.exception.reason, ConnectionAbortedError)
        self.assertEqual(fw.calls, len(T.SEND_WAITS) + 1)
        self.assertEqual(self.waits, list(T.SEND_WAITS))
        self.assertEqual(self.srv.seen, [])

    def test_a_write_time_out_is_not_sent_again(self):
        with FailWrite(1, TimeoutError('timed out')):
            with self.assertRaises(urllib.error.URLError):
                self.new()(dict(BODY))
        self.assertEqual(self.waits, [])

    def test_refused_is_raised_until_the_server_has_answered(self):
        send = self.new()
        with FailConnect(1, ConnectionRefusedError(errno.ECONNREFUSED, 'refused')):
            with self.assertRaises(urllib.error.URLError):
                send(dict(BODY))
        self.assertEqual(self.waits, [])
        send(dict(BODY))
        with FailConnect(2, ConnectionRefusedError(errno.ECONNREFUSED, 'refused')):
            self.assertEqual(send(dict(BODY)), dict(content='x', seed=7))
        self.assertEqual(self.waits, [1, 2])

    def test_a_failure_after_the_request_was_written_is_raised_and_never_sent_again(self):
        errs = []
        for send in (fork_probe._make_http_post(self.srv.url), self.new()):
            self.srv.modes.append('drop')   # the server read the whole request, then closed with no reply
            with self.assertRaises(Exception) as cm:
                send(dict(BODY))
            errs.append(type(cm.exception))
        self.assertEqual(errs[0], errs[1])   # raised as urlopen raised it
        self.assertEqual(len(self.srv.seen), 2)   # one request each, none sent again
        self.assertEqual(self.waits, [])

    def test_http_errors_go_to_post_waiting_as_before(self):
        send = self.new()
        self.srv.modes += ['format', 'ok']
        self.assertEqual(T.post_waiting(send, dict(BODY), sleep=lambda s: None), dict(content='x', seed=8))   # the seed moved by one
        self.srv.modes += ['bad']
        with self.assertRaises(urllib.error.HTTPError) as cm:
            T.post_waiting(send, dict(BODY), sleep=lambda s: None)
        self.assertEqual(cm.exception.code, 400)
        self.assertEqual(self.waits, [])


if __name__ == '__main__':
    unittest.main()

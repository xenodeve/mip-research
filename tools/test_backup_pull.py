"""backup_pull.py (2026-11-27: no result of a Colab session is lost): a broken pack never replaces a kept one; a changed file is kept
in history, pruned to KEEP copies; an unchanged one adds no history."""
import io
import shutil
import sys
import tarfile
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts' / 'colab'))
import backup_pull as B  # noqa: E402


class Keep(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)

    def pack(self, name, data):
        p = self.d / name
        with tarfile.open(p, 'w:gz') as t:
            info = tarfile.TarInfo('x.txt')
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))
        return p

    def test_good_and_broken_tar(self):
        good = self.pack('a.tar.gz', b'hello')
        self.assertTrue(B.good_tar(good))
        broken = self.d / 'b.tar.gz'
        broken.write_bytes(good.read_bytes()[:20])
        self.assertFalse(B.good_tar(broken))

    def test_history_only_on_change_and_pruned(self):
        root = self.d / 'root'
        src = self.d / 'STATUS.json'
        src.write_text('1', encoding='utf-8')
        self.assertTrue(B.keep(src, root, 'STATUS.json'))
        self.assertFalse(B.keep(src, root, 'STATUS.json'))     # unchanged: no new history
        for i in range(B.KEEP + 3):
            src.write_text(f'v{i}', encoding='utf-8')
            time.sleep(1.05)                                    # history names carry the second
            B.keep(src, root, 'STATUS.json')
        self.assertEqual(len(list((root / 'history').glob('*-STATUS.json'))), B.KEEP)
        self.assertEqual((root / 'latest' / 'STATUS.json').read_text(encoding='utf-8'), f'v{B.KEEP + 2}')


if __name__ == '__main__':
    unittest.main()

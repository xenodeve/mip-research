"""scripts/lanta/pack-back.sh and unpack-back.sh: a big LANTA run folder copied back to the PC in parts of at most 50 MB (the helper
moves base64 text, one part a call). Hermetic: a generated folder of random bytes, small parts through PACK_PART_BYTES (the 50 MB
parts were checked once by hand on a ~200 MB dummy). Checked: the round trip is byte-equal; a part's byte or sha256 change, a missing
or an extra part, an existing destination and a tar member outside the folder are each refused before anything is unpacked."""
import hashlib
import io
import os
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANTA = ROOT / 'scripts' / 'lanta'
BASH = shutil.which('bash')


def tree_digest(d):
    d = Path(d)
    return {p.relative_to(d).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.rglob('*')) if p.is_file()}


@unittest.skipUnless(BASH and shutil.which('tar') and shutil.which('split') and shutil.which('sha256sum'), 'needs bash, tar, split, sha256sum')
class PackBack(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='packback'))
        self.src = self.tmp / 'py4f-run'
        (self.src / 'fork-bank-room' / 'py4fal').mkdir(parents=True)
        (self.src / 'empty-dir').mkdir()
        (self.src / 'fork-bank-room' / 'py4fal' / 'records.json').write_bytes(os.urandom(180_000))
        (self.src / 'fork-bank-room' / 'llama.log').write_bytes(os.urandom(70_001))
        (self.src / 'setup-lanta.txt').write_text('x\n', encoding='utf-8')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def sh(self, name, *args, **env):
        e = dict(os.environ, **env)
        p = subprocess.run([BASH, (LANTA / name).as_posix(), *[str(Path(a).as_posix()) for a in args]], capture_output=True, text=True,
                           env=e, timeout=120)
        return p.returncode, p.stdout + p.stderr

    def pack(self):
        rc, out = self.sh('pack-back.sh', self.src, self.tmp / 'parts', PACK_PART_BYTES='100000')
        self.assertEqual(rc, 0, out)
        return self.tmp / 'parts'

    def test_the_round_trip_is_byte_equal(self):
        parts = self.pack()
        files = sorted(p.name for p in parts.iterdir())
        self.assertIn('py4f-run.manifest', files)
        chunks = [f for f in files if '.tar.part-' in f]
        self.assertGreaterEqual(len(chunks), 3)
        self.assertTrue(all((parts / f).stat().st_size <= 100000 for f in chunks))
        rc, out = self.sh('unpack-back.sh', parts, self.tmp / 'back')
        self.assertEqual(rc, 0, out)
        self.assertIn('UNPACKED', out)
        self.assertEqual(tree_digest(self.tmp / 'back' / 'py4f-run'), tree_digest(self.src))
        self.assertTrue((self.tmp / 'back' / 'py4f-run' / 'empty-dir').is_dir())

    def test_the_default_part_is_at_most_50_mb_and_a_larger_one_is_refused(self):
        text = (LANTA / 'pack-back.sh').read_text(encoding='utf-8')
        self.assertIn('PART=${PACK_PART_BYTES:-50000000}', text)
        rc, out = self.sh('pack-back.sh', self.src, self.tmp / 'parts', PACK_PART_BYTES='60000000')
        self.assertEqual(rc, 2, out)

    def test_an_existing_output_or_destination_is_refused(self):
        (self.tmp / 'parts').mkdir()
        rc, out = self.sh('pack-back.sh', self.src, self.tmp / 'parts', PACK_PART_BYTES='100000')
        self.assertEqual(rc, 2, out)
        shutil.rmtree(self.tmp / 'parts')
        parts = self.pack()
        (self.tmp / 'back').mkdir()
        (self.tmp / 'back' / 'keep.txt').write_text('mine', encoding='utf-8')
        rc, out = self.sh('unpack-back.sh', parts, self.tmp / 'back')
        self.assertEqual(rc, 1, out)
        self.assertIn('exists', out)
        self.assertEqual(sorted(p.name for p in (self.tmp / 'back').iterdir()), ['keep.txt'])

    def test_a_damaged_missing_or_extra_part_is_refused_before_unpacking(self):
        parts = self.pack()
        first = sorted(parts.glob('*.tar.part-*'))[0]
        good = first.read_bytes()
        for label, damage, want in (
                ('one byte', lambda: first.write_bytes(bytes([good[0] ^ 1]) + good[1:]), 'sha256 differs'),
                ('short', lambda: first.write_bytes(good[:-1]), 'bytes, the manifest says'),
                ('missing', lambda: first.unlink(), 'missing part'),
                ('extra', lambda: (parts / 'py4f-run.tar.part-999').write_bytes(b'x'), 'does not name')):
            with self.subTest(label):
                damage()
                rc, out = self.sh('unpack-back.sh', parts, self.tmp / f'back-{label.replace(" ", "")}')
                self.assertEqual(rc, 1, out)
                self.assertIn(want, out)
                self.assertFalse((self.tmp / f'back-{label.replace(" ", "")}').exists())
                first.write_bytes(good)
                (parts / 'py4f-run.tar.part-999').unlink(missing_ok=True)

    def test_a_member_outside_the_folder_is_refused(self):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode='w', format=tarfile.GNU_FORMAT) as t:
            for name in ('evil', 'evil/ok.txt', 'evil/../../outside.txt'):
                info = tarfile.TarInfo(name)
                if name == 'evil':
                    info.type = tarfile.DIRTYPE
                    t.addfile(info)
                else:
                    info.size = 2
                    t.addfile(info, io.BytesIO(b'ab'))
        data = buf.getvalue()
        parts = self.tmp / 'bad'
        parts.mkdir()
        (parts / 'evil.tar.part-000').write_bytes(data)
        sha = hashlib.sha256(data).hexdigest()
        (parts / 'evil.manifest').write_text(f'name evil\nparts 1\nbytes {len(data)}\nwhole {sha}\npart {sha} {len(data)} evil.tar.part-000\n',
                                             encoding='utf-8')
        rc, out = self.sh('unpack-back.sh', parts, self.tmp / 'back')
        self.assertEqual(rc, 1, out)
        self.assertIn('refused members', out)
        self.assertFalse((self.tmp / 'back').exists())
        self.assertFalse((self.tmp / 'outside.txt').exists())


if __name__ == '__main__':
    unittest.main()

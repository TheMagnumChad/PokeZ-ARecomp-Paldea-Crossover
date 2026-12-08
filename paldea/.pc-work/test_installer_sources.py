"""Exercise a W21 archive-backed stage with generated data and no game installation."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from W9_flat_write import Builder
from W9_archive import fnv
from paldea_romfs import index_romfs
from UC_og_textures import ARCHIVE_MEMBERS, NAME

WORK = Path(__file__).resolve().parent


def offset_table(builder, offsets):
    return builder.table(len(offsets), [(i, 'offset', offset) for i, offset in enumerate(offsets)])


def directory_image(payloads):
    """An invented arc/ directory with a OnePack holding the supplied test strings."""
    pack_name = 'arc/synthetic.trpak'
    keys = [fnv(name) for name in payloads]
    b = Builder()
    records = []
    for body in payloads.values():
        raw = b.vector_of_scalars('B', body)
        records.append(b.table(5, [(3, 'Q', len(body)), (4, 'offset', raw)]))
    pack = b.finish(offset_table(b, [b.vector_of_scalars('Q', keys), b.vector_of_offsets(records)]))
    b = Builder()
    footer = b.finish(offset_table(b, [b.vector_of_scalars('Q', [fnv(pack_name)]), b.vector_of_scalars('Q', [16])]))
    archive = struct.pack('<8sQ', b'ONEPACK', 16 + len(pack)) + pack + footer
    b = Builder()
    owners = [b.table(1, [(0, 'Q', 0)]) for _ in keys]
    directory = b.finish(offset_table(b, [b.vector_of_scalars('Q', keys),
                                          b.vector_of_offsets([b.string(pack_name)]), b.vector_of_offsets(owners)]))
    end = 0xffffffff
    dirs = struct.pack('<6I', 0, end, 24, end, end, 0) + struct.pack('<6I', 0, end, end, 0, end, 3) + b'arc\0'
    first, second = b'data.trpfd', b'data.trpfs'
    f2 = (32 + len(first) + 3) & ~3
    files = (struct.pack('<IIQQII', 24, f2, 0, len(directory), end, len(first)) + first).ljust(f2, b'\0')
    files += struct.pack('<IIQQII', 24, end, len(directory), len(archive), end, len(second)) + second
    base = 80 + len(dirs) + len(files)
    return struct.pack('<10Q', 80, 80, 0, 80, len(dirs), 80, 0, 80 + len(dirs), len(files), base) + dirs + files + directory + archive


class InstallerSourceTest(unittest.TestCase):
    def test_texture_stage_and_verifier(self):
        bodies = {name: b'BNTX-fixture-' + str(i).encode() for i, name in enumerate(ARCHIVE_MEMBERS)}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            image = root / 'world-integration-inputs-01/violet/extracted/v400/romfs/romfs.bin'
            image.parent.mkdir(parents=True)
            image.write_bytes(directory_image(bodies))
            self.assertEqual([r['path'] for r in index_romfs(image)], ['arc/data.trpfd', 'arc/data.trpfs'])
            env = dict(os.environ, W21_PRIVATE_ROOT=temp, BX_SV_FIXTURE='1')
            env.pop('AY_CONFIG', None)
            env.pop('AY_LAUNCHER_ROOT', None)
            cmd = [sys.executable, '-B', str(WORK / 'UC_og_textures.py')]
            for options in ([], [], ['--check']):
                subprocess.run(cmd + ['--private-root', temp, *options], cwd=temp, env=env, check=True, capture_output=True)
            output = root / 'w12/mods' / NAME
            manifest = json.loads((output / 'overlay-manifest.json').read_bytes())
            rows = {r['relative_file']: r for r in manifest['files']}
            self.assertEqual(len(rows), 1 + len(bodies))
            for name, body in bodies.items():
                rel = 'romfs/ik_' + name
                self.assertEqual((output / rel).read_bytes(), body)
                self.assertEqual(rows[rel]['sha256'], sha256(body).hexdigest())
            (output / rel).write_bytes(b'BNTX-corrupt')
            self.assertNotEqual(subprocess.run(cmd + ['--check'], cwd=temp, env=env, capture_output=True).returncode, 0)

    def test_truncated_image(self):
        with tempfile.TemporaryDirectory() as temp:
            image = Path(temp) / 'fixture.img'
            image.write_bytes(directory_image({'synthetic': b'hello'})[:-1])
            with self.assertRaises(ValueError):
                index_romfs(image)

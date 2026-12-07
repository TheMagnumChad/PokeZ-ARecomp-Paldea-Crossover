"""Lead-thread mount of W12's w12-sv-pokemon mod into a private QA data dir (for TR-W17-2; W17 mounts after it).

The mod is about 63,000 files / 2.7 GB on the same D: volume, so files are hard-linked (no data copied, nothing in
the W12 folder changes). The one file W17 rewrites, the personal array, is a real byte copy so W17's slot-2 patch
lands only in the QA copy. Nothing is deleted."""
import os
import json
from pathlib import Path
import shutil

from sv_source import fixture_or_selected
from W12_mount import guard

SV_SOURCE = fixture_or_selected()
SOURCE = SV_SOURCE.workspace(Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12')) / 'mods/w12-sv-pokemon'
REAL_COPY = {'romfs/avalon/data/personal_array.bin'}


def mount(data):
    if SV_SOURCE.game:
        manifest = json.loads((SOURCE / 'overlay-manifest.json').read_bytes())
        if manifest.get('sv_identity') != SV_SOURCE.identity():
            raise ValueError('W12 model layer belongs to a different SV source')
    target = Path(data) / 'mods' / SOURCE.name
    if target.exists():
        raise ValueError('w12-sv-pokemon already mounted')
    guard(target)           # later in-process writes to a linked file copy it first
    if os.environ.get('VP_JUNCTION') == '1':   # VP (opt-in after the 12-02 incident): one junction instead of ~114k hard links (VP_junction.py)
        import VP_junction as J
        J.guard(data)                            # copy-on-write: writes never reach SOURCE through the junction
        J.junction(target, SOURCE)
        for rel in REAL_COPY:
            t = target / rel
            t.unlink()                           # (the guard splits the junctions above it first)
            shutil.copyfile(SOURCE / rel, t)
        personal = target / 'romfs/avalon/data/personal_array.bin'
        if personal.exists() and os.stat(personal).st_nlink != 1:
            raise ValueError('personal array must be a private copy')
        return {'files': len(J.listing(SOURCE)), 'junction': str(SOURCE)}
    count = 0
    for root, _, files in os.walk(SOURCE):
        rel_root = Path(root).relative_to(SOURCE)
        (target / rel_root).mkdir(parents=True, exist_ok=True)
        for name in files:
            rel = (rel_root / name).as_posix()
            if rel in REAL_COPY:
                shutil.copyfile(Path(root) / name, target / rel_root / name)
            else:
                os.link(Path(root) / name, target / rel_root / name)
            count += 1
    personal = target / 'romfs/avalon/data/personal_array.bin'
    if personal.exists() and os.stat(personal).st_nlink != 1:
        raise ValueError('personal array must be a private copy')
    return {'files': count}

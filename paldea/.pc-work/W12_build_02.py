"""W12: build the sealed w12-sv-pokemon-02 next to the sealed w12-sv-pokemon (slot job: ~5.1 GB read + ~5.2 GB
written on D:, Blender's Python for the forms step). The -01 folder is only read, never written.

  1. copy   every file of w12-sv-pokemon's overlay-manifest (pinned SHA-256 90fd765b...) into mods/w12-sv-pokemon-02,
            hashing each source body against its manifest row while copying (a changed source stops the job);
  2. forms  W12_MOD=w12-sv-pokemon-02 Blender W12_remap_forms.py --ride: the 7 forms past #1010 under their slots
            (832-1..3, 796-1..2, 793-1, 788-1) and the Koraidon/Miraidon ride builds 998-1..4 / 999-1..4
            (pm1102_12_00 / pm1103_12_00 with their SV ride clips) for W8; must report 15/15 ok;
  3. icons  W12_bake_icons.py --mod w12-sv-pokemon-02: AR's 982 verified real icons (icons-ar-01, manifest
            1a41dc05...), including the 7 forms;
  4. seal   W12_mount.seal('w12-sv-pokemon-02') -> overlay-manifest.json; receipt build-02-receipt.json.
W16 needs no new overlay: regenerated into overlay-02 on 2026-11-30 it was byte-identical (1375 files) and already
holds records for all 15 new keys. Spawn time rules are per edition (spawn-conditions-02-<edition>.json).
Log: private/w12/build-02.log. Resumable: `--resume` skips a finished copy (marker file) and re-runs steps 2-4 on
a fresh copy only if step 2 had not started; otherwise delete mods/w12-sv-pokemon-02 and start again.
Tera Python. Usage: W12_build_02.py [--resume]
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W12_mount  # noqa: E402

SV_SOURCE = W12_mount.SOURCE
PRIVATE = W12_mount.MODS.parent
SRC = PRIVATE / 'mods' / 'w12-sv-pokemon'
NAME = 'w12-sv-pokemon-02'
DST = PRIVATE / 'mods' / NAME
SRC_MANIFEST_SHA = '90fd765b72f1f8592b75f01d5f7b385feb32339d9d4441b54286bcc6d9cbc6dd'
BLENDER = r'D:\Games\Paldea\pc-agent-20261114\private\tools\blender-4.5.16-windows-x64\4.5\python\bin\python.exe'
LOG = PRIVATE / 'build-02.log'
COPIED = DST / '.copy-done'
FORMS_STARTED = DST / '.forms-started'
FORMS_REPORT = PRIVATE / ('species-remap-forms-%s.json' % NAME)


def log(msg):
    line = '%s %s' % (time.strftime('%Y-%m-%dT%H:%M:%S'), msg)
    print(line, flush=True)
    with LOG.open('a', encoding='utf-8') as f:
        f.write(line + '\n')


def copy(rows, digest):
    done = 0
    for row in rows:
        body = (SRC / row['relative_file']).read_bytes()
        if len(body) != row['size'] or sha256(body).hexdigest() != row['sha256']:
            raise SystemExit('source changed: ' + row['relative_file'])
        target = DST / row['relative_file']
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
        done += 1
        if done % 10000 == 0:
            log('copy %d/%d' % (done, len(rows)))
    COPIED.write_text(digest, encoding='utf-8')
    log('copy done: %d files' % done)


def run(cmd, env=None):
    log('run ' + ' '.join(str(c) for c in cmd[1:]))
    p = subprocess.run(cmd, cwd=str(HERE), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    with LOG.open('a', encoding='utf-8') as f:
        f.write(p.stdout[-20000:] + p.stderr[-8000:])
    if p.returncode:
        raise SystemExit('step failed (%d): %s' % (p.returncode, cmd[2]))
    return p.stdout


def main(argv):
    resume = '--resume' in argv
    if DST.exists() and not resume:
        raise SystemExit('%s exists; use --resume or remove it' % DST)
    if resume and FORMS_STARTED.exists():
        raise SystemExit('the forms step had started on this copy; remove %s and start again' % DST)
    raw = (SRC / 'overlay-manifest.json').read_bytes()
    manifest = json.loads(raw)
    digest = sha256(raw).hexdigest()
    if (manifest.get('sv_identity') != SV_SOURCE.identity()
            or (not SV_SOURCE.game and digest != SRC_MANIFEST_SHA)):
        raise SystemExit('W12 -02 requires a sealed W12 base from the same SV source')
    log('start build %s' % NAME)
    if not COPIED.exists():
        copy(manifest['files'], digest)
    elif COPIED.read_text(encoding='utf-8') != digest:
        raise SystemExit('The W12 base changed after the -02 copy')
    FORMS_STARTED.write_text('1', encoding='utf-8')
    env = dict(os.environ, W12_MOD=NAME)
    run([BLENDER, '-B', 'W12_remap_forms.py', '--ride'], env)
    forms = json.loads(FORMS_REPORT.read_text(encoding='utf-8'))['forms']
    if not forms or (not SV_SOURCE.game and len(forms) != 15) or not all(v.get('ok') for v in forms.values()):
        raise SystemExit('forms step: %d/%d ok' % (sum(1 for v in forms.values() if v.get('ok')), len(forms)))
    icons = json.loads(run([sys.executable, '-B', 'W12_bake_icons.py', '--mod', NAME]).strip().splitlines()[-1])
    if not icons.get('ok'):
        raise SystemExit('icons step failed')
    for marker in (COPIED, FORMS_STARTED):
        marker.unlink()
    sealed = W12_mount.seal(NAME)
    receipt = {'mod': NAME, 'from': {'mod': 'w12-sv-pokemon', 'manifest_sha256': digest},
               'forms': {k: {'slot_form': v['slot_form'], 'stem': v.get('stem'), 'host': v.get('host'),
                             'ride_anims_added': v.get('ride_anims_added')} for k, v in forms.items()},
               'icons': icons, 'sealed': sealed,
               'w16': 'unchanged: overlay manifest 1b16441ed520c7fc... (regenerated 1375/1375 identical)',
               'spawn_conditions': ['spawn-conditions-02-violet.json', 'spawn-conditions-02-scarlet.json']}
    if SV_SOURCE.game:
        receipt.update(sv_identity=SV_SOURCE.identity(),
                       w16='Separate W16 overlay from the selected source',
                       spawn_conditions=[f'spawn-conditions-02-{SV_SOURCE.edition}.json'])
    (PRIVATE / 'build-02-receipt.json').write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    log('sealed %s: %d files, %d bytes, manifest %s' % (NAME, sealed['files'], sealed['bytes'], sealed['manifest_sha256']))
    log('end')


if __name__ == '__main__':
    main(sys.argv)

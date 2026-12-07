"""BD restage + rerun against the current p1_wrld stage (fresh revision ao-spawn-03, fresh run label bd-poco-v03).

Why: BD's sealed stage w5/ao-spawn-02-violet pins W4 p1_wrld manifest 31406b..., but p1_wrld was restaged at
2026-11-30 00:13 (a106be...). BD_poco_run.preflight therefore refuses it. The sealed ao-spawn-02 stage is left as is.

  RR_bd_restage.py stage    slot job, AFTER unified-za-w4v-restore-st01: runs AO_build_spawns.py ao-spawn-03 --edition
                            violet (same fixture-mode Violet build as BD's ao-spawn-02; writes private/w5/ao-spawn-03-violet,
                            both the poco and the world layer), then writes RR_bd-poco-v03.json = BD_poco_control.json with
                            the new label and the new sealed poco manifest SHA. Refuses if either already exists.
  RR_bd_restage.py check    static BD preflight on the new stage (BD_poco_run --check with the new label/root/control)
  RR_bd_restage.py run      lead slot only: BD_poco_run --run with the new label/root/control (hidden, muted, private save)
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

REVISION = 'ao-spawn-03'
LABEL = 'bd-poco-v03'
CONTROL = HERE / f'RR_{LABEL}.json'
W4_MANIFEST = Path('D:/Games/Paldea/pc-agent-20261114/private/claude2/w4-staging/p1_wrld/overlay/overlay-manifest.json')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage():
    from AC_build_spawns import OUTPUT
    dest = OUTPUT / f'{REVISION}-violet'
    if dest.exists() or CONTROL.exists():
        raise FileExistsError(f'{dest} or {CONTROL} already exists: pick a fresh revision/label')
    w4_sha = sha(W4_MANIFEST)
    print(json.dumps({'w4_p1_wrld_manifest_sha256': w4_sha}), flush=True)
    # SceneLayers.prepare() inside AO re-checks both W4 root scenes against this manifest, so a damaged
    # (un-restored) p1_wrld stops the build before anything is renamed into place.
    subprocess.run([sys.executable, '-B', str(HERE / 'AO_build_spawns.py'), REVISION, '--edition', 'violet'],
                   cwd=HERE, check=True)
    plan = json.loads((dest / 'AO_spawn_plan.json').read_bytes())
    poco = plan['layers']['ao-w5-violet-poco']
    manifest = dest / 'ao-w5-violet-poco' / 'overlay-manifest.json'
    if sha(manifest) != poco['sha256'] or json.loads(manifest.read_bytes())['w4_manifest_sha256'] != w4_sha:
        raise ValueError('New BD poco layer does not match its plan or the current p1_wrld manifest')
    control = json.loads((HERE / 'BD_poco_control.json').read_bytes())
    control['label'] = LABEL
    control['bd_poco_ingredient'] = {'manifest_sha256': poco['sha256']}
    with CONTROL.open('x', encoding='utf-8') as f:
        f.write(json.dumps(control, indent=2) + '\n')
    print(json.dumps({'stage': str(dest), 'poco_manifest_sha256': poco['sha256'], 'control': str(CONTROL)}), flush=True)
    return 0


def bd_with_new_paths():
    import BD_poco_run as bd   # same module object the QA runner imports for the bd_poco_ingredient layer
    from AC_build_spawns import OUTPUT
    bd.LABEL, bd.CONTROL = LABEL, CONTROL
    bd.ROOT = OUTPUT / f'{REVISION}-violet' / bd.MOD
    return bd


if __name__ == '__main__':
    mode = sys.argv[1:] and sys.argv[1]
    if mode == 'stage':
        raise SystemExit(stage())
    if mode in ('check', 'run'):
        bd = bd_with_new_paths()
        sys.argv = [sys.argv[0], f'--{mode}']
        raise SystemExit(bd.main())
    raise SystemExit(__doc__)

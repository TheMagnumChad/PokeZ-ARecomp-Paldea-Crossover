"""VQ81: rebase the superseded queue specs (guest import > 4,095 MB on a pre-mh-75 host) in place.

  VQ_rebase_queue.py --plan     (re)write D:/Games/Paldea/temp/vq/queue-superseded.txt with a 'target' column
                                 (pc6gb | stock); the lead may edit that column (veto) before --apply
  VQ_rebase_queue.py --dry      show what --apply would change, per row (no writes)
  VQ_rebase_queue.py --apply    do it (only after the lead says XN has finished)

Targets:
  pc6gc  VH specs: base vhn-g-9746a72cee (run2.py + a byte-identical copy of the plan in its snapshot), VP_TEST_HOST
         za-mh-75, VH_EXTRA memory entries (wh-overlay|*, vy26-lift|*, vq-wh-*) replaced by vq-wh-pc.json|pc6gc,
         LARECOMP_APP_MEMORY_MB 6336.
  stock  memory entries and LARECOMP_APP_MEMORY_MB removed (import 3,221 MB: the skinning fallback reaches it on any
         host), host unchanged; VH specs also move to base 9746a72cee. Non-VH specs: only the env memory key.
Every other key, label, plan content, captures and the order of the other VH_EXTRA entries stay as they are.
Safeguards (--apply): skip a label with a run dir; skip the first three spec lines of lead-q2.txt (re-read per spec);
.pre-mh75 backup beside the spec (kept if it exists); read-modify-write with a re-read just before an atomic replace
(retried up to 3 times if another helper - XN - changed the file in between); then dry proof (mh-75 as is),
BF_spec_lint --deep, VY_preflight, VY_layer_collide on the new file; any failure restores the backup unless the file
changed again meanwhile (then it is reported, not touched).
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
P = 'D:/Games/Paldea/pc-agent-20261114/private/'
QUEUE = Path('D:/Games/Paldea/temp/lead-q2.txt')
TABLE = Path('D:/Games/Paldea/temp/vq/queue-superseded.txt')
B = '9746a72cee'   # (VQ81: fe3930da70 + PROF_SVC, KLOCK_FAST, XP VK_* switches, APP_MEMORY_MB <= 11264)
SNAP = Path(f'D:/Games/Paldea/temp/vh/snap-{B}')
PC, PC_MB = P + 'vq-wh-pc/vq-wh-pc.json|pc6gc', '6336'   # (VQ81: pc6gc = pc6gb + Physics 576, app 6336)
WAIT_XT = {f'vhn-{x}' for x in '94hd 94hn 94wg 91xe 91xd 91xa 91xl 93se 93ne 92gn 92gv 95ln'.split()}  # XT trims plans
ON_MH75 = {'vhn-90h', 'vhn-90h5', 'vhn-90p2', 'vhn-85vp', 'vhn-89h2', 'vhn-89h3', 'vhn-89h4', 'vhn-91xs1', 'vhn-88hc1',
           'vhn-88hc2', 'vhn-85c2', 'vhn-86c2', 'vhn-85g2', 'vhn-121p', 'vhn-121q'}
KEEP = {'vhn-83dbg': 'debug-frame twin of 83b: must keep 83b memory/host so the draw classes compare'}
FORCE_PC = {'vhn-90x': 'judges Pokemon visuals (W12 config A/B)', 'vhn-87m': 'judges Pokemon materials / glow',
            **{f'vhn-{x}': 'lead VQ83: XT wild Paldea + first-areas teaser, pc6gc' for x in ('94hd4', '94hn4', '94wg4')}}
GFAST_ON = '--gfast-all' in sys.argv   # VQ90: add LARECOMP_GFAST_ALL=1 (lead default on mh-75) except the A/B runs on it
GFAST_AB = {'vhn-91f0', 'vhn-91fg', 'vhn-91fc'}
RT_ON = '--rt-on' in sys.argv   # VQ83: drop LARECOMP_RENDER_THREAD (=0 was a planes workaround) once 90h passes with it on
STOCK_WORDS = re.compile(r'cr(y|ies)\b|wwise|audio|bgm|music|sound|glow|stained|spawn|banner|place ?name|fall\b|dex', re.I)
MEM = ('wh-overlay/', 'vy26-lift/', 'vq-wh-')


def queue_specs():
    q = QUEUE.read_text(encoding='utf-8').splitlines()
    hold = next((i for i, l in enumerate(q) if l.strip() == 'HOLD'), len(q))
    return [(i + 1, l.strip()) for i, l in enumerate(q[:hold]) if l.strip().endswith('.json') and not l.strip().startswith('#')]


def superseded(s):
    e = s.get('env', {})
    host = e.get('VP_TEST_HOST') or 'za-mh-69'
    m = re.search(r'mh-(\d+)', host)
    return int(e.get('LARECOMP_APP_MEMORY_MB') or 3285) - 64 > 4095 and (int(m[1]) if m else 0) < 75


def is_vh(s):
    return s['command'][-2].replace('\\', '/').endswith('/run2.py') and '/temp/vh/snap-' in s['command'][-2].replace('\\', '/')


def choose(s):
    if not is_vh(s):
        return 'stock', 'non-VH runner: only the env memory key'
    ex = s['env'].get('VH_EXTRA', '')
    if 'vy25-scenery' in ex or 'vy26-lift' in ex or re.search(r'(fps|pace|profile|heap|lift|memory|shaders?|perf)', s.get('purpose', ''), re.I):
        return 'pc6gc', 'forced scenery / perf / memory: needs the large pools'
    if STOCK_WORDS.search(s.get('purpose', '')):
        return 'stock', 'measures audio / scenery / spawns / text only: stock memory reaches on any host'
    return 'pc6gc', 'teaser / characters: pc6gc on mh-75 (closest to plus2g)'


def rebased(s, target):
    s = json.loads(json.dumps(s))
    e = s['env']
    ex = [x for x in e.get('VH_EXTRA', '').split(';') if x and not any(m in x for m in MEM)]
    if is_vh(s):
        plan = Path(s['command'][-1])
        s['command'][-2] = (SNAP / 'run2.py').as_posix()
        s['command'][-1] = (SNAP / plan.name).as_posix()
        e['VH_OVERLAY'] = f'vhn-g-{B}'
    if target in ('pc6gb', 'pc6gc'):
        ex.append(PC)
        e['LARECOMP_APP_MEMORY_MB'] = PC_MB
        e['VP_TEST_HOST'] = 'za-mh-75'
    else:
        e.pop('LARECOMP_APP_MEMORY_MB', None)
    if 'VH_EXTRA' in e:
        e['VH_EXTRA'] = ';'.join(ex)
    if RT_ON:
        e.pop('LARECOMP_RENDER_THREAD', None)
    if GFAST_ON and e.get('VP_TEST_HOST') == 'za-mh-75' and s.get('label') not in GFAST_AB             and 'GFAST' not in s.get('purpose', '').upper():
        e.setdefault('LARECOMP_GFAST_ALL', '1')
    return s


def plan_table():
    rows = []
    for no, path in queue_specs():
        try:
            s = json.loads(Path(path).read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        lab = s.get('label') or Path(path).stem
        if lab in ON_MH75 or not superseded(s):
            continue
        target, why = choose(s)
        if lab in KEEP:
            target, why = 'skip', KEEP[lab]
        elif lab in WAIT_XT:
            target, why = 'wait-xt', 'XT trims its capture list; the rebase copies the plan into the new snapshot: wait, then set pc6gc/stock'
        elif lab in FORCE_PC:
            target, why = 'pc6gc', FORCE_PC[lab] + ': pc6gc on mh-75'
        rows.append((no, lab, path, target, why))
    TABLE.write_text('# VQ81 queue specs above HOLD with guest import > 4,095 MB on a pre-mh-75 host. Edit the target column '
                     '(pc6gc | stock | skip | wait-xt) to veto; VQ_rebase_queue.py --apply follows it.\n# line\tlabel\tspec\ttarget\twhy\n'
                     + ''.join('\t'.join(map(str, r)) + '\n' for r in rows), encoding='utf-8')
    return rows


def read_table():
    out = []
    for ln in TABLE.read_text(encoding='utf-8').splitlines():
        if ln.startswith('#') or not ln.strip():
            continue
        no, lab, path, target, why = ln.split('\t')[:5]
        out.append((lab, path, target))
    return out


def run(cmd):
    r = subprocess.run(cmd, cwd=str(HERE), capture_output=True, text=True, timeout=900)
    return r.returncode, (r.stdout + r.stderr)[-400:]


def checks(path, label):
    code, out = run([PY, '-B', 'D:/Games/Paldea/temp/vq/proof_env.py', path])
    for p in (P + f'unified-za-qa/{label}p', P + f'runs/{label}p'):
        shutil.rmtree(p, ignore_errors=True)
    for f in Path('D:/Games/Paldea/temp/vh').glob(f'snap-*/{label}p.json'):
        f.unlink()
    if 'STOPPED AT LAUNCH GUARD' not in out:
        return f'proof: {out[-200:]}'
    for cmd in (['BF_spec_lint.py', '--deep', path], ['VY_preflight.py', path]):
        code, out = run([PY, '-B', *cmd])
        if code or ('PASS' not in out and cmd[0] == 'VY_preflight.py'):
            return f'{cmd[0]}: {out[-200:]}'
    # layer collisions: fail only on NEW unreviewed ones (old layer sets already carry overlaps that ran, e.g. 84b: 5)
    def unreviewed(f):
        m = re.search(r'UNREVIEWED (\d+)', run([PY, '-B', 'VY_layer_collide.py', f])[1])
        return int(m[1]) if m else 0
    old_copy = Path(path + '.collide-old.json')
    shutil.copyfile(path + '.pre-mh75', old_copy)
    try:
        new, old = unreviewed(path), unreviewed(str(old_copy))
    finally:
        old_copy.unlink()
    if new > old:
        return f'VY_layer_collide: unreviewed collisions {old} -> {new}'
    return None


def apply_one(label, path, target, dry):
    spec = Path(path)
    if (Path(P) / 'runs' / label).exists() or (Path(P) / 'unified-za-qa' / label).exists():
        return 'skip: label has a run dir'
    if path in [p for _, p in queue_specs()[:3]]:
        return 'skip: in the first three queue lines'
    for attempt in range(3):
        before = spec.read_bytes()
        s = json.loads(before)
        new = rebased(s, target)
        if new == s:                               # VQ90: already rebased (a re-run after a stop): nothing to do
            return 'no change (already rebased)'
        diff = {k: (s['env'].get(k), new['env'].get(k)) for k in set(s['env']) | set(new['env']) if s['env'].get(k) != new['env'].get(k)}
        if dry:
            short = {k: (str(a)[-60:] if a else a, str(b)[-60:] if b else b) for k, (a, b) in diff.items() if k != 'VH_EXTRA'}
            return f'would set {short}' + (' + VH_EXTRA memory entry swapped' if 'VH_EXTRA' in diff else '')
        if is_vh(new):
            src = Path(s['command'][-1])
            dst = Path(new['command'][-1])
            if dst != src and not dst.exists():
                shutil.copyfile(src, dst)
        bak = spec.with_name(spec.name + '.pre-mh75')
        if not bak.exists():
            bak.write_bytes(before)
        tmp = spec.with_name(spec.name + '.vq-tmp')
        tmp.write_text(json.dumps(new, indent=1), encoding='utf-8')
        if spec.read_bytes() != before:            # XN (or anyone) changed it meanwhile: recompute from the new bytes
            tmp.unlink()
            continue
        os.replace(tmp, spec)
        written = spec.read_bytes()
        bad = checks(path, label)
        if bad:
            if spec.read_bytes() == written:
                shutil.copyfile(bak, spec)
                return f'RESTORED ({bad})'
            return f'FAILED and changed again since (not restored): {bad}'
        return f'ok -> {target}'
    return 'skip: the file kept changing (3 tries)'


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--plan']:
        for r in plan_table():
            print('\t'.join(map(str, r)))
    elif a and a[0] in ('--dry', '--apply') and set(a[1:]) <= {'--rt-on', '--gfast-all'}:
        a = a[:1]
        for lab, path, target in read_table():
            spec_now = json.loads(Path(path).read_text(encoding='utf-8'))
            trimmed = Path(spec_now['command'][-1] + '.pre-trim').exists() or Path(path + '.pre-trim').exists()
            if target == 'wait-xt' and trimmed:     # VQ82/83: XT trimmed its plan (backup beside the plan): re-plan now
                target, why = choose(json.loads(Path(path).read_text(encoding='utf-8')))
                target = 'pc6gc' if lab in FORCE_PC else target
                print(f'{lab}\twait-xt -> {target} (XT trim backup found; {why})', flush=True)
            if target in ('skip', 'wait-xt'):
                print(f'{lab}\t{target} (not touched)')
                continue
            print(f'{lab}\t{target}\t{apply_one(lab, path, target, a == ["--dry"])}', flush=True)
    else:
        raise SystemExit(__doc__)

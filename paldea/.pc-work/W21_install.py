"""W21: install-time pipeline the launcher runs on a player's machine.

One manifest (W21_steps.json) lists every build step with its dependencies, inputs, outputs and checks. This
orchestrator validates the two game copies through AY, resolves the steps for the selected edition and Compass
profile, runs the generators in dependency order with resumable receipts and JSON-line progress, verifies each
stage's manifest, and hands the final stack to the BR/CA composer (launcher tools/BH_stack.py).

  W21_install.py plan     [source] [profile] [--json]            what would be built, in order, with the disk estimate
  W21_install.py dry-run  [source] [profile] [--no-checks] [--only a,b] [--timeout S] [--deep] [--report PATH]
                          plan + stage-manifest verification + every step's existing read-only generator check,
                          run under the W21 guard (no compiler, flatc, Blender or game; no writes outside temp)
  W21_install.py status   [source] [profile]                     which steps are current, stale or missing
  W21_install.py install  [source] [profile] [--resume] [--only a,b] [--progress-file P] [--lead-slot]

  source:  --config <launcher JSON> [--launcher-root DIR]   (owned copies, validated by AY)
           --fixture                                         (retained Violet QA fixture, no owned identity)
  profile: --compass on|off (default on for Violet, off for Scarlet) [--compass-partial] (Scarlet only)

Static by design: plan, dry-run and status never start a game, native job, compiler or lock. install runs the
generators; in this workspace it refuses steps marked slot unless --lead-slot says the lead holds the native slot.
Nothing here packages game content: every output stays below the private root on D:.
"""
import argparse
from dataclasses import dataclass, field
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
STEPS = HERE / 'W21_steps.json'
GUARD = HERE / 'W21_guard'
SCRATCH = Path('D:/Games/Paldea/temp')          # shared scratch dir some readers use for temp files
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
LAUNCHER = Path('D:/Games/Paldea/PokeZ-ARecomp-Paldea-Crossover')
PY = sys.executable
LETTER = {'scarlet': 'A', 'violet': 'B'}
UNIFORM = {'scarlet': 'naranja', 'violet': 'uva'}
COMPASS_EDITIONS = {'violet'}          # W13: Compass 2.1.1.1 is a Violet mod
# BR roles the BH composer requires (tools/BH_stack.py LAYERS minus OPTIONAL) and W21's producers for them.
BH_REQUIRED = ('w12', 'w16', 'w17', 'w18', 'w19', 'w4', 'w5', 'w13', 'w7', 'w9', 'w10', 'w11', 'bb', 'launcher')
BH_OPTIONAL = ('w4-dlc1', 'w4-dlc2', 'w20', 'w6', 'w6c')
BH_STATIC_ROLES = {'launcher': 'launcher checkout (not a game-derived stage)', 'bb': 'BB map travel layer (not yet a W21 step)'}
SV_WARDROBE = {'shoes': 'school-shoes', 'socks': 'school-socks', 'hats': 'school-hats',
               'eyewear': 'eyewear', 'gloves': 'gloves'}


# ---------------------------------------------------------------------------------------------------- inputs

@dataclass
class Inputs:
    """The validated game pair (or the fixture) plus the Compass profile the steps resolve against."""
    edition: str
    fixture: bool
    compass: bool
    partial: bool
    notices: list = field(default_factory=list)
    sources: dict | None = None          # BH_stack.source_identity(za, sv): the exact identity the composer checks
    config: Path | None = None
    launcher: Path = LAUNCHER
    private: Path = PRIVATE
    sv_weather: bool = False
    sv_spawn_phase: bool = False
    sv_school_bags: bool = False
    sv_wardrobe: tuple = ()

    @property
    def sv_identity(self):
        return None if self.sources is None else {k: v for k, v in self.sources['sv'].items() if k != 'version'}

    def id24(self):
        return sha256(json.dumps(self.sv_identity, sort_keys=True).encode()).hexdigest()[:24]

    @property
    def profile(self):
        return 'compass' if self.compass else 'stock'

    def fingerprint(self):
        return {'edition': self.edition, 'fixture': self.fixture, 'profile': self.profile, 'partial': self.partial,
                'sources': self.sources}


def launcher_tools(launcher):
    tools = str(Path(launcher) / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


def resolve_inputs(args):
    """AY validation of both copies, edition detection and the Compass policy (W13 rules)."""
    notices = []
    launcher = Path(args.launcher_root or os.environ.get('AY_LAUNCHER_ROOT') or LAUNCHER)
    if args.fixture and args.config:
        raise SystemExit('Choose --config (owned copies) or --fixture, not both.')
    if args.fixture:
        edition, sources, config = 'violet', None, None
        notices.append('Fixture mode: the retained Violet image has no owned-copy identity; AY validation skipped.')
        if getattr(args, 'preview_edition', None):
            if args.command != 'plan':
                raise SystemExit('--preview-edition only lists a plan; it never checks or builds.')
            edition = args.preview_edition
            notices.append(f'Preview of the {edition} build list. Paths use fixture names; an owned copy is source-keyed.')
    else:
        config = Path(args.config or os.environ.get('AY_CONFIG') or launcher / 'crossover.local.json')
        sys.path.insert(0, str(HERE))
        from AY_game_paths import load_game_paths
        try:
            za, sv = load_game_paths(config, launcher)
        except (OSError, RuntimeError, ValueError) as error:
            raise SystemExit(f'Game folders: {error}')
        launcher_tools(launcher)
        from BH_stack import source_identity
        sources = source_identity(za, sv)
        edition = sv.edition
    wanted = {'on': True, 'off': False, None: edition in COMPASS_EDITIONS}[args.compass]
    partial = bool(args.compass_partial)
    if partial and edition in COMPASS_EDITIONS:
        notices.append('--compass-partial only applies to Scarlet; Violet applies the Compass delta strictly.')
        partial = False
    compass = wanted
    if wanted and edition not in COMPASS_EDITIONS and not partial:
        compass = False
        notices.append('Compass 2.1.1.1 is a Violet mod. Compass stays off for Scarlet; pass --compass-partial to '
                       'layer only the revalidated delta ops and record their coverage.')
    if partial and not wanted:
        partial = False
    private = Path(args.private_root or PRIVATE)
    return Inputs(edition, bool(args.fixture), compass, partial and compass, notices, sources, config, launcher, private,
                  getattr(args, 'sv_weather', False), getattr(args, 'sv_spawn_phase', False),
                  getattr(args, 'sv_school_bags', False), tuple(getattr(args, 'sv_wardrobe', None) or ()))


# ---------------------------------------------------------------------------------------------------- steps

def load_steps(path=STEPS):
    doc = json.loads(Path(path).read_text(encoding='utf-8'))
    steps = {s['id']: s for s in doc['steps']}
    if len(steps) != len(doc['steps']):
        raise ValueError('W21 manifest has duplicate step ids')
    for s in steps.values():
        missing = [d for d in s['depends'] if d not in steps]
        if missing:
            raise ValueError(f'{s["id"]} depends on unknown steps {missing}')
        step_env(s)
    return doc, steps


def topo_order(steps):
    """Kahn's algorithm with manifest order as the tie-break, so the listing is stable."""
    position = {sid: i for i, sid in enumerate(steps)}
    indegree = {sid: len(s['depends']) for sid, s in steps.items()}
    users = {sid: [] for sid in steps}
    for sid, s in steps.items():
        for d in s['depends']:
            users[d].append(sid)
    ready = sorted((sid for sid, n in indegree.items() if n == 0), key=position.get)
    order = []
    while ready:
        sid = ready.pop(0)
        order.append(sid)
        for u in users[sid]:
            indegree[u] -= 1
            if indegree[u] == 0:
                ready.append(u)
                ready.sort(key=position.get)
    if len(order) != len(steps):
        raise ValueError(f'W21 manifest has a dependency cycle among {sorted(set(steps) - set(order))}')
    return order


def active(step, inp):
    """Why a step is skipped for this edition/profile, or None when it runs."""
    if step.get('enabled') is False:
        return 'disabled (work in progress)'
    if step.get('sv_school_bags') and not inp.sv_school_bags:
        return 'optional (pass --sv-school-bags)'
    if (category := step.get('sv_wardrobe')) and category not in inp.sv_wardrobe:
        return f'optional (pass --sv-{SV_WARDROBE[category]})'
    if step.get('reference_only') and not inp.fixture:   # LB: generator has no owned-copy source adapter yet
        return 'reference-only generator (owned-copy adapter pending)'
    if step.get('opt_in_env') and os.environ.get(step['opt_in_env']) != '1':   # LB: optional producer, consumer falls back
        return f"optional (set {step['opt_in_env']}=1 to build)"
    if step.get('editions') and inp.edition not in step['editions']:
        return f'Unavailable for {inp.edition}'
    if step.get('compass') == 'only' and not inp.compass:
        return 'Compass profile off'
    if step.get('compass') == 'stock' and inp.compass:
        return 'Stock profile only'
    return None


def expand(value, inp, step):
    """Fill one argv template entry. Returns a list (some placeholders expand to zero or several args)."""
    ws = '' if inp.fixture else f'sv-sources/{inp.edition}-{inp.id24()}/'
    if value == '{fixture_flag}':
        return ['--fixture'] if inp.fixture else []
    if value == '{source_args}':
        return ['--reference'] if inp.fixture else ['--config', str(inp.config)]
    if value == '{config_args}':
        return [] if inp.fixture else ['--config', str(inp.config)]
    if value in ('{compass_flag}', '{profile_args}', '{partial_flag}'):
        table = step.get('args', {})
        if value == '{partial_flag}':
            return [expand_one(a, inp, ws) for a in table.get('compass_partial', [])] if inp.partial else []
        key = 'compass_partial' if inp.partial else inp.profile
        return [expand_one(a, inp, ws) for a in table.get(key, [])]
    if value == '{ch_stage}':
        return [f'{inp.profile}-03-gated']
    return [expand_one(value, inp, ws)]


def expand_one(value, inp, ws):
    out = (value.replace('{edition}', inp.edition).replace('{letter}', LETTER[inp.edition])
           .replace('{uniform}', UNIFORM[inp.edition]).replace('{profile}', inp.profile)
           .replace('{ao_suffix}', '-compass' if inp.compass else '')
           .replace('{w13_gifts_stage}', 'fixed-gifts-01' if inp.fixture else f'fixed-gifts-02-{inp.profile}')
           .replace('{private}', inp.private.as_posix()).replace('{ws}', ws))
    if '{w24_suffix}' in out:
        ready = (inp.private / 'w24/chars3g-full-02/ko-verified').is_file()
        out = out.replace('{w24_suffix}', '-full-02' if ready else '')
    while '{cache:' in out:
        start = out.index('{cache:')
        end = out.index('}', start)
        name = out[start + 7:end]
        out = out[:start] + (name if inp.fixture else f'{inp.edition}-{inp.id24()}') + out[end + 1:]
    return out


def commands(spec, inp, step):
    """Normalise build/check: None, one argv, or a list of argv lists."""
    if not spec:
        return []
    argvs = spec if isinstance(spec[0], list) else [spec]
    return [[part for v in argv for part in expand(v, inp, step)] for argv in argvs]


def outputs(step, inp):
    ws = '' if inp.fixture else f'sv-sources/{inp.edition}-{inp.id24()}/'
    picked = []
    for out in step.get('outputs', []):
        tag = out.get('profile')
        if tag and tag not in (inp.profile, inp.edition):
            continue
        picked.append({**out, 'path': inp.private / expand_one(out['path'], inp, ws)})
    return picked


def runtime_outputs(steps, inp):
    """Resolve the active ingredient inventory used by production handoff."""
    return {key: outputs(step, inp) for key, step in steps.items() if active(step, inp) is None}


def source_files(step):
    """Generator scripts and declared inputs whose bytes enter the step fingerprint."""
    names = {argv[0] for argv in commands(step.get('build'), _Probe(), step)} if step.get('build') else set()
    if step.get('builtin') == 'handoff':
        names.update(('W21_install.py', 'W21_runtime.py', 'W21_animation.py', 'W21_inventory.py',
                      'AL_town_stall.py', 'BI_items.py', 'CI_mesagoza_stage.py', 'FO_refcheck.py', 'W4_area_import.py'))
    return sorted({n for n in names if n.endswith('.py')} | set(step.get('sources', ())))


class _Probe:
    """Placeholder inputs for listing script names without a validated pair."""
    edition, fixture, compass, partial, profile, private, config = 'violet', True, True, False, 'compass', PRIVATE, None

    def id24(self):
        return '0' * 24


# ---------------------------------------------------------------------------------------------------- stage checks

def long_path(path):
    """Windows extended-length form: stage trees (W5 spawner scenes) go past the 260-character MAX_PATH."""
    text = os.path.abspath(os.fspath(path))
    prefix = '\\\\?\\'
    return Path(text if os.name != 'nt' or text.startswith(prefix) else prefix + text)


def tree_size(path):
    path = long_path(path)
    total, files = 0, 0
    if path.is_file():
        return path.stat().st_size, 1
    for root, _, names in os.walk(path):
        for n in names:
            try:
                total += os.stat(os.path.join(root, n)).st_size
                files += 1
            except OSError:
                pass
    return total, files


def manifest_inventory(manifest):
    """[(relative path, size or None, sha256 or None)] from the stage manifest shapes the generators write."""
    if not isinstance(manifest, dict):      # LB: a receipt may be a plain list (kn-03/fo-rooms.json): presence only
        return []
    files = manifest.get('files')
    rows = []
    if isinstance(files, list):
        for f in files:
            if isinstance(f, dict) and (f.get('relative_file') or f.get('path')):
                rows.append((f.get('relative_file') or f['path'], f.get('size', f.get('bytes')), f.get('sha256')))
    elif isinstance(files, dict):
        for name, f in files.items():
            if isinstance(f, dict):
                rows.append((name, f.get('size', f.get('bytes')), f.get('sha256')))
            elif isinstance(f, str) and len(f) == 64:
                rows.append((name, None, f))
    return rows


def verify_output(out, deep=False):
    """Presence, manifest parse, inventory sizes (and digests with deep). Returns a result dict."""
    path = out['path']
    res = {'path': str(path), 'exists': path.exists()}
    if out.get('pending'):
        res['pending'] = out['pending']
    if not path.exists():
        res['ok'] = False
        return res
    size, count = tree_size(path)
    res.update(bytes=size, files=count)
    receipt = out.get('manifest') or out.get('receipt')
    if not receipt:
        res['ok'] = True
        return res
    mpath = path / receipt
    if not mpath.is_file():
        res.update(ok=False, problem=f'missing {receipt}')
        return res
    try:
        manifest = json.loads(mpath.read_text(encoding='utf-8'))
    except ValueError as error:
        res.update(ok=False, problem=f'{receipt} does not parse: {error}')
        return res
    res['manifest_sha256'] = sha256(mpath.read_bytes()).hexdigest()
    res['sv_identity'] = manifest.get('sv_identity', 'absent') if isinstance(manifest, dict) else 'absent'
    if isinstance(manifest, dict):                # receipts that summarise several layers record per-layer errors
        errors = {k: str(v['error']).strip().splitlines()[-1][:200] for k, v in manifest.items()
                  if isinstance(v, dict) and v.get('error')}
        if errors:
            res['warnings'] = [f'{k}: {e}' for k, e in errors.items()]
    rows = manifest_inventory(manifest) if isinstance(manifest, dict) else []
    res['inventory'] = len(rows)
    if rows:
        base = find_base(path, rows, out.get('files_base'))
        bad = []
        for rel, want, digest in rows:
            f = long_path(base / rel)
            if not f.is_file():
                bad.append(f'missing {rel}')
            elif want is not None and f.stat().st_size != want:
                bad.append(f'size {rel}')
            elif deep and digest and sha256(f.read_bytes()).hexdigest() != digest:
                bad.append(f'sha256 {rel}')
            if len(bad) >= 5:
                break
        if bad:
            res['problem'] = bad
    res['ok'] = 'problem' not in res
    return res


def find_base(path, rows, hint=None):
    """Manifests key files relative to the stage, its romfs, or the single mod romfs below it."""
    candidates = [path / hint] if hint else []
    candidates += [path, path / 'romfs', *sorted(p / 'romfs' for p in (path / 'mods').glob('*') if (p / 'romfs').is_dir())]
    probe = rows[0][0]
    return next((c for c in candidates if (c / probe).is_file()), path)


# ---------------------------------------------------------------------------------------------------- checks

def check_write_paths(step, inp):
    """Report files a check is declared to rewrite: 'repo:<name>' in .pc-work, otherwise below the private root."""
    return [HERE / w[5:] if w.startswith('repo:') else inp.private / w for w in step.get('check_writes', [])]


def step_env(step):
    """HB: a step's own environment (string values only), applied to its build and check commands."""
    env = step.get('env') or {}
    if not all(isinstance(k, str) and isinstance(v, str) for k, v in env.items()):
        raise ValueError(f"{step['id']}: env values must be strings")
    return dict(env)


def run_check(argv, timeout, inp, extra_writes=(), guarded=True, step_vars=None):
    """One existing generator check, under the W21 guard unless the lead asked for --lead-checks.
    Returns (ok, seconds, exit code, tail of output)."""
    env = dict(os.environ, **(step_vars or {}))
    env['PYTHONPATH'] = os.pathsep.join(([str(GUARD)] if guarded else []) + [str(HERE)]
                                        + ([env['PYTHONPATH']] if env.get('PYTHONPATH') else []))
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    env['PYTHONIOENCODING'] = 'utf-8'
    env['W21_GUARD_ALLOW'] = os.pathsep.join([tempfile.gettempdir(), str(SCRATCH), *map(str, extra_writes)])
    env['W21_DUMP_AFTER'] = str(max(5, timeout - 20))
    if inp.fixture:
        env.pop('AY_CONFIG', None)
        env['BX_SV_FIXTURE'] = '1'
    else:
        env['AY_CONFIG'] = str(inp.config)
        env['AY_LAUNCHER_ROOT'] = str(inp.launcher)
        env.pop('BX_SV_FIXTURE', None)
    started = time.time()
    try:
        done = subprocess.run([PY, '-B', *argv], cwd=HERE, env=env, capture_output=True, text=True,
                              encoding='utf-8', errors='replace', timeout=timeout)
        code, text = done.returncode, (done.stdout + done.stderr)
    except subprocess.TimeoutExpired as error:
        code, text = 'timeout', f'{error.stdout or ""}{error.stderr or ""}'
    tail = '\n'.join(text.strip().splitlines()[-6:])[-1200:]
    return code == 0, round(time.time() - started, 1), code, tail


# ---------------------------------------------------------------------------------------------------- receipts

def wardrobe_tag(inp):
    if inp.edition != 'violet':
        return ''
    bits = int(getattr(inp, 'sv_school_bags', False))
    for i, category in enumerate(SV_WARDROBE, 1):
        if category in getattr(inp, 'sv_wardrobe', ()):
            bits |= 1 << i
    return f'c{bits:02x}' if bits else ''


def state_dir(inp):
    root = inp.private / 'w21' / ('fixture-violet' if inp.fixture else f'{inp.edition}-{inp.id24()}') / inp.profile
    return root / tag if (tag := wardrobe_tag(inp)) else root


def step_fingerprint(step, inp, upstream):
    scripts = {n: sha256((HERE / n).read_bytes()).hexdigest() if (HERE / n).is_file() else None for n in source_files(step)}
    body = {'step': step, 'inputs': inp.fingerprint(), 'scripts': scripts, 'upstream': upstream}
    if step['id'] == 'w24-npcs':
        body['cast_suffix'] = expand_one('{w24_suffix}', inp, '')
    return sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()


def read_receipt(inp, sid):
    path = state_dir(inp) / 'receipts' / f'{sid}.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None


def write_receipt(inp, sid, body):
    path = state_dir(inp) / 'receipts' / f'{sid}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(body, indent=1, default=str), encoding='utf-8')
    os.replace(tmp, path)


def statuses(steps, order, inp):
    """current | stale (fingerprint differs: a game copy, profile, script or upstream changed) | missing | skipped."""
    result, prints = {}, {}
    for sid in order:
        step = steps[sid]
        why = active(step, inp)
        if why:
            result[sid] = ('skipped', why)
            continue
        upstream = {d: prints.get(d) for d in step['depends']}
        prints[sid] = step_fingerprint(step, inp, upstream)
        receipt = read_receipt(inp, sid)
        if receipt is None:
            result[sid] = ('missing', None)
        elif receipt.get('fingerprint') != prints[sid]:
            result[sid] = ('stale', 'inputs, profile, generator or an upstream step changed')
        else:
            result[sid] = ('current', receipt.get('finished'))
    return result, prints


# ---------------------------------------------------------------------------------------------------- reports

class Progress:
    """JSON lines on stdout and, for the launcher, appended to --progress-file."""

    def __init__(self, path=None, quiet=False):
        self.path, self.quiet = (Path(path) if path else None), quiet

    def emit(self, **event):
        event = {'t': round(time.time(), 1), **event}
        line = json.dumps(event, default=str)
        if not self.quiet:
            print(line, flush=True)
        if self.path:
            with self.path.open('a', encoding='utf-8') as stream:
                stream.write(line + '\n')


def plan(steps, order, inp, measure=True):
    rows, total_bytes, total_seconds = [], 0, 0
    for i, sid in enumerate(order, 1):
        step = steps[sid]
        why = active(step, inp)
        outs = outputs(step, inp)
        measured = []
        for o in outs:
            size = None
            if measure and o['path'].exists():
                size = manifest_bytes(o) or tree_size(o['path'])[0]
            measured.append({'path': str(o['path']), 'bytes': size, 'pending': o.get('pending')})
        est = sum(m['bytes'] or 0 for m in measured)
        if not why:
            total_bytes += est
            total_seconds += step.get('est_seconds', 0)
        rows.append({'n': i, 'id': sid, 'workstream': step['workstream'], 'title': step['title'],
                     'skip': why, 'depends': step['depends'], 'tools': step.get('tools', []),
                     'slot': bool(step.get('slot')), 'role': step.get('role'), 'edition_logic': step.get('edition'),
                     'build': commands(step.get('build'), inp, step), 'check': commands(step.get('check'), inp, step),
                     'env': step_env(step),
                     'outputs': measured, 'est_bytes': est, 'est_seconds': step.get('est_seconds', 0)})
    return {'edition': inp.edition, 'fixture': inp.fixture, 'profile': inp.profile, 'compass_partial': inp.partial,
            'notices': inp.notices, 'private_root': str(inp.private), 'steps': rows,
            'disk_estimate_bytes': total_bytes, 'time_estimate_seconds': total_seconds,
            'tools_needed': sorted({t for r in rows if not r['skip'] for t in r['tools']}),
            'bh_roles': bh_coverage(steps, inp)}


def manifest_bytes(out):
    """Sum of the stage inventory sizes when the manifest lists them (fast for 100k-file stages)."""
    receipt = out.get('manifest')
    path = out['path'] / receipt if receipt else None
    if not path or not path.is_file():
        return None
    try:
        rows = manifest_inventory(json.loads(path.read_text(encoding='utf-8')))
    except ValueError:
        return None
    if not rows or any(size is None for _, size, _ in rows):
        return None
    return sum(size for _, size, _ in rows) + path.stat().st_size


def bh_coverage(steps, inp):
    produced = {}
    for sid, s in steps.items():
        if s.get('role') and not active(s, inp):
            produced.setdefault(s['role'], []).append(sid)
    table = {}
    for role in BH_REQUIRED + BH_OPTIONAL:
        table[role] = {'required': role in BH_REQUIRED, 'steps': produced.get(role, []),
                       'note': BH_STATIC_ROLES.get(role)}
    table['unassigned_steps'] = sorted(sid for sid, s in steps.items() if not s.get('role') and not s.get('builtin')
                                       and not active(s, inp))
    return table


def human(n):
    for unit in ('B', 'KB', 'MB', 'GB', 'TB'):
        if n < 1024 or unit == 'TB':
            return f'{n:.1f} {unit}' if unit != 'B' else f'{n} B'
        n /= 1024


def print_plan(p):
    print(f"W21 plan: {p['edition']} ({'retained fixture' if p['fixture'] else 'owned copy'}), profile {p['profile']}"
          f"{' (partial)' if p['compass_partial'] else ''}, private root {p['private_root']}")
    for n in p['notices']:
        print('  note:', n)
    for r in p['steps']:
        flag = f"skip: {r['skip']}" if r['skip'] else ('slot' if r['slot'] else '')
        print(f"{r['n']:>3}. {r['id']:<22} {r['workstream']:<6} {human(r['est_bytes']):>10}  {flag}")
        for argv in r['build']:
            print('       build:', ' '.join(argv))
        for argv in r['check']:
            print('       check:', ' '.join(argv))
    print(f"Disk estimate {human(p['disk_estimate_bytes'])} (sizes of the current stages); time estimate "
          f"{p['time_estimate_seconds'] / 3600:.1f} h; tools {', '.join(p['tools_needed'])}")


# ---------------------------------------------------------------------------------------------------- commands

def cmd_plan(args, steps, order, inp):
    p = plan(steps, order, inp)
    print(json.dumps(p, indent=1, default=str) if args.json else '', end='')
    if not args.json:
        print_plan(p)
    return 0


def report_check(sid, argv, result):
    ok, secs, code, tail = result
    print(f"  check {sid}: {' '.join(argv)} -> {'ok' if ok else 'FAIL ' + str(code)} ({secs}s)", flush=True)
    if not ok:
        print('    ' + tail.replace('\n', '\n    '), flush=True)
    return result


def cmd_dry_run(args, steps, order, inp):
    only = set(args.only.split(',')) if args.only else None
    p = plan(steps, order, inp)
    if not args.json:
        print_plan(p)
    results, failed = {}, []
    jobs = []
    if not args.no_checks:
        for r in p['steps']:
            if (only and r['id'] not in only) or r['skip'] or steps[r['id']].get('builtin'):
                continue
            jobs += [(r['id'], tuple(argv)) for argv in r['check']]
    done = {}
    if jobs:
        from concurrent.futures import ThreadPoolExecutor, as_completed
        lead_only = [j for j in jobs if steps[j[0]].get('check_tools') and not args.lead_checks]
        for sid, argv in lead_only:                   # starts flatc/texconv: a lead job, never a static check
            done[(sid, argv)] = 'lead-only'
            print(f"  check {sid}: {' '.join(argv)} -> lead-only (starts {', '.join(steps[sid]['check_tools'])})")
        jobs = [j for j in jobs if j not in lead_only]
        heavy = [j for j in jobs if steps[j[0]].get('slot')]
        light = [j for j in jobs if j not in heavy]

        def launch(sid, argv):
            step = steps[sid]
            return run_check(list(argv), args.timeout, inp, check_write_paths(step, inp),
                             guarded=not (args.lead_checks and step.get('check_tools')), step_vars=step_env(step))
        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            futures = {pool.submit(launch, sid, argv): (sid, argv) for sid, argv in light}
            for future in as_completed(futures):
                sid, argv = futures[future]
                done[(sid, argv)] = report_check(sid, argv, future.result())
        for sid, argv in heavy:                       # slot-sized checks run one at a time (memory and CPU)
            done[(sid, argv)] = report_check(sid, argv, launch(sid, argv))
    for r in p['steps']:
        sid = r['id']
        if only and sid not in only:
            continue
        step = steps[sid]
        entry = {'skip': r['skip']}
        if r['skip'] or step.get('builtin'):
            results[sid] = entry
            continue
        entry['stage'] = [verify_output(o, deep=args.deep) for o in outputs(step, inp)]
        stage_ok = all(s['ok'] or s.get('pending') for s in entry['stage'])
        entry['checks'] = []
        if not args.no_checks:
            for argv in r['check']:
                if done[(sid, tuple(argv))] == 'lead-only':
                    entry['lead_only_checks'] = entry.get('lead_only_checks', []) + [argv]
                    continue
                ok, secs, code, tail = done[(sid, tuple(argv))]
                entry['checks'].append({'argv': argv, 'ok': ok, 'code': code, 'seconds': secs, 'tail': tail})
        entry['verified_by'] = ('generator check + stage manifest' if entry['checks'] else
                                f"stage manifest (generator check is lead-only: starts {', '.join(step['check_tools'])})"
                                if entry.get('lead_only_checks') else 'stage manifest (no read-only generator check)')
        known = step.get('known_check_failure')
        for c in entry['checks']:
            if not c['ok'] and known and known.split(' (')[0] in c['tail']:
                c['known_failure'] = known          # pre-existing, recorded upstream; reported, not hidden
        entry['ok'] = stage_ok and all(c['ok'] or c.get('known_failure') for c in entry['checks'])
        if not entry['ok']:
            failed.append(sid)
        results[sid] = entry
        if not args.json:
            pend = [s['pending'] for s in entry['stage'] if s.get('pending') and not s['ok']]
            warn = [w for s in entry['stage'] for w in s.get('warnings', [])]
            known = [c['known_failure'] for c in entry['checks'] if c.get('known_failure')]
            state = 'ok' if entry['ok'] else 'FAIL'
            print(f"  {sid:<22} {state:<5} {entry['verified_by']}{'; pending: ' + '; '.join(pend) if pend else ''}"
                  f"{'; stage warning: ' + '; '.join(warn) if warn else ''}{'; known check failure: ' + '; '.join(known) if known else ''}")
    warnings = {sid: [w for st in e.get('stage', []) for w in st.get('warnings', [])]
                + [c['known_failure'] for c in e.get('checks', []) if c.get('known_failure')] for sid, e in results.items()}
    warnings = {sid: w for sid, w in warnings.items() if w}
    report = {'plan': p, 'results': results, 'failed': failed, 'warnings': warnings, 'checked': not args.no_checks}
    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=1, default=str), encoding='utf-8')
    if args.json:
        print(json.dumps(report, indent=1, default=str))
    else:
        print(f"Dry run: {len(results)} steps, {len(failed)} failed{': ' + ', '.join(failed) if failed else ''}, "
              f"{len(warnings)} with warnings{': ' + ', '.join(warnings) if warnings else ''}")
    return 1 if failed else 0


def cmd_status(args, steps, order, inp):
    table, _ = statuses(steps, order, inp)
    stale = [sid for sid, (state, _) in table.items() if state in ('stale', 'missing')]
    out = {'state_dir': str(state_dir(inp)), 'steps': {sid: {'state': s, 'detail': d} for sid, (s, d) in table.items()},
           'rebuild': stale}
    print(json.dumps(out, indent=1, default=str))
    return 0


def cmd_install(args, steps, order, inp, runner=None):
    """Run generators in order. Resumable: a step whose receipt fingerprint matches and whose outputs verify is kept.
    A changed game copy, profile, generator or upstream receipt changes the fingerprint and reruns that step and every
    step after it that depends on it."""
    runner = runner or run_build
    progress = Progress(args.progress_file, quiet=args.json)
    only = set(args.only.split(',')) if args.only else None
    if inp.private.resolve() != PRIVATE.resolve() and not args.relocatable:
        raise SystemExit('The generators still write below the fixed private root; a different --private-root needs '
                         'the W21 relocation migration (see W21_install_pipeline.md).')
    table, prints = statuses(steps, order, inp)
    work = [sid for sid in order if table[sid][0] != 'skipped' and (not only or sid in only)]
    total = sum(steps[s].get('est_seconds', 1) for s in work) or 1
    done_weight = 0
    progress.emit(event='start', steps=len(work), edition=inp.edition, profile=inp.profile, partial=inp.partial,
                  notices=inp.notices)
    for i, sid in enumerate(work, 1):
        step = steps[sid]
        weight = step.get('est_seconds', 1)
        state, _ = table[sid]
        outs = outputs(step, inp)
        if args.resume and state == 'current' and all(verify_output(o)['ok'] for o in outs):
            done_weight += weight
            progress.emit(event='skip', step=sid, index=i, total=len(work), reason='current',
                          fraction=round(done_weight / total, 4))
            continue
        if step.get('slot') and not args.lead_slot and inp.private.resolve() == PRIVATE.resolve():
            progress.emit(event='blocked', step=sid, reason='heavy step needs the native slot here; rerun with --lead-slot')
            return 2
        progress.emit(event='step', step=sid, index=i, total=len(work), title=step['title'],
                      fraction=round(done_weight / total, 4))
        started = time.time()
        if step.get('builtin') == 'validate':
            log = 'validated' if not inp.fixture else 'fixture'
        elif step.get('builtin') == 'handoff':
            log = handoff(steps, order, inp, progress)
        else:
            extra = step_env(step)
            for argv in commands(step['build'], inp, step):
                code, log = runner(argv, inp, **({'step_vars': extra} if extra else {}))
                if code != 0:
                    progress.emit(event='failed', step=sid, argv=argv, code=code, log=log[-2000:])
                    return 1
        checked = [verify_output(o) for o in outs]
        if not all(c['ok'] for c in checked):
            progress.emit(event='failed', step=sid, reason='stage verification', stage=checked)
            return 1
        write_receipt(inp, sid, {'step': sid, 'fingerprint': prints[sid], 'finished': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                                 'seconds': round(time.time() - started, 1), 'outputs': checked, 'inputs': inp.fingerprint()})
        done_weight += weight
        progress.emit(event='done', step=sid, index=i, total=len(work), fraction=round(done_weight / total, 4))
    if not inp.fixture and only is None:
        from W21_runtime import handoff as publish_handoff
        seal = publish_handoff(inp, steps)
        progress.emit(event='published', seal=seal)
    progress.emit(event='finished', fraction=1.0)
    return 0


def run_build(argv, inp, step_vars=None):
    env = dict(os.environ, **(step_vars or {}))
    env.update(PYTHONIOENCODING='utf-8', W21_PRIVATE_ROOT=str(inp.private),
               W21_COMPASS_PROFILE='partial' if inp.partial else inp.profile)
    if inp.fixture:
        env.pop('AY_CONFIG', None)
        env['BX_SV_FIXTURE'] = '1'
    else:
        env.update(AY_CONFIG=str(inp.config), AY_LAUNCHER_ROOT=str(inp.launcher))
        env.pop('BX_SV_FIXTURE', None)
    done = subprocess.run([PY, '-B', *argv], cwd=HERE, env=env, capture_output=True, text=True,
                          encoding='utf-8', errors='replace')
    return done.returncode, done.stdout + done.stderr


def handoff(steps, order, inp, progress):
    """Write the stack plan (role -> stages and manifest digests) and run the BH composer when the sealed stack
    exists. The sealer that turns W21 stages into bh/layers/<role>.json receipts is not written yet (gap recorded in
    W21_install_pipeline.md), so without a sealed stack this reports and stops before Play."""
    roles = {}
    for sid in order:
        s = steps[sid]
        if s.get('role') and not active(s, inp):
            roles.setdefault(s['role'], []).extend(verify_output(o) for o in outputs(s, inp))
    from W21_host import select_host
    host = None if inp.fixture else select_host()
    path = state_dir(inp) / 'stack-plan.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    import W21_launch   # JO: the release module switches the sealed install will carry (W21_runtime.handoff)
    launch, unset = W21_launch.declared(steps)
    plan = {'edition': inp.edition, 'profile': inp.profile, 'sources': inp.sources,
            'host': host, 'roles': roles, 'launch_env': launch, 'launch_env_off': unset}
    if inp.fixture:
        from W21_runtime import reference_animation

        selected = {key: [row['path'] for row in rows] for key, rows in runtime_outputs(steps, inp).items()}
        plan['animation'] = reference_animation(selected, inp.profile, path.parent, inp.private)
    release = steps['bh-handoff']
    if 'final_text' in release:
        import W21_layers
        output, = outputs(release, inp)
        files = W21_layers.final_text_files(output['path'], release['final_text'])
        plan['final_text'] = dict(release['final_text'], path=output['path'], files=len(files))
    path.write_text(json.dumps(plan, indent=1, default=str), encoding='utf-8')
    progress.emit(event='handoff', stack_plan=str(path))
    return str(path)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument('command', nargs='?', choices=('plan', 'dry-run', 'status', 'install', 'runtime-check', 'runtime-handoff'))
    cli.add_argument('--check', action='store_true', help='validate the step graph without starting generators')
    cli.add_argument('--config', type=Path)
    cli.add_argument('--launcher-root', type=Path)
    cli.add_argument('--fixture', action='store_true')
    cli.add_argument('--compass', choices=('on', 'off'))
    cli.add_argument('--compass-partial', action='store_true')
    cli.add_argument('--sv-weather', action='store_true', help='compose optional Violet outdoor schedules at handoff')
    cli.add_argument('--sv-school-bags', action='store_true', help='include the optional Violet school backpack catalogue')
    for category, flag in SV_WARDROBE.items():
        cli.add_argument(f'--sv-{flag}', action='append_const', const=category, dest='sv_wardrobe',
                         help=f'include the optional Violet {category} catalogue')
    cli.add_argument('--sv-spawn-phase', action='store_true',
                     help='apply Violet phase masks to imported W5 encounters at handoff')
    cli.add_argument('--sv-spawn-weather', action='store_true',
                     help='report the absence of per-row weather predicates in ordinary Violet encounters')
    cli.add_argument('--preview-edition', choices=('scarlet', 'violet'), help='plan only: list the steps for an edition')
    cli.add_argument('--private-root', type=Path)
    cli.add_argument('--steps', type=Path, default=STEPS)
    cli.add_argument('--only')
    cli.add_argument('--json', action='store_true')
    cli.add_argument('--no-checks', action='store_true')
    cli.add_argument('--deep', action='store_true', help='also hash every inventoried stage file')
    cli.add_argument('--timeout', type=int, default=1800)
    cli.add_argument('--jobs', type=int, default=3, help='dry-run checks to run at once')
    cli.add_argument('--report', type=Path)
    cli.add_argument('--resume', action='store_true')
    cli.add_argument('--progress-file', type=Path)
    cli.add_argument('--lead-slot', action='store_true')
    cli.add_argument('--lead-checks', action='store_true', help='lead only: also run checks that start flatc/texconv')
    cli.add_argument('--relocatable', action='store_true', help=argparse.SUPPRESS)
    args = cli.parse_args(argv)
    if args.sv_spawn_weather:
        print('--sv-spawn-weather has no effect. Violet 4.0.0 ordinary encounter rows have no weather predicate.',
              file=sys.stderr)
    if args.command == 'runtime-check' or (args.command == 'runtime-handoff' and args.check):
        from W21_runtime import check
        check()
        print('Synthetic runtime handoff passed: stage mapping, W17 edit, host and sealed inventory')
        return 0
    if args.command == 'runtime-handoff':
        from W21_runtime import handoff
        print(handoff(resolve_inputs(args), load_steps(args.steps)[1]))
        return 0
    if args.check == bool(args.command):
        cli.error('choose one command or --check')
    _, steps = load_steps(args.steps)
    order = topo_order(steps)
    if args.check:
        from W21_runtime import check_order
        check_order()
        import W21_layers
        W21_layers.check(steps)   # LB: every KS/LB layer overlap has an explicit rule
        from FP_w12 import REVISION
        from W21_runtime import check_references
        check_references([REVISION])
        for mount in sorted((PRIVATE / 'rt').glob('*/mount/mods')):
            check_references(sorted(mount.glob('*/romfs')))
        print(f'Validated {len(order)} install steps')
        from W21_host import report_selection
        report_selection()
        return 0
    inp = resolve_inputs(args)
    return {'plan': cmd_plan, 'dry-run': cmd_dry_run, 'status': cmd_status, 'install': cmd_install}[args.command](
        args, steps, order, inp)


if __name__ == '__main__':
    raise SystemExit(main())

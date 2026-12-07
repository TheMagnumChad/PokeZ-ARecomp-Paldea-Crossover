"""VQ98: the after-promotion regression set (pc6gc promoted into the shared build) on a NEW sealed base, site starts
where the run is at the court. New files only; never edits a spec.

  VQ_regress98.py --base vhn-g-<key> [--prefix vhn-9r1] [--write]      (default: dry run)

Why a new base: the overlay key holds the shared-build pin, so promoting pc6gc stales every sealed base (9c6487f908,
b96d4acd4a). Seal the new base first (VP_overlay --build + VQ_fresh --seal on the promoted pin), then run this.
Every spec drops the profile layers (vq-wh-pc|*, wh-overlay|*): the profile now comes from the build.

  R1 <p>1  boot check (VQ92 R1, vhn-9r01): ~3 min, verdict only                         travel (no court)
  R2 <p>2  stock Lumiose walk (VQ92 R2, vhn-9r02): arrived, fps, no planes              travel (no court)
  R3 <p>3  the teaser (VQ92 R3, vhn-9r03 = 91w stack) as a 10:00 SITE start, gated      ~1/3 the frames of R3
  R4 <p>4  the showable teaser (vhn-200ta stack: vy85, material A, ball, post-battle, Compass), site, gated
  R5 <p>5  one TRAVEL teaser (vhn-91fx stack), gated: the dawn-arrival case and the old fps baseline
Gated = wrapped in VQ_class_gate.py (PARTIAL arrival -> stop the game, retry; retries 3 site / 2 travel).
Score: R3/R4 with VQ_run_score.py --delta -6600, the rest plain; compare FULL-class numbers only.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import VQ_site_convert as SC  # noqa: E402

VH = Path('D:/Games/Paldea/temp/vh')
QA = Path('D:/Games/Paldea/pc-agent-20261114/private')
GATE = (HERE / 'VQ_class_gate.py').as_posix()
SETS = (('1', 'vhn-9r01', 'travel', 0), ('2', 'vhn-9r02', 'travel', 0), ('3', 'vhn-9r03', 'site', 3),
        ('4', 'vhn-200ta-core', 'site-ready', 3), ('5', 'vhn-91fx', 'travel', 2))


def strip_profile(extra):
    return ';'.join(x for x in extra.split(';') if x and 'vq-wh-pc/' not in x and 'wh-overlay/' not in x)


def make(n, src, mode, retries, base, prefix, write):
    key = base.removeprefix('vhn-g-')
    snap = VH / f'snap-{key}'
    if write:
        assert (snap / 'run2.py').is_file(), f'{snap} is not a sealed base'
    spec = json.loads((VH / f'{src}-spec.json').read_text(encoding='utf-8-sig'))
    plan = json.loads(Path(spec['command'][-1]).read_text(encoding='utf-8'))
    label = f'{prefix}{n}'
    assert not any((QA / d / label).exists() for d in ('runs', 'unified-za-qa')), f'{label} used'
    if mode == 'site':                                  # same conversion as the s2 twins (cut 9300, ready 2700)
        why = SC.why_not(dict(spec, label='__regress__', purpose=''), plan, set())
        assert not why, f'{src}: no site start ({why})'
        out, plan, _ = SC.twin(spec, plan, 'vq-court-75')
        spec = out
    plan = dict(plan, label=label)
    if len(plan['capture_frames']) > 18:
        plan['capture_frames'] = plan['capture_frames'][:18]
    env = dict(spec['env'], VH_OVERLAY=base, VH_EXTRA=strip_profile(spec['env'].get('VH_EXTRA', '')))
    pp = snap / f'{label}.json'
    core = dict(spec, label=label, env=env, command=spec['command'][:2] + [(snap / 'run2.py').as_posix(), pp.as_posix()],
                purpose=f'VQ98 AFTER-PROMOTION REGRESSION R{n} from {src} ({mode}; profile layers dropped: pc6gc is in '
                        f'the build; base {base}). ' + spec.get('purpose', ''))
    files = {VH / f'{label}-spec.json': core}
    if retries:
        corep = VH / f'{label}-core-spec.json'
        files = {corep: core, VH / f'{label}-spec.json': dict(core, timeout_seconds=3600, purpose='GATED (VQ_class_gate). '
                 + core['purpose'], command=spec['command'][:2] + [GATE, corep.as_posix(), '--retries', str(retries)])}
    if write:
        assert not pp.exists() and not any(p.exists() for p in files), f'{label}: files exist'
        pp.write_text(json.dumps(plan, indent=1), encoding='utf-8')
        for k in range(1, retries + 1):
            (snap / f'{label}r{k}.json').write_text(json.dumps(dict(plan, label=f'{label}r{k}'), indent=1), encoding='utf-8')
        for p, body in files.items():
            p.write_text(json.dumps(body, indent=1), encoding='utf-8')
    dropped = len(spec['env'].get('VH_EXTRA', '').split(';')) - len(env['VH_EXTRA'].split(';'))
    return (f'R{n} {label}: {mode}{" gated x" + str(retries) if retries else ""}, captures {len(plan["capture_frames"])}, '
            f'stop {plan["stop_frame"]}, profile layers dropped {dropped}, queue {next(iter(files)) if not retries else VH / (label + "-spec.json")}')


def main(argv):
    base = argv[argv.index('--base') + 1]
    prefix = argv[argv.index('--prefix') + 1] if '--prefix' in argv else 'vhn-9r1'
    write = '--write' in argv
    for n, src, mode, retries in SETS:
        try:
            print(make(n, src, mode, retries, base, prefix, write))
        except AssertionError as e:
            print(f'R{n} from {src}: REFUSED {e}')


if __name__ == '__main__':
    main(sys.argv[1:])

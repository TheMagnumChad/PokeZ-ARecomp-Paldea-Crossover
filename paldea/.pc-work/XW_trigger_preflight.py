"""XW: install step xw-trigger-preflight: compose the trigger tables of every built step that ships one, in mount order,
before the handoff, so a refusal stops the install at this step with the two stages named (the handoff composes again
and is the authority: XW_trigger_install.patch). Needs that patch applied (W21_tables.compose_triggers).
Read-only on stages; writes only <out>/report.json and <out>/manifest.json.
  XW_trigger_preflight.py <out dir> <stage dir> [<stage dir> ...]      exit 2 = refused, 1 = patch not applied
A stage dir that does not exist (step not built, or disabled) is skipped and listed."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
TRIGGER_DIR = 'ik_event/bin/trigger/'


def tables_of(stage):
    """{logical: path} of every trigger table under a stage's romfs trees (variants and junctions skipped)."""
    out = {}
    for path in sorted(stage.rglob('*.bin')):
        text = path.as_posix()
        if '/romfs/' + TRIGGER_DIR not in text or '/variants/' in text:
            continue
        out.setdefault(TRIGGER_DIR + text.split('/romfs/' + TRIGGER_DIR, 1)[1], path)
    return out


def main(out, stages):
    import W21_tables
    if not hasattr(W21_tables, 'compose_triggers'):
        sys.exit('XW_trigger_install.patch is not applied (W21_tables.compose_triggers missing)')
    import W9_boss_build as B
    copies, skipped = {}, []
    for stage in map(Path, stages):
        if not stage.is_dir():
            skipped.append(str(stage))
            continue
        for logical, path in tables_of(stage).items():
            copies.setdefault(logical, []).append((stage.name, path.read_bytes()))
    report, refused = {'skipped': skipped, 'tables': {}}, None
    for logical, bodies in sorted(copies.items()):
        if len({b for _, b in bodies}) == 1:
            report['tables'][logical] = {'holders': [n for n, _ in bodies], 'identical': True}
            continue
        body, refusal, counts = W21_tables.compose_triggers(logical, bodies, (B.ZA / logical).read_bytes())
        report['tables'][logical] = dict(counts, holders=[n for n, _ in bodies], refused=refusal)
        refused = refused or (refusal and f'{logical}: {refusal}')
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    if refused:
        print('REFUSED:', refused)
        sys.exit(2)
    (out / 'manifest.json').write_text(json.dumps({'kind': 'xw-trigger-preflight-01', 'tables': len(copies)}),
                                       encoding='utf-8')
    print(json.dumps({k: {x: v.get(x) for x in ('rows_in', 'rows_out', 'no_prebattle_call')}
                      for k, v in report['tables'].items()}))


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])

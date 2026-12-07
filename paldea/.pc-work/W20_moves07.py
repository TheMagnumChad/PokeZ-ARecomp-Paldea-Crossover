"""Stage the two dedicated SV particles on the moves-06 donor timelines."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import W20_moves06 as M6
from FO_refcheck import check, default_stock

W = M6.W
STAGE = M6.STAGE.with_name('moves-07')
PARTICLES = {
    513: 'effect/battle_ew/ew0513/ew0513_auraA.ptcl',
    661: 'effect/battle_ew/ew0661/ew0661_start.ptcl',
}


class Visuals(W.SvVisuals):
    def plan(self, move, typed=None):
        result = super().plan(move, typed)
        if move in PARTICLES:
            path = PARTICLES[move]
            body = self.read(move)[0][path]
            if body[4:12] != self.header[4:12]:
                raise ValueError(f'Incompatible SV particle container: {path}')
            result['main'] = path
            result['bodies'][path] = body
            result['caster'].remove(path)
            result['caster_note'] = bool(result['caster']) and 'caster particles need a timeline effect command (adapt later)'
        return result


def stage():
    with patch.object(W, 'SvVisuals', Visuals), patch.multiple(M6, MOD='w20m7', KIND='w20-moves-07'):
        files, report, ledger, trainer = M6.build()
    prior = json.loads((M6.STAGE / 'overlay-manifest.json').read_bytes())
    old_moves = {row['move']: row for row in prior['moves']}
    moves = {row['move']: row for row in report['moves']}
    assert moves.keys() == old_moves.keys()
    assert all(row['donor'] == old_moves[i]['donor'] for i, row in moves.items())
    for move, path in PARTICLES.items():
        row = moves[move]
        assert row['visual'] == 'sv' and row['sv_main'] == path and row['swapped_bullets'], row
    report['moves07'] = {'base': 'moves-06', 'particles': PARTICLES}
    trainer['kind'] = 'w20-trainer-waza-07'
    for name, value in [('overlay-manifest.json', report), ('W20_ledger.json', ledger),
                        ('trainer-waza-07.json', trainer)]:
        files[name] = (json.dumps(value, indent=1) + '\n').encode()

    with TemporaryDirectory(dir=STAGE.parent, prefix='W20M7_') as tmp:
        pending = Path(tmp) / 'stage'
        for key, body in files.items():
            path = pending / key
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(body)
        effects = {r['logical_path']: pending / r['relative_file'] for r in report['files']
                   if r['logical_path'].endswith(('.trsot', '.ptcl', '.trtml'))}
        refs = check(effects, default_stock())
        assert refs['strict_missing'] == 0, refs['rows'][:5]
        assert not M6.C.co_rule(pending)['violations']
        if STAGE.exists():
            assert {p.relative_to(STAGE).as_posix() for p in STAGE.rglob('*') if p.is_file()} == set(files)
            assert all((STAGE / key).read_bytes() == body for key, body in files.items())
        else:
            pending.rename(STAGE)
    print(f'{STAGE.name}: {len(files)} files, FO_refcheck strict_missing={refs["strict_missing"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--reference', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        M6.C.self_test()
    else:
        stage()

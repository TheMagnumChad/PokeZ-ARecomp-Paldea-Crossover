"""Write the private W20 moves-03 ledger: every SV-enabled move -> native / enabled / donor / adapted / held / dropped.

Reads the staged moves-03 manifest and decision ledger plus the move names from the retained Z-A text, and writes
private/w20/W20M3_ledger.md (game text stays on D:). Static only.
"""
from collections import Counter
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import BO_moves as bo  # noqa: E402
from BO_moves import numbered, scalar  # noqa: E402
import W20_moves03 as W  # noqa: E402
from W17_msg import Msg  # noqa: E402

STATUS_TEXT = {
    'native': 'Native Z-A move (stock data).',
    'enabled': 'Carried from moves-01/02.',
    'donor': 'Converted on a Z-A donor.',
    'adapted': 'Converted with a stated real-time adaptation.',
    'held': 'Held.',
    'dropped': 'Dropped (user decision: ally-targeting support).',
}


def main():
    stage = W.STAGE
    report = json.loads((stage / 'overlay-manifest.json').read_bytes())
    ledger = json.loads((stage / 'W20_ledger.json').read_bytes())
    p = 'ik_message/dat/English/common/wazaname'
    m = bo.read_members(bo.IMAGES['za'], [p + '.dat', p + '.tbl'])
    names = Msg(m[p + '.dat'], m[p + '.tbl'])
    name = lambda i: f"{names.text(f'WAZANAME_{i:03d}')} ({i})" if i is not None else '—'
    sv = numbered(bo.read_members(bo.IMAGES['violet'], [bo.ZA_MOVES])[bo.ZA_MOVES])
    za = numbered(bo.read_members(bo.IMAGES['za'], [bo.ZA_MOVES])[bo.ZA_MOVES])
    moves = {mm['move']: mm for mm in report['moves']}
    decisions = {int(k): v for k, v in ledger['decisions'].items()}
    demand = {int(k): v for k, v in ledger['demand'].items()}
    rows, counts = [], Counter()
    for i in sorted(sv):
        if not i or not scalar(sv[i], 1, 'B'):
            continue
        d = decisions.get(i)
        status = d['status'] if d else 'native'
        assert d or (i in za and scalar(za[i], 1, 'B'))
        counts[status] += 1
        mm = moves.get(i, {})
        visual = mm.get('visual', 'stock' if status == 'native' else '—')
        if visual == 'sv':
            visual = 'SV ' + Path(mm['sv_main']).stem + (f" + {Path(mm['sv_hit']).stem}" if mm.get('sv_hit') and mm['sv_hit'] != mm['sv_main'] else '')
        why = '' if not d else (d.get('reason') or ' '.join(d.get('notes', [])) or d.get('rule', ''))
        if d and d.get('alias'):
            why += f" W20H alias: {name(d['alias'])}."
        rule = d.get('rule', '') if d else ''
        rows.append(f"| {name(i)} | {status} | {name(d.get('donor')) if d and d.get('donor') else '—'} | {rule} | "
                    f"{visual} | {', '.join(demand.get(i, [])) or '—'} | {why} |")
    lines = ['# W20 moves-03 ledger (private)', '',
             f"Manifest `{W.digest((stage / 'overlay-manifest.json').read_bytes())}`. Every Scarlet/Violet-enabled move. "
             'Status: native (Z-A ships it), enabled (moves-01/02), donor, adapted, held, dropped. Donor = the Z-A '
             'move supplying range, hit shape, charge and recast. Visual = SV particles staged for the move, or the '
             'Z-A donor fallback. Demand = who needs it (ported/native learnsets, W18, trainers, raids, W9 bosses; '
             'Compass marked).', '',
             '| Status | Moves |', '|---|---:|'] + [f'| {k} | {v} |' for k, v in sorted(counts.items())] + [
             '', '| Move | Status | Z-A donor | Rule | Visual | Demand | Notes |', '|---|---|---|---|---|---|---|'] + rows
    out = stage.parent / 'W20M3_ledger.md'
    out.write_text('\n'.join(lines) + '\n', encoding='utf8')
    print(dict(counts), out)


if __name__ == '__main__':
    main()

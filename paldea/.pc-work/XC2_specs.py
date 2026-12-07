"""XC2: write the six town plans/specs (Los Platos East = the first Center a new player reaches, Cortondo East) and the
run list. Mesagoza East reuses the existing TS_qa specs (the city world needs the GQ/DY mount, not this runner).
Static only; writes D:/Games/Paldea/temp/xc2/*.json, xc2-expected-mart.json and D:/Games/Paldea/temp/xc2-specs.txt."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import XC2_run as run  # noqa: E402

xc = run.xc
TEMP = Path('D:/Games/Paldea/temp')
OUT = TEMP / 'xc2'
SEES = {
    'heal': ('Start: lead Pokemon at half HP (private save copy). f8900 the Center counter with nurse in the field; '
             'f9216-9400 the nurse prompt/greeting and heal dialogue; f9800/f10300 the recovery message then field control; '
             'f10900 the main menu/save; f11300 saved; f11900 the player has walked away (game continues). '
             'XC2_result.json must say hp_recovered (authenticated save: lead at max HP).'),
    'buy': ('f8900 the counter with the clerk; f9216-9300 clerk greeting; f9500 the Mart menu: the zero-badge line-up (8 items, '
            'generator list in D:/Games/Paldea/temp/xc2/xc2-expected-mart.json) with the Z-A native price column; '
            'f9740/f9850 a one-unit purchase confirmed and the exit; f11300 saved; f11900 the player walked away. '
            'XC2_result.json: exactly one item +1 and money debited (authenticated save).'),
}


def write():
    OUT.mkdir(parents=True, exist_ok=True)
    mart = json.loads(xc.chs.read_stage(xc.CH)[1]['mart.json'])
    tiers = {str(b): [dict(za_item=r['za_item'], sv_item=r['sv_item'], sv_price=r['sv_price'], sort=r['sort'],
                           flag=r['flag']) for r in sorted(mart['items'], key=lambda r: r['sort'])
                      if r['badges'] <= b] for b in range(9)}
    (OUT / 'xc2-expected-mart.json').write_bytes(xc.ce.json_bytes(dict(
        note='Line-up per badge count as CH generated it (SV+Compass). The shown price is Z-A item_data until the '
             'shop-price host module exists (HM_shops2.md); sv_price is the SV price the generator recorded.',
        tiers=tiers)))
    lines = []
    for town, (name, pin, _, _) in run.TOWNS.items():
        for kind in run.KINDS:
            plan = run.control(town, kind)
            label = plan['label']
            slot = 'paldea-unified-za-' + label
            if (xc.PRIVATE / 'runs' / slot).exists() or (run.QA / label).exists():
                raise ValueError(f'Used label {slot}')
            seen = f'{name} ({pin}), {"nurse" if kind == "heal" else "clerk"} contact {plan["xc2_ingredient"]["contact"]}. ' + SEES[kind]
            plan_path, spec_path = OUT / f'{label}.json', OUT / f'{label}-spec.json'
            spec = {'label': slot, 'purpose': seen, 'cwd': HERE.as_posix(), 'timeout_seconds': 600,
                    'command': [xc.ce.PYTHON, '-B', (HERE / 'XC2_run.py').as_posix(), plan_path.as_posix()],
                    'env': {'BX_SV_FIXTURE': '1', 'PYTHONIOENCODING': 'utf-8'}}
            for path, content in ((plan_path, plan), (spec_path, spec)):
                body = xc.ce.json_bytes(content)
                if path.exists() and path.read_bytes() != body:
                    raise ValueError(f'Existing fixture differs: {path}')
                assert len(str(path)) < 200
                path.write_bytes(body)
            lines += ['# ' + seen, spec_path.as_posix()]
    for label, text in (('ts-mesa-heal-a01', 'Mesagoza East (PC_05) nurse: stock-variant TS contact via the GQ city mount; damaged lead healed, authenticated save readback.'),
                        ('ts-mesa-mart-a01', 'Mesagoza East (PC_05) clerk: Mart menu, one purchase, money debit, authenticated save readback.')):
        lines += ['# ' + text + ' (existing TS spec, not part of this layer\'s mount)',
                  (HERE / f'TS_{label}-spec.json').as_posix()]
    (TEMP / 'xc2-specs.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return len(lines) // 2


if __name__ == '__main__':
    print(write(), 'specs listed')

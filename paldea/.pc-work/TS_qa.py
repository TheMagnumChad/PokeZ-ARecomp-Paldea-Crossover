"""Prepare and run the hidden Mesagoza healing and Mart readback controls."""
import json
from pathlib import Path
import sys

import CH_save
import QY_qa as fixture
import TS_centers as ts

qy = ts.qy
LABELS = {'ts-mesa-heal-a01': 'nurse', 'ts-mesa-mart-a01': 'clerk'}
CONTACTS = {'nurse': 'hm_ctr_c03a', 'clerk': 'hm_ctr_c02a'}
CH = qy.ce.PRIVATE / 'chatgpt/CH/stock-04-gated'
TS = qy.ce.PRIVATE / 'ts/center-fixture-stock-03'


def fresh(label):
    qy.require(label in LABELS and all(not (root / label).exists()
               for root in (fixture.QA, qy.ce.PRIVATE / 'runs')), 'Expected a fresh TS replay label')


def inputs():
    service, _ = ts.apply(TS, qy.ROOT, qy.read_stage(), CH)
    _, files, _ = ts.CH_services.read_stage(CH)
    return service, files


def mount(value, data):
    plan = qy.hm.PLAN
    service, files = inputs()
    mounted = qy.hm.mount(value, data)
    romfs = Path(data) / qy.hc.MOD
    prefix = f'mods/{ts.CH_services.MOD}/romfs/'
    for logical in (qy.ch.SHOP, qy.ch.LINEUP):
        qy.replace(romfs / logical, files[prefix + logical])
    path = romfs / qy.TRIG
    point = next(p for p in service['points'] if p['name'] == plan['hc_ingredient']['point'])
    row, = qy.hm.trigger_rows([point])
    rows = qy.trigger.rows(path.read_bytes())
    qy.require(rows.count(row) == 1, 'Mesagoza fixture contact differs from TS')
    if LABELS[plan['label']] == 'nurse':
        out = Path(data).parent
        (out / 'TS_damage.json').write_bytes(qy.ce.json_bytes(CH_save.prepare(out)))
    return mounted


def run(path):
    import GQ_mesagoza as gq
    import run_unified_za_qa as qa
    from AS_run_w18_mega import inventory
    from QO_tm_run import quantity
    from za_academy_area_registry import save_context

    plan = json.loads(path.read_bytes())
    label = plan['label']
    fresh(label)
    gq.gates()
    qy.hm.PLAN = plan
    qa.LAYERS['dy_ingredient'] = 'TS_qa'
    sys.modules['TS_qa'] = sys.modules[__name__]
    result = qa.main(path)
    if result:
        return result
    out = fixture.QA / label
    trace = (out / 'romfs-reads.log').read_text(encoding='utf-8')
    qy.require(qy.ch.EVENT in trace and 'normal_pos_interact' in trace and '/p1_msc1_/' in trace,
               'Missing Mesagoza contact or service event reads')
    _, _, layout, authenticate = save_context()
    before = CH_save.SEED.read_bytes()
    after = (out / 'save/save_0/main').read_bytes()
    qy.require(before != after and authenticate(after[:-32]) == after[-32:],
               'Expected an authenticated new save')
    if LABELS[label] == 'nurse':
        report = CH_save.verify(out, json.loads((out / 'TS_damage.json').read_bytes()))
        qy.require(report['hp_recovered'], 'Party HP was not restored in the saved party')
    else:
        _, files = inputs()
        catalog = json.loads(files['mart.json'])['items']
        report = {}
        for item in catalog:
            key = item['za_item']
            change = quantity(after, layout, key) - quantity(before, layout, key)
            if change:
                report[key] = change
        qy.require(len(report) == 1 and list(report.values()) == [1]
                   and inventory(after, layout)[2] < inventory(before, layout)[2],
                   'Expected one Mart item purchased and a money debit in the saved bag')
    (out / 'TS_result.json').write_bytes(qy.ce.json_bytes(report))
    print(f'{label}: authenticated save readback passed. Review the contact and menu captures.')
    return 0


def specs():
    from W6C_run import BOOT

    service, _ = inputs()
    floor = qy.hc.city_floor()
    paths = []
    for label, role in LABELS.items():
        fresh(label)
        point = next(p for p in service['points'] if p['name'] == CONTACTS[role])
        plan = fixture.TEMP / f'{label}.json'
        spec = fixture.HERE / f'TS_{label}-spec.json'
        opening = '3650:A:10,3930:A:10,9200:STICK_LEFT:10,9220:A:8'
        response = ('9780:A:10,10240:A:10' if role == 'nurse' else
                    '9320:A:8,9420:A:8,9520:A:8,9730:B:8,9840:B:8')
        saving = '11000:X:10,11090:R:10,11210:A:10'
        plan.write_bytes(qy.ce.json_bytes(dict(
            label=label, stop_frame=12000,
            capture_frames=[8900, 9216, 9250, 9300, 9400, 9500, 9800, 10300, 11260, 11900],
            input=','.join((BOOT, opening, response, saving)), trace_reads=True,
            supplied_save_seed=CH_save.SEED_NAME, dy_ingredient={'release': 'city'},
            hc_ingredient={'manifest_sha256': qy.ce.digest((qy.hm.OUT / 'manifest.json').read_bytes()),
                           'travel_position': fixture.approach(point, floor), 'point': point['name']},
        )))
        proof = ('Start with a damaged party lead. Require full HP in the authenticated save.' if role == 'nurse'
                 else 'Buy one item. Require a one-unit bag increase and a money debit in the authenticated save.')
        spec.write_bytes(qy.ce.json_bytes(dict(
            label=label, cwd=fixture.HERE.as_posix(), timeout_seconds=3600,
            command=[qy.ce.PYTHON, '-B', Path(__file__).resolve().as_posix(), plan.as_posix()],
            env={'BX_SV_FIXTURE': '1', 'FT_BC': 'on', 'PYTHONIOENCODING': 'utf-8', 'W4T_IDX': 'keep'},
            purpose=f'Hidden muted Mesagoza East direct {role} control on a private save copy. {proof} '
                    'Review the captured interaction for continuous scene rendering.',
        )))
        paths.append(spec.as_posix())
    (fixture.TEMP / 'ts-new-specs.txt').write_text('\n'.join(paths) + '\n', encoding='utf-8')


if __name__ == '__main__':
    if sys.argv[1:] == ['specs']:
        specs()
    else:
        sys.exit(run(Path(sys.argv[1])))

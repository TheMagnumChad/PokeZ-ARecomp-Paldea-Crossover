"""VT12: first on-screen Compass item price. Twin of QY's Center route (qy-ctr-a01) with the shop-price host module on.

Compass item prices reach Z-A shops through the shop-price host module (HU_shop_price.c, MH key 'shop-price') and its
table (IJ price-05, built from HM shops-02's SV+Compass sidecar). Clearest Compass row: Potion (item 17), every Center
mart ch_mart_0..41: SV stock 200, Z-A 150, Compass 100. No run so far has mounted the price table, so ₽100 has never
been on screen. QY_qa is not edited: this wrapper adds its label to QY_qa.LABELS in process, runs QY's own layer
(dy_ingredient -> QY_qa.fixture_mount), and swaps the plain runner for MH_module_run.runner(price-05 env) on za-mh-75
(its manifest carries shop-price).

  VT12_items_shop_run.py prepare        write the control D:/Games/Paldea/temp/vt/VT12_vt12-shop-c01.json (static)
  VT12_items_shop_run.py check          static: control, price table hash, Potion row in the sidecar, host manifest
  VT12_items_shop_run.py run CONTROL    lead slot only (hidden, muted, private save copy)
PASS: in the Center shop list, Potion at ₽100 (Z-A price would be ₽150); game.log has `[shop-price] installed 1`.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
LABEL = 'vt12-shop-c01'
CONTROL = Path('D:/Games/Paldea/temp/vt/VT12_vt12-shop-c01.json')
HOST_JOB, HOST_DIR = 'mh-75', 'za-mh-75'
POTION, COMPASS_PRICE, ZA_PRICE = '17', 100, 150


def price():
    import IJ_tms as ij
    root = ij.MOUNT_PRICE
    man = json.loads((root / 'manifest.json').read_bytes())
    env = man['env'] if isinstance(man['env'], dict) else json.loads(man['env'].replace("'", '"'))
    src = next(iter(man['sources']))
    side = json.loads(Path(src).read_bytes())
    marts = {s: v.get(POTION) for s, v in side['shops'].items() if s.startswith('ch_mart_')}
    assert side['differs_from_za'].get(POTION) == [ZA_PRICE, COMPASS_PRICE], 'Potion is no longer the Compass witness'
    assert marts and set(marts.values()) == {COMPASS_PRICE}, f'Center marts lost the Compass Potion price: {marts}'
    return env, len(marts)


def prepare():
    import QY_qa as Q
    from W6C_run import BOOT
    qy = Q.qy
    receipt = qy.read_stage()
    counter = next(p for p in receipt['points'] if p['area'] == qy.ce.CITY and p['event'] == 'W25C_qy_center')
    captures, inputs = [8900], [BOOT, '3650:A:10,3930:A:10']
    for i, direction in enumerate(('UP', 'LEFT', 'DOWN', 'RIGHT')):   # QY's 4 approach probes, plus "Shop"
        s = 9200 + 260 * i
        inputs += [f'{s}:STICK_{direction}:14', f'{s + 20}:A:8', f'{s + 70}:DOWN:8', f'{s + 100}:A:8',
                   f'{s + 200}:B:8', f'{s + 230}:B:8']
        captures += [s + 24, s + 90, s + 140, s + 180]
    captures.append(10500)
    inputs += ['10380:B:10', '10450:STICK_DOWN:18']
    CONTROL.write_bytes(qy.ce.json_bytes(dict(
        label=LABEL, stop_frame=10600, capture_frames=sorted(captures), input=','.join(inputs), trace_reads=True,
        supplied_save_seed='lumiose-open-01', dy_ingredient={'release': 'city'}, hc_ingredient={
            'manifest_sha256': qy.ce.digest((qy.hm.OUT / 'manifest.json').read_bytes()),
            'travel_position': Q.approach(counter, qy.hc.city_floor()), 'point': counter['name']})))
    print(CONTROL)


def check():
    import MH_module_run as mh
    env, marts = price()
    plan = json.loads(CONTROL.read_bytes())
    assert plan['label'] == LABEL and len(plan['capture_frames']) <= 18
    assert not (mh.QA / LABEL).exists(), 'label used'
    assert '"shop-price"' in (HERE / f'MH_{HOST_JOB}-manifest.json').read_text(encoding='utf-8')
    assert (mh.PRIVATE / HOST_DIR).is_dir()
    print(f'{LABEL}: OK host {HOST_DIR} shop-price, table {Path(env["LARECOMP_HM_SHOP_PRICE_TABLE"]).parent.name}, '
          f'Potion {COMPASS_PRICE} in {marts} Center marts (Z-A {ZA_PRICE})')


def run(path):
    import GQ_mesagoza as gq
    import MH_module_run as mh
    import QY_qa as Q
    env, _ = price()
    control = json.loads(Path(path).read_bytes())
    assert control['label'] == LABEL
    Q.LABELS = (*Q.LABELS, LABEL)
    gq.gates()
    Q.qy.hm.PLAN = control
    sys.modules['QY_qa'] = Q
    mh.HOST_JOB, mh.HOST_DIR = HOST_JOB, HOST_DIR
    scope = mh.runner(env)
    scope['LAYERS']['dy_ingredient'] = 'QY_qa'
    status = scope['main'](str(path))
    if status:
        return status
    log = (mh.QA / LABEL / 'game.log').read_text(encoding='utf-8', errors='replace')
    assert '[shop-price] installed 1' in log, 'shop-price did not install'
    print('ran; read the captures for Potion ₽100')
    return 0


if __name__ == '__main__':
    cmd = sys.argv[1:2]
    if cmd == ['prepare']:
        prepare()
    elif cmd == ['check']:
        check()
    elif cmd == ['run']:
        raise SystemExit(run(sys.argv[2]))
    else:
        raise SystemExit(__doc__)

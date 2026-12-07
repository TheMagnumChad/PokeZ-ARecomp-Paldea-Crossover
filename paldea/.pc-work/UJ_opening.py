"""QA-only checkpoint revision for the sealed opening stages."""

from hashlib import sha256
import json
from math import dist
from pathlib import Path

import W6C_trigger as trigger
import UJ2_opening as uj2
import UJ3_opening as uj3
import UJ4_opening as uj4


REVISION = 'uj-01'
LAYERS = {'RF_open', 'RN_open', 'SI_open', 'SU_open', 'TV_open'}
POCO_TALK = 11500
POCO_PAGES = (12050, 12270, 12490, 12710)
TARGET_TALK = 13600


def inputs(original, house):
    from W6C_run import talk_close

    keys = original.split(',')
    timed = [(int(key.split(':', 1)[0]), key) for key in keys]
    boot = [key for frame, key in timed if frame < 9200]
    poco = [] if house else talk_close(POCO_TALK) + [f'{t}:A:8' for t in POCO_PAGES]
    # The demo-only plans already use this period for dialogue advance.
    tail = [key for frame, key in sorted(timed) if frame >= 13400]
    return ','.join(boot + poco + tail)


def arrival(qf, house):
    if house:
        _, event = qf.PK.OK.ek5()
        (x, y, z), = (row[3] for row in event.NPCS if row[0] == event.MOM and row[2] == event.HOUSE)
        return [x, y + 0.05, round(z - 1.05, 3)]
    doors = json.loads((qf.OY.STAGE / 'manifest.json').read_bytes())['report']['doors']
    actors = json.loads((qf.PK.STAGE / 'manifest.json').read_bytes())['report']['npcs']
    arrival, = (d['arrival_xyz'] for d in doors if d['area'] == qf.WORLD)
    target = actors[qf.PK.NEMONA_PO]['xyz']
    other = actors[qf.PK.CLAVELL_PO]['xyz']
    qf.require(dist(arrival, target) < 1.5 and dist(arrival, other) > 2.0,
               'UJ: Poco checkpoint no longer isolates Nemona within talk range')
    return arrival


def checkpoint(qf, files, value):
    """Read the variant's actual 0065 hop and construct the QA-only mounted bytes."""
    from za_w4_area_layer import route

    _, event = qf.PK.OK.ek5()
    member = event.w.MAP_TRIGGER
    original = files[event.MOD][member]
    rows = trigger.rows(original)
    stock = event.w._za(member)
    stock_rows = trigger.rows(stock)
    qf.require(rows[:len(stock_rows)] == stock_rows, 'UJ: stock trigger prefix differs')
    poco, = (r for r in rows[len(stock_rows):] if r['kind'] == 1 and r['params'] == [qf.PK.NEMONA_PO])
    first = poco['branches'][0]
    group, = first['cmds']
    hop_index, = (i for i, cmd in enumerate(group) if cmd['code'] == 6)
    hop = group[hop_index]['params']
    prefix = group[:hop_index]
    qf.require(first['conds'] == event.branch([event.off(qf.PK.MET)])['conds']
               and event.setflag(qf.PK.MET) in prefix and len(hop) == 7,
               'UJ: expected the one-shot 0065 hop after the outdoor greeting')
    house = hop[0] == event.HOUSE
    qf.require(house == (qf.VARIANT == 'mom') and hop[0] in (qf.WORLD, event.HOUSE),
               'UJ: unexpected opening hop destination')
    area = event.HOUSE if house else qf.WORLD
    position = arrival(qf, house)
    qf.require(value.get('opening_qa') == REVISION and value.get('travel_position') == position,
               'UJ: outdoor 0065 hop is unreachable from the old bedroom script; use a revised checkpoint plan')
    if house:
        # Command 6 to the custom house once fell through to t1. Use the proven
        # private travel row for the transition and run the 0095 setup on Mom's talk.
        mom, = (r for r in rows[len(stock_rows):] if r['kind'] == 1 and r['params'] == [event.MOM])
        branch = mom['branches'][0]
        ready_group, unclaimed_group = branch['conds']
        ready, = ready_group
        unclaimed, = unclaimed_group
        seeds = [cmd for cmd in prefix if cmd['code'] == 8]
        qf.require(ready['name'] == unclaimed['name'] == 'flag_condition' and ready['op'] == 1
                   and unclaimed['op'] == 2 and event.setflag(ready['params'][0]) in seeds,
                   'UJ: Mom 0095 branch no longer matches the hop seed')
        branch['conds'] = [unclaimed_group]
        commands, = branch['cmds']
        commands[:0] = seeds
        group[hop_index:] = []
    else:
        # The original hop is within p1_wrlv. Use the stock same-map operation.
        group[hop_index] = event.cmd(61, *hop[1:4], hop[5])
    revised = trigger.append(stock, rows[len(stock_rows):])
    qf.require(trigger.rows(revised) == rows, 'UJ: revised trigger table failed readback')
    from za_poco_private_destination import jump

    travel = route(area, position)[jump.PATH]
    return (member, revised), (jump.PATH, travel), {
        'revision': REVISION, 'source_stage': qf.STAGE.name, 'variant': qf.VARIANT,
        'entry': area, 'trigger_sha256': sha256(revised).hexdigest(),
        'travel_sha256': sha256(travel).hexdigest(),
    }


def required(qf, plan):
    layer = plan.get('fo_host', {}).get('layers', {}).get('w6c_ingredient')
    if layer not in LAYERS or not qf.VARIANT:
        return False
    value = plan['w6c_ingredient']
    if 'opening_qa' in value:
        qf.require(value['opening_qa'] == REVISION or
                   (layer == 'RF_open' and value['opening_qa'] in (uj2.REVISION, uj3.REVISION, uj4.REVISION)),
                   'UJ: unknown opening QA revision for this runner')
        return True
    _, event = qf.PK.OK.ek5()
    legacy = value['travel_position'] == list(event.BED_LANDING) and set(qf._head()) <= set(plan['input'].split(','))
    qf.require(not legacy, 'UJ: outdoor 0065 hop is unreachable from the old bedroom script; use a revised checkpoint plan')
    return False


def check(qf, files, plan):
    value = plan['w6c_ingredient']
    if value['opening_qa'] == uj4.REVISION:
        return uj4.check(qf, files, plan)
    if value['opening_qa'] == uj3.REVISION:
        actual = plan['input'], plan['capture_frames'], plan['stop_frame']
        qf.require(plan['label'] == uj3.LABEL and plan['supplied_save_seed'] == uj3.SEED
                   and actual == uj3.timeline(qf), 'UJ3: expected the private seed and focused approach')
        report = uj3.checkpoint(qf, files, value)[2]
        return dict(report, clock=uj3.prepare_clock(qf))
    if value['opening_qa'] == uj2.REVISION:
        expected = uj2.timeline(qf, qf.VARIANT)
        actual = plan['input'], plan['capture_frames'], plan['stop_frame']
        qf.require(actual == expected, 'UJ2: expected the early encounter approach and capture timeline')
        return uj2.checkpoint(qf, files, value)[2]
    _, _, report = checkpoint(qf, files, value)
    timeline = plan['input']
    house = qf.VARIANT == 'mom'
    qf.require(timeline == inputs(timeline, house), 'UJ: missing the dedicated 0065 input window or legacy bedroom input remains')
    frames = [int(key.split(':', 1)[0]) for key in timeline.split(',')]
    qf.require(frames == sorted(set(frames)) and frames[-1] < plan['stop_frame']
               and any(frame >= TARGET_TALK for frame in frames), 'UJ: checkpoint input must reach its target interaction')
    return report


def mount(qf, files, value, data):
    revision = value.get('opening_qa')
    prepare = {uj2.REVISION: uj2.checkpoint, uj3.REVISION: uj3.checkpoint,
               uj4.REVISION: uj4.checkpoint}.get(revision, checkpoint)
    trigger_file, travel_file, report = prepare(qf, files, value)
    member, raw = trigger_file
    files['ek5'][member] = raw
    member, raw = travel_file
    target = qf._target(Path(data), 'ek5', member)
    qf.require(target.is_file(), 'UJ: expected the private travel table before retargeting it')
    target.unlink()
    with open(target, 'xb') as stream:
        stream.write(raw)
    if revision == uj3.REVISION:
        report['clock'] = uj3.prepare_clock(qf, data)
    if revision == uj4.REVISION:
        report['clock'] = uj4.daylight(value, data)
    return report

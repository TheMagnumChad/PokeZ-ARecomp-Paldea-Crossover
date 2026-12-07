"""Check the Medali chef rules and RS stage against private stock and Compass data."""
import json
import sys

sys.dont_write_bytecode = True
import KP_chef as chef
import KP_trace as trace
import RS_raid_shards as raid
import SB_build as host
from W13_compass_delta import open_oracle
from W25_gym_tests import Msg


DYNAMIC = 'script/lua/bin/release/main_dynamic/main_dynamic.blua'
COST_SYMBOL = 'S10C30E20FF72D2CF'


def check():
    stock, lua = trace.protos()
    oracle, members, _ = open_oracle()
    with oracle:
        compass = lua.load(oracle.read('romfs/' + DYNAMIC))
    def involved(root):
        return [(path, p) for path, p in lua.walk(root) if COST_SYMBOL in p.k]

    def function_body(proto):
        return proto.k, proto.code, [function_body(child) for child in proto.p]

    pairs = list(zip(involved(stock['dyn']), involved(compass), strict=True))
    host.kp.require(len(pairs) == 4, 'Expected chef, menu, bag and constant prototypes')
    for (sp, s), (cp, c) in pairs:
        host.kp.require(function_body(s) == function_body(c), f'Compass chef rules differ: {sp} / {cp}')
    const = pairs[-1][0][1]
    cost_at = next(i for i, word in enumerate(const.code) if word & 127 == 3 and const.k[word >> 15] == COST_SYMBOL)
    cost_word = const.code[cost_at + 1]
    host.kp.require(cost_word & 127 == 1 and (cost_word >> 15) - 65535 == chef.COST == 50,
                    'Expected a 50-shard chef cost')
    host.kp.require([list(r) for r in chef.TABLE] == trace.gem_rows(lua, const), 'Chef target rows changed')
    host.kp.require(not any('/script/sub_011.' in p for p in members), 'Compass replaces the chef text bank')
    items = chef.za_items()
    raid_by_sv_item = dict(zip(raid.SV_IDS, raid.SHARDS.values(), strict=True))
    host.kp.require(host.kp.rows() == [(gem, raid_by_sv_item[item]) for gem, item, _, _ in chef.TABLE]
                    and items[99] == raid.SHARDS['STELLAR'] == 2708, 'Chef and raid shard IDs differ')

    rs_manifest = json.loads((raid.OUT / raid.MANIFEST).read_bytes())
    item_rel = raid.den.PREFIX + raid.bi.ZA_ITEMS
    raw_items = (raid.OUT / item_rel).read_bytes()
    host.kp.require(raid.cl.digest(raw_items) == rs_manifest['files'][item_rel]['sha256'], 'RS item stage changed')
    staged = raid.bi.indexed(raid.bi.tables(raw_items), lambda row: raid.bi.scalar(row, 0))
    host.kp.require(set(items.values()) <= staged.keys(), 'RS item stage lacks a chef shard')

    svc = json.loads((chef.ROOT / 'sidecar/kp_service.json').read_bytes())
    prompt, short = (svc['messages'][chef.MSG[i]] for i in (4, 5))
    banks = list((chef.ROOT / 'romfs/ik_message/dat').glob('*/script/kp_tera.dat'))
    host.kp.require(bool(banks), 'No staged chef text banks')
    for dat in banks:
        lines = Msg(dat.read_bytes(), dat.with_suffix('.tbl').read_bytes())
        host.kp.require(prompt in lines.labels and short in lines.labels, f'Chef text missing in {dat}')
    fixture = [dict(egg=False, locked=False, tera=5)]
    refused = chef.serve(False, {2549: 49}, fixture, {})
    paid = chef.serve(False, {2549: 51}, fixture, {'menu': [99], 'mon': [0], 'yes': [True]})
    host.kp.require(refused['lines'] == [chef.MSG[4], chef.MSG[5]]
                    and refused['bag'] == {2549: 49} and refused['party'] == fixture
                    and paid['changed'] == (0, 99) and paid['bag'] == {2549: 1}, 'Chef reference behavior changed')
    return {'stock_compass_equal_protos': [[a[0], b[0]] for a, b in pairs],
            'cost': 50, 'matching_shards': len(items), 'stellar_item': items[99],
            'shortage_bank': chef.BANK, 'shortage_labels': [prompt, short]}


if __name__ == '__main__':
    print(json.dumps(check()))

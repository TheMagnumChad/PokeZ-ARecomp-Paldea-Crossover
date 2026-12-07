"""LB: overlap rules for the KS/LB release layers (HC, HM, IJ, IF, HJ, HL, HY, JW, KB, JY, KA, KN, W20 chain).

Every pair of layers that carries different bytes at the same ROMFS path has one explicit disposition here. Nothing
falls back to "the later layer wins" for a table file:

  table-merge  the file is a row table W21 merges by key (W21_tables NPC/pokemon_data/flag tables, the HX/W5R spawn
               tables). Only different rows of one id between unrelated layers refuse the install.
  supersede    the later layer is built as the revision of the earlier one and is a dependent step in the graph
               (the graph check below enforces that); the earlier layer is not mounted.
  merge        (MA) a composed layer, a step of its own named in `by`, carries the row-level union or regeneration of
               the overlapping files and depends on both layers. The layers keep their other files; the composed
               layer's manifest `replaces` names, per layer, the members a mount must drop in its favour.
  conflict     a real conflict: no merge rule exists for the file and the two layers are not built on each other.
               Both layers stay "staged, not mounted" (BLOCKED) until the fix named in the entry is done.

W21_layers.py --check validates the table against the step graph and the runtime mapping.
Evidence for the table-merge rows is in KS_release_layers.md ("LB application"): a static merge of the real staged
tables of HC, HM, IJ, HJ, HL and JY (and HJ/JW/JY pokemon_data, HX/JW spawner rows) ran with 0 conflicts.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = HERE / 'W21_steps.json'

# step ids this item adds (all are leaf or input steps of the release graph)
LAYER_STEPS = ('w20-moves-07', 'hc-shops', 'hm-shops', 'ij-tms', 'hj-carriers', 'if-picker', 'jw-raid-fidelity',
               'kb-raid-02', 'ka-house', 'kn-rooms', 'jy-story', 'hy-course', 'hl-olive', 'w24-full-cast',
               'if-picker-ij', 'ma-compose', 'ma-house')
# inputs of another step: never mounted themselves (hy-course is baked into the w4town overlay; w24-full-cast only
# changes which cast stage w24-npcs reads; hc-shops is superseded by hm-shops)
INPUT_ONLY = {'hy-course': 'baked into the w4town-towns overlay (hyc layer)',
              'w24-full-cast': 'feeds w24-npcs through the {w24_suffix} marker; opt-in, fallback = ordinary cast',
              'hc-shops': 'superseded by hm-shops (HM is the 1:1 SV revision of HC)'}
BLUEBERRY_STAGES = ('penny-02', 'blueberry-03', 'trials-03')


def blueberry_battles(stages):
    roots = stages.get('sl-encounters', ())
    if not roots:
        return (), None
    if tuple(root.name for root in roots) != BLUEBERRY_STAGES:
        raise ValueError('W21 Penny/Blueberry ingredients differ from their declared mount order')
    return roots[:2], roots[2]

NPC = 'NPC tables'
FLAG = 'system_flag'
TRIG = 'trigger_map_t2.bin'
EVENT = 'event_ik.blua'
TALK = 'npc_talk_data.bin'
SHOP = 'shop_item.bin + shop_item_lineup.bin'
ITEM = 'item_data.bin'
ITEMTXT = 'iteminfo/itemname .dat/.tbl (11 languages)'
SPAWN = 'pokemon_spawner_data_array.bin'
POKE = 'pokemon_data_array.bin'
SCENE = 'p1_ekhm.trscn + p1_ekhm_0.trscn (root scenes)'

# the 21 overlapping pairs KS found, in KS order. files = the differing logical paths (short names).
PAIRS = [
    dict(a='hc-shops', b='hm-shops', files=[TRIG, TALK, NPC], how='supersede',
         note='hm-shops depends on hc-shops and is the revision (shops-02 replaces shops-01 tables, HM_shops2.md); '
              'shops-01 is not mounted. NPC rows are merged anyway.'),
    dict(a='hc-shops', b='ij-tms', files=[TRIG, EVENT, ITEM, SHOP, NPC], how='supersede',
         note='moot: hc-shops is not mounted (superseded by hm-shops); the remaining overlap is hm-shops/ij-tms.'),
    dict(a='hc-shops', b='if-picker', files=[ITEM], how='supersede',
         note='moot: hc-shops is not mounted; shops-02 does not replace item_data (HM_shops2.py refuses it).'),
    dict(a='hc-shops', b='hj-carriers', files=[NPC], how='table-merge', note='placement/transform rows differ by id.'),
    dict(a='hc-shops', b='hl-olive', files=[NPC], how='table-merge', note='placement rows differ by id.'),
    dict(a='hc-shops', b='jy-story', files=[TRIG, EVENT, TALK, FLAG, NPC], how='supersede',
         note='moot: hc-shops is not mounted; the remaining overlap is hm-shops/jy-story.'),
    dict(a='hm-shops', b='ij-tms', files=[TRIG, EVENT, SHOP, NPC], how='merge', by='ma-compose',
         note='IJ appends its nine counters to tm-02 (HU) tables built from stock, not to shops-02, so both layers '
              'carried a whole shop_item / shop_item_lineup / event_ik / trigger_map_t2 built from stock. MA: the '
              'trigger rows are a row union (both are stock + appended rows), shop_item/lineup = HM shops-02 + IJ nine '
              'TM lineups (listed for all 9 badge counts, identical), event_ik regenerated once with both layers buys. '
              'NPC tables merge by row as before.'),
    dict(a='hm-shops', b='hj-carriers', files=[NPC], how='table-merge', note='placement/transform rows differ by id.'),
    dict(a='hm-shops', b='hl-olive', files=[NPC], how='table-merge', note='placement rows differ by id.'),
    dict(a='hm-shops', b='jy-story', files=[TRIG, EVENT, TALK, FLAG, NPC], how='merge', by='ma-compose',
         note='JY story stages each ship a whole trigger_map_t2 / npc_talk_data / event_ik built from stock (stock + '
              'appended rows, proto 0.6340 only). MA: trigger and talk rows are unioned, event_ik is regenerated with '
              'the JY menus (ek, jy_desk) next to HM menus. system_flag and NPC tables merge by row.'),
    dict(a='if-picker', b='ij-tms', files=[ITEM, ITEMTXT], how='merge', by='if-picker-ij',
         note='picker-02 was built on W19 items + stock, so item_data and the item text lacked IJ TMs. MA: IF is '
              'restaged on IJ item_data (IF --base-romfs) as IF/picker-03 and IJ TM names/descriptions are merged '
              'into its 22 item text banks by label (IJ labels are sparse, IF base rule needs contiguous ones). '
              'picker-03 replaces picker-02 and IJ item_data and item text.'),
    dict(a='hj-carriers', b='ij-tms', files=[NPC], how='table-merge', note='object template/asset/placement/transform.'),
    dict(a='hj-carriers', b='jy-story', files=[NPC, POKE], how='table-merge', note='pokemon_data rows by id.'),
    dict(a='hj-carriers', b='hl-olive', files=[NPC], how='table-merge', note='object template/asset/placement.'),
    dict(a='hj-carriers', b='jw-raid-fidelity', files=[POKE], how='table-merge', note='pokemon_data rows by id.'),
    dict(a='hl-olive', b='ij-tms', files=[NPC], how='table-merge', note='object template/asset/placement.'),
    dict(a='hl-olive', b='jy-story', files=[NPC], how='table-merge', note='asset/placement rows.'),
    dict(a='ij-tms', b='jy-story', files=[TRIG, EVENT, NPC], how='merge', by='ma-compose',
         note='as hm-shops/jy-story: whole trigger_map_t2 and event_ik per layer; the same composed layer carries both.'),
    dict(a='jw-raid-fidelity', b='jy-story', files=[POKE], how='table-merge', note='pokemon_data rows by id.'),
    dict(a='w5-wrlv', b='jw-raid-fidelity', files=[SPAWN], how='table-merge',
         note='HX uses the selected AO and W13 profile; Compass omits W5R registration controls. One merged copy '
              'under mods/w5-wrlv; JW adds boss rows only.'),
    dict(a='jy-story', b='ka-house', files=[SCENE], how='merge', by='ma-house', also=['kn-rooms'],
         note='JY ek5/ek6 and KA wb/wc both rewrite the two p1_ekhm root scenes; kn-03 carries KA wc copy '
              '(identical bytes) for the house variant. JY only addition is one SubScene link (its Nemona '
              'container) and its dep entry; MA appends both to KA wb and wc roots (house-01).'),
]
# relations outside the 21 pairs that the graph also needs explicit rules for
EXTRA = [
    dict(a='jw-raid-fidelity', b='kb-raid-02', files=['raid tables, den models'], how='supersede',
         note='raid-fidelity-02 starts from the sealed -01 stage (KB_raid_stage2.py); only -02 is mounted. Needs the '
              'mh-27 raid-rules host module.'),
    dict(a='kb-raid-02', b='hm-shops', files=[TRIG], how='merge', by='ma-compose',
         note='-02 rewrites trigger_map_t2 (62 attendant rows); HM/IJ/JY carried whole copies of the same table. '
              'Not in the KS list (it compared -01). Its rows are part of the compose-01 union.'),
    dict(a='ka-house', b='kn-rooms', files=['house root, wc/wb rooms'], how='supersede',
         note='kn-03 uses KA wc for the house and supersedes KA for that variant; mount only the per-room ROMFS '
              'listed in kn-03/fo-rooms.json.'),
    dict(a='ce-doors', b='kn-rooms', files=['room romfs (60 rooms)'], how='supersede',
         note='kn-rooms depends on ce-doors, dy-mesagoza, ea/eb-rooms and eh-academy; listed rooms replace theirs.'),
    dict(a='w20h-weather', b='w20-moves-07', files=['moves/learnset tables'], how='supersede',
         note='moves-04..07 are cumulative on moves-03c; only moves-07 is mounted. Needs the KD host module (mh-28).'),
]
HOW = ('table-merge', 'supersede', 'merge', 'conflict')


def load_steps():
    return {s['id']: s for s in json.loads(STEPS.read_text(encoding='utf-8-sig'))['steps']}


def ancestors(steps, sid, seen=None):
    seen = set() if seen is None else seen
    for d in steps[sid]['depends']:
        if d not in seen:
            seen.add(d)
            ancestors(steps, d, seen)
    return seen


def open_conflicts():
    return [p for p in PAIRS + EXTRA if p['how'] == 'conflict']


def blocked():
    """Steps that must stay staged-not-mounted: every layer of an open conflict."""
    out = {}
    for p in open_conflicts():
        for sid in (p['a'], p['b'], *p.get('also', ())):
            out.setdefault(sid, []).append(f"{p['a']}/{p['b']}: {', '.join(p['files'])}")
    return out


def check(steps=None, packaged=()):
    steps = steps or load_steps()
    handoff = steps['bh-handoff']
    blueberry = steps['sl-encounters']
    if blueberry.get('reference_only') or tuple(Path(o['path']).name for o in blueberry['outputs']) != BLUEBERRY_STAGES:
        raise ValueError('W21 Penny/Blueberry requires the same ordered stages for both Violet sources')
    if not set(handoff['final_text']['after']) <= ancestors(steps, 'bh-handoff'):
        raise ValueError('Final text must follow IJ and the composed picker')
    pairs = {frozenset((p['a'], p['b'])) for p in PAIRS}
    if len(PAIRS) != 21 or len(pairs) != 21:   # KS found 21 overlapping pairs (HC/HM ... HX/JW, JY/KA)
        raise ValueError(f'expected the 21 KS pairs, found {len(PAIRS)}')
    for p in PAIRS + EXTRA:
        for sid in (p['a'], p['b']):
            if sid not in steps:
                raise ValueError(f'{p["a"]}/{p["b"]}: unknown step {sid}')
        if p['how'] not in HOW or not p.get('note'):
            raise ValueError(f'{p["a"]}/{p["b"]}: needs a disposition and a note')
        if p['how'] == 'supersede':
            later, earlier = p['b'], p['a']
            if earlier not in ancestors(steps, later) and not (
                    # a moot pair: the earlier layer is not mounted at all
                    earlier in INPUT_ONLY):
                raise ValueError(f'{later} supersedes {earlier} but does not depend on it in the step graph')
        if p['how'] == 'conflict' and not (p.get('fix') and 'Owner' in p['fix']):
            raise ValueError(f'{p["a"]}/{p["b"]}: a conflict names its fix and owner')
        if p['how'] == 'merge':
            by = p.get('by')
            if by not in steps or by not in LAYER_STEPS:
                raise ValueError(f'{p["a"]}/{p["b"]}: merge needs a composed layer step in `by`, got {by}')
            below = ancestors(steps, by)
            for sid in (p['a'], p['b'], *p.get('also', ())):
                if sid not in below:
                    raise ValueError(f'{by} merges {sid} but does not depend on it in the step graph')
    for sid in LAYER_STEPS:
        if sid not in steps:
            raise ValueError(f'unknown layer step {sid}')
    open_ = blocked()
    both = sorted(set(open_) & set(packaged))
    if both:
        raise ValueError(f'layers with an open overlap conflict are mounted by the runtime: {both}')
    return len(PAIRS), len(open_conflicts()), sorted(open_)


def final_text_files(root, pins):
    """Verify the merged PR, picker, IJ and QG banks before changing a mount."""
    raw = (root / 'qg-manifest.json').read_bytes()
    if sha256(raw).hexdigest() != pins['manifest_sha256']:
        raise ValueError('QG text manifest differs from its pin')
    romfs = root / 'romfs'
    sizes = json.loads(raw)['files']
    files = {rel: romfs / rel for rel in sorted(sizes)}
    hashes = {}
    for rel, source in files.items():
        bank = source.read_bytes()
        if len(bank) != sizes[rel]:
            raise ValueError(f'QG text size differs for {rel}')
        hashes[rel] = sha256(bank).hexdigest()
    if sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest() != pins['inventory_sha256']:
        raise ValueError('QG text inventory differs from its pin')
    return files


def mount_final_text(files, target, *earlier, opening=None):
    """Use one provider per merged bank, independent of mod enumeration order."""
    mod = target / 'mods/qg-sv-text'
    mod.mkdir(parents=True)
    (mod / 'mod.json').write_text(json.dumps({'name': 'qg-sv-text', 'version': '1', 'author': 'QG'}),
                                 encoding='utf-8')
    roots = [romfs for base in (target, *earlier) for romfs in (base / 'mods').glob('*/romfs')]
    openings = {}
    if opening is not None:
        from TF_items import GIFTS, merge_bank
        from UK_items import MATERIALS
        from W17_msg import Msg
        import W19_items as w19
        from BI_items import read_members
        from W9_archive import IMAGES

        source = opening / 'mods' / w19.MOD / 'romfs'
        pairs = [(bank, tuple(w19.message_stem(lang, bank) + ext for ext in ('.dat', '.tbl')))
                 for lang in w19.LANGUAGES for bank in w19.BANKS]
        active = [(bank, pair) for bank, pair in pairs if set(pair) & files.keys()]
        stock = read_members(IMAGES['za'], [rel for _, pair in active for rel in pair])
        slots = list(GIFTS)
        if opening.name == 'items-04':
            slots.extend(row[1] for row in MATERIALS.values())
        if opening.name == 'items-07':
            slots.append(w19.ORB_SLOT)
        for bank, pair in active:
            updated = merge_bank([files[rel].read_bytes() for rel in pair], bank,
                                 Msg(*((source / rel).read_bytes() for rel in pair)),
                                 Msg(*(stock[rel] for rel in pair)), slots)
            openings.update(zip(pair, updated, strict=True))
    for rel, source in files.items():
        dest = mod / 'romfs' / rel
        for romfs in roots:
            (romfs / rel).unlink(missing_ok=True)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if rel in openings:
            dest.write_bytes(openings[rel])
        else:
            os.link(source, dest)


def merges():
    """{composed step: [(a, b, files)]} for every merge pair, for the mount code and the staged check."""
    out = {}
    for p in PAIRS + EXTRA:
        if p['how'] == 'merge':
            out.setdefault(p['by'], []).append((p['a'], p['b'], p['files']))
    return out


PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
COMPOSED = {'ma-compose': PRIVATE / 'ma/compose-01', 'ma-house': PRIVATE / 'ma/house-01'}


def staged_replaces():
    """{composed step: {layer: [members to drop from that layer]}} from the staged manifests (empty where absent).
    A mount must drop these members from each named layer in favour of the composed copy."""
    out = {}
    for sid, root in COMPOSED.items():
        manifest = root / 'manifest.json'
        if manifest.is_file():
            out[sid] = json.loads(manifest.read_bytes()).get('replaces', {})
    return out


def check_staged():
    """If a composed layer is staged, every layer of every merge pair it serves must be named in its `replaces`."""
    staged = staged_replaces()
    for by, pairs in merges().items():
        if by not in staged:
            continue
        named = {k.split(':')[0] for k in staged[by]}
        for a, b, _ in pairs:
            for sid in (a, b):
                if sid not in named:
                    raise ValueError(f'{by} is staged but its manifest does not replace anything of {sid}')
    return sorted(staged)


def report():
    steps = load_steps()
    check(steps)
    return {'pairs': PAIRS, 'extra': EXTRA, 'blocked': blocked(), 'input_only': INPUT_ONLY,
            'merges': merges(), 'staged_composed': check_staged()}


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument('--check', action='store_true')
    cli.add_argument('--json', action='store_true')
    args = cli.parse_args()
    if args.json:
        print(json.dumps(report(), indent=1))
    else:
        n, c, names = check()
        staged = check_staged()
        print(f'{n} pair rules, {c} open conflicts, blocked layers: {", ".join(names) or "none"}; '
              f'{sum(len(v) for v in merges().values())} merge rules via {", ".join(sorted(merges()))}; '
              f'staged composed layers: {", ".join(staged) or "none"}')

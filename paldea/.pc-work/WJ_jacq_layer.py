"""WJ r13: Jacq (tr0140_t_ecology) in the Academy biology room, as a small unmounted layer private/wj-jacq-bio-01.

Contents:
  romfs/ik_chara/model_uq/tr4016_00_tecology/*   hard links: W24 chars3g-full-02's full tr0140 pack with XN's pack
                                                  (xn-chars-all-03, 'tr0140_tecology-tr0140_00') over it,
                                                  so VY_refcheck_stack.py can verify every texture the materials name
  rows.json   merge-ready rows (XR_item_balls recipe shape; a merge() adapter appends them onto the effective tables):
    placement  one NPC row: room a_sch_room03 (SV sub-scene a_sch_room03_kizuna_bio_teacher), room-local position
               (6.05, 0.16, -10.72), rotation y 1.5708 (SV template tr0140_t_ecology.trsot), model slot tr4016_00_tecology
    talk       two trigger rows on that NPC, the two grants SV's scripts give through this actor:
               Paldea completion (kizuna_ecology_e: Shiny Charm 632 x1) and Kitakami completion (s1_sub_010, same tr0140:
               Glimmering Charm 2481 x1, W19-staged); each: flag <DONE_REACHED> on && <DONE_GOT> off ->
               command 25 give [za_item, qty], command 8 set <DONE_GOT> (flags: wj-dex-flags-01 sidecar)
Open (not in this layer): the EH room's port area id and the merge() adapter that writes NPC placement + talk tables.
Usage: WJ_jacq_layer.py build | check
"""
from hashlib import sha256
import json
import os
from pathlib import Path

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
XN = PRIVATE / 'xn-chars-all-03/romfs'
W24 = PRIVATE / 'w24/chars3g-full-02/tr0140_tecology-tr0140_00/romfs'   # full pack; XN overlays its changed files
PACK = 'ik_chara/model_uq/tr4016_00_tecology'
REWARDS = PRIVATE / 'wj-dex-rewards-02/rewards.json'
OUT = PRIVATE / 'wj-jacq-bio-01'
NPC = {'id': 'npc_pld_wj_jacq_bio', 'sv_actor': 'event_kizuna_bio_teacher', 'sv_template': 'tr0140_t_ecology',
       'xn_pack': 'tr0140_tecology-tr0140_00', 'model_slot': 'tr4016_00_tecology', 'room': 'a_sch_room03',
       'room_local_position': [6.05, 0.16, -10.72], 'rotation_y_rad': 1.5708,
       'sv_scene': 'a_sch_room03_event_/a_sch_room03_kizuna_bio_teacher_/a_sch_room03_kizuna_bio_teacher_0.trscn'}


def rows():
    rw = {(r['region'], r['kind']): r for r in json.loads(REWARDS.read_text(encoding='utf-8'))['rows']}
    talk = []
    for region, event in (('paldea', 'kizuna_ecology_e'), ('kitakami', 's1_sub_010')):
        r = rw[(region, 'completion')]
        assert r['za_item'] in (632, 2719), r      # Glimmering Charm = W19 staged id 2719
        talk.append({'npc': NPC['id'], 'sv_event': event, 'condition': {'on': r['flag_reached'], 'off': r['flag_got']},
                     'commands': [{'command': 25, 'give': [r['za_item'], r['qty']]}, {'command': 8, 'set': r['flag_got']}]})
    return {'placement': [NPC], 'talk': talk}


def build():
    src = {p.name: p for p in (W24 / PACK).iterdir() if p.is_file()}
    src.update({p.name: p for p in (XN / PACK).iterdir() if p.is_file()})      # XN wins where both have a file
    assert src, 'tr0140 pack missing'
    import shutil
    shutil.rmtree(OUT / 'romfs', ignore_errors=True)
    man = {}
    for p in sorted(src.values()):
        dest = OUT / 'romfs' / PACK / p.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            os.link(p, dest)
        man[f'romfs/{PACK}/{p.name}'] = sha256(p.read_bytes()).hexdigest()
    body = json.dumps(rows(), indent=1).encode('utf-8')
    (OUT / 'rows.json').write_bytes(body)
    man['rows.json'] = sha256(body).hexdigest()
    (OUT / 'manifest.json').write_text(json.dumps({'layer': 'wj-jacq-bio-01', 'mounted': False, 'files': man}, indent=1))
    return len(man)


def check():
    m = json.loads((OUT / 'manifest.json').read_text())
    for rel, h in m['files'].items():
        assert sha256((OUT / rel).read_bytes()).hexdigest() == h, rel
    assert json.loads((OUT / 'rows.json').read_text()) == rows()
    return {'ok': True, 'files': len(m['files'])}


if __name__ == '__main__':
    import sys
    if (sys.argv[1] if len(sys.argv) > 1 else 'check') == 'build':
        build()
    print(json.dumps(check()))

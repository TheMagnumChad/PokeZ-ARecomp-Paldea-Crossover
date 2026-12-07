"""Stage the signed Cabo Poco contact-writer A/B drafts without running either."""
import json
from hashlib import sha256
from pathlib import Path
from struct import Struct

import VQ_transplant as vq
from W12P_pack import fnv

PRIVATE = vq.SUP.parents[1]
VH = Path('D:/Games/Paldea/temp/vh')
FLAG = 'FSYS_YMAP_FLY_02'
SEED = 'xg-visit-clear-01'


def write(path, value):
    with path.open('x', encoding='utf-8') as out:
        json.dump(value, out, indent=2)
        out.write('\n')


def clear_seed():
    source = vq.SUP/'xt-noon-1030-01'
    raw = (source/'save/save_0/main').read_bytes()
    sign = vq.signer()
    assert sign(raw[:-32]) == raw[-32:]
    assert sha256(raw).hexdigest() == json.loads((source/'receipt.json').read_bytes())['main_sha256']
    blocks = vq.blocks(raw)
    key = 0xed6f46e7
    head, payload = blocks[key]
    record = Struct('<QB7s')
    entries = list(record.iter_unpack(payload))
    assert head.width == len(payload) == 2048*record.size
    hits = [i for i, (name, _, _) in enumerate(entries) if name == fnv(FLAG)]
    assert len(hits) <= 1
    pos = hits[0] if hits else entries.index((fnv(''), 0, bytes(7)))
    updated = bytearray(payload)
    record.pack_into(updated, pos*record.size, fnv(FLAG), 0, entries[pos][2])
    body = bytearray(raw[:-32])
    at = head.offset
    body[at:at+len(payload)] = bytes(c ^ a ^ b for c, a, b in
                                    zip(body[at:at+len(payload)], payload, updated, strict=True))
    result = bytes(body) + sign(body)
    back = vq.blocks(result)
    assert back.keys() == blocks.keys()
    assert all(back[k][1] == (bytes(updated) if k == key else v[1]) for k, v in blocks.items())
    assert [value for name, value, _ in record.iter_unpack(back[key][1]) if name == fnv(FLAG)] == [0]
    dest = vq.SUP/SEED
    (dest/'save/save_0').mkdir(parents=True)
    for name in ('main', 'backup'):
        with (dest/'save/save_0'/name).open('xb') as out:
            out.write(result)
    write(dest/'receipt.json', dict(kind='user_supplied_za_save', source_archive_unchanged=True,
                                   size=len(result), main_sha256=sha256(result).hexdigest(),
                                   source_flag_value=entries[pos][1] if hits else None,
                                   fixture=f'xt-noon-1030-01 private copy with {FLAG} explicit false'))


def prepare():
    clear_seed()
    dest = PRIVATE/'xg-visit-cabo-proof-01'
    dest.mkdir()
    name = 'pos_pld_xg_visit_proof_cabo'
    box = dict(name=name, kind='contact', xyz=[2521.1, 27.49, -737.3], size=[12, 4, 3], rot=[0, 0, 0])
    row = dict(kind=5, params=[name], branches=[dict(
        conds=[[dict(name='flag_condition', op=2, params=[FLAG])]],
        cmds=[[dict(code=8, params=[FLAG, 'TRUE'])]])])
    write(dest/'contact.json', dict(mounted=False, boxes=[box], rows=[row], story_completion_commands=[]))
    for root in (dest, PRIVATE/'xg-travel-unlock-03'):
        contact = root/'contact.json'
        write(root/'manifest.json', dict(kind='xg_visit_contacts', member=contact.name,
                                         sha256=sha256(contact.read_bytes()).hexdigest()))

    template = json.loads((VH/'vhn-99cw-spec.json').read_bytes())
    original = Path(template['command'][-1])
    source_plan = json.loads(original.read_bytes())
    for label, enabled in (('vhn-99xvp', True), ('vhn-99xvc', False)):
        path = original.with_name(label+'.json')
        plan = dict(source_plan, label=label, supplied_save_seed=SEED, candidate_layers=['xg-fly-03'],
                    capture_frames=[2330, 8900, 9640, 10150, 10700, 11250, 11600], stop_frame=11900,
                    input=('900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2680:A:10,3010:A:10,'
                           '9200:PLUS:10,9430:Y:10,9780:B:10,9930:B:10,10200:ZL:40,10280:STICK_UP:100,'
                           '10900:PLUS:10,11160:Y:10'),
                    visit_proof=dict(flag=FLAG, target='Poco Path Lighthouse', ingress='p1_poco_crossover_gate',
                                     requires='VQ successor seal, list filter, and reviewed heading/menu inputs'))
        env = dict(template['env'], VH_SEED=SEED, LARECOMP_SN_FLY='trace', LARECOMP_SP_MAP='1')
        env.pop('VH_VISIT_UNLOCK', None)
        if enabled:
            env['VH_VISIT_UNLOCK'] = (dest/'manifest.json').as_posix()
        spec = dict(template, label=label, env=env, command=[*template['command'][:-1], path.as_posix()],
                    purpose='Static draft. Requires VQ successor seal, list filtering and reviewed inputs.')
        write(path, plan)
        write(VH/(label+'-spec.json'), spec)


if __name__ == '__main__':
    prepare()

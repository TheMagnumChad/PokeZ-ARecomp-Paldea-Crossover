"""XN: dry run of the face bake (RZ) + mask patch (XN_face_masks) for every W24 base pack (read-only).
Per pack: SV blink/mouth curves available (RZ's own picker: RZ_facebake.slot_tracms), face meshes with morph targets
(LOD0 .trmsh MorphShapes), graph facial layers in the .tracl (eye_blink01 / mouth01 masks to extend), already baked.
    XN_bake_dryrun.py [set]   -> D:/Games/Paldea/temp/xn/bake-dryrun.json + summary"""
import collections, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\source')
from za_trinity import Table  # noqa: E402
import RZ_facebake as RZ  # noqa: E402

W24 = Path('D:/Games/Paldea/pc-agent-20261114/private/w24')


def tracl_layers(raw):
    g = Table.root(raw).table(0)
    return {L.string(1) for L in g.tables(0)}


def main(set_name='chars3g-rel-03'):
    rows, tally = {}, collections.Counter()
    for man in sorted((W24 / set_name).glob('*/pack-manifest.json')):
        d = json.loads(man.read_text(encoding='utf-8'))
        if d.get('base'):
            continue
        new = d['template']['path'].split('/')[-2][:-1]
        stem = new[:9]
        mdir = man.parent / 'romfs/ik_chara/model_uq' / new
        mot = man.parent / 'romfs/ik_chara/motion_uq' / new
        r = {'name': d.get('name'), 'host': d.get('graph_host'), 'baked': bool((d.get('td_rel03') or {}).get('bake'))}
        try:
            picks = RZ.slot_tracms({}, d, set())
            r['curves'] = {s: src for s, (raw, src) in picks.items()}
            r['blink'] = picks['08000_eyeblink01'][0] is not None
            r['mouth'] = sum(picks[s][0] is not None for s in RZ.SLOTS[1:])
        except Exception as e:  # noqa: BLE001
            r['curves'] = f'ERROR {e!r}'[:200]
            r['blink'], r['mouth'] = False, 0
        sh = mdir / f'{stem}.trmsh'
        r['morph_meshes'] = sum(1 for m in Table.root(sh.read_bytes()).tables(1) if m.has(14) and m.tables(14)) if sh.is_file() else 0
        tl = mot / f'{stem}_base.tracl'
        lay = tracl_layers(tl.read_bytes()) if tl.is_file() else set()
        r['graph_face_layers'] = sorted(lay & {'eye_blink01', 'mouth01', 'eye01', 'eyebrow01'})
        ok_graph = {'eye_blink01', 'mouth01'} <= lay
        r['verdict'] = ('ready: blink+mouth' if r['blink'] and r['mouth'] == 3 and r['morph_meshes'] and ok_graph else
                        'ready: blink only' if r['blink'] and r['morph_meshes'] and ok_graph else
                        'no graph facial layers (cc graph)' if not ok_graph else
                        'no morph face' if not r['morph_meshes'] else 'no SV curves')
        tally[r['verdict']] += 1
        tally['already baked (RZ generic)'] += r['baked']
        rows[d['key']] = r
    Path('D:/Games/Paldea/temp/xn/bake-dryrun.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
    for k, v in tally.most_common():
        print(f'{v:4d}  {k}')


if __name__ == '__main__':
    main(*sys.argv[1:2])

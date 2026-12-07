"""XR13: W12 model_param interaction radius by Z-A's stock rule (XD11 item 6: all 635 stock rows have
interactionCollision.radius = npcCollision.radius + 0.5 m). Every served row that breaks the rule is set to it;
rows that keep it are untouched. Whole-file layer (model_param is one array): Titan layers (xd/titan-scale-03d) also
carry this file, so XD rebases on this layer or mounts after it. Unmounted. Run with W12_env.PYTHON.
  XR_interact.py   -> private/xr-interact-01 (pin) and private/xr-interact-01-03c (sealed 03-c), tsv per species"""
import hashlib, json, struct, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402
from XD10_collide import PRIV, ZA_ROOT, Root  # noqa: E402

SRCS = {'xr-interact-01': Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs'),
        'xr-interact-01-03c': Path('D:/Games/Paldea/shared-build/store/cand/w12-sv-pokemon-03-c@fca38c620b/romfs')}
MARGIN = 0.5
f32 = lambda v: struct.unpack('<f', struct.pack('<f', v))[0]  # noqa: E731


def main():
    _, pm = W12_env.toolkit()
    for name, src in SRCS.items():
        out = PRIV / name
        assert not out.exists(), out
        doc, schema = pm.load(ZA_ROOT, Root(src), pm.MODEL_PARAM)
        rows, n = [], 0
        for g in doc['values']:
            for r in g['root']:
                n += 1
                npc, it = r['npcCollision']['radius'], r['interactionCollision']['radius']
                want = round(npc + MARGIN, 4)
                if abs(it - want) > 1e-3:
                    r['interactionCollision']['radius'] = want
                    rows.append((r.get('devId'), r.get('formId', 0), npc, it, want))
        (out / 'romfs').mkdir(parents=True)
        pm.save(Root(out / 'romfs'), pm.MODEL_PARAM, doc, schema)
        back, _ = pm.load(ZA_ROOT, Root(out / 'romfs'), pm.MODEL_PARAM)
        got = {(r.get('devId'), r.get('formId', 0)): r['interactionCollision']['radius'] for g in back['values'] for r in g['root']}
        assert all(abs(got[(d, f)] - f32(w)) < 1e-6 for d, f, _, _, w in rows), 'readback'
        body = (out / 'romfs' / pm.MODEL_PARAM).read_bytes()
        mj = json.dumps({'source': 'XR_interact.py', 'proposal': True, 'rule': 'interaction = npc + 0.5',
                         'base': str(src), 'rows_total': n, 'rows_changed': len(rows),
                         'files': {pm.MODEL_PARAM: {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}}}, indent=1)
        (out / f'{name}.json').write_text(mj)
        Path(f'D:/Games/Paldea/temp/xr/xr13/{name}.tsv').write_text(
            'devId\tformId\tnpc_radius\tinteraction_old\tinteraction_new\n' +
            '\n'.join(f'{d}\t{f}\t{a:.3f}\t{b:.3f}\t{c:.3f}' for d, f, a, b, c in rows) + '\n')
        big = sorted(rows, key=lambda x: -abs(x[3] - x[4]))[:6]
        print(name, n, 'rows,', len(rows), 'changed; sha256', hashlib.sha256(mj.encode()).hexdigest(), '| largest', big)


if __name__ == '__main__':
    main()

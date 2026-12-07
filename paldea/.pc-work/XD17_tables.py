"""XD17: (a) the Titan lock-on half-height table the VX/XA hook reads, (b) the Titan talk event additions as a
VX_event_contract provider (no event_ik.blua in romfs).

  halfheight  -> D:/Games/Paldea/temp/xd/titan-half-heights.json: per Titan form (devNo, form) the model height
                 (full-detail mesh, as XD8_sv_sizes), SV scale per phase, H and H/2. Six Titans from
                 titan-sv-sizes.json + Great Tusk (Scarlet, dev 978; mesh read from pm1082 in the SV image, scale
                 4.0/4.0 from nushi_jimen_fp_1082_010/_020). Orthworm has two rows (phase 1 talentScale 0 -> cfg 5,
                 phase 2 talentScale 255 -> cfg 8): the hook picks by the individual's talentScale.
  event       -> private/xd/event-provider-01/event-provider/{event_ik.blua, provider.json}: UW's 25 Herba feeding
                 menus (XD_event.uw_menus) prepended to the OPENING's dispatcher (ek5@c87b927395, sha fe65335b...)
                 instead of the older ek5-tf21-wc base event-compose-01 used. Then VX_event_compose.py compose with the
                 opening + this provider + xc2-centers (the providers in vx-event-compose-01) -> temp test file.
usage: XD17_tables.py halfheight | event"""
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
SIZES = Path('D:/Games/Paldea/temp/xd/titan-sv-sizes.json')
HALF = Path('D:/Games/Paldea/temp/xd/titan-half-heights.json')
NAMES = {962: 'Klawf', 959: 'Bombirdier', 944: 'Orthworm', 986: 'Iron Treads', 931: 'Dondozo', 952: 'Tatsugiri',
         978: 'Great Tusk'}
FORMS = {962: 1, 959: 1, 944: 1, 986: 1, 931: 1, 952: 6}    # titan-scale-03..05 manifest (Titan-only forms)
OPENING = Path('D:/Games/Paldea/shared-build/store/ek5@c87b927395/romfs/script/lua/bin/release/event_ik/event_ik.blua')
OPENING_SHA = 'fe65335b1d7f36d7fdb930ac5a72124661ab89ad02835a990189bd2fd025f493'
OUT = PRIV / 'xd/event-provider-01'
COMPOSED = PRIV / 'vx-event-compose-01/event-provider/compose.json'


def halfheight():
    import XD8_sv_sizes as S
    from W9_archive import Game
    sizes = json.loads(SIZES.read_text(encoding='utf-8'))
    scale = json.loads((PRIV / 'xd/titan-scale-05/manifest.json').read_text(encoding='utf-8'))
    forms = {int(k.split('/')[0]): int(k.split('/')[1]) for k in scale['collision']}
    assert forms == FORMS, forms
    rows = []
    for dev, form in FORMS.items():
        s = sizes[str(dev)]
        h = s['za_model']['height']
        for phase, k in enumerate(sorted(set(s['za_cfg']))):
            rows.append({'species': NAMES[dev], 'devNo': dev, 'form': form,
                         'talentScale': (0 if phase == 0 else 255) if len(set(s['za_cfg'])) > 1 else 'any',
                         'model_height_m': h, 'scale': k, 'H_m': round(h * k, 3), 'half_H_m': round(h * k / 2, 3),
                         'source': f"titan-sv-sizes.json ({s['sv_actor']})"})
    with Game('violet') as g:
        def sv_read(rel):
            rel = 'pokemon/data/' + rel
            own = g.owners([rel])[rel]
            return g.read(rel, own[0]) if own else None
        h = S.extent(sv_read, 'pm1082/pm1082_00_00')['height']
    rows.append({'species': 'Great Tusk', 'devNo': 978, 'form': 'next free Titan form (1 today: served 978 has form 0 '
                 'only; XD7 assigns it at the Scarlet build)', 'talentScale': 'any', 'model_height_m': h, 'scale': 4.0,
                 'H_m': round(h * 4, 3), 'half_H_m': round(h * 2, 3),
                 'source': 'SV pm1082 full-detail mesh (shared data) x SRT 4.0 nushi_jimen_fp_1082_010/_020 (Scarlet only)'})
    doc = {'about': 'Titan lock-on aim: raise the aim to half_H_m above the root for these (devNo, form) only (XD10_lockon_hook.md; '
                    'xa/re-answers.md 3b: devNo u16 model+0x48, shown form u16 model+0x56). Heights = mesh height x Titan scale; '
                    'Z-A and SV meshes are identical for these forms.', 'rows': rows}
    HALF.write_text(json.dumps(doc, indent=1), encoding='utf-8')
    for r in rows:
        print(r['species'], r['devNo'], r['form'] if isinstance(r['form'], int) else '?', r['talentScale'], r['half_H_m'])


def event():
    import W25C_menu as menu
    import XD_event as E
    if OUT.exists():
        raise SystemExit(f'{OUT} exists')
    base = OPENING.read_bytes()
    E.require(sha256(base).hexdigest() == OPENING_SHA, 'opening event_ik changed')
    menus, _ = E.uw_menus()
    body = menu.patch(base, menus, extend=True)
    menu.check(body, menus)
    d = OUT / 'event-provider'
    d.mkdir(parents=True)
    (d / 'event_ik.blua').write_bytes(body)
    prov = {'provider': 'xd-event-provider-01', 'base': 'opening', 'base_sha256': OPENING_SHA, 'keys': sorted(menus),
            'owner': 'XD', 'note': "UW's Titan Herba feeding menus (Arven picnic talk -> kind-10 result rows); keys keep "
                                   "UW's W25C_uw_* names because un-titans-06's trigger rows call them (UW layer retired "
                                   "by event-compose-01); replaces xd/event-compose-01 (romfs blua, older base)"}
    (d / 'provider.json').write_text(json.dumps(prov, indent=1), encoding='utf-8')
    (OUT / 'manifest.json').write_text(json.dumps({'kind': 'vx-event-provider', 'romfs': None, 'sidecars': ['event-provider/'],
                                                   'sha256': sha256(body).hexdigest(), 'size': len(body),
                                                   'replaces_layers': ['event-compose-01']}, indent=1), encoding='utf-8')
    comp = json.loads(COMPOSED.read_text(encoding='utf-8')) if COMPOSED.is_file() else {'providers': []}   # install: alone
    others = [f"{p['name']}={p['file']}@{p['base_file']}" for p in comp['providers'] if p['name'] != 'xd-titan-talk']
    test = Path('D:/Games/Paldea/temp/xd/event_ik.test.blua')
    cmd = [sys.executable, '-B', str(HERE / 'VX_event_compose.py'), 'compose', str(test), str(OPENING),
           f"xd-event-provider-01={d / 'event_ik.blua'}@{OPENING}", *others]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    print(r.returncode, (r.stdout + r.stderr).strip()[-600:])
    test.unlink(missing_ok=True)


if __name__ == '__main__':
    {'halfheight': halfheight, 'event': event}[sys.argv[1]]()

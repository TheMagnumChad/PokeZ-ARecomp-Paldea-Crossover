"""XW: check of XW_ek5_player.patch (+ XW_kn03_house.patch), both loaded from memory, nothing applied.
  XW_ek5_player_check.py          runs both modes below in child processes and prints one summary
  ... unset   EK5_PLAYER unset, legacy holder, sealed importer: ek5-tf21 and jy ek6-tf21 byte-identical to the sealed
              references (the patch changes nothing for queued tests)
  ... player  XW_PLAYER=1 chain ek5 -> jy (+ SV Mom bound) -> ka -> ma into a D: scratch folder (deleted after):
              no stair skip, no t1 harness files, no battle/menu/pokemon tables, door only from p1_ekhm to p1_wrlv,
              qa_only false, both Mom rows on npc_w24_4113. XW_MOM_PACK defaults to the REV 04 chars3g-nu-02 Mom
              pack here (the boot cast's chars3g-fp-01 pack does not exist on this PC yet).
"""
import json
import os
import subprocess
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SCRATCH = Path('D:/Games/Paldea/temp/xw/house-player')
PATCHES = {'EK5_stage.py': 'XW_ek5_player.patch', 'JY_stage.py': 'XW_kn03_house.patch',
           'KA_bedroom.py': 'XW_kn03_house.patch'}


def load_patched(kn03):
    import XW_hfr_check as H
    H.COMPOSED = (*H.COMPOSED, *PATCHES)
    for unit, patch in PATCHES.items():
        if patch == 'XW_kn03_house.patch' and not kn03:
            continue
        raw = H.M.lf((HERE / unit).read_bytes())
        edits = H.read_edits((HERE / patch).read_bytes())[unit]
        body = H.apply(raw, edits)
        assert H.apply(body, edits, reverse=True) == raw
        mod = types.ModuleType(unit[:-3])
        mod.__file__ = str(HERE / unit)
        sys.modules[unit[:-3]] = mod
        exec(compile(body, str(HERE / unit), 'exec'), mod.__dict__)


def unset():
    os.environ.update(EK5_LEGACY_HOLDER='1', W6_TALK='tf21')
    os.environ.pop('EK5_PLAYER', None)
    load_patched(False)
    import XW_house_owned as X
    X.SCRATCH = SCRATCH
    out = X.compare()
    return {k: out[k]['identical'] for k in ('ek5-tf21', 'jy/ek6-tf21')}


def player():
    import shutil
    os.environ.update(XW_PLAYER='1', EK5_PLAYER='1', XW_HOUSE_DU='kn03', W6_TALK='tf21')
    os.environ.pop('EK5_LEGACY_HOLDER', None)
    os.environ.setdefault('XW_MOM_PACK', 'D:/Games/Paldea/pc-agent-20261114/private/w24/chars3g-nu-02/tr0880_mother-tr0880_00')
    load_patched(True)
    import XW_house_owned as X
    if SCRATCH.exists():
        shutil.rmtree(SCRATCH)
    try:
        for what in ('ek5', 'jy', 'ka', 'ma'):
            X.stage(what, SCRATCH)
        E, J, K, M = X.modules(SCRATCH)
        w, T = E.w, E.T
        ek5 = json.loads((SCRATCH / 'ek5-tf21/overlay/overlay-manifest.json').read_bytes())
        ref = json.loads((X.PRIVATE / 'ek5-tf21/overlay/overlay-manifest.json').read_bytes())
        qa_members = [w.FIX11_ROOT, w.L['result'], w.L['btl'], w.L['trdata'], E.menu.EVENT, E.POKEMON + '.bin']
        romfs = SCRATCH / 'jy/ek6-tf21/overlay/mods/ek5/romfs'
        rows = [r for r in T.rows((romfs / w.MAP_TRIGGER).read_bytes()) if r['kind'] == 1]
        codes = sorted({c['code'] for r in rows for b in r['branches'] for g in b['cmds'] for c in g})
        jy = json.loads((SCRATCH / 'jy/ek6-tf21/overlay/overlay-manifest.json').read_bytes())
        import NS_house as NS
        pv = NS.schema(NS.PLACEMENT).decode((romfs / (NS.PLACEMENT + '.bin')).read_bytes())
        mom = {r['id']: r['assetId'] for g in pv['values'] for r in g['root'] if r['id'] in (E.MOM_UP, E.MOM)}
        out = {'qa_only': ek5['qa_only'], 'qa_only_content': ek5['qa_only_content'],
               'qa_members_in_ref': sum(m in ref['files'] for m in qa_members),
               'qa_members_left': [m for m in qa_members if m in ek5['files']],
               'talk_rows': [r['params'] for r in rows if r['params'][0].startswith('npc_pld_ek')],
               'talk_cmd_codes': codes, 'stair_skip_left': 6 in codes,
               'doors': [(d['area'], d['destination']) for d in ek5['doors']],
               'mom_assets': mom, 'player_mom': jy.get('player_mom'),
               'files': {'ek5': len(ek5['files']), 'ek5_ref': len(ref['files']), 'jy': len(jy['files'])},
               'ma': json.loads((SCRATCH / 'ma/house-01/manifest.json').read_bytes())['variants']['wb']['objects']}
    finally:
        shutil.rmtree(SCRATCH, ignore_errors=True)
    return out


if __name__ == '__main__':
    if sys.argv[1:] in (['unset'], ['player']):
        print('XWRESULT ' + json.dumps({'unset': unset, 'player': player}[sys.argv[1]]()))
    else:
        res = {}
        for mode in ('unset', 'player'):
            done = subprocess.run([sys.executable, '-B', __file__, mode], capture_output=True, text=True,
                                  encoding='utf-8', errors='replace', env=dict(os.environ, PYTHONIOENCODING='utf-8'))
            line = [l for l in done.stdout.splitlines() if l.startswith('XWRESULT ')]
            res[mode] = json.loads(line[-1][9:]) if line else {'rc': done.returncode, 'tail': (done.stdout + done.stderr)[-1500:]}
        print(json.dumps(res, indent=1))

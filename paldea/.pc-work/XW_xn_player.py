"""XW: the player boot set's opening cast = XN's xn-opening-cast-02 builder run over the PLAYER house chain instead of
the QA stack (new file; XN_opening_cast*.py are imported unchanged, only their bases and stage folder are rebound).
XN's own bases are QA/dev layers no step builds (rn-open-05, qm-pk-poco-nemona-01, qm-ok-ek5-open-01, nr-ek5-house-01,
ek5-tf21; vh = the VH teaser stack). XN writes WHOLE members (placement array, transform array, pokemon_data, house
leaves, map trigger), so a cast layer built over the QA stack would put the QA rows back over the player stages. Here
the only base is the player jy stage (ek6-tf21: player ek5 + SV Mom), and the 'vh' variant is not built.
  XW_xn_player.py [--stage] [--base ROMFS]   build (and stage into SV_SOURCE.workspace(private/xn-player)/...)
  XW_xn_player.py --check                    builds the player chain in a D: scratch folder (XW_ek5_player_check's
                                             patched modules), then this build over it; prints what it kept/missed
"""
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
SCRATCH = Path('D:/Games/Paldea/temp/xw/xn-player')


def bind(base, stage_dir=None):
    import XN_opening_cast as X
    import XN_opening_cast2 as X2
    X.BASES = {'files': [Path(base)]}
    if stage_dir:
        X2.STAGE = Path(stage_dir)
    return X, X2


def default_base():
    import W6C_build as w
    return w.SV_SOURCE.workspace(PRIVATE / 'jy-player') / 'ek6-tf21/overlay/mods/ek5/romfs'


def check():
    import XW_ek5_player_check as C
    os.environ.update(XW_PLAYER='1', EK5_PLAYER='1', XW_HOUSE_DU='kn03', W6_TALK='tf21')
    os.environ.pop('EK5_LEGACY_HOLDER', None)
    os.environ.setdefault('XW_MOM_PACK', str(PRIVATE / 'w24/chars3g-nu-02/tr0880_mother-tr0880_00'))
    C.load_patched(True)
    import XW_house_owned as H
    shutil.rmtree(SCRATCH, ignore_errors=True)
    try:
        for what in ('ek5', 'jy'):
            H.stage(what, SCRATCH)
        X, X2 = bind(SCRATCH / 'jy/ek6-tf21/overlay/mods/ek5/romfs')
        try:
            trees, report = X2.build()
        except Exception as error:   # (the missing rows are the answer)
            return {'built': False, 'error': f'{type(error).__name__}: {str(error)[:400]}'}
        return {'built': True, 'members': len(trees['files']), 'report': report['files']}
    finally:
        shutil.rmtree(SCRATCH, ignore_errors=True)


if __name__ == '__main__':
    if '--check' in sys.argv:
        print('XWRESULT ' + json.dumps(check()))
    else:
        base = sys.argv[sys.argv.index('--base') + 1] if '--base' in sys.argv else default_base()
        import W6C_build as w
        X, X2 = bind(base, w.SV_SOURCE.workspace(PRIVATE / 'xn-player') / 'xn-opening-cast-02')
        print(json.dumps(X2.stage() if '--stage' in sys.argv else {b: len(t) for b, t in X2.build()[0].items()}))

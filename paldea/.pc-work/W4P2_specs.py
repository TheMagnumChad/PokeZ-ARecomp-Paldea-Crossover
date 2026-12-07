"""W4P2: write the W4P2 plans and slot specs (no game, no lock). Called by W4P2_fixes.py --specs.

Order (D:/Games/Paldea/temp/w4p2-ready.txt):
  1 w4p2-poco      fixture p1_vga1-w4t2cxp (lod pin + min fade) on the er-poco-cliffs-a04 route   [fixture staged]
  2 w4p2-pocol     fixture p1_vga1-w4t2cxl (lod pin only): bisect for 1 (fade vs LOD)            [fixture staged]
  3 w4p2-st        STAGE (lead slot, static, heavy compose): fk-all-st stack + W4T_CLIFF_LOD=pin,
                   W4T_CLIFF_FADE=min, W4T_CLOD_SHADOW=off (w4t _cliff part only; tiles cached)
  4 w4p2-ter       fp-ter poco, hill and sand legs on the W4P2 p1_wrlv (green lines, square shadow, fk-hill enclosure)
  5 w4p2-gym-st    STAGE (static): DU doors stage 'doors-w4p2' pinned to the W4P2 p1_wrlv
  6 w4p2-gym       fk-gym route on doors-w4p2 (Cortondo gym door, flat walls)
  opt w4p2-col-st  STAGE option (issue 4): as 3 + W4C_COL_BANDS=s,m,l,xl,xxl plus W4C_S_DROP_TILES=06_05,06_06,07_05,07_06,08_06 (tapered small rocks) with
                   W4TOWN_COL_BANDS=resident,m,l,xl to stay in the 18,000 window; compose refuses if over.
                   Afterwards rerun 4 and 6 with fresh labels.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
LAYERS = 'lod,water,clod,detail,wmat,w4t,w4c,town,grass'
W4P2_ENV = {'W4T_CLIFF_LOD': 'pin', 'W4T_CLIFF_FADE': 'min', 'W4T_CLOD_SHADOW': 'off'}
READY = Path('D:/Games/Paldea/temp/w4p2-ready.txt')


def _w(name, value):
    (HERE / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    return name


def _spec(label, purpose, script, args, env=None, timeout=3600):
    return {'label': label, 'purpose': purpose, 'cwd': HERE.as_posix(), 'timeout_seconds': timeout,
            'command': [PY, '-B', (HERE / script).as_posix(), *args],
            'env': {'PYTHONIOENCODING': 'utf-8', **(env or {})}}


def main():
    import W4P2_fixes as P
    out = []
    # 1-2: Poco fixtures on the er-poco-cliffs-a04 route
    for variant, label, what in (('cxp', 'w4p2-poco', 'lod pin + min depth fade'),
                                 ('cxl', 'w4p2-pocol', 'lod pin only (bisect: fade vs LOD)')):
        plan = _w(f'{label}.json', P.poco_plan(variant, label))
        out.append(_w(f'{label}-spec.json', _spec(
            label, f'W4P2 Poco cliffs, er-poco-cliffs-a04 route, fixture p1_vga1-w4t2{variant} ({what}). Pass: SV rock '
                   'cliffs show full-detail rock with no green grass lines or dithered seams where rock meets ground; '
                   'compare with er-poco-cliffs-a04 frames.', 'W4P2_poco.py', [(HERE / plan).as_posix()], timeout=1500)))
    # 3: W4P2 stage
    fk = json.loads((HERE / 'fk-all-st-spec.json').read_bytes())
    out.append(_w('w4p2-st-spec.json', _spec(
        'w4p2-st', 'W4P2 STAGE (static, no game; lead slot). Recomposes p1_wrlv from ' + LAYERS + ' with fk-all-st\'s env '
                   'plus W4T_CLIFF_LOD=pin (SV detail models draw lod0 at every LOD level), W4T_CLIFF_FADE=min '
                   '(DepthFadeDistance 1e-4) and W4T_CLOD_SHADOW=off (241 clod rows CastShadow 0). Only the w4t _cliff '
                   'part is rebuilt (pure-Python in-place patches, ~1,580 files); tile parts and other layers are kept. '
                   'Restore the default world afterwards with fk-all-st-spec.json.',
        'W4V_layers.py', ['--stage-apply', 'p1_wrld', LAYERS], {**fk['env'], **W4P2_ENV})))
    # 4: terrain legs (fp-ter poco + hill) on the W4P2 world
    fp = json.loads((HERE / 'fp-ter.json').read_bytes())
    legs = []
    for leg in fp['legs']:
        if leg['label'] in ('fp-poco', 'fp-hill', 'fp-sand'):       # W4T lint: exactly 3 legs, <= 18 captures
            legs.append(dict(leg, label=leg['label'].replace('fp-', 'w4p2-t'),
                             purpose='W4P2 rerun on the W4P2 p1_wrlv (w4p2-st). ' + leg['purpose']))
    plan = _w('w4p2-ter.json', {'legs': legs})
    out.append(_w('w4p2-ter-spec.json', _spec(
        'w4p2-ter', 'W4P2 terrain legs ' + ', '.join(l['label'] for l in legs) + ' (fp-ter poco, hill, sand) on p1_wrlv after '
                    'w4p2-st. Pass: no green lines on the Poco rock, no square dark shadow on the grass, and at the hill '
                    'the avatar is visible with no giant flat polygons around the camera.',
        'W4P2_ter.py', ['--run', (HERE / plan).as_posix()])))
    # 5-6: gym route
    out.append(_w('w4p2-gym-st-spec.json', _spec(
        'w4p2-gym-st', 'W4P2 STAGE (static): DU interiors stage doors-w4p2 pinned to the W4P2 p1_wrlv (after w4p2-st).',
        'W4P2_gym.py', ['stage'])))
    gym = json.loads((HERE / 'fk-gym.json').read_bytes())
    gym['label'] = 'w4p2-gym'
    gym['du_ingredient'] = dict(gym['du_ingredient'], stage='doors-w4p2')
    plan = _w('w4p2-gym.json', gym)
    out.append(_w('w4p2-gym-spec.json', _spec(
        'w4p2-gym', 'W4P2 Cortondo gym door (fk-gym route) on doors-w4p2. Pass: textured gym walls, the avatar visible, '
                    'no frame split at the screen centre.', 'W4P2_gym.py', ['run', (HERE / plan).as_posix()])))
    # option: collision
    out.append(_w('w4p2-col-st-spec.json', _spec(
        'w4p2-col-st', 'W4P2 OPTION STAGE (issue 4, static, heavy: W4C rebuilds every tile): as w4p2-st plus '
                       'W4C_COL_BANDS=s,m,l,xl,xxl plus the OW tapered W4C_S_DROP_TILES set, '
                       'with W4TOWN_COL_BANDS=resident,m,l,xl to stay under the 18,000 collider window (compose refuses '
                       'if over). Keeps W4_SRT_VERSION=2 and W4T_IDX=keep (W4X fix).',
        'W4V_layers.py', ['--stage-apply', 'p1_wrld', LAYERS],
        {**fk['env'], **W4P2_ENV, 'W4C_COL_BANDS': 's,m,l,xl,xxl', 'W4C_S_DROP_TILES': '06_05,06_06,07_05,07_06,08_06', 'W4TOWN_COL_BANDS': 'resident,m,l,xl'})))
    READY.parent.mkdir(parents=True, exist_ok=True)
    READY.write_text(__doc__.split('Order', 1)[1].split('\n', 1)[1] + '\nspecs: ' + ' '.join(out) + '\n',
                     encoding='utf-8')
    print('\n'.join(out))
    return out


if __name__ == '__main__':
    main()

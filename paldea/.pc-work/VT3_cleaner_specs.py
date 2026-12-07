"""VT3: two NOT-queued specs, Area One Janitor (area01_trainer_cleaning), plain Violet vs Compass team.
Clones the W6T trio tf8 pair (stock a02 / compass a01) onto the tf22 W6T stages, starts 3 m in front of the Janitor
and talks/fights. Host za-mh-75 (VP_TEST_HOST), pc6gc memory (LARECOMP_APP_MEMORY_MB 6336 + vq-wh-pc pc6gc romfs).
Expected battle: plain = Gokurin Lv5 (one); Compass = Gokurin Lv8 (W6T's r2 trdata row keeps only Z-A-stock
species, so Compass' 2nd Pokemon, Umidhiguda Lv10, is not in the row). Inputs are PROVISIONAL (talk A taps + attack
A taps): the lead tunes them on the first run, like TB's tails.
    python VT3_cleaner_specs.py      -> VT3_vt3-cleaner-{plain,compass}-01[-spec].json (refuses overwrite)"""
import json
from pathlib import Path

H = Path(__file__).resolve().parent
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
PAIRS = {'plain': ('W6T_w6t-trio-a02-t1-tf8', 'w6t-ds01-t1-r2-tf22', []),
         'compass': ('W6T_w6t-compass-trio-a01-t1-tf8', 'w6t-c-ds01-t1-r2-tf22', ['--compass'])}
INPUT = ('900:A:10,1850:A:10,4200:A:10,4500:A:10,4800:A:10,5100:A:10,5400:A:10,5700:A:10,6000:A:10,'
         '6600:A:10,7200:A:10,7800:A:10,8400:A:10,9000:A:10')   # talk, challenge text, then first move repeatedly


def main():
    for kind, (src, stage, flags) in PAIRS.items():
        label = f'vt3-cleaner-{kind}-01'
        cp, sp = H / f'VT3_{label}.json', H / f'VT3_{label}-spec.json'
        assert not cp.exists() and not sp.exists(), cp
        for d in ('runs', 'unified-za-qa'):
            assert not (PRIV / d / label).exists() and not (PRIV / d / f'paldea-unified-za-{label}').exists(), label
        man = json.loads((PRIV / stage / 'overlay/overlay-manifest.json').read_text(encoding='utf-8'))
        t, = (t for t in man['trainers'] if t['sv_id'] == 'area01_trainer_cleaning')
        x, y, z = t['za_xyz']
        c = json.loads((H / f'{src}.json').read_text())
        s = json.loads((H / f'{src}-spec.json').read_text())
        c['label'] = label
        c['stop_frame'], c['capture_frames'], c['input'] = 10200, [1800, 4300, 4900, 5500, 6100, 7300, 8500, 9700], INPUT
        ing = c['w6t_ingredient']
        ing['w6t'] = man['stage']
        ing['travel_position'] = [x, y, z + 3.0]   # shortcut: 3 m on +z, facing not set; tune if the talk misses
        ing.pop('fix8', None)
        cp.write_text(json.dumps(c, indent=1))
        env = dict(s['env'], W6_TALK='tf22', VP_TEST_HOST='za-mh-75', LARECOMP_APP_MEMORY_MB='6336',
                   VT3_PC_PROFILE=(PRIV / 'vq-wh-pc/vq-wh-pc.json').as_posix() + '|pc6gc')
        spec = dict(s, label='paldea-unified-za-' + label, env=env,
                    purpose=(f'VT3 Compass check, {kind}: Area One Janitor ({t["trid"]}) battle on the tf22 W6T stage '
                             f'{man["stage"]}. Expect {"Gokurin Lv8" if kind == "compass" else "Gokurin Lv5"}; '
                             'SEE the send-out level. NOT queued; provisional talk/attack inputs; pc6gc profile must be '
                             'mounted by the slot runner (W6T --run has no VH_EXTRA hook).'),
                    command=[s['command'][0], '-B', (H / 'W6T_trainers.py').as_posix(), *flags,
                             '--doubles', 'singles', '--run', cp.as_posix()])
        sp.write_text(json.dumps(spec, indent=1))
        print(sp.as_posix())


if __name__ == '__main__':
    main()

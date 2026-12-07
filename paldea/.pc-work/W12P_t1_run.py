"""W12P trainer-species test (t1 A/B site, same boot/taps/captures as W6C a21): Distan's stock row (Ev_sub_004_010
shape, -20b setup) with poke1 = W12 Tarountula L16 [Tackle, String Shot], on W6C stage paldea-w6-trainers-20t, with
the W12P revision mounted last.

  W12P_t1_run.py --specs                 (re)write W12P_w12p-a22t{,-spec}.json next to this file
  W12P_t1_run.py <control.json> --dry-check   static: W6C t1 dry check + W12P_pack.check
  W12P_t1_run.py <control.json>          run (lead slot only) on za-mh-17 through MH17_run.py with
                                         LARECOMP_W12P_PACKS=1 (the plan's w12p_host block). Refuses unless za-mh-17 is
                                         built + smoked and carries the [w12p-packs] marker.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from W6C_run import PY  # noqa: E402

LABEL = 'w12p-a22t'
REVISION = 'w12p-trainer-packs-01'
PURPOSE = (
    'W12P (W12P_trainer_species.md). a17a: a W12 species in a trainer party reads only its loose trpokecfg; stock '
    'species come as one folder pack (trpokecfg + model + motions) and the battle uses what the pack brought. '
    'W12P registers a stock-shaped pack for pm1022 (Tarountula) via a merged data.trpfd + data.trpfs tail '
    '(host merge W12P_fs_packs.c, MH module w12p-packs in za-mh-17, LARECOMP_W12P_PACKS=1 via MH17_run.py). This run: a20b/a21b setup (Distan whole row, stock s14) with poke1 = Tarountula L16 '
    '[Tackle, String Shot], Fletchling/Skiddo unchanged. Readout: game.log "[w12p-packs] merged" and a pack read of '
    'ik_pokemondatapm1022...base.trmdt.trpak at the preloads (no loose pm1022 trpokecfg), then a Pokemon at the '
    'opponent spot by f10200 and a send-out = W12 species are trainer-usable: pack every W12 folder. "withheld" in '
    'the log = guard failed (read nothing else). Merged + pack read but stall = the trainer path needs more than the '
    'pack (compare with a21b).')


def plan():
    import W6C_build as B
    import W6C_t1_run as R
    label, c = R.plan17('t', LABEL, B.TRAINER_STAGE_20T)
    c['w6c_ingredient']['w12p'] = REVISION
    c['w12p_host'] = {'module': 'w12p-packs', 'env': {'LARECOMP_W12P_PACKS': '1'}, 'log_prefix': '[w12p-packs]',
                      'layers': {'w6c_ingredient': 'W12P_t1_layer'}}
    return label, c


def specs():
    label, c = plan()
    path, spec = HERE / f'W12P_{label}.json', HERE / f'W12P_{label}-spec.json'
    path.write_text(json.dumps(c, indent=2) + '\n')
    spec.write_text(json.dumps({'label': f'paldea-unified-za-{label}', 'purpose': PURPOSE, 'cwd': HERE.as_posix(),
                                'timeout_seconds': 2400,
                                'command': [PY, '-B', (HERE / 'W12P_t1_run.py').as_posix(), path.as_posix()],
                                'env': {'PYTHONIOENCODING': 'utf-8'}}, indent=2) + '\n')
    return [spec.name, path.name]


if __name__ == '__main__':
    if sys.argv[1:2] == ['--specs']:
        print('\n'.join(specs()))
        raise SystemExit(0)
    path = Path(sys.argv[1])
    control = json.loads(path.read_bytes())
    import W12P_t1_layer
    if len(sys.argv) > 2 and sys.argv[2] == '--dry-check':
        print(json.dumps(W12P_t1_layer.dry_check(control['w6c_ingredient'])))
        raise SystemExit(0)
    import MH17_run
    import W12P_pack
    exe = MH17_run.run.PRIVATE / MH17_run.run.HOST_DIR / 'lasrecomp.exe'
    if not exe.is_file() or not W12P_pack.host_has_merge(exe):
        print('W12P: za-mh-17 is not built or has no W12P merge (W12P_fs_packs.c); without it this run repeats '
              'a17a. Not run.')
        raise SystemExit(2)
    raise SystemExit(MH17_run.main([str(path)]))

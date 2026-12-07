"""Replay native input against a disposable copy of the user's current test save."""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from delibird_user_test import GAME, HOST, P, REPO, ROOT, environment, inventory, verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    parser.add_argument('inputs')
    parser.add_argument('frames')
    parser.add_argument('--royale-seed', action='store_true')
    parser.add_argument('--royale-aftermath', action='store_true')
    parser.add_argument('--form-fixture', action='store_true')
    parser.add_argument('--normal-palette', action='store_true')
    parser.add_argument('--portrait-path-probe', action='store_true')
    parser.add_argument('--stock-portrait-probe', action='store_true')
    parser.add_argument('--observe-portrait', action='store_true')
    parser.add_argument('--sack-candidate', action='store_true')
    args = parser.parse_args()
    assert not args.normal_palette or args.form_fixture
    assert re.fullmatch(r'(baseline|revision|live)-[0-9]{2}', args.label)
    frames = list(map(int, args.frames.split(',')))
    assert frames == sorted(set(frames)) and 1 <= frames[0] <= frames[-1] <= 12000
    verify()
    original_save = inventory(ROOT/'save')
    source = ROOT/'data/mods'
    candidate = P/'private/mega-delibird-integration-01/gameplay-revision-03'
    replay = P/'private/mega-delibird-integration-01/gameplay-replays'/args.label
    replay.mkdir(parents=True)
    mods = replay/'data/mods'
    shutil.copytree(source, mods)
    if args.sack_candidate:
        sack = candidate.parent/'gameplay-sack-02/romfs'
        assert len(inventory(sack)) == 10
        shutil.copytree(sack, mods/'mega-delibird/romfs', dirs_exist_ok=True)
    if args.label.startswith('revision'):
        shutil.copytree(candidate/'romfs', mods/'mega-delibird/romfs', dirs_exist_ok=True)
    if args.label.startswith('live'):
        assets = candidate.parent/'gameplay-live-02/romfs'
        assert len(list(assets.glob('ik_pokemon/data/pm0225/pm0225_51_00/icon/*.bntx'))) == 2
        shutil.copytree(assets, mods/'mega-delibird/romfs', dirs_exist_ok=True)
        if args.stock_portrait_probe:
            icons = mods/'mega-delibird/romfs/ik_pokemon/data/pm0225'
            stock = icons/'pm0225_00_00/icon'
            stock.mkdir(parents=True, exist_ok=True)
            for variant in (0, 1):
                name = f'pm0225_51_00_00_{variant}'
                alias = f'pm0225_00_00_00_{variant}'
                raw = (icons/'pm0225_51_00/icon'/f'{name}.bntx').read_bytes()
                (stock/f'{alias}.bntx').write_bytes(raw.replace(name.encode(), alias.encode()))
        if args.portrait_path_probe:
            icons = mods/'mega-delibird/romfs/ik_pokemon/data/pm0225'
            for variant in (0, 1):
                name = f'pm0225_51_00_00_{variant}'
                raw = (icons/'pm0225_51_00/icon'/f'{name}.bntx').read_bytes()
                for folder in ('00', '01', '51'):
                    for form in ('00', '01', '51'):
                        if folder == form == '00':
                            continue
                        for sex in ('00', '01', '02'):
                            alias = f'pm0225_{form}_00_{sex}_{variant}'
                            path = icons/f'pm0225_{folder}_00/icon/{alias}.bntx'
                            if not path.exists():
                                path.parent.mkdir(parents=True, exist_ok=True)
                                path.write_bytes(raw.replace(name.encode(), alias.encode()))
    if args.royale_seed or args.form_fixture:
        from delibird_royale_seed import create
        create(replay/'save', aftermath=args.royale_aftermath, form_fixture=args.form_fixture,
               normal_palette=args.normal_palette)
    else:
        shutil.copytree(ROOT/'save', replay/'save')
    reference = P/'private/unified-za-qa/stock-royale-trainer-result-01/settings.ini'
    shutil.copyfile(reference if args.royale_seed else ROOT/'settings.ini', replay/'settings.ini')
    (replay/'data-home').mkdir()
    shots = replay/'data/build/frames'
    shots.mkdir(parents=True)
    env = environment(replay)
    env.update(LARECOMP_HIDDEN='1', LARECOMP_NO_USER_INPUT='1', LARECOMP_NO_AUDIO='1',
               LARECOMP_NO_MOVIE_AUDIO='1', SDL_AUDIODRIVER='dummy', LARECOMP_INPUT=args.inputs,
               LARECOMP_SHOT_AT=args.frames, LARECOMP_SCREENSHOT_EVERY='0',
               LARECOMP_WINDOW_SHOT=str(frames[-1]+30), LARECOMP_EXIT_AFTER_SHOT='1',
               LARECOMP_LOG_READS=str(replay/'romfs-reads.log'))
    if args.label.startswith('live'):
        env.update(LARECOMP_FNPROF=f'{frames[0]}:{frames[-1]}', LARECOMP_FNPROF_X0='70003aa940',
                   LARECOMP_FNPROF_OUT=str(replay/'mega-counter.txt'))
    if args.royale_seed:
        env.update(LARECOMP_WINDOW='960x540', LARECOMP_SWKBD_ANSWER='PaldeaQA')
    host = HOST
    if args.observe_portrait:
        from build_delibird_portrait_observer import OUT
        receipt = json.loads((OUT/'receipt.json').read_text())
        assert receipt['portrait_observer'] is True and receipt['read_only'] is True
        host = OUT/'lasrecomp.exe'
        from delibird_user_test import sha
        assert sha(host) == receipt['host_sha256']
        env.update(LARECOMP_QA_DELIBIRD_PORTRAIT='1', LARECOMP_FNPROF=f'0:{frames[-1]}')
    helper = P/'mailbox/run_za_judge_observation.py'
    code = helper.read_text(encoding='utf-8').split('\nresume=OUT.exists()', 1)[0]
    bindings = {}
    exec(compile(code, str(helper), 'exec'), bindings)
    result = bindings['isolated_run']([str(host), '--play', str(GAME)], REPO, env, replay/'game.log', 245)
    assert result['exit_code'] == 0 and not result['global_input_or_desktop_switch']
    assert all((shots/f'frame_{f:05}.png').is_file() for f in frames)
    assert inventory(ROOT/'save') == original_save
    result.update(label=args.label, frames=frames, input=args.inputs, playable_save_unchanged=True,
                  royale_seed=args.royale_seed, form_fixture=args.form_fixture,
                  live_stage='gameplay-live-02' if args.label.startswith('live') else None,
                  portrait_path_probe=args.portrait_path_probe, stock_portrait_probe=args.stock_portrait_probe,
                  normal_palette=args.normal_palette, sack_candidate=args.sack_candidate)
    (replay/'receipt.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()

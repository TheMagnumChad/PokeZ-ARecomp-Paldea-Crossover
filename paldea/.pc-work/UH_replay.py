"""Run the fresh mh-60 BBQ and mh-61 trial controls for the merged hosts."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch


SUFFIX = '-uh01'


def table(compass):
    from TT2_build import table as checked_table

    path, digest = checked_table(compass)
    expected = 'fc9ecbc9d0c6dd76' if compass else 'e24cd734af5689f9'
    if digest != expected:
        raise ValueError('UH needs the sealed BBQ v2 table')
    return path, digest


def sandwich(path, check):
    import TT_run as tt

    labels = {**tt.LABELS, 'sw': tt.LABELS['sw'] + SUFFIX}
    original_env = tt.env_for

    def env_for(kind, compass):
        env = original_env(kind, compass)
        env['LARECOMP_TT_BBQ_TABLE'], env['LARECOMP_TT_BBQ_HASH'] = table(compass)
        return env

    def check_sandwich(plan_path):
        plan = json.loads(plan_path.read_bytes())
        if plan != tt.plans()['sw']:
            raise ValueError('The TT sandwich fixture changed')
        compass = tt.profile()
        row = tt.rows(compass)['missions'][tt.SANDWICH_ROW]
        if (row['type'], row['goal'], row['reward_bp']) != ('SANDWICH', 1, 220 if compass else 150):
            raise ValueError('The forced sandwich row changed in BBQ v2')
        env_for('sw', compass)
        return 'sw', plan, compass

    with (patch.object(tt, 'LABELS', labels), patch.object(tt.st, 'OUT', tt.st.OUT2),
          patch.object(tt, 'env_for', env_for), patch.object(tt, 'released_host', lambda: 'mh-60'),
          patch.object(tt, 'check_plan', check_sandwich),
          patch.object(sys, 'argv', [str(tt.__file__), *(['--check'] if check else []), str(path)])):
        return tt.main()


def board_mount(picker_mount, value, data):
    from AJ_W7_sv_registration_boot import mount
    from OV_w7_table import TABLE_SHA, checked_table

    state = picker_mount(value, data)
    mount(data, {'overlay_sha256': TABLE_SHA}, checked_table())
    return state


def support_board(path, check):
    import SJ_run as sj
    import UD_run as ud
    from OV_w7_table import base, checked_table

    labels = {kind: label + SUFFIX for kind, label in ud.LABELS.items()}
    with (patch.object(ud, 'LABELS', labels), patch.object(ud, 'released_host', lambda: 'mh-60'),
          patch.object(sys, 'argv', [str(ud.__file__), *(['--check'] if check else []), str(path)])):
        kind, _, compass = ud.check_plan(path)
        env = ud.env_for(compass)
        if (env['LARECOMP_TT_BBQ_TABLE'], env['LARECOMP_TT_BBQ_HASH']) != table(compass):
            raise ValueError('UD and the UH host require the same BBQ v2 table')
        if kind == 'buy':
            flags = set(base.names_of(checked_table()))
            if not {ud.COASTAL_FLAG, ud.SAVANNA_FLAG} <= flags:
                raise ValueError('The sealed W7 table must supply the two biome control flags')
            picker_mount = sj.mount
            with patch.object(sj, 'mount', lambda value, data: board_mount(picker_mount, value, data)):
                return ud.main()
        return ud.main()


def trials(path, check):
    import TU_run as tu

    if os.environ.get('TU_MH_HOST') != 'mh-61':
        raise ValueError('Set TU_MH_HOST=mh-61 for the UH trial controls')
    labels = {label + SUFFIX: case for label, case in tu.LABELS.items()}
    plan = json.loads(path.read_bytes())
    with patch.object(tu, 'LABELS', labels):
        if plan != tu.control(plan['label']):
            raise ValueError('The TU fixture changed')
        if check:
            print(f'TU {plan["label"]} fixture and mh-61 selection checked')
            return 0
        return tu.run(path)


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('kind', choices=('sandwich', 'board', 'trials'))
    cli.add_argument('plan', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    return {'sandwich': sandwich, 'board': support_board, 'trials': trials}[args.kind](args.plan, args.check)


if __name__ == '__main__':
    raise SystemExit(main())

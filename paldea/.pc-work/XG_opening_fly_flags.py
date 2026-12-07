"""Optional staging adapter for original SV Fly flag writes at accepted completions."""
import os
from unittest.mock import patch

SWITCH = 'XG_OPENING_FLY_FLAGS'
FLAGS = {
    'common_0000': ('FSYS_YMAP_FLY_01',),
    'common_0210': ('FSYS_YMAP_POKECEN_02',),
    'common_0310': ('FSYS_YMAP_POKECEN_03', 'FSYS_YMAP_POKECEN_05'),
}


def completion(event, commands):
    """Use on the successful completion group only, before any warp."""
    if os.environ.get(SWITCH) != '1':
        return commands
    writes = [{'code': 8, 'params': [flag, 'TRUE']} for flag in FLAGS[event]]
    return commands + [command for command in writes if command not in commands]


def platos_rows(rows_builder):
    """Wrap TZ_story.rows before TZ_open.event_tables encodes the rows."""
    def rows(*args, **kwargs):
        talk, choices, menus = rows_builder(*args, **kwargs)
        if os.environ.get(SWITCH) != '1':
            return talk, choices, menus
        import TZ_story as story
        from EK5_stage import setflag
        marker = setflag(story.flag('platos'))
        hits = [(groups, i, group) for row in talk if row['params'] == [story.actor('platos')]
                for branch in row['branches'] for groups in (branch['cmds'],)
                for i, group in enumerate(groups) if marker in group]
        if len(hits) != 1 or hits[0][2][-1] != marker:
            raise ValueError('Expected the unique final TZ Los Platos completion command')
        groups, i, group = hits[0]
        groups[i] = completion('common_0210', group)
        return talk, choices, menus
    return rows


if __name__ == '__main__':
    commands = [{'code': 8, 'params': ['fixture', 'TRUE']}]
    with patch.dict(os.environ, {SWITCH: '0'}):
        assert completion('common_0000', commands) is commands
    with patch.dict(os.environ, {SWITCH: '1'}):
        for event, flags in FLAGS.items():
            added = completion(event, commands)
            assert [c['params'][0] for c in added[1:]] == list(flags)
            assert completion(event, added) == added
    print('opening post-step default-off, flags, and idempotence verified')

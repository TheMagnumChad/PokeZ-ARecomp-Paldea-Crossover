"""Keep riding captures unchanged and fit the auxiliary profile to Station's bound."""

import sys
from unittest.mock import patch

import za_ride_mount_lead_run as tests


def clipped_control(control):
    def prepare(*args, **kwargs):
        plan, seed, library = control(*args, **kwargs)
        profile = plan['function_profile']
        start, end = profile['frames']
        profile['frames'] = [max(start, end - 1400), end]
        return plan, seed, library
    return prepare


def main(variant, *, retry=False):
    lobby = tests.run.lobby
    original = lobby.run

    def run(**args):
        with patch.object(lobby, 'control', clipped_control(lobby.control)):
            return original(**args)

    if retry:
        label, *values = tests.run.VARIANTS[variant]
        tests.run.VARIANTS[variant] = (label[:-1] + 'r' + label[-1], *values)
    with patch.object(lobby, 'run', run):
        tests.main(variant)


if __name__ == '__main__':
    if sys.argv[1:] == ['check']:
        fake = lambda: ({'function_profile': {'frames': [2000, 4450]}}, None, None)
        plan, _, _ = clipped_control(fake)()
        assert plan['function_profile']['frames'] == [3050, 4450]
    else:
        main(sys.argv[1], retry=sys.argv[2:] == ['retry'])

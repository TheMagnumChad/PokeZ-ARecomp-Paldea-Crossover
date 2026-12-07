"""Common W21 source switches for world and room generators."""
import argparse

from sv_source import fixture_or_selected


def world_args(argv=None):
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument('--edition', choices=('scarlet', 'violet'),
                        help='Require the matching BX donor for this stage')
    parser.add_argument('--compass', action='store_true',
                        help='World geometry uses the stock donor and staged layers')
    args, remaining = parser.parse_known_args(argv)
    if args.edition and fixture_or_selected().edition != args.edition:
        parser.error('selected BX donor does not match --edition')
    return remaining

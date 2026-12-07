"""W17: which SV edition the Pokédex text comes from (Scarlet or Violet). Static, no game.

The shared launcher source determines the edition. Command-line or W17_EDITION values must agree with a
configured copy. The historical fixture can still exercise either bank from the retained Violet image.
Configured outputs are isolated by source identity. The Violet fixture retains its original output names.
"""
import os
from pathlib import Path
from sv_source import fixture_or_selected

EDITIONS = ('scarlet', 'violet')
ENV = 'W17_EDITION'


def from_env():
    source = fixture_or_selected()
    edition = os.environ.get(ENV, source.edition).strip().lower() or source.edition
    if source.game and edition != source.edition:
        raise ValueError(f'{ENV} conflicts with the selected {source.edition} source')
    if edition not in EDITIONS:
        raise ValueError(f'{ENV} must be scarlet or violet, not {edition!r}')
    return edition


def _value(argv, flag):
    if flag not in argv:
        return None
    at = argv.index(flag)
    if at + 1 >= len(argv):
        raise ValueError(f'{flag} needs a value')
    return argv[at + 1]


def resolve(argv):
    """Resolve the edition from argv (see module doc), export it as W17_EDITION and return it."""
    argv = list(argv)
    chosen = {'--scarlet': 'scarlet', '--violet': 'violet'}
    picked = {chosen[a] for a in argv if a in chosen}
    named = _value(argv, '--edition')
    if named:
        picked.add(named.strip().lower())
    config, launcher = _value(argv, '--config'), _value(argv, '--launcher-root')
    if config:
        os.environ['AY_CONFIG'] = str(Path(config).resolve())
    if launcher:
        os.environ['AY_LAUNCHER_ROOT'] = str(Path(launcher).resolve())
    source = fixture_or_selected()
    if source.game:
        picked.add(source.edition)
    if len(picked) > 1:
        raise ValueError(f'Conflicting editions: {sorted(picked)}')
    edition = picked.pop() if picked else from_env()
    if edition not in EDITIONS:
        raise ValueError(f'Unknown edition {edition!r}')
    os.environ[ENV] = edition
    return edition


def suffix(edition):
    """'' for Violet (original output names), '-scarlet' for Scarlet."""
    return '' if edition == 'violet' else '-' + edition


def letter(edition):
    """SV bank letter: A = Scarlet, B = Violet (zukan_comment_A/B, bunpu_comment*_A/B)."""
    return {'scarlet': 'A', 'violet': 'B'}[edition]

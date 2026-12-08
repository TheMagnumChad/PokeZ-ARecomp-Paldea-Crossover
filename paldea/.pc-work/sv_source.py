"""Resolve the launcher's local SV 4.0.0 donor or the explicit Violet QA fixture."""

from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path

from AY_game_paths import load_game_paths


PRIVATE = Path(os.environ.get('W21_PRIVATE_ROOT', 'D:/Games/Paldea/pc-agent-20261114/private'))
LAUNCHER = Path(__file__).resolve().parents[2]
FIXTURE_ROMFS = PRIVATE / 'world-integration-inputs-01/violet/extracted/v400/romfs/romfs.bin'
VERSION_KEY = {'scarlet': 'A', 'violet': 'B'}


@dataclass(frozen=True)
class Source:
    edition: str
    romfs: Path
    game: object | None = None

    def identity(self):
        return self.game.identity() if self.game else None

    def cache(self, base, fixture_name):
        if self.game is None:
            return base / fixture_name
        raw = json.dumps(self.identity(), sort_keys=True).encode()
        return base / f'{self.edition}-{sha256(raw).hexdigest()[:24]}'

    def workspace(self, base):
        return self.cache(base / 'sv-sources', '') if self.game else base


@lru_cache(maxsize=1)
def _validated(config, launcher):
    return load_game_paths(config, launcher)


def game_paths(config=None, launcher=None):
    launcher = Path(launcher or os.environ.get('AY_LAUNCHER_ROOT') or LAUNCHER).resolve()
    config = Path(config or os.environ.get('AY_CONFIG') or launcher / 'crossover.local.json').resolve()
    return _validated(config, launcher)


def selected(config=None, launcher=None, *, expected=None, fixture=False):
    explicit = config or os.environ.get('AY_CONFIG')
    fixture = fixture or os.environ.get('BX_SV_FIXTURE') == '1'
    if fixture and explicit:
        raise ValueError('Use the retained SV fixture or a launcher config separately.')
    if fixture:
        source = Source('violet', FIXTURE_ROMFS)
    else:
        _, game = game_paths(config, launcher)
        image = Path(game.romfs)
        source = Source(game.edition, image if image.is_file() else image / 'romfs.bin', game)
        if not source.romfs.is_file():
            raise ValueError('The selected SV RomFS image is missing.')
    if expected and expected != source.edition:
        raise ValueError(f'Expected {expected}, launcher source is {source.edition}.')
    return source


class CompassUnavailable(ValueError):
    """Compass was requested but cannot be layered on this SV source (message says why and what to run)."""


@dataclass(frozen=True)
class Compass:
    """W13: Compass 2.1.1.1 layered on one SV source. Members come from the private applied stage that
    W13_compass_delta.py --apply built from the launcher's built-in delta and this exact SV copy. No archive is read
    here; players are not asked for a Compass download (user decision 2026-11-30)."""
    source: Source
    root: Path
    manifest: dict

    @property
    def partial(self):
        return bool(self.manifest['partial'])

    def members(self):
        return set(self.manifest['files'])

    def read(self, member):
        record = self.manifest['files'].get(member)
        if record is None:
            return None
        body = (self.root / 'romfs' / member).read_bytes()
        if sha256(body).hexdigest() != record['sha256']:
            raise CompassUnavailable(f'Compass applied stage changed on disk: {member}')
        return body

    def identity(self):
        return {'compass_version': '2.1.1.1', 'delta_revision': self.manifest['delta_revision'],
                'delta_sha256': self.manifest['delta_sha256'], 'edition': self.manifest['edition'],
                'partial': self.partial, 'coverage': self.manifest['coverage'],
                'manifest_sha256': sha256((self.root / 'manifest.json').read_bytes()).hexdigest()}


def compass(source=None, *, allow_partial=False):
    """The validated Compass layer for `source` (default: the selected SV copy).

    Checks: the applied stage exists for this source identity, it was built from the current delta revision, every
    staged file matches its digest on read, and the edition policy. Compass is a Violet mod: Violet applies strictly
    (every base row hash matched). Scarlet gets only the ops whose keys and base hashes revalidate, so it is refused
    unless the caller passes allow_partial=True and records the reported coverage."""
    from W13_compass_delta import APPLIED_BASE, DELTA_DIR, VALIDATED_EDITIONS
    source = source or fixture_or_selected()
    root = source.cache(APPLIED_BASE, 'violet-fixture')
    path = root / 'manifest.json'
    if not path.is_file():
        raise CompassUnavailable(f'No Compass stage for this {source.edition} copy. '
                                 'Run W13_compass_delta.py --apply with the same launcher config first.')
    manifest = json.loads(path.read_text(encoding='utf-8'))
    current = json.loads((DELTA_DIR / 'manifest.json').read_text(encoding='utf-8'))['delta_sha256']
    if manifest['delta_sha256'] != current or manifest['sv_identity'] != source.identity() \
            or manifest['edition'] != source.edition:
        raise CompassUnavailable('The Compass stage belongs to another delta revision or SV copy; re-apply it.')
    if source.edition not in VALIDATED_EDITIONS and not allow_partial:
        c = manifest['coverage']
        raise CompassUnavailable(
            f'Compass 2.1.1.1 is a Violet mod. On {source.edition} only {c["ops_applied"]} of {c["ops_total"]} '
            'delta ops revalidate, so Compass is disabled. Pass allow_partial=True (generator flag '
            '--compass-partial) to layer the revalidated subset and record its coverage.')
    return Compass(source, root, manifest)


def read_layered(paths, layer=None, **resolve_args):
    """{path: (owner, bytes|None, refusal|None)} in W4_area_import.resolve's shape. Members the Compass layer
    provides come from it (owner 'compass:<revision>'); everything else (including .bfbs schemas) from the SV copy."""
    from W4_area_import import resolve
    paths = list(paths)
    out = {}
    if layer is not None:
        for p in paths:
            body = layer.read(p)
            if body is not None:
                out[p] = (f'compass:{layer.manifest["delta_revision"]}', body, None)
    rest = [p for p in paths if p not in out]
    if rest:
        out.update(resolve(rest, **resolve_args))
    return out


def fixture_or_selected():
    """Read old retained stage fixtures only when a stage consumer has no configured source."""
    if os.environ.get('AY_CONFIG') or os.environ.get('AY_LAUNCHER_ROOT') or os.environ.get('BX_SV_FIXTURE') == '1':
        return selected()
    config = LAUNCHER / 'crossover.local.json'
    if config.is_file():
        values = json.loads(config.read_text(encoding='utf-8-sig'))
        if values.get('sv_game_folder') or values.get('za_game_folder'):
            return selected(config)
    return Source('violet', FIXTURE_ROMFS)

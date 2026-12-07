"""Read-only checks for the player's already prepared Z-A and SV inputs."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import struct


ZA_BUILD = bytes.fromhex('b1f12fd919eae86a')  # runtime/main.c, Z-A 2.0.2
ZA_DLC = 'aoc/0100f43008c45002.bin'          # runtime/services/misc.c, Mega Dimension
SV_CODE = ('main', 'sdk', 'subsdk0', 'rtld')  # Tera tools/extract.py: EXEFS_CODE
SV_MERGE = 'BKTR merge; all six IVFC levels verified'  # Tera tools/extract.py: merge receipt
SV_TITLES = {
    'scarlet': ('0100A3D008C5C000', '0100A3D008C5D001', 'expected-v4.0.0.json'),
    'violet': ('01008F6008C5E000', '01008F6008C5F001', 'violet/expected-v4.0.0.json'),
}


def file_hash(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def configured_path(config, name):
    value = config.get(name)
    if not isinstance(value, str) or not Path(value).is_absolute():
        raise ValueError(f'Set {name} to an absolute local path in the launcher configuration.')
    path = Path(value).resolve()
    if path.anchor.startswith('\\\\'):
        raise ValueError(f'{name} must be on a local drive.')
    return path


def source_folder(config, name, *private_roots):
    title = 'Z-A' if name == 'za_game_folder' else 'Scarlet or Violet'
    if not config.get(name):
        raise ValueError(f'Choose the {title} game folder in Settings (F1).')
    folder = configured_path(config, name)
    if not folder.is_dir():
        raise ValueError(f'The {title} game folder does not exist: {folder}')
    if folder == Path(folder.anchor) or any(folder.is_relative_to(root) or root.is_relative_to(folder)
                                           for root in private_roots):
        raise ValueError(f'Choose a separate {title} game folder outside the launcher sources and data folder.')
    return folder


def member(folder, relative):
    path = folder / relative
    if not path.resolve().is_relative_to(folder):
        raise ValueError(f'A game file points outside the selected folder: {path}')
    return path


def required(folder, relative, message):
    path = member(folder, relative)
    if not path.is_file() or not path.stat().st_size:
        raise ValueError(f'{message}: {path}')
    return path


def layout(folder, nested, title):
    direct = member(folder, 'exefs').is_dir()
    prepared = member(folder, f'{nested}/exefs').is_dir()
    if direct == prepared:
        reason = 'has two prepared layouts; select one' if direct else 'has no prepared ExeFS; select an extracted copy'
        raise ValueError(f'The {title} game folder {reason}: {folder}')
    return folder / nested if prepared else folder


def romfs_image(path, message):
    with path.open('rb') as stream:
        header = stream.read(0x50)
    if len(header) != 0x50:
        raise ValueError(f'{message}: {path}')
    size, *fields, data_offset = struct.unpack('<10Q', header)
    length = path.stat().st_size
    if (size != 0x50 or not 0x50 <= data_offset < length
            or any(offset < 0x50 or count == 0 or offset + count > length
                   for offset, count in zip(fields[::2], fields[1::2], strict=True))):
        raise ValueError(f'{message}: {path}')


@dataclass(frozen=True)
class ZaGame:
    root: Path
    exefs: Path
    romfs: Path
    dlc: Path
    exefs_hashes: dict


def validate_za(folder):
    root = layout(folder, 'extracted', 'Z-A').resolve()
    main = required(root, 'exefs/main', 'Z-A ExeFS main is missing')
    sdk = required(root, 'exefs/sdk', 'Z-A ExeFS SDK is missing')
    with main.open('rb') as stream:
        header = stream.read(0x60)
    if len(header) != 0x60 or header[:4] != b'NSO0' or header[0x40:0x48] != ZA_BUILD:
        raise ValueError('Z-A 2.0.2 is required. Apply the 2.0.2 update to your prepared Z-A copy.')
    romfs = member(root, 'romfs.bin')
    if romfs.exists():
        romfs = required(root, 'romfs.bin', 'Z-A base plus update RomFS is missing')
        romfs_image(romfs, 'Invalid Z-A RomFS image')
    else:
        for name in ('data.trpfd', 'data.trpfs'):
            required(root, f'romfs/arc/{name}', 'Z-A base plus update RomFS is incomplete')
        romfs = member(root, 'romfs')
    dlc = required(root, ZA_DLC, 'Z-A Mega Dimension DLC is missing')
    romfs_image(dlc, 'Invalid Z-A Mega Dimension DLC image')
    return ZaGame(root, member(root, 'exefs'), romfs, dlc, {'main': file_hash(main), 'sdk': file_hash(sdk)})


@dataclass(frozen=True)
class SvGame:
    edition: str
    title_id: str
    exefs: Path
    romfs: Path
    dlc: Path
    expected: Path
    exefs_hashes: dict
    index_hash: str
    dlc_hash: str
    image_size: int
    image_mtime_ns: int

    def identity(self):
        return {'edition': self.edition, 'title_id': self.title_id, 'exefs': str(self.exefs),
                'exefs_hashes': self.exefs_hashes, 'romfs': str(self.romfs), 'index': self.index_hash,
                'image_size': self.image_size, 'image_mtime_ns': self.image_mtime_ns,
                'dlc': str(self.dlc), 'dlc_hash': self.dlc_hash}


def validate_sv(folder, tera):
    root = layout(folder, 'extracted/v400', 'Scarlet or Violet')
    relative = root.relative_to(folder)
    exefs = member(folder, relative / 'exefs')
    hashes = {name: file_hash(required(folder, relative / 'exefs' / name, f'SV ExeFS {name} is missing'))
              for name in (*SV_CODE, 'main.npdm')}
    matches = []
    for edition, (title_id, dlc_id, reference) in SV_TITLES.items():
        expected = tera / 'tools/data' / reference
        try:
            manifest = json.loads(expected.read_text(encoding='utf-8-sig'))
            fingerprints = manifest['exefs_sha256']
            if (manifest['title_id'] != title_id or manifest['display_version'] != '4.0.0'
                    or any(not re.fullmatch('[0-9a-f]{64}', fingerprints[name]) for name in SV_CODE)):
                raise ValueError('Unexpected reference data')
        except (OSError, ValueError, TypeError, KeyError) as error:
            raise ValueError(f'Install the cached Tera 4.0.0 reference manifests: {expected}') from error
        if hashes['main'] == fingerprints['main']:
            matches.append((edition, title_id, dlc_id, expected, manifest))
    if len(matches) != 1:
        raise ValueError('Scarlet or Violet 4.0.0 is required. The selected ExeFS main has an unknown or ambiguous fingerprint.')
    edition, title_id, dlc_id, expected, manifest = matches[0]
    mismatches = [name for name in SV_CODE if hashes[name] != manifest['exefs_sha256'][name]]
    if mismatches:
        raise ValueError(f'{edition.title()} 4.0.0 ExeFS has mismatched modules: {", ".join(mismatches)}.')

    aoc_root = Path('extracted/aoc') if relative.parts else Path('aoc')
    dlc = member(folder, aoc_root / dlc_id / 'keyfile.dat')
    if not dlc.is_file():
        raise ValueError(f'{edition.title()} DLC is missing. The Teal Mask and The Indigo Disk require {dlc}.')
    image = required(folder, relative / 'romfs/romfs.bin', 'SV merged base plus update RomFS is missing')
    romfs_image(image, 'Invalid SV RomFS image')
    index = required(folder, relative / 'romfs/index.json', 'SV Tera RomFS merge index is missing')
    index_bytes = index.read_bytes()
    stat = image.stat()
    try:
        receipt = json.loads(index_bytes)
        digest = receipt.get('romfs_sha256')
        reference = manifest.get('romfs')
        if (receipt.get('status') != 'pass' or receipt.get('integrity') != SV_MERGE
                or receipt.get('romfs_size') != stat.st_size
                or not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest)
                or not isinstance(receipt.get('files'), list) or not receipt['files']
                or (reference and (digest, stat.st_size) != (reference['sha256'], reference['size']))):
            raise ValueError('Invalid merge receipt')
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        raise ValueError(f'SV RomFS does not match its verified Tera base plus update merge index: {index}') from error
    return SvGame(edition, title_id, exefs, image.parent, dlc, expected, hashes,
                  hashlib.sha256(index_bytes).hexdigest(), file_hash(dlc), stat.st_size, stat.st_mtime_ns)


def validate_pair(config, data_root, launcher_root):
    za = source_folder(config, 'za_game_folder', data_root, launcher_root)
    sv = source_folder(config, 'sv_game_folder', data_root, launcher_root, za)
    return validate_za(za), validate_sv(sv, configured_path(config, 'karpur_root'))

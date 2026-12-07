"""Stage and verify the release-language names for Violet wardrobe items."""

import argparse
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import SO_school_bags as bags
from W17_dex import SV_LANG, ZA_LANGS
from W17_msg import Msg, write_dat, write_tbl


ae = bags.ae
STAGE = ae.PRIVATE / 'w10/so-bags-03'


def bank_paths(lang, source=False):
    root = 'message' if source else 'ik_message'
    folder = f'{root}/dat/{lang}/common/dressup_item_name'
    return tuple(folder + ext for ext in ('.dat', '.tbl'))


def add_lines(raw, additions):
    bank = Msg(*raw)
    ae.check(bank.roundtrip_ok(*raw), 'Wardrobe bank is not losslessly writable')
    for label, line in additions.items():
        ae.check(label not in bank.index, f'Wardrobe label already exists: {label}')
        bank.labels.append(label)
        bank.lines.append(line)
    result = write_dat(bank.lines), write_tbl(bank.labels_with_max())
    check = Msg(*result)
    ae.check(all(check.get(label) == line for label, line in additions.items()), 'Localized message did not round trip')
    return result


def localized(entries, english_base=bags.UNIFORMS):
    stock_paths = [p for lang in ZA_LANGS if lang != 'English' for p in bank_paths(lang)]
    stock = ae.za_members(stock_paths, ae._Budget())
    src_paths = {p for lang in ZA_LANGS for p in bank_paths(SV_LANG[lang], source=True)}
    source = ae.sv_members(src_paths)
    files = {}
    for lang in ZA_LANGS:
        paths = bank_paths(lang)
        base = tuple((english_base / p).read_bytes() if lang == 'English' else stock[p] for p in paths)
        donor = Msg(*(source[p] for p in bank_paths(SV_LANG[lang], source=True)))
        additions = {entry['label']: donor.get(entry['source_label']) for entry in entries}
        ae.check(all(donor.text(entry['source_label']).strip() for entry in entries),
                 f'Empty Violet source name in {lang}')
        files.update(zip(paths, add_lines(base, additions), strict=True))
    return files, {p: ae.digest(v) for p, v in sorted(source.items())}


def verify_names(root, entries):
    for lang in ZA_LANGS:
        bank = Msg(*[(root / 'romfs' / p).read_bytes() for p in bank_paths(lang)])
        ae.check(all(bank.text(entry['label']).strip() for entry in entries), f'Missing localized wardrobe text in {lang}')


def build_bags(root):
    report = bags.verify()
    new_names, source_hashes = localized(report['bags'])
    for path in report['files']:
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if path.removeprefix('romfs/') not in new_names:
            copyfile(bags.STAGE / path, target)
    for logical, raw in new_names.items():
        target = root / 'romfs' / logical
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    report['files'] = inventory(root)
    report['donor_banks'] = source_hashes
    report['languages'] = ZA_LANGS
    report['description_source'] = None
    write_manifest(root, report)


def inventory(root):
    files = {}
    for path in sorted(root.rglob('*')):
        if path.is_file():
            raw = path.read_bytes()
            files[path.relative_to(root).as_posix()] = {'size': len(raw), 'sha256': ae.digest(raw)}
    return files


def inventory_without_manifest(root):
    files = inventory(root)
    files.pop('manifest.json', None)
    return files


def write_manifest(root, report):
    (root / 'manifest.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    op = cli.add_mutually_exclusive_group(required=True)
    op.add_argument('--stage', action='store_true')
    op.add_argument('--check', action='store_true')
    args = cli.parse_args()
    if args.stage and not STAGE.exists():
        with TemporaryDirectory(prefix='so2-', dir=STAGE.parent) as temp:
            root = Path(temp) / STAGE.name
            build_bags(root)
            verify_names(root, bags.verify(root)['bags'])
            root.rename(STAGE)
    report = bags.verify(STAGE)
    verify_names(STAGE, report['bags'])
    print(f"{STAGE.name}: {len(ZA_LANGS)} languages, {len(report['files'])} files verified")


if __name__ == '__main__':
    main()

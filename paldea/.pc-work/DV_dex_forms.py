"""Regional dex form overlay. All generated files live under the selected private D: stage."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import CT_dex_distribution as ct
import W17_dex as dex
import W17_mount
import W17_w12_02 as w12mount
import W12_build_03b as w12
from W17_flat import root
from W17_msg import Msg, write_dat, write_tbl
from sv_source import PRIVATE, compass, read_layered, selected

MOD = 'w17-sv-pokedex-04'
PERSONAL = 'avalon/data/personal_array.bin'
BANKS = ('zkn_form', 'zukan_comment_A', 'zkn_height', 'zkn_weight')
PROFILES = ('stock', 'compass', 'compass-partial')


def digest(body):
    return sha256(body).hexdigest()


def source_inputs(profile):
    if profile not in PROFILES:
        raise ValueError('Unknown SV profile')
    source = selected()
    if source != dex.SV_SOURCE or source.edition != dex.EDITION:
        raise ValueError('W17 and W12 must use the same selected SV source')
    layer = None if profile == 'stock' else compass(source, allow_partial=profile == 'compass-partial')
    base = ct.revision(source, profile) / 'manifest.json'
    manifest = json.loads(base.read_bytes())
    identity = layer.identity() if layer else None
    if (manifest['name'], manifest['edition'], manifest['sv_identity'], manifest['profile'], manifest['compass'],
        manifest['base_sha256']) != (ct.MOD, source.edition, source.identity(), profile, identity,
                                    w12.sha(dex.OVERLAY / 'overlay-manifest.json')):
        raise ValueError('Wrong W17 -03 parent')
    out = source.workspace(PRIVATE / 'chatgpt/DV') / f'{MOD}-{source.edition}-{profile}'
    return out, layer, {'parent': w12.sha(base), 'source': source.identity(), 'edition': source.edition,
                        'profile': profile, 'compass': identity}


def slots(cs, additions):
    mapping = {tuple(map(int, key.split('-'))): (tuple(value['target']), None)
               for key, value in cs.items()}
    for row in additions:
        sv = tuple(row['sv'])
        if sv in mapping:
            raise ValueError('Duplicate W12 source key')
        mapping[sv] = (tuple(row['target']), row['alias_form'])
    if len({t for t, _ in mapping.values()}) != len(mapping):
        raise ValueError('Duplicate W12 target key')
    return mapping


def layout(mapping, personal, species):
    regions = {}
    for row in species:
        dev, slot = row['dev'], row['slot']
        added = {f: target[1] for (d, f), (target, _) in mapping.items() if d == dev}
        if not added:
            continue
        numbered = {f for forms in row['numbered_forms'].values() for f in forms}
        for region, view in W17_mount.VIEW_OF.items():
            if region not in row:
                continue
            forms = {added.get(f, f) for f in row['numbered_forms'][region] if (dev, f) in personal}
            forms.update(target for f, target in added.items() if f not in numbered)
            regions[(view, row[region], slot)] = sorted(forms)
    return regions


def pair(stem):
    return [stem + ext for ext in ('.dat', '.tbl')]


def donor_name(bank):
    if bank == 'zukan_comment_A' and dex.EDITION == 'violet':
        return 'zukan_comment_B'
    return bank


def rewrite(bank, base, donor, unknown, mapping, personal, counts):
    prefix = dex.FILES[bank][2]
    source_prefix = 'ZKN_COMMENT_B_' if donor_name(bank) == 'zukan_comment_B' else prefix
    holes = dex.stripped_identity(base)
    for (dev, form), ((slot, target), alias) in sorted(mapping.items()):
        options = [form] + ([alias] if alias is not None else [])
        if bank == 'zukan_comment_A':
            options.append(0)
        for candidate in options:
            line = donor.get(source_prefix + '%03d_%03d' % (dev, candidate))
            if line is None or dex.placeholder(line[0]) or (bank != 'zkn_form' and not line[0][0]):
                continue
            if candidate != form and bank in ('zkn_height', 'zkn_weight'):
                dim = int(bank == 'zkn_weight')
                if personal[(dev, form)][dim] != personal[(dev, candidate)][dim]:
                    raise ValueError(f'Invalid dimension alias {dev}-{form}')
            counts['exact' if candidate == form else 'alias_or_species'] += 1
            break
        else:
            if bank != 'zukan_comment_A':
                raise ValueError(f'Missing {bank} for {dev}-{form}')
            line = unknown
            counts['unknown_comment'] += 1
        dex.place(base.lines, base.labels, base.index, holes, prefix + '%03d_%03d' % (slot, target), line)
        if bank == 'zkn_form':
            named = donor.get('ZKN_FORM_NAME_%03d_%03d' % (dev, form))
            if named and not dex.placeholder(named[0]):
                dex.place(base.lines, base.labels, base.index, holes, 'ZKN_FORM_NAME_%03d_%03d' % (slot, target), named)
    blobs = write_dat(base.lines), write_tbl(base.labels_with_max())
    if not Msg(*blobs).roundtrip_ok(*blobs):
        raise ValueError('Patched message banks failed round trip')
    return blobs


def stage(profile):
    out, layer, parents = source_inputs(profile)
    _, plan = W17_mount.verify()
    _, _, baseline, cs = w12.baseline(True)
    census = json.loads(w12.CS_PLAN.read_bytes())
    if (census['sv_identity'], census['edition'], census['baseline_sha256']) != (
            dex.SV_SOURCE.identity(), dex.EDITION, baseline['manifest_sha256']):
        raise ValueError('CS census belongs to another source or -02 baseline')
    mapping = slots(cs, w12.make_plan(True)['add'])
    stems = {f'message/dat/{lang}/common/{name}' for lang in dex.SV_LANG.values()
             for name in ('pokedex', *map(donor_name, BANKS))}
    paths = {p for stem in stems for p in pair(stem)} | {PERSONAL}
    raw = read_layered(sorted(paths), layer, seconds=240, limit=256 << 20)
    if any(p not in raw or raw[p][1] is None for p in paths):
        raise ValueError('Incomplete layered SV dex banks or personal table')
    personal = {}
    for row in root(raw[PERSONAL][1]).vector_tables(0):
        dev, form, _, _, height, weight = row.struct(0, '6H')
        if row.scalar(1, 'B'):
            personal[dev, form] = (height, weight)
    if not mapping.keys() <= personal.keys():
        raise ValueError('W12 forms missing from the selected SV personal table')
    views = layout(mapping, personal, plan['species'])
    files = {'forms.txt': ''.join(f'{v} {n} {s} {f}\n' for (v,n,s), forms in sorted(views.items())
                                  for f in forms).encode('ascii')}
    counts = Counter()
    for lang, sv_lang in dex.SV_LANG.items():
        def donor(bank):
            return Msg(*(raw[p][1] for p in pair(f'message/dat/{sv_lang}/common/{bank}')))
        unknown = donor('pokedex').get('pokedex_04_13')
        if not unknown or dex.placeholder(unknown[0]):
            raise ValueError('Missing localized unknown-entry label')
        for bank in BANKS:
            paths = pair(f'ik_message/dat/{lang}/common/{bank}')
            base = Msg(*[(dex.MOD_ROOT / p).read_bytes() for p in paths])
            blobs = rewrite(bank, base, donor(donor_name(bank)), unknown, mapping, personal, counts)
            files.update(zip(('romfs/' + p for p in paths), blobs, strict=True))
    keys = [[*sv, *target, alias] for sv, (target, alias) in sorted(mapping.items())]
    manifest = {'name': MOD, **parents, 'forms': keys, 'coverage': dict(counts),
                'files': {p: digest(body) for p, body in sorted(files.items())}}
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage_dir = Path(tmp)/MOD
        for path, body in files.items():
            dest = stage_dir / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
        (stage_dir/'manifest.json').write_text(json.dumps(manifest, sort_keys=True), encoding='utf-8')
        if out.exists():
            if json.loads((out/'manifest.json').read_bytes()) != manifest or any(
                    w12.sha(out/p) != h for p,h in manifest['files'].items()):
                raise ValueError('Existing -04 differs; stage a fresh revision')
        else:
            stage_dir.rename(out)
    return {'stage': str(out), 'forms': len(keys), 'regional_species_rows': len(views), **counts}


def seal():
    receipt = json.loads(w12.RECEIPT.read_bytes())
    parent = w12.baseline(False)
    manifest_file = w12.DEST / 'overlay-manifest.json'
    if (receipt['mod'], receipt['sv_identity'], receipt['baseline'], receipt['manifest_sha256']) != (
            w12.NAME, dex.SV_SOURCE.identity(), parent[2], w12.sha(manifest_file)):
        raise ValueError('W12 -03b seal does not match -03 and the selected copy')
    manifest = json.loads(manifest_file.read_bytes())
    if manifest['mod'] != w12.NAME or manifest['sv_identity'] != dex.SV_SOURCE.identity():
        raise ValueError('Unexpected -03b manifest')
    return manifest, receipt, slots(parent[3], receipt['add'])


def mount(value, data, *, profile='compass'):
    data = Path(data).resolve()
    if not data.is_relative_to(PRIVATE.resolve()) or data.is_relative_to(w12.W12.resolve()):
        raise ValueError('Expected a fresh private replay directory')
    manifest, receipt, mapping = seal()
    out, _, parents = source_inputs(profile)
    revision = json.loads((out/'manifest.json').read_bytes())
    expected = {'forms.txt'} | {'romfs/'+p for lang in dex.ZA_LANGS for bank in BANKS
                                for p in pair(f'ik_message/dat/{lang}/common/{bank}')}
    if revision['name'] != MOD or any(revision[k] != v for k,v in parents.items()) or set(revision['files']) != expected:
        raise ValueError('Wrong -04 revision')
    if revision['forms'] != [[*sv, *target, alias] for sv,(target,alias) in sorted(mapping.items())]:
        raise ValueError('Staged form slots differ from W12 seals')
    files = {p: (out/p).read_bytes() for p in expected}
    if any(digest(body) != revision['files'][p] for p,body in files.items()):
        raise ValueError('Damaged -04 file')
    with patch.multiple(w12mount, SOURCE=w12.DEST, MANIFEST_SHA=receipt['manifest_sha256']), patch.object(
            w12mount, 'checked_manifest', return_value=(manifest, receipt['manifest_sha256'])):
        state = ct.mount(value, data, profile=profile)
    mod = data/'mods'/ct.MOD
    actual = dex.personal(Path(state['w17']['personal_source']))
    if any(not actual.get(target, {}).get('present') for target,_ in mapping.values()):
        raise ValueError('Mounted personal table lacks a sealed form')
    rows = [tuple(map(int, line.split())) for line in files['forms.txt'].decode('ascii').splitlines()]
    files['forms.txt'] = ''.join('%d %d %d %d\n' % r for r in rows
                                 if actual.get((r[2], r[3]), {}).get('present')).encode('ascii')
    for p, body in files.items():
        dest = data/(W17_mount.VIEWS_FILE + '.forms') if p == 'forms.txt' else mod/p
        if dest.exists() and os.stat(dest).st_nlink != 1:
            raise ValueError('Expected private mounted file')
        dest.write_bytes(body)
    mod.rename(mod.with_name(MOD))
    state['w17']['mod'] = MOD
    return {**state, 'dv': {'revision': w12.sha(out/'manifest.json'), 'w12': receipt['manifest_sha256']}}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('profile', choices=PROFILES)
    print(json.dumps(stage(parser.parse_args().profile)))

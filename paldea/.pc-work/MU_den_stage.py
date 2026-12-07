"""Build the boss 14 placement trace on sealed FG and raid-fidelity-02 inputs."""

import argparse
from copy import deepcopy
import json
import sys
from tempfile import TemporaryDirectory
from pathlib import Path, PurePosixPath

sys.dont_write_bytecode = True

import GI2_raid_run as gi
import ML_den_build as ml
import W4_scene_write as scene
import W6C_build as w6
import W6C_scene as pose
from CL_raids import checked, digest, json_bytes
from CV_raid_native import write_table
from KB_raid_stage2 import OUT as FIDELITY, PREFIX
from W9_flat import Buf, Schema
from W9_flat_write import Builder


OUT = gi.PRIVATE / 'chatgpt/ML/raid-den-trace-01'
FIDELITY_SHA = '2f3b09e182474ad331a78b40db117451a6d6314276425308623a6a8bd87a841d'
SITE = 'paldea:RaidPoint_5_1_21'
BOSS, INDEX = 'spn_pld_cv0014', 14
AREA = gi.FG_AREA
SCENE_BASE = f'{PREFIX}{w6.SCN}/{AREA}/sub_scene/{AREA}_cv_raid'
LEAF, BANK = f'{AREA}_cv_raid_spn', f'{AREA}_cv_raid_mu'
BURST = 'world/ik_obj_template/effect/battle/tera/tjend_/tjend_0.trsot'
PARTICLE = 'ik_effect/data/battle/tera/tjend.ptcl'
MANIFEST = 'overlay-manifest.json'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fidelity_manifest():
    raw = (FIDELITY / 'manifest.json').read_bytes()
    require(digest(raw) == FIDELITY_SHA, 'raid-fidelity-02 manifest changed')
    return json.loads(raw)


def scene_paths(label):
    stem = f'{SCENE_BASE}/{label}_/{label}'
    return [stem + suffix + '.trscn' for suffix in ('', '_0')]


def inline_template(name, embedded, donor, *, asset=None, children=(), obj_id):
    raw = Buf(donor['payload'])
    table = raw.table(raw.u('I', 0))
    b = Builder()
    fields = [(0, 'offset', b.string(name)), (3, 'B', raw.u('B', table.field_at(3))),
              (4, 'offset', b.string('trinity_SceneObject')),
              (5, 'offset', b.vector_of_scalars('B', embedded))]
    if asset:
        path = '../../../../../../../' + asset.removeprefix('world/').replace('_0.trsot', '.trsot')
        fields += [(1, 'offset', b.string('tjend')), (2, 'offset', b.string(path))]
    return {'type': donor['type'], 'payload': b.finish(b.table(6, fields)),
            'children': list(children), 'id': obj_id}


def scene_edits(raw, rows):
    leaf = scene.parse(raw)
    require(leaf['label'] == LEAF and not leaf['deps'], 'unexpected raid spawner scene')
    names = [r['name'] for r in rows]
    selected = [o for o in leaf['objects'] if pose.name(o) in names]
    require(sorted(map(pose.name, selected)) == sorted(names[:3]), 'expected exactly three stock den visuals')
    by_name = {pose.name(o): o for o in selected}
    crystal, beam, model = (by_name[name] for name in names[:3])
    require(crystal['type'] == beam['type'] == 'trinity_ObjectTemplate' and
            model['type'] == 'trinity_SceneObject', 'unexpected den visual types')
    model_template = inline_template(names[2], model['payload'], crystal, children=model['children'], obj_id=model['id'])
    b = Buf(crystal['payload'])
    root = b.table(b.u('I', 0))
    embedded = b.deref(root.field_at(5))
    payload = b.d[embedded + 4:embedded + 4 + b.u('I', embedded)]
    burst = inline_template(names[3], payload, crystal, asset=BURST, obj_id=scene.object_id('mu', names[3]))
    require(pose.pose(model_template) == pose.pose(model) and pose.pose(burst) == pose.pose(crystal),
            'den template pose changed')

    # Keep the definitions at the original path depth for their relative resources.
    # A dependency has no SubScene instance. Native placement lookup through it is the trace question.
    leaf['objects'] = [o for o in leaf['objects'] if pose.name(o) not in names]
    leaf['deps'].append(f'../{BANK}_/{BANK}.trscn')
    bank = {**leaf, 'label': BANK, 'objects': [crystal, beam, model_template, burst], 'deps': []}
    require([pose.name(o) for o in bank['objects']] == names, 'placement names do not join the template bank')
    result = {}
    for value in (leaf, bank):
        body = scene.write(value)
        require(scene.parse(body) == value, f'{value["label"]}: scene failed round trip')
        result.update(dict.fromkeys(scene_paths(value['label']), body))
    return result, w6.transform_rows([bank])


def placement(raw, rows):
    path = w6.L['placement']
    schema = Schema(w6._za(path + '.bfbs'))
    value = schema.decode(raw)
    all_rows = [r for g in value['values'] for r in g['root']]
    require(not set(r['id'] for r in all_rows) & {r['name'] for r in rows}, 'placement id already used')
    npc_id = f'npc_cv{INDEX:04d}'
    carrier, = (g['root'] for g in value['values'] if any(r['id'] == npc_id for r in g['root']))
    attendant, = (r for r in carrier if r['id'] == npc_id)
    for row in rows:
        new = deepcopy(attendant)
        new['id'] = row['name']
        cond, = new['appearingConditionList']
        cond['element'] = [{'param': [{'condition': 'flag_condition', 'op': row['op'], 'param': [row['key']]}]}]
        spawner, = cond['spawnerObjectInfoList']
        spawner['objectName'] = row['name']
        carrier.append(new)
    return write_table(schema, value, path)


def build():
    fg, fg_sha = gi.fg_manifest()
    fidelity = fidelity_manifest()
    require(fidelity['base_manifest_sha256'] == fg_sha, 'raid-fidelity-02 FG base differs')
    source = {**fg['files'], **fidelity['files']}

    def read(name):
        root = FIDELITY if name in fidelity['files'] else gi.FG
        return checked(root / name, source[name])

    ledger = json.loads(read('jw-ledger.json'))
    require(ledger['den']['sites'][BOSS]['site'] == SITE and gi.site_info(SITE)['index'] == INDEX,
            'boss 14 no longer binds the stock Noibat den')
    bosses = ml.row_plan(json.loads(read('raid-rules.json')))['bosses']
    boss, = (r for r in bosses if r['boss'] == BOSS)
    rows = [{**r, 'name': r['object_template'].format(index=INDEX)} for r in boss['rows']]
    for asset in (BURST, PARTICLE):
        read(PREFIX + asset)
    leaf, leaf0 = scene_paths(LEAF)
    raw = read(leaf)
    require(raw == read(leaf0), 'raid-fidelity-02 leaf variants differ')
    files, transforms = scene_edits(raw, rows)
    place, transform = (PREFIX + w6.L[key] + '.bin' for key in ('placement', 'transform'))
    files[place] = placement(read(place), rows)
    base = read(transform)
    files[transform], _ = w6.build_transform(transforms, base=base)
    w6.check_transform(base, files[transform], transforms)
    require(set(files) - set(source) == set(scene_paths(BANK)), 'unexpected new ROMFS paths')

    manifest = {'stage': OUT.name, 'site': SITE, 'boss': BOSS, 'rows': rows, 'fg_manifest_sha256': fg_sha,
                'source_manifest_sha256': FIDELITY_SHA,
                'replaces': {p: source[p]['sha256'] for p in files if p in source},
                'files': {p: {'bytes': len(b), 'sha256': digest(b)} for p, b in files.items()}}
    return files, manifest


def verified_files(root, manifest):
    for name, row in manifest['files'].items():
        if name.startswith(PREFIX):
            path = PurePosixPath(name)
            require(path.as_posix() == name and '..' not in path.parts and '\\' not in name,
                    f'Invalid overlay member {name}')
            yield name, checked(root / name, row)


def staged_manifest():
    raw = (OUT / MANIFEST).read_bytes()
    manifest = json.loads(raw)
    require(manifest['stage'] == OUT.name and manifest['site'] == SITE and manifest['boss'] == BOSS and
            manifest['source_manifest_sha256'] == FIDELITY_SHA, 'wrong raid-den trace manifest')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('stage', 'check'))
    command = parser.parse_args().command
    files, manifest = build()
    files[MANIFEST] = json_bytes(manifest)
    if command == 'stage':
        require(not OUT.exists(), f'{OUT} exists; use check')
        OUT.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=OUT.parent, prefix='mu-') as tmp:
            staged = Path(tmp) / 's'
            for name, body in files.items():
                dst = staged / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(body)
            staged.rename(OUT)
    else:
        for name, body in files.items():
            require((OUT / name).read_bytes() == body, f'Staged file differs: {name}')
    print(json.dumps({'stage': OUT.name, 'members': len(manifest['files']), 'rows': len(manifest['rows']),
                      'manifest_sha256': digest(files[MANIFEST]), 'status': command}))


if __name__ == '__main__':
    main()

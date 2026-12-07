"""Static EC trainer ingredient. Run with --dlc --compass --doubles singles --tf6."""
import json
from pathlib import Path

import DK_league as dk
import W6T_trainers as w
import W6C_build as B
import W4_scene_write as scene
from W24_stage import OBJTEMP
from W9_flat_write import encode

OUT = w.PRIVATE / ('chatgpt/EC' + ('-tf22' if w.TF22 else w.TFX if w.TF7 else ''))
KIT, BB = w.DLC_REGIONS
ELITE = {'hono': 'tr1090', 'hagane': 'tr1070', 'fairy': 'tr1050', 'dragon': 'tr1080'}


def cast(key, row):
    if key.endswith('_strong') or '_strong_' in key or ('_opt' in key and not key.endswith('_opt1')):
        return None
    if key.startswith('sister_01_'):
        return KIT, 'tr1011' if '_01_02_' in key else 'tr1010'
    if key.startswith('brother_01_'):
        return KIT, 'tr1001' if '_01_05_' in key else 'tr1000'
    if key.startswith('sp_trainer_'):
        return KIT, 'tr1310' if row['trainerType'].endswith('_f') else 'tr1300'
    if key == 'brother_02_01_opt1':
        return BB, 'tr1002'
    for prefix, model in ELITE.items():
        if key == prefix + ('4_02_02_opt1' if prefix == 'fairy' else '4_02_01_opt1'):
            return BB, model


def prepare():
    if not (w.DLC and w.PROFILE == 'compass' and w.TF6 and w.DOUBLES == 'singles'):
        raise ValueError(__doc__)
    base = w.verify_stage()
    sv, za = w.read_sv(), w.read_za()
    if sv['edition'] != 'violet' or not sv['compass'] or sv['identity'] != base['sv_source']['identity']:
        raise ValueError('Expected the private Violet Compass source used by W6T')
    ctx = w.load_ctx(sv, za)
    forms = dk.planned(sv['identity'])
    admit, stock, _ = w.dlc_models()
    ctx.update(w12_admit=forms.apply(admit), za_catalog_forms=stock, forms_only=True, w12_03b_models=forms.models)
    items, active, dependencies = dk.cv.inputs(dk.cl.W19, dk.cv.MOVES)
    entries, packs = [], {}
    for key, row in sorted(sv['trdata'].items()):
        role = cast(key, row)
        if not role:
            continue
        area, model = role
        pack = next((w.PRIVATE/'w24/chars2').glob(model + '_*-' + model + '_00'))
        manifest = json.loads((pack/'pack-manifest.json').read_bytes())
        packs[pack] = manifest
        anchors = [r for r in base['trainers'] if r.get('area') == area]
        index = sum(e['area'] == area for e in entries)
        anchor = anchors[index]
        xyz = list(anchor['za_xyz'])
        xyz[0] += 4
        ids = w.ident('ec_' + key)
        common = dict(area=area, spawner=w.object_name(90000+len(entries)), court=w.court_name(9000+len(entries)),
                      za_rot=[0.,anchor['yaw'],0.], za_xyz=xyz, tile=anchor['tile'], model_id=manifest['template']['id'])
        cls = w.za_class('businessman', None)
        entry = dk.variant(row, key, cls, ctx, za, sv, active, items, common)
        entry.update(ids=ids, **{'class': cls})
        if w.TF22:
            entry['name_label'] = row.get('trNameLabel')
        entry['za_row']['trid'] = ids['trid']
        # W12 remapped numeric species can alias a named target enum value.
        names = {v:k for k,v in za['enums']['DevID'].items()}
        for n in range(1, 7):
            member = entry['za_row'][f'poke{n}']
            member['devId'] = names.get(member['devId'], member['devId'])
        entries.append(entry)
    return base, za, entries, packs, dependencies, forms.receipt


def stage(check=False):
    base, za, entries, packs, dependencies, form_receipt = prepare()
    def original(path):
        member = w.ROMFS / path
        if w.TF20:
            member = Path('\\\\?\\' + str(member.resolve()))
        return dk.cl.checked(member, base['files'][path])
    keys = [B.L[k] for k in ('trdata','btl','result','flags')]
    keys += [B.L[k]+'.bin' for k in ('placement','asset','transform')]
    keys += [B.MAP_TRIGGER,B.NPC_TALK,w.ZA_EVENT_FLAG]
    if w.TF22:
        keys += [path for path in base['files'] if '/common/trname.' in path]
    files = {k:original(k) for k in keys}
    for area in (KIT, BB):
        part = [e for e in entries if e['area'] == area]
        # W6T emits the same group and tile names as its base. Merge leaf objects
        # into the already linked base scenes, preserving original trainer objects.
        w.append_trainers(files, part, za, B.L, area)
        for path in list(files):
            if path not in base['files'] or not path.endswith('.trscn') or area not in path:
                continue
            old, new = scene.parse(original(path)), scene.parse(files[path])
            if '_placement_npc_spawner_w6t_' in path:
                old['objects'].extend(new['objects'])
                files[path] = scene.write(old)
            else:
                # The anchors use existing tiles; existing holder/group links suffice.
                if not set(new['deps']) <= set(old['deps']):
                    raise ValueError(path)
                files[path] = original(path)
    # W6H: -tf7 keeps the talk rows in map_t2 only (append_trainers already put them there). A second copy in
    # trigger_global breaches W6C Fix 4 (W6F_check 'outside'); -tf6 keeps the old shape so its stage reproduces.
    if not w.TF7:
        global_talk = B.L['talk']
        old = original(global_talk) if global_talk in base['files'] else B._za(global_talk)
        files[global_talk] = B.T.append(old, w.trainer_talk_rows(entries), before=B.T.wildcard_talk_index(old))
    schema = B.Schema(B._za(OBJTEMP+'.bfbs'))
    table = schema.decode(B._za(OBJTEMP+'.bin'))
    for pack, manifest in packs.items():
        template = manifest['template']
        if any(t['id'] == template['id'] for t in table['root']):
            raise ValueError(template)
        table['root'].append(template)
        for path, digest in manifest['files'].items():
            files[path] = dk.cl.checked(pack/'romfs'/path, digest)
    files[OBJTEMP+'.bin'] = encode(schema, table)
    root = OUT/'romfs'
    if check:
        receipt = json.loads((OUT/'receipt.json').read_bytes())
        if set(files) != set(receipt['files']):
            raise ValueError('EC staged file list differs')
        for path, data in files.items():
            if dk.cl.checked(root/path, receipt['files'][path]) != data:
                raise ValueError(f'EC staged bytes differ: {path}')
        return receipt
    if w.TF22 and OUT.exists():
        raise FileExistsError(f'EC stage already exists: {OUT}; use --check')
    for path, data in files.items():
        target = root/path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    receipt = dict(base=w.STAGE, base_sha=w.sha((w.OVERLAY/"overlay-manifest.json").read_bytes()), form_receipt=form_receipt, dependencies=dependencies, files={k:{'sha256':w.sha(v),'bytes':len(v)} for k,v in files.items()}, entries=entries)
    (OUT/'receipt.json').write_text(json.dumps(receipt))
    if not w.TF22:
        write_controls(entries)
    return receipt


def write_controls(entries):
    for key,label in [('sister_01_01_opt1','ec-carmine'), ('brother_02_01_opt1','ec-champion')]:
        actor, = [e for e in entries if e['sv_id']==key]
        control = w.control(label, actor, area=actor['area'])
        (OUT/(label+'.json')).write_text(json.dumps(control,indent=2))


def mount(value, data):
    from DI_form_slots import mount as mount_forms
    from DK_run import add_dependencies
    import za_w4_area_layer

    data = Path(data)
    receipt = json.loads((OUT/'receipt.json').read_bytes())
    area = value['area']
    base = w.verify_stage()
    if area not in w.DLC_REGIONS or value['w6t'] != receipt['base'] or receipt['base'] != w.STAGE:
        raise ValueError('Unexpected EC stage or area')
    if w.sha((w.OVERLAY/'overlay-manifest.json').read_bytes()) != receipt['base_sha']:
        raise ValueError('W6T baseline changed')
    w.verify_dlc_inputs(base)
    _, world = w.w4_root_manifest(area, base)
    roots = w._root_targets(world['files'], area)
    if not roots:
        raise ValueError('Missing DLC root')
    field = za_w4_area_layer.mount(dict(area=area, travel_position=value['travel_position']),data,
                                   link_readonly_assets=value.get('link_readonly_w4_assets') is True)
    mount_forms(data, receipt['form_receipt'])
    if 'fix8' in value:
        import EW_fix8
        EW_fix8.mount(value, data)
    add_dependencies(data, receipt)
    dst = data/'mods'/w.MOD/'romfs'
    dst.mkdir(parents=True)
    (dst.parent/'mod.json').write_bytes((w.ROMFS.parent/'mod.json').read_bytes())
    for path, row in base['files'].items():
        if path not in receipt['files']:
            dest = dst/path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(dk.cl.checked(w.ROMFS/path, row))
    for rel in roots:
        target = data/rel
        if target.stat().st_nlink != 1:
            raise ValueError(f'Expected private DLC root: {rel}')
        target.write_bytes(w.patch_root(target.read_bytes(), area))
    for path, digest in receipt['files'].items():
        body = dk.cl.checked(OUT/'romfs'/path, digest)
        target = dst/path
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.stat().st_nlink != 1:
            raise ValueError(f'Expected private mount copy: {target}')
        target.write_bytes(body)
    return dict(mode="w6t", w4=field, roots_patched=roots)


if __name__ == '__main__':
    import sys
    if '--run' in sys.argv:
        import run_unified_za_qa as qa
        qa.LAYERS['w6t_ingredient'] = 'EC_dlc_trainers'
        raise SystemExit(qa.main(Path(sys.argv[-1])))
    print(len(stage(check='--check' in sys.argv)['entries']), 'EC trainer encounters')

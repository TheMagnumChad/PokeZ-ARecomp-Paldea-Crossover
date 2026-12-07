"""Read encounter identities from the staged replay inputs and check the wild catalog."""
from functools import lru_cache
from pathlib import Path

import FA_w16_run as fa
import W5R_build as w5

P = fa.ez.ew.PRIVATE
TABLE = w5.TABLE_PATHS['encount'] + '.bin'


@lru_cache
def encounter_schema():
    schema, tree, _ = w5.table('encount')
    return schema, {row['id']: row for row in w5.rows_of(tree)}


def encounters(root):
    manifest = fa.read(root / 'overlay-manifest.json')
    file = next(row for row in manifest['files'] if row['logical_path'] == TABLE)
    body = fa.ez.di.verified(root / file['relative_file'], file['sha256'])
    return changed_encounters(body)


def changed_encounters(body):
    schema, original = encounter_schema()
    rows = w5.rows_of(schema.decode(body, enum_names=False))
    return {(r['devNo'], r['formNo']) for r in rows if original.get(r['id']) != r}


def party_pairs(path):
    schema, _, _, stock = fa.ez.ew.sources()
    rows = schema.decode(path.read_bytes(), enum_names=False)['values']
    return {(poke['devId'], poke['formId']) for row in rows if stock.get(row['trid']) != row
            for i in range(1,7) if (poke := row[f'poke{i}'])['devId']}


def pairs(base, plan):
    if base.startswith('W24_'):
        stage = {'W24_w24-nemona-a01':'stage-01', 'W24_w24-nemona-v3-a01':'stage-v3-01',
                 'W24_w24-nemona-v3s-a01':'stage-v3s-01'}[base]
        path, = (P/'w24'/stage/'overlay/mods').glob('*/romfs/world/ik_data/trainer/trdata/trdata_array.bin')
        return party_pairs(path)
    if base.startswith(('CV_', 'W6F_cv')):
        catalog = fa.read(P / 'chatgpt/CV/stock-violet-f8140ecdc3-02-tf6/catalogue.json')
        value = plan.get('cv_ingredient') or plan['w24_sv_ingredient']['base']
        stage = fa.read(P / 'chatgpt/CV' / value['stage'] / 'manifest.json')
        boss = catalog['encounters'][stage['choice']['encounter']]['species']
        return {(boss['arena_devNo'], boss.get('arena_formNo', boss['formNo']))}
    if base.startswith('CL_'):
        import CL_raids as cl
        files = fa.read(cl.DST/'manifest.json')['files']
        rel, = [path for path in files if path.endswith('/romfs/' + TABLE)]
        return changed_encounters(fa.ez.di.verified(cl.DST/rel, files[rel]['sha256']))
    if base.startswith(('ds-', 'EU_', 'CU_')):
        stage = plan.get('w9_boss_ingredient', 'w9-ds-oki03')
        return encounters(P/'w9/staging'/stage/'overlay')
    if base.startswith('ED_'):
        return encounters(P/'w13/fixed-gifts-01/poco')
    if base.startswith(('AC_', 'AO_', 'DI_ac')):
        import AC_w5_native as ac
        import AO_w5_native as ao
        root = ao.ROOT / ao.MOD if base.startswith('AO_') else ac.ROOT / ac.SMOKE
        if base.startswith('DI_ac'):
            root = ac.ROOT.with_name('ac-spawn-02-f3') / 'ac-w5-form-probe'
        return encounters(root)
    if base.startswith(('DI_w5d', 'W5D_')):
        import W5D_native as d
        value = plan[d.LAYER]
        source = d.donor()
        root = d.D.stage_dir(value['stage'], source.edition, source, value['variant'])
        name = 'w5d' + d.D.REGIONS[value['region']]['code'] + value['layer'][0]
        return encounters(root / name)
    reg = 'reg-04' if base.startswith('W5R_') else 'reg-03' if base.startswith('DM_m8') else 'reg-02'
    return encounters(P/'w5'/reg/'w5r-0501-zone')


def catalogs():
    w = fa.ez.w
    def catalog(path):
        return set(w.Walk(path.read_bytes()).root()['f0'])
    rows = fa.ez.manifest(fa.ez.REV)['files']
    wild = next(r for r in rows if r['logical_path'] == w.LOGICAL_CATALOGUE)
    fa.ez.di.verified(fa.ez.REV/wild['relative_file'], wild['sha256'])
    return catalog(w.ZA_CATALOGUE), catalog(fa.ez.REV/wild['relative_file'])


if __name__ == '__main__':
    stock, ez = catalogs()
    for base,label in fa.BASES.items():
        plan = fa.read(fa.HERE / ('FA_'+label+'.json'))
        keys = pairs(base,plan)
        stems = {f'{dev:04}_{form:02}_00' for dev,form in keys}
        print(label,len(stems & stock),len((stems - stock) & ez),sorted(stems - stock - ez))

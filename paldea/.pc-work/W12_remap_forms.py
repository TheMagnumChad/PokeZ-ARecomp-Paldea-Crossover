"""W12: the extra forms of the species past #1010, placed under their remapped Z-A slot (follow-up to W12_remap.py).

W12_remap.py places only form 0 (Ogerpon -> slot 832 etc.). This adds each remaining Violet form listed in
species-remap-01.json `not_done_forms` (Ogerpon masks 1011-1..3, Terapagos 1021-1..2, Poltchageist/Sinistcha
artisan forms 1024-1 / 1025-1) as form rows of the slot, with the pattern W18_custom.py uses for added forms
(proven natively by the Mega Delibird test: Z-A accepts an added personal form row):
  * model: the Violet form folder (own pmNNNN_FF_00 stem) via the toolkit's port_model onto the SAME Z-A host
    as the slot's form 0 (medium-matched W12_port.pick_host), so all forms share one animation system;
  * species row (slot, form): the Violet form row converted to Z-A format (W12_svpersonal.convert, with the form-0
    slot row as template), inserted after the slot's existing rows;
  * resource-table entry: the Violet form entry renumbered to (slot, form);
  * size/movement rows and the alpha move: the slot's form-0 rows with the form set (W18_custom helpers).
Writes D:/.../private/w12/species-remap-forms-01.json. Rerun after every W12_remap.py (the rebuild regenerates
the mod). Never run it while anything else writes or mounts mods/w12-sv-pokemon.
--ride (W8): also the Koraidon/Miraidon ride builds, Violet forms 998-1..4 / 999-1..4 (Limited, Sprinting,
Swimming, Gliding Build; all four share pm1102_12_00 / pm1103_12_00) under their own species (no remap). The
toolkit's port places only the animations the host's list names, so the ride build's own SV animation set
(rideon/quickride/ride locomotion clips, referenced by the copied pm110x_12_00_ride.* files) is added on top
under its original names; files the host placement already wrote are left alone. Koraidon is Scarlet's mount
and Miraidon Violet's: both are built, W8 picks by edition (AY_game_paths sv.edition).
A model folder is ported once per run even when several forms share it.
Run with W12_env.PYTHON (Blender's Python). Usage: W12_remap_forms.py [--ride] [--only 1011-1,998-2,...]
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402,F401
import W12_port as P  # noqa: E402
import W12_remap as R  # noqa: E402
import W12_svpersonal as SVP  # noqa: E402
import W18_custom as C  # noqa: E402

zm, pm = P.zm, P.pm
RIDE_FORMS = ['%d-%d' % (dev, form) for dev in (998, 999) for form in (1, 2, 3, 4)]


def add_ride_anims(mod, stem):
    """Copy the SV ride build's animation files that the host placement did not write. Returns the count."""
    src_dir = os.path.join(P.SV, 'data', stem[:6], stem)
    rel_dir = 'ik_pokemon/data/%s/%s' % (stem[:6], stem)
    added = 0
    for f in sorted(os.listdir(src_dir)):
        if pm.ANIM.match(f) and not os.path.isfile(mod.path_for(rel_dir + '/' + f)):
            mod.add_file(rel_dir + '/' + f, os.path.join(src_dir, f))
            added += 1
    return added
OUT = P.PRIVATE / ('species-remap-forms-01.json' if P.MOD_NAME == 'w12-sv-pokemon' else 'species-remap-forms-%s.json' % P.MOD_NAME)


def main(argv):
    remap = json.loads(R.REMAP.read_text(encoding='utf-8'))
    mapping = {int(k): v for k, v in remap['map'].items()}
    todo = list(remap.get('not_done_forms') or [])
    if '--ride' in argv:
        todo += RIDE_FORMS
        for dev in (998, 999):
            mapping.setdefault(dev, dev)
    if '--only' in argv:
        only = set(argv[argv.index('--only') + 1].split(','))
        todo = [k for k in todo if k in only]
    mod = zm.Mod(str(P.MOD_DIR))
    sv_rows = SVP.decode_sv()
    sv_by = {(r['species']['species_index'], r['species']['species_form']): r for r in sv_rows}
    sv_cat = pm.sv_catalog(P.SV)
    usable, _ = pm.usable_moves(P.ROOT)
    report = {}
    ported = {}
    for key in todo:
        sv_dev, form = (int(x) for x in key.split('-'))
        slot = mapping[sv_dev]
        rep = {'sv': key, 'slot_form': '%d-%d' % (slot, form)}
        try:
            entry0 = next(e for e in sv_cat if e['species_info'].get('species') == sv_dev
                          and not e['species_info'].get('form') and not e['species_info'].get('gender'))
            entry = next(e for e in sv_cat if e['species_info'].get('species') == sv_dev
                         and e['species_info'].get('form') == form and not e['species_info'].get('gender'))
            stem0, stem = entry0['model_path'].split('/')[1], entry['model_path'].split('/')[1]
            rep['stem'] = stem
            height = sv_by[(sv_dev, 0)]['species']['height']
            host = P.pick_host(os.path.join(P.SV, 'data', stem0[:6], stem0), stem0, height, sv_dev)
            rep['host'] = host['name']
            cat, _ = pm.load(P.ROOT, mod, pm.CATALOG)
            before0 = json.dumps(next(e for e in cat['table'] if e['species_info'].get('species') == slot
                                      and not e['species_info'].get('form')), sort_keys=True)
            if stem in ported:
                rep['stand_ins'] = 'model folder already ported for %s' % ported[stem]
            elif stem != stem0:
                port = pm.port_model(P.ROOT, P.SV, mod, slot, host['folder'], sv_folder=stem, log=lambda m: None)
                rep['stand_ins'] = len(port['stand_ins'])
                ported[stem] = key
                if key in RIDE_FORMS:
                    rep['ride_anims_added'] = add_ride_anims(mod, stem)
            else:
                rep['stand_ins'] = 'form shares the form-0 model folder'
            # species row
            za, sch, at = C.rows_by(mod)
            template = za['entries'][at[(slot, 0)]]
            src = sv_by.get((sv_dev, form)) or sv_by[(sv_dev, 0)]
            row = SVP.convert(src, template, usable, mapping)
            # as W12_remap: the converted row keeps Violet's size; species struct word 2 = the slot itself
            row['species']['species_index'], row['species']['species_form'] = slot, form
            row['species']['f2'] = slot
            for k in ('f2', 'f17'):
                if k in template:
                    row[k] = template[k]
            row['is_present'] = True
            if (slot, form) in at:
                za['entries'][at[(slot, form)]] = row
            else:
                last = max(i for (s, f), i in at.items() if s == slot)
                za['entries'].insert(last + 1, row)
            pm.save(mod, pm.PERSONAL, za, sch)
            # resource table entry (Violet's, renumbered) after the slot's rows
            e = json.loads(json.dumps(entry))
            e['species_info'] = {'species': slot, 'form': form}
            e['defence_path'] = '%s/%s/%s_defence.hkx' % (stem[:6], stem, stem)
            cat, csch = pm.load(P.ROOT, mod, pm.CATALOG)
            table = [r for r in cat['table'] if not (r['species_info'].get('species') == slot
                                                     and r['species_info'].get('form', 0) == form
                                                     and not r['species_info'].get('gender'))]
            # port_model registers the guest under the slot; keep the slot's form-0 entry exactly as before
            table = [json.loads(before0) if (r['species_info'].get('species') == slot and not r['species_info'].get('form')
                                             and not r['species_info'].get('gender')) else r for r in table]
            at_i = next((i for i, r in enumerate(table)
                         if (r['species_info'].get('species', 0), r['species_info'].get('form', 0)) > (slot, form)),
                        len(table))
            table.insert(at_i, e)
            cat['table'] = table
            pm.save(mod, pm.CATALOG, cat, csch)
            C.form_params(mod, slot, form)
            rep['alpha_move'] = C.alpha_form(mod, slot, form, None)
            za, _, at = C.rows_by(mod)
            cat, _ = pm.load(P.ROOT, mod, pm.CATALOG)
            after0 = json.dumps(next(x for x in cat['table'] if x['species_info'].get('species') == slot
                                     and not x['species_info'].get('form')), sort_keys=True)
            rep['form_check'] = {
                'row': (slot, form) in at,
                'catalog': any(x['species_info'].get('species') == slot and x['species_info'].get('form') == form
                               for x in cat['table']),
                'model_folder': os.path.isdir(mod.path_for('ik_pokemon/data/%s/%s' % (stem[:6], stem))),
                'form0_entry_unchanged': before0 == after0,
            }
            rep['ok'] = all(rep['form_check'].values())
        except Exception as error:  # noqa: BLE001
            import traceback
            rep.update(ok=False, error='%s: %s' % (type(error).__name__, error), trace=traceback.format_exc(limit=4)[-1200:])
        report[key] = rep
        print('%-8s -> %-8s %s %s' % (key, rep['slot_form'], 'ok' if rep.get('ok') else 'ERR', rep.get('error', '')[:160]),
              flush=True)
    OUT.write_text(json.dumps({'about': 'W12_remap_forms.py: forms of species past #1010 under their Z-A slots',
                               'forms': report}, indent=1, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({'ok': sum(1 for r in report.values() if r.get('ok')), 'of': len(report), 'report': str(OUT)}))


if __name__ == '__main__':
    main(sys.argv)

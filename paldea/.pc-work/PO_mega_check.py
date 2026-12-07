"""PO (Claude child, 2026-12-02): static Mega Flygon (330-1) pipeline check. Read-only; no game, lock or build.

Run with W12_env.PYTHON (Blender 4.5 python):  PO_mega_check.py [qa-label]   (default lh-fly-mega-nm-05)
Checks the W12 stage + the QA run's mounted copy:
  1. model-param / movement-param / personal / catalog / megaevo rows for 330-1 exist and point at pm0330_51_00;
  2. every catalog path that is a real file name exists in the stage; the 51_00 folder is byte-identical in the run;
  3. romfs-reads.log signal: loose reads of pm0330_51_00 (only appear when the Mega model/icon is really requested).
Exit 1 on any failure. FO_refcheck.py --qa <label> covers the model reference chain (0 missing for nm-05).
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import W12_port as P  # noqa: E402
import W18_mega as M  # noqa: E402

zm, pm = P.zm, P.pm
QA = Path(r'D:\Games\Paldea\pc-agent-20261114\private\unified-za-qa')
FOLDER = 'ik_pokemon/data/pm0330/pm0330_51_00'
bad = []


def ok(cond, text):
    print(('OK   ' if cond else 'FAIL ') + text)
    if not cond:
        bad.append(text)


def tree_hash(root):
    h = hashlib.sha1()
    for p in sorted(x for x in Path(root).rglob('*') if x.is_file()):
        h.update(p.relative_to(root).as_posix().encode())
        h.update(hashlib.sha1(p.read_bytes()).digest())
    return h.hexdigest()[:12]


def main(label):
    mod = zm.Mod(str(P.MOD_DIR))
    data = P.MOD_DIR / 'romfs' / 'ik_pokemon' / 'data'
    d, _ = pm.load(P.ROOT, mod, pm.MODEL_PARAM)
    row = next((g['root'][0] for g in d['values'] if g['root'][0].get('devId') == 330 and g['root'][0].get('formId') == 1), None)
    ok(row is not None and 'mega_preset01' in row.get('megaEvoAuraFile', ''), 'poke_model_param 330-1 with megaEvoAuraFile')
    d, _ = pm.load(P.ROOT, mod, pm.MOVE_PARAM)
    ok(any(g['root'][0].get('devNo') == 330 and g['root'][0].get('formNo') == 1 for g in d['values']), 'poke_movement_param 330-1')
    d, _ = pm.load(P.ROOT, mod, pm.CATALOG)
    cat = next((e for e in d['table'] if e['species_info'].get('species') == 330 and e['species_info'].get('form') == 1), None)
    ok(cat is not None and cat['model_path'] == 'pm0330/pm0330_51_00/pm0330_51_00.trmdl', 'catalog 330-1 model_path')
    for key in ('model_path', 'material_table_path', 'config_path', 'defence_path'):
        ok((data / cat[key]).is_file(), 'catalog %s file exists: %s' % (key, cat[key]))
    d, _ = pm.load(P.ROOT, mod, pm.PERSONAL)
    stats = next((r for r in d['entries'] if (r['species']['species_index'], r['species']['species_form']) == (330, 1)), None)
    ok(stats is not None, 'personal 330-1 row')
    fb = M.FB((P.MOD_DIR / 'romfs' / M.P_MEGA).read_bytes())
    rows = {}
    for t in fb.rows():
        f = fb.fields(t)
        rows[fb.u32(t + f[0][0])] = tuple(fb.u32(t + f[k][0]) if k in f else None for k in (1, 3))
    ok(rows.get(330) == (2686, 1), 'megaevo_data row 330 = (stone 2686, form 1): %s' % (rows.get(330),))
    ok((P.MOD_DIR / 'romfs' / (M.P_ICON % (2686, 2686))).is_file(), 'Flygonite item icon (stand-in) present')
    for stem in ('pm0330_51_00.trmdl', 'pm0330_51_00.trmsh', 'pm0330_51_00.trmmt', 'pm0330_51_00.trmtr', 'pm0330_51_00.trskl',
                 'pm0330_51_00.trpokecfg', 'pm0330_51_00_base.tracn', 'icon/pm0330_51_00_00_0.bntx', 'icon/pm0330_51_00_00_1.bntx'):
        ok((data / 'pm0330' / 'pm0330_51_00' / stem).is_file(), 'file ' + stem)
    run = QA / label / 'data' / 'mods' / 'w12-sv-pokemon' / 'romfs' / FOLDER
    if run.is_dir():
        ok(tree_hash(run) == tree_hash(data.parent.parent / FOLDER), 'run %s mounted 51_00 folder identical to the stage' % label)
    log = QA / label / 'romfs-reads.log'
    if log.is_file():
        n = sum(1 for line in log.open(encoding='utf-8', errors='replace') if 'pm0330_51_00' in line)
        print('INFO romfs-reads.log %s: %d loose reads of pm0330_51_00 (0 = Mega model/icon never requested)' % (label, n))
    print(json.dumps({'failures': bad}))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'lh-fly-mega-nm-05'))

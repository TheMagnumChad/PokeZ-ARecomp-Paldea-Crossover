"""PV (Claude child, 2026-12-02): Mega Flygon stage variant "w18-pv-stage-01" (static; Blender python, no game/lock).

Why: in lh-fly-mega-nm-04 the Mega fired (counter 70003aa940 = 1, HP 285 -> 325) but romfs-reads.log has no read of
pm0330_51_00 and the HUD portrait stayed base Flygon. Two data differences from every working stock Mega were found
(Mega Delibird shares the first; its in-battle model was never seen on a real transformation either):
  1. poke_model_param 330-1 voiceFormNo = -1. 88 of the 101 stock Mega rows have voiceFormNo == formId (the rest are
     shared-cry forms); 330-1 (-1) and 225-1 (0) are the only custom outliers. Variant: voiceFormNo = 1.
  2. The 51_00 folder has no <stem>_00620_megaappeal01.{tranm,tracm,traef}; 64 of the 96 stock 5x forms (every Mega
     with a model of its own) carry it. Variant: Flygon's own appeal01 (00310) is copied under that name (same
     skeleton, so valid for the Mega skeleton; no SV motion is invented).
Output: private/w18-pv-stage-01/{poke_model_param/..., megaappeal/*, pv-report.json}. NOTHING in the sealed w12/w18 stages
is touched; PV_mount.py applies the files to the QA copy of the mounted w12-sv-pokemon mod (like ND replaces the encounter).
Run:  W12_env.PYTHON PV_build.py        (idempotent: rebuilds the stage folder)
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import W12_port as P  # noqa: E402

zm, pm = P.zm, P.pm
STAGE = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w18-pv-stage-01')
FOLDER = Path('ik_pokemon/data/pm0330/pm0330_51_00')
STEM = 'pm0330_51_00'
APPEAL_SRC, APPEAL_DST = '_00310_appeal01', '_00620_megaappeal01'
EXTS = ('.tranm', '.tracm', '.traef')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    mod = zm.Mod(str(P.MOD_DIR))
    src_table = Path(mod.path_for(pm.MODEL_PARAM))
    if STAGE.exists():
        shutil.rmtree(STAGE)
    out_mod = zm.Mod(str(STAGE / 'mod'))
    d, sch = pm.load(P.ROOT, mod, pm.MODEL_PARAM)
    rows = [g['root'][0] for g in d['values'] if g['root'][0].get('devId') == 330 and g['root'][0].get('formId') == 1]
    assert len(rows) == 1, rows
    old = rows[0].get('voiceFormNo')
    # round-trip control: an unmodified re-save must decode identically
    pm.save(out_mod, pm.MODEL_PARAM, d, sch)
    ctl, _ = pm.load(P.ROOT, out_mod, pm.MODEL_PARAM)
    assert ctl == d, 'unmodified re-save changed the table'
    rows[0]['voiceFormNo'] = 1
    pm.save(out_mod, pm.MODEL_PARAM, d, sch)
    new, _ = pm.load(P.ROOT, out_mod, pm.MODEL_PARAM)
    base, _ = pm.load(P.ROOT, mod, pm.MODEL_PARAM)
    diffs = [(a['root'][0]['devId'], a['root'][0].get('formId', 0)) for a, b in zip(new['values'], base['values'])
             if a != b]
    assert diffs == [(330, 1)] and len(new['values']) == len(base['values']), diffs
    out_table = Path(out_mod.path_for(pm.MODEL_PARAM))
    anim = {}
    src_dir = P.MOD_DIR / 'romfs' / FOLDER
    for ext in EXTS:
        s = src_dir / (STEM + APPEAL_SRC + ext)
        assert s.is_file(), s
        t = STAGE / 'megaappeal' / (STEM + APPEAL_DST + ext)
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(s, t)
        anim[t.name] = {'sha256': sha(t), 'bytes': t.stat().st_size, 'copied_from': s.name}
        assert not (src_dir / t.name).exists()
    rel = out_table.relative_to(out_mod.romfs).as_posix()
    report = {
        'stage': 'w18-pv-stage-01',
        'model_param': {'rel': rel, 'sha256': sha(out_table), 'source_sha256': sha(src_table),
                        'changed': '330-1 voiceFormNo %s -> 1' % old},
        'folder': FOLDER.as_posix(), 'megaappeal': anim}
    (STAGE / 'pv-report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()

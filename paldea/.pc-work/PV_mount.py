"""PV: apply the w18-pv-stage-01 Mega Flygon variant to a QA data dir (PV_run wraps NF_icons_mount.mount with it). Static module.

PV_build.py writes private/w18-pv-stage-01 (patched poke_model_param with 330-1 voiceFormNo=1, plus a
pm0330_51_00_00620_megaappeal01 trio). apply(data) overlays the stage on the QA copy of the
mounted w12-sv-pokemon mod: the (hard-linked) table entry is REPLACED by the variant file after its source hash is
verified, and the three animation files are added to the 51_00 folder. Sealed stages are never written.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile


STAGE = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w18-pv-stage-01')
MOD = 'w12-sv-pokemon'


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def apply(data):
    data = Path(data)
    report = json.loads((STAGE / 'pv-report.json').read_text(encoding='utf-8'))
    romfs = data / 'mods' / MOD / 'romfs'
    mp = report['model_param']
    variant = STAGE / 'mod' / 'romfs' / mp['rel']
    if _sha(variant) != mp['sha256']:
        raise ValueError('PV stage model_param changed')
    target = romfs / mp['rel']
    if not target.is_file() or _sha(target) != mp['source_sha256']:
        raise ValueError('Mounted w12 poke_model_param is not the one PV was built from')
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix='PV_', delete=False) as temp:
        temp.write(variant.read_bytes())
    os.replace(temp.name, target)             # replaces the directory entry (breaks the hard link to the sealed file)
    if _sha(target) != mp['sha256']:
        raise ValueError('PV model_param readback failed')
    folder = romfs / report['folder']
    if not folder.is_dir():
        raise ValueError('Mounted Mega Flygon folder missing')
    for name, row in report['megaappeal'].items():
        src, dst = STAGE / 'megaappeal' / name, folder / name
        if dst.exists() or _sha(src) != row['sha256']:
            raise ValueError('PV animation file clash or changed: ' + name)
        shutil.copyfile(src, dst)
        if _sha(dst) != row['sha256']:
            raise ValueError('PV animation readback failed: ' + name)
    return {'pv_stage': report['stage'], 'model_param': mp['changed'], 'megaappeal': sorted(report['megaappeal'])}



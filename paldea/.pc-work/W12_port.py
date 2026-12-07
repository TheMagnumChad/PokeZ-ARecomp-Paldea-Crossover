"""W12 (SV-only Pokemon into Z-A): batch-port every free-slot Scarlet/Violet species into one private mod.

Drives the Lumiose Toolkit's own port routine (za_portmon.port, proven in game on Z-A 2.0) headlessly over
the loose files W12_materialize.py unpacked, with the schemas W12_schemas.py rebuilt offline. Per species:
SV model/skeleton/textures kept, materials rebuilt with Z-A shaders, a Z-A host's animation system
(best walk-cycle/skeleton/size match, chosen by the toolkit's ranking), every Z-A animation slot filled,
resource-table entry, species row flagged "in this game" with Z-A-usable moves, size and movement rows,
alpha move. Left out on purpose:
  * wild behaviour - W16's per-species records (mod w16-overworld-behavior) replace the toolkit's copy
    of the host's record;
  * icons - need the toolkit's renderer (Pillow/three.js); the cry is a copy of the host's cry;
  * Pokedex entries and spawn points - owned by the roster/spawn work (ChatGPT Tasks C/D).
Output: D:/Games/Paldea/pc-agent-20261114/private/w12/mods/w12-sv-pokemon (mod.json + romfs/), plus
port-report-01.json. Never touches the game, saves, the toolkit install or its settings.
Run with W12_env.PYTHON. Usage: W12_port.py [--only 906,907] [--limit N] [--list]
"""
import json
import os
import shutil
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_env  # noqa: E402

zm, pm = W12_env.toolkit()

from sv_source import fixture_or_selected

BASE = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w12')
SOURCE = fixture_or_selected()
PRIVATE = SOURCE.workspace(BASE)
ROOT = str(BASE / 'za-root')
SV = str(PRIVATE / 'sv-root' / 'pokemon')
# W12_MOD selects the output mod folder (default w12-sv-pokemon). A second folder lets a rebuild run
# while tests still read the first; each folder has its own port report.
MOD_NAME = os.environ.get('W12_MOD', 'w12-sv-pokemon')
MOD_DIR = PRIVATE / 'mods' / MOD_NAME
REPORT = PRIVATE / ('port-report-01.json' if MOD_NAME == 'w12-sv-pokemon' else 'port-report-%s.json' % MOD_NAME)
pm.HOSTS_CACHE = str(PRIVATE / 'port_hosts-03.json')   # -03: profiles include the bone needs of EXTRA_SUPPORT files


class _Names:
    """Species names from the toolkit's own English list (the in-app reader needs the game's message files)."""

    def __init__(self):
        self.species = {}
        path = W12_env.TOOLKIT / 'names' / 'monsname_english.txt'
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            cols = line.split('\t')          # number, hash, label, name
            if cols and cols[0].strip().isdigit():
                self.species[int(cols[0])] = cols[-1].strip()


_NAMES = _Names()
pm.names = lambda root: _NAMES
zm.Mod.snapshot = lambda self, note='': []          # no per-file history copies for a batch build
# Some Z-A hosts have a spring-bone file (_base.trspn) their animation list names; the toolkit's support list
# lacks it, so ports on those hosts missed a file. Copy it like the other support files, and rank hosts by
# whether the guest has the bones it names.
EXTRA_SUPPORT = ('_base.trspn', '_base.trmae', '_base.truno', '_base.trslt', '_base.trbsm')   # rarer host files
pm.SUPPORT = pm.SUPPORT + EXTRA_SUPPORT
pm.BONE_CHECKED = pm.BONE_CHECKED + EXTRA_SUPPORT
# Violet keeps form 0 of some species in a _11_00 folder (Deoxys, Shellos, Dialga, ...); port() assumes
# _00_00, so the model folder is taken from the candidate list instead.
SV_FOLDER = {}
_REAL_PORT_MODEL = pm.port_model


def _port_model(root, sv, mod, species, host_folder, sv_folder=None, log=print):
    return _REAL_PORT_MODEL(root, sv, mod, species, host_folder, sv_folder=sv_folder or SV_FOLDER.get(species), log=log)


pm.port_model = _port_model


def restore_evolutions(mod, ported):
    """Ports run one species at a time, and the toolkit keeps only evolutions to species already in the
    game at that moment. Once every species is in, give each ported species back every evolution from the
    game's own row whose target is now present."""
    game, sch = pm.load(ROOT, None, pm.PERSONAL)
    d, _ = pm.load(ROOT, mod, pm.PERSONAL)
    present = {r['species']['species_index'] for r in d['entries'] if r.get('is_present')}
    original = {(r['species']['species_index'], r['species']['species_form']): r.get('evo_table') or []
                for r in game['entries']}
    restored = 0
    for r in d['entries']:
        key = (r['species']['species_index'], r['species']['species_form'])
        if key[0] not in ported:
            continue
        keep = [e for e in original.get(key, []) if e.get('species') in present]
        if len(keep) != len(r.get('evo_table') or []):
            restored += len(keep) - len(r.get('evo_table') or [])
            r['evo_table'] = keep
    pm.save(mod, pm.PERSONAL, d, sch)
    return restored


# ---- host choice by movement medium ---------------------------------------------------------------
# The toolkit's ranking adds a bonus for its one in-game-proven host (Tepig), so 359 of 462 species ended up
# on Tepig's animation system, including floaters and swimmers. Hosts are now limited to Z-A Pokemon that
# move through the same medium as the guest: guest medium from W16's Violet-derived locomotion, host medium
# from Z-A's own chara_anime record (ground / water / sky anim sets). Within that set the toolkit's score
# (no missing bones first, walk-cycle similarity, skeleton similarity, size) still decides.
pm.PROVEN = {}
W16_TABLE = SOURCE.workspace(Path(r'D:\Games\Paldea\pc-agent-20261114\private\w16')) / 'behavior/W16-behavior-table-01.json'
ANIME = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w16\za\files\param_chr\data\character\anime\chara_anime')
MEDIUM = {'land': 'ground', 'immovable': 'ground', 'levitation': 'sky', 'bird': 'sky', 'swim': 'water',
          'amphibian': 'water'}
_GUEST = {}
_HOST_MEDIA = {}


def _load_media():
    if _HOST_MEDIA:
        return
    from W9_flat import Schema
    schema = Schema((ANIME / '0001_00_00.bfbs').read_bytes())
    for p in ANIME.glob('*.bin'):
        dev, form, _ = p.stem.split('_')
        if form != '00':
            continue
        root = schema.decode(p.read_bytes())['root']
        if root:
            _HOST_MEDIA[int(dev)] = {m for m in ('ground', 'water', 'sky') if any(root[0].get(m) or [])}
    receipt = json.loads(W16_TABLE.read_text(encoding='utf-8'))
    if receipt.get('sv_identity') != SOURCE.identity():
        raise ValueError('W12 behavior input belongs to a different SV source')
    table = receipt['table']
    for key, e in table.items():
        dev, form = key.split('-')
        if form == '0' and e.get('locomotion'):
            _GUEST[int(dev)] = MEDIUM.get(e['locomotion'], 'ground')


def pick_host(guest_dir, stem, height, species):
    _load_media()
    ranked = pm.hosts(ROOT, guest_dir, stem, height, limit=60)
    want = _GUEST.get(species, 'ground')
    same = [h for h in ranked if want in _HOST_MEDIA.get(h['species'], {'ground'})]
    if want == 'ground':      # walkers: prefer hosts that only walk (no floaters dragging their feet)
        same = [h for h in same if _HOST_MEDIA.get(h['species']) == {'ground'}] or same
    best = (same or ranked)[0]
    return dict(best, medium=want, medium_matched=bool(same))



def candidates(root, sv):
    """The toolkit's candidate list, plus species whose Violet model folder has another number. Violet keeps
    Gen 9 models under their own folder numbers (Sprigatito 906 -> pm1010, Lechonk 915 -> pm1019), which the
    toolkit's folder check (pm<species>) misses."""
    out = {c['species']: c for c in pm.candidates(root, sv)}
    rows = {(r['species']['species_index'], r['species']['species_form']): r for r in pm.personal_rows(root)}
    for e in pm.sv_catalog(sv):
        si = e.get('species_info', {})
        sp = si.get('species', 0)
        if not sp or si.get('form') or si.get('gender') or sp in out or sp > 1010:
            continue
        folder = e['model_path'].split('/')[1]
        if not os.path.isdir(os.path.join(sv, 'data', folder[:6], folder)):
            continue
        r = rows.get((sp, 0))
        if r is None or r.get('is_present'):
            continue
        out[sp] = {'species': sp, 'name': _NAMES.species.get(sp, '#%d' % sp), 'folder': folder, 'free': True,
                   'reason': f'free slot ({SOURCE.edition.title()} model folder {folder[:6]})',
                   'height': r.get('species', {}).get('height', 0)}
    return sorted(out.values(), key=lambda c: c['species'])


def main(argv):
    only = set()
    if '--only' in argv:
        only = {int(x) for x in argv[argv.index('--only') + 1].split(',')}
    limit = int(argv[argv.index('--limit') + 1]) if '--limit' in argv else 0
    cands = [c for c in candidates(ROOT, SV) if c['free'] and (not only or c['species'] in only)]
    SV_FOLDER.update({c['species']: c['folder'] for c in cands})
    if '--list' in argv:
        print(json.dumps([(c['species'], c['name'], c['folder']) for c in cands]))
        print(len(cands), 'free-slot species')
        return
    if not only and MOD_DIR.exists():
        shutil.rmtree(MOD_DIR)
    MOD_DIR.mkdir(parents=True, exist_ok=True)
    mod = zm.Mod(str(MOD_DIR))
    mod.info.update(name=MOD_NAME, author='W12 batch (private)', version='0.1',
                    description='Scarlet/Violet species in free Z-A slots (private test build)')
    mod.save()
    report = json.loads(REPORT.read_text(encoding='utf-8')) if only and REPORT.exists() else {}
    started = time.time()
    for n, c in enumerate(cands):
        if limit and n >= limit:
            break
        sp = c['species']
        entry = {'name': c['name'], 'folder': c['folder']}
        try:
            guest = os.path.join(SV, 'data', c['folder'][:6], c['folder'])
            host = pick_host(guest, c['folder'], c['height'], sp)
            entry['host'] = {k: host[k] for k in ('folder', 'name', 'score', 'similarity', 'gait', 'missing',
                                                  'medium', 'medium_matched')}
            rep = pm.port(ROOT, SV, mod, sp, host, {'behaviour': False, 'dex': 'none'}, log=lambda m: None)
            entry['stand_ins'] = len(rep['model']['stand_ins'])
            entry['materials'] = rep['model']['materials']
            entry['ragdoll'] = rep['model'].get('ragdoll')
            entry['alpha_move'] = rep.get('alpha_move')
            entry['personal'] = rep.get('personal')
            entry['check'] = rep['check']
            entry['cry'] = rep.get('cry')
            entry['ok'] = all(ok for ok, text in entry['check'] if not text.startswith('icons'))
        except Exception as error:  # one species failing must not stop the batch
            entry['ok'] = False
            entry['error'] = '%s: %s' % (type(error).__name__, str(error)[:400])
            entry['trace'] = traceback.format_exc(limit=3)[-800:]
        report[str(sp)] = entry
        REPORT.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding='utf-8')
        print('%4d %-14s %s %s' % (sp, c['name'][:14], 'ok ' if entry['ok'] else 'ERR',
                                   entry.get('host', {}).get('name', entry.get('error', '')[:80])), flush=True)
    ported = {int(k) for k, e in report.items() if e['ok']}
    evo = restore_evolutions(mod, ported) if ported else 0
    if ported and '--legacy-textures' not in argv:
        from FP_w12 import recover
        recover(MOD_DIR / 'romfs', MOD_DIR / 'romfs')
    done = len(ported)
    print(json.dumps({'ported_ok': done, 'attempted': len(report), 'seconds': round(time.time() - started), 'evolutions_restored': evo,
                      'mod': str(MOD_DIR), 'report': str(REPORT)}))


if __name__ == '__main__':
    main(sys.argv)

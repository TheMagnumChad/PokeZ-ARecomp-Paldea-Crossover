"""W12: check that every imported SV species can appear as an Alpha, and repair what is missing.

What makes a Z-A Pokemon an Alpha (oyabun), read from the game data:
  * per species: an alpha-move row in world/ik_data/field/oyabun/oyabun_waza/oyabun_waza.bin
    (devNo -> [formNo, wazaNo]); species without a row cannot be an alpha;
  * per model: <stem>_oybn.trpokecfg next to <stem>.trpokecfg (the alpha presentation config used by the
    model when it spawns as an alpha);
  * per spawn: encounter rows carry oyabunProbability (chance) and oyabunAdditionalLevel (level bonus);
  * global: world/ik_data/field/oyabun/oyabun_setting (MaxTalentValueCount 3, StrengthenValue 20).
The toolkit port writes the first two; this audit verifies them for every ported and remapped species,
writes a missing alpha move (best Z-A-usable damaging level-up move, else the host's) and a missing
_oybn config (the host's, renamed), and reports the stock encounter alpha chances as the default for new
spawn tables. Run with W12_env.PYTHON. Usage: W12_alpha_audit.py
"""
import collections
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W12_port as P  # noqa: E402

zm, pm = P.zm, P.pm
PRIVATE = P.PRIVATE
W9_FILES = Path(r'D:\Games\Paldea\pc-agent-20261114\private\w9\za\files')


def main():
    mod = zm.Mod(str(P.MOD_DIR))
    report = json.loads(P.REPORT.read_text(encoding='utf-8'))
    species = {int(k): (e['folder'], e['host']['folder'], e['host']['name']) for k, e in report.items() if e.get('ok')}
    remap = json.loads((PRIVATE / 'species-remap-01.json').read_text(encoding='utf-8'))
    hosts = json.loads((PRIVATE / 'port_hosts-02.json').read_text(encoding='utf-8'))['hosts']
    by_name = {P._NAMES.species.get(h['species']): h for h in hosts}
    cat, _ = pm.load(P.ROOT, mod, pm.CATALOG)
    model_of = {e['species_info'].get('species'): e['model_path'].split('/')[1] for e in cat['table']
                if not e['species_info'].get('form') and not e['species_info'].get('gender')}
    for e in remap['mapping'].values():
        if e.get('ok'):
            species[e['slot']] = (model_of[e['slot']], by_name[e['host']]['folder'], e['host'])
    oy, _ = pm.load(P.ROOT, mod, pm.OYABUN)
    have_move = {r.get('devNo') for r in oy['root']}
    out = {'species': len(species), 'alpha_move_added': [], 'oybn_added': [], 'oybn_host_lacks': []}
    for sp, (stem, host, host_name) in sorted(species.items()):
        if sp not in have_move:
            host_sp = next(h['species'] for h in hosts if h['folder'] == host)
            pm.add_alpha_move(P.ROOT, mod, sp, host_sp)
            out['alpha_move_added'].append(sp)
        rel = 'ik_pokemon/data/%s/%s/%s_oybn.trpokecfg' % (stem[:6], stem, stem)
        if not os.path.isfile(mod.path_for(rel)):
            src = Path(P.ROOT) / 'ik_pokemon/data' / host[:6] / host / (host + '_oybn.trpokecfg')
            if src.exists():
                mod.add_bytes(rel, src.read_bytes().replace(host.encode(), stem.encode()))
                out['oybn_added'].append(sp)
            else:
                out['oybn_host_lacks'].append(sp)
    oy, _ = pm.load(P.ROOT, mod, pm.OYABUN)
    have_move = {r.get('devNo') for r in oy['root']}
    out['without_alpha_move'] = sorted(set(species) - have_move)
    out['without_oybn'] = sorted(sp for sp, (stem, _, _) in species.items()
                                 if not os.path.isfile(mod.path_for('ik_pokemon/data/%s/%s/%s_oybn.trpokecfg'
                                                                    % (stem[:6], stem, stem))))
    enc = json.loads(zm.to_json(str(W9_FILES / pm.ENCOUNT), str(W9_FILES / (pm.ENCOUNT[:-4] + '.bfbs'))))
    probs = collections.Counter((r.get('oyabunProbability', 0), r.get('oyabunAdditionalLevel', 0))
                                for g in enc['values'] for r in g.get('root', []))
    out['stock_encounter_alpha_chance'] = [{'probability': p, 'additional_level': l, 'rows': n}
                                           for (p, l), n in probs.most_common(8)]
    (PRIVATE / 'alpha-audit-01.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(json.dumps({k: (len(v) if isinstance(v, list) and k != 'stock_encounter_alpha_chance' else v)
                      for k, v in out.items()}, indent=1))


if __name__ == '__main__':
    main()

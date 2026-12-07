"""XT round 20: D:/Games/Paldea/temp/xt/voice-class.tsv: the ambient-call class (EnvPokeVoice) of every species in
the route layer (SV/Compass area 1, South Province Area One incl. Poco Path) and the city-spawn layer (all twelve
towns, usual and rare species): SV's own class (pokeVoiceClassification on its encounter rows; same names as Z-A's
env_poke_voice classification rows), whether the species is Z-A native (W16 source za_native), and what a ported SV
species carries in Z-A: no per-species class field was found in Z-A data (personal, catalog/trpokecfg, encount,
spawner, W16 records, any non-message data pack), so "not found" (inferred: chosen in code). Static.
Usage: XT_voice_class.py"""
import csv, json
from collections import Counter, defaultdict
from pathlib import Path

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
XT = Path('D:/Games/Paldea/temp/xt')


def main():
    import AO_build_spawns as AO
    from sv_source import selected
    from W5D_build_spawns import compass_layer, source_game
    from W12_spawn_conditions import VERSION_KEY
    keys = json.loads((PRIV / 'w12/species-keys-01.json').read_text())['species']
    name = {int(k): v.get('name') for k, v in keys.items()}
    beh = json.loads((PRIV / 'w16/behavior/W16-behavior-table-01.json').read_text())['table']
    native = {name.get(v['dev']) for v in beh.values() if v.get('source') == 'za_native'}
    d = selected(expected='violet', fixture=True)
    with source_game(d, compass_layer(d, d.edition, 'compass')) as g:
        pts, ro = AO.regions(g, ('paldea',))[0]['paldea']
    cls, where = defaultdict(Counter), defaultdict(set)
    for r in ro:
        if r['versiontable'][VERSION_KEY['violet']]:
            n = name.get(r['devid'])
            cls[n][r['pokeVoiceClassification']] += 1
            if 1 in {int(a) for a in r['area'].replace('.', ',').split(',') if a}:
                where[n].add('route (Area One)')
    for f in sorted(XT.glob('city2-*.tsv')):
        town = f.stem.split('-')[1]
        for r in csv.DictReader(open(f, encoding='utf-8'), delimiter='\t'):
            for s in r['species (temperament)'].split(', '):
                where[s.split(' (')[0]].add(town)
            if r.get('rare Z-A-only (5 %)'):
                where[r['rare Z-A-only (5 %)']].add(town + ' rare')
    rows = [['species', 'where', 'sv_class', 'za_native', 'ported species in Z-A', 'note']]
    for s in sorted(where):
        c = cls.get(s)
        sv = c.most_common(1)[0][0] if c else ''
        nat = s in native
        rows.append([s, ' '.join(sorted(where[s])), sv, 'yes' if nat else 'no',
                     'Z-A native: Z-A decides (not found where)' if nat else 'no class field found (inferred: decided in code)',
                     'Z-A-only species: no SV class' if not c else ''])
    with open(XT / 'voice-class.tsv', 'w', newline='', encoding='utf-8') as f:
        csv.writer(f, delimiter='\t').writerows(rows)
    print(len(rows) - 1, 'species;', Counter(r[2] for r in rows[1:]))


if __name__ == '__main__':
    main()

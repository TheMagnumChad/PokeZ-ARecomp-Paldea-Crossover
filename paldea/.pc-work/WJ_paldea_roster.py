"""WJ r8: the Paldea regional dex vs what the player can obtain (Violet + Compass), with the 03-c forms. Static.

Inputs: Violet personal (Paldea numbers, slot 2; evolutions), the Compass consumer stage (every (dev, form) key Compass
puts in front of the player: wild per region and version, fixed symbols, gifts, trades), W12's remap, the 03-c mod's
personal (what this game can load) and the 03-c dex text layer (entry lines).
Writes D:/Games/Paldea/temp/wj/paldea-roster.json:
  order          Paldea 1..400 (number, dev, Z-A slot, name)
  catch_no_dex   keys catchable in Paldea's wild (Violet version) whose species has no Paldea number
  catch_no_entry keys catchable in Paldea's wild whose (slot, form) has no present personal row or no entry text here
  dex_no_obtain  Paldea numbers no method reaches: wild (any region), fixed, gift, trade, evolution from an obtainable
                 species, or egg (pre-evolutions of an obtainable species)
"""
from collections import defaultdict
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W17_dex as w  # noqa: E402
from W17_flat import root  # noqa: E402
from W17_msg import Msg  # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
SPECIES = PRIVATE / 'w13/compass-consumers-01/species.json'
MOD03C = PRIVATE / 'w12/mods/w12-sv-pokemon-03-c/romfs/avalon/data/personal_array.bin'
TEXT = PRIVATE / 'w12-03c-dex-01/mods/w17-sv-pokedex/romfs/ik_message/dat/English/common'
OUT = Path('D:/Games/Paldea/temp/wj/paldea-roster.json')        # <region>-roster.json for the DLC regions
REGIONS = {'paldea': (2, 400), 'kitakami': (3, 200), 'blueberry': (4, 243)}   # Violet personal slot, size


def main(region='paldea'):
    slot_ix, size = REGIONS[region]
    import W12_svpersonal as P
    sv = w.personal(w.SV_FILES / 'avalon/data/personal_array.bin')
    rows = P.decode_sv()
    evo = defaultdict(set)
    for r in rows:
        for e in r.get('evo_table') or []:
            if e.get('species'):
                evo[r['species']['species_index']].add(e['species'])
    pre = defaultdict(set)
    for a, bs in evo.items():
        for b in bs:
            pre[b].add(a)
    remap = {int(d): s for d, s in json.loads(w.REMAP.read_text(encoding='utf-8'))['map'].items()}
    names = w.msg(w.SV_FILES, 'message', 'English', 'monsname')[0]
    name = lambda dev: names.text('MONSNAME_%03d' % dev)
    paldea = {}
    for (dev, form), v in sv.items():
        n = v['slots'][slot_ix]
        if n:
            paldea.setdefault(n, dev)
    assert sorted(paldea) == list(range(1, size + 1))
    in_dex = set(paldea.values())
    here = {}
    for r in root(MOD03C.read_bytes()).vector_tables(0):
        s = r.struct(0, 'HHHHHH')
        here[(s[0], s[1])] = bool(r.scalar(1, 'B'))
    text = Msg((TEXT / 'zukan_comment_A.dat').read_bytes(), (TEXT / 'zukan_comment_A.tbl').read_bytes())
    has_text = lambda slot, form: bool(text.get(f'ZKN_COMMENT_A_{slot:03d}_{form:03d}')) and \
        not w.placeholder(text.get(f'ZKN_COMMENT_A_{slot:03d}_{form:03d}')[0])
    keys = json.loads(SPECIES.read_text(encoding='utf-8'))['species']
    wild_paldea, obtain = set(), set()
    for k in keys:
        dev, form = map(int, k['key'].split('-'))
        src = k['sources']
        if 'B' in src.get('compass_wild', {}).get(region, {}).get('version', []):
            wild_paldea.add((dev, form))
        if any('B' in v.get('version', []) for v in src.get('compass_wild', {}).values()) or \
                any(s in src for s in ('compass_fixed', 'compass_gift', 'compass_trade')):
            obtain.add(dev)
    grow = True
    while grow:                                   # evolution (forward) and eggs (pre-evolutions) from obtainable species
        new = {b for a in obtain for b in evo[a]} | {a for b in obtain for a in pre[b]}
        grow = not new <= obtain
        obtain |= new
    catch_no_dex = sorted({(d, f) for d, f in wild_paldea if d not in in_dex})
    catch_no_entry = []
    for d, f in sorted(wild_paldea):
        slot = remap.get(d, d)
        if not here.get((slot, f)):
            catch_no_entry.append((d, f, name(d), 'no personal row in 03-c'))
        elif not has_text(slot, f) and not (f and has_text(slot, 0)):
            catch_no_entry.append((d, f, name(d), 'no entry text'))
    dex_no_obtain = [(n, d, name(d)) for n, d in sorted(paldea.items()) if d not in obtain]
    out = {'order': [(n, d, remap.get(d, d), name(d)) for n, d in sorted(paldea.items())],
           'wild_paldea_keys': len(wild_paldea),
           'catch_no_dex': [(d, f, name(d)) for d, f in catch_no_dex], 'catch_no_entry': catch_no_entry,
           'dex_no_obtain': dex_no_obtain}
    OUT.with_name(f'{region}-roster.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    return {k: (len(v) if isinstance(v, list) else v) for k, v in out.items()} | \
        {f'{k}_first10': out[k][:10] for k in ('catch_no_dex', 'catch_no_entry', 'dex_no_obtain')}


if __name__ == '__main__':
    print(json.dumps(main(sys.argv[1] if len(sys.argv) > 1 else 'paldea'), ensure_ascii=False))

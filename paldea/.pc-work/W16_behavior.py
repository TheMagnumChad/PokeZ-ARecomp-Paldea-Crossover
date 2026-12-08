"""W16 (overworld behavior): give every SV species a Z-A wild_single behavior record.

Z-A defines per-species overworld AI in param_chr/data/character/pokemon/wild_single/<dev>_<form>_00.bin
(WildSingleDB: aiTags, sight/hearing reaction, home range). The aiTags select Z-A's own tag scenarios
(Warlike = aggro, Gentle1..10 = calm variants, Cowardice = flee, Torpor1..10 = dull/sleepy), so a species
acts natively once it has a record. Violet ships its own per-species wild AI in
world/data/pokemon/wild/wild_pokemon_single_data/<dev>_<form>_00.bin (idle style, player reaction,
sight/hearing, escape, needs). This script learns the Violet -> Z-A correspondence on the species both
games share, then assigns every SV-only species:

  1. za_native  - Z-A already has this exact species/form: keep Z-A's record (no file written).
  2. za_form    - Z-A has another form of the species: copy that form's record.
  3. learned    - naive Bayes over Violet behavior features picks the temperament (Warlike, Gentle,
                  Cowardice, Torpor); the nearest shared species with that temperament supplies the
                  exact Z-A record (sub-tags, ranges, home range). Its key is reported as the analog.

Outputs (private D: only, generated game components never enter the workspace or Git):
  D:/.../private/w16/behavior/W16-behavior-table-01.json      every SV key with source, analog, record
  D:/.../private/w16/overlay/mods/w16-overworld-behavior/romfs/...  generated .bin files + merged catalogue
  D:/.../private/w16/overlay/overlay-manifest.json            sizes and SHA-256 for W16_mount.py

Every generated file is decoded back through the game's own wild_single .bfbs before it is accepted.
Reads files written by W16_extract.py. No game launch, no lock, no saves.
Usage: W16_behavior.py [--self-test]
"""
import collections
import hashlib
import json
import math
import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W9_flat import Schema  # noqa: E402
from W16_flatbuild import catalogue, chara_anime_db, wild_single_db  # noqa: E402
from W16_flatwalk import Walk  # noqa: E402

from sv_source import PRIVATE as STAGING_ROOT, fixture_or_selected

BASE = (STAGING_ROOT / 'w16')
SOURCE = fixture_or_selected()
PRIVATE = SOURCE.workspace(BASE)
SV_CACHE = SOURCE.cache(BASE, "violet")
ZA_DIR = BASE / 'za/files/param_chr/data/character/pokemon/wild_single'
ZA_CATALOGUE = BASE / 'za/files/param_chr/catalog/bin/sources/flatbuffers/character/pokemon/wild_single.data.bin'
SV_DIR = SV_CACHE / 'files/world/data/pokemon/wild/wild_pokemon_single_data'
SV_ENUM = SV_CACHE / 'pokemon_ai_nature_table.fbs.txt'
SV_SPECIES_DIR = SV_CACHE / 'files/world/data/pokemon/ai/pokemon_species_table'
MOD = 'w16-overworld-behavior'
# W16_OVERLAY=<dir> regenerates into a separate overlay (and its own behaviour table) so a sealed overlay that
# queued tests mount is never rewritten; W16_mount.py honours the same variable.
OVERLAY = Path(os.environ['W16_OVERLAY']) if os.environ.get('W16_OVERLAY') else PRIVATE / 'overlay'
ROMFS = OVERLAY / 'mods' / MOD / 'romfs'
LOGICAL_DIR = 'param_chr/data/character/pokemon/wild_single/'
LOGICAL_CATALOGUE = 'param_chr/catalog/bin/sources/flatbuffers/character/pokemon/wild_single.data.bin'
TABLE = OVERLAY / 'W16-behavior-table.json' if os.environ.get('W16_OVERLAY') else PRIVATE / 'behavior/W16-behavior-table-01.json'
# Locomotion media per species: chara_anime/<stem>.bin = {ground, water, sky} anim-set ids (0 = medium unused).
# Loaded by the same preloader (0x76d044) from its own catalogue just before wild_single.
ANIME_DIR = BASE / 'za/files/param_chr/data/character/anime/chara_anime'
ANIME_CATALOGUE = BASE / 'za/files/param_chr/catalog/bin/sources/flatbuffers/character/anime/chara_anime.data/poke.bin'
LOGICAL_ANIME_DIR = 'param_chr/data/character/anime/chara_anime/'
LOGICAL_ANIME_CATALOGUE = 'param_chr/catalog/bin/sources/flatbuffers/character/anime/chara_anime.data/poke.bin'
# Most common single-state Z-A pattern for each Violet locomotion class on the shared species
# (land 84/159, amphibian 11/15, swim 6/13, levitation 18/25, bird 7/8, immovable 5/13).
LOCOMOTION_ANIME = {
    'land': {'ground': [1], 'water': [0], 'sky': [0]},
    'immovable': {'ground': [1], 'water': [0], 'sky': [0]},
    'amphibian': {'ground': [1], 'water': [1], 'sky': [0]},
    'swim': {'ground': [1], 'water': [1], 'sky': [0]},
    'levitation': {'ground': [0], 'water': [0], 'sky': [1]},
    'bird': {'ground': [1], 'water': [0], 'sky': [1]},
}

TEMPERAMENTS = ('Warlike', 'Cowardice', 'Torpor', 'Gentle')
SOURCES = ('za_native', 'za_form', 'learned', 'sv_form', 'category')
NEIGHBOURS = 7
# Species keys are the games' internal dev numbers (the pmNNNN folders). They equal the national dex up to
# #905; Gen 9 is in Scarlet/Violet's own order (e.g. 921 Lokix, 999 Miraidon), so Gen 9 groups are listed by
# English name and resolved through the Lumiose Toolkit's dev-ordered name list.
MONSNAMES = Path(os.environ.get('PALDEA_SPECIES_NAMES', r'D:\Games\Paldea\Lumiose-Toolkit-2.1.0-windows\Lumiose Toolkit\names\monsname_english.txt'))


def _dev_names():
    out = {}
    for line in MONSNAMES.read_text(encoding='utf-8-sig').splitlines():
        cols = line.split('\t')
        if cols and cols[0].strip().isdigit():
            out[cols[-1].strip()] = int(cols[0])
    return out


DEV = _dev_names()
GEN9_LEGENDARY = ('Koraidon', 'Miraidon', 'Wo-Chien', 'Chien-Pao', 'Ting-Lu', 'Chi-Yu', 'Okidogi', 'Munkidori',
                  'Fezandipiti', 'Ogerpon', 'Terapagos', 'Pecharunt', 'Walking Wake', 'Iron Leaves',
                  'Gouging Fire', 'Raging Bolt', 'Iron Boulder', 'Iron Crown')
# National dex groups up to #905 plus the Gen 9 names above, for species Violet gives no wild record.
LEGENDARY = (set(range(144, 147)) | {150, 151, 243, 244, 245, 249, 250, 251} | set(range(377, 387))
             | set(range(480, 495)) | set(range(638, 650)) | set(range(716, 722)) | {772, 773}
             | set(range(785, 810)) | set(range(888, 899)) | {905} | {DEV[n] for n in GEN9_LEGENDARY})
# Hand-assigned movement for species Violet never spawns (category tier); everything else walks.
HAND_LOCOMOTION = {
    **dict.fromkeys((144, 145, 146, 249, 250, 641, 642, 645, 792, 905, 635), 'bird'),
    **dict.fromkeys((151, 251, 385, 386, 494, 789, 790, 800, 890, 887, DEV['Flutter Mane'], DEV['Iron Moth'],
                     DEV['Chi-Yu']), 'levitation'),
    **dict.fromkeys((489, 490, 902), 'swim'),
}
# Hand temperament fixes, with the reason: key -> temperament (record = Z-A's most common for it).
HAND_TEMPERAMENT = {
    '%d-1' % DEV['Gimmighoul']: 'Cowardice',  # roaming Gimmighoul runs from the player in Violet
    # 2026-11-29 per-species pass over the 'category' tier (no Z-A or Violet record; default would be Warlike):
    # roaming legendaries that flee on sight in the main series
    **dict.fromkeys(('243-0', '244-0', '245-0', '480-0', '481-0', '482-0', '488-0', '151-0'), 'Cowardice'),
    # small, curious or harmless mythicals
    **dict.fromkeys(('489-0', '490-0', '492-0', '492-1', '789-0', '891-0', '385-0'), 'Gentle'),
    '790-0': 'Torpor',  # Cosmoem: a cocoon that does not move
    # evolutions whose pre-evolution has a Gentle record (Poltchageist -> Sinistcha)
    **dict.fromkeys(('%d-0' % DEV['Sinistcha'], '%d-1' % DEV['Sinistcha']), 'Gentle'),
}
STARTERS = (set(range(1, 10)) | set(range(152, 161)) | set(range(252, 261)) | set(range(387, 396))
            | set(range(495, 504)) | set(range(650, 659)) | set(range(722, 731)) | set(range(810, 819))
            | {DEV[n] for n in ('Sprigatito', 'Floragato', 'Meowscarada', 'Fuecoco', 'Crocalor', 'Skeledirge',
                                'Quaxly', 'Quaxwell', 'Quaquaval')})

# Violet wild_pokemon_single_data field paths (schema-less walk; meaning inferred from the enum names
# each field carries across all 649 records).
SV_FEATURES = {
    'idle_active': ('f1', 'f0'),        # time-zone idle movement, active slot (e.g. LAND_POSITIVE_ACTIVE)
    'idle_inactive': ('f1', 'f3'),      # time-zone idle movement, inactive slot
    'eat': ('f2', 'f0', 'f2'),          # needs: eating action
    'rest': ('f2', 'f1', 'f2'),         # needs: resting action
    'sleep': ('f2', 'f2', 'f2'),        # needs: sleeping action
    'weather': ('f4', 'f3'),            # weather reaction
    'view': ('f5', 'f0', 'f0'),         # sight range
    'hear': ('f5', 'f1', 'f0'),         # hearing range
    'sense_mode': ('f5', 'f2', 'f0'),   # 1 or 2
    'vigilance': ('f5', 'f2', 'f1'),    # petrify/defence reaction (string when present)
    'player_reaction': ('f5', 'f2', 'f2'),  # reaction on noticing the player (menace, interest, ...)
    'escape': ('f6', 'f0'),
    'jeer': ('f6', 'f1'),
    'jeer_parts': ('f6', 'f2'),
    'before_battle': ('f6', 'f3'),
    'after_battle': ('f7',),
    'home': ('f9',),
}
WORD_FEATURES = ('idle_active', 'player_reaction', 'vigilance', 'jeer', 'jeer_parts', 'escape')
WORD_STOP = {'0', 'PATCH', 'EXCL', 'PARTS', 'IF', 'THE', 'TO', 'OF', 'NONE', 'ACTIVE', 'INAVTIVE', 'INACTIVE'}


def action_names():
    if SOURCE.game:
        path = 'files/world/data/pokemon/ai/pokemon_ai_nature_table/pokemon_ai_nature_table_array.bfbs'
        schema = Schema((SV_CACHE / path).read_bytes())
        enum, = [item for item in schema.enums if item['name'] == 'pokemon_ai.PokemonActionID']
        return enum['values']
    line = next(l for l in SV_ENUM.read_text(encoding='utf-8').splitlines()
                if l.startswith('enum pokemon_ai.PokemonActionID'))
    return {int(v): k for k, v in re.findall(r'(\w+)=(\d+)', line)}


def _get(tree, path):
    for key in path:
        if not isinstance(tree, dict) or key not in tree:
            return None
        tree = tree[key]
    return tree


def _value(raw, names):
    if isinstance(raw, dict) and set(raw) == {'f', 'i'}:
        return raw['f']
    if isinstance(raw, int) and raw >= 100:
        return names.get(raw, raw)
    if isinstance(raw, (dict, list)):
        return None
    return raw


def sv_records(names):
    rows = {}
    for path in sorted(SV_DIR.glob('*.bin')):
        dev, form, _ = path.stem.split('_')
        tree = Walk(path.read_bytes()).root()
        feats = {name: _value(_get(tree, p), names) for name, p in SV_FEATURES.items()}
        rows[f'{int(dev)}-{int(form)}'] = {'dev': int(dev), 'form': int(form), 'features': feats,
                                           'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    return rows


def _words(value):
    return {w for w in str(value).split('_') if w and w not in WORD_STOP and not w.isdigit()}


def locomotion(feats):
    idle = str(feats.get('idle_active') or '')
    for key, name in (('SWIM', 'swim'), ('AMPHIBIAN', 'amphibian'), ('LEVITATION', 'levitation'),
                      ('BIRD', 'bird'), ('IMMOVABLE', 'immovable')):
        if key in idle:
            return name
    return 'land'


def sv_escapes(feats):
    words = set(str(feats.get('player_reaction')).split('_'))
    return bool(words & {'ESCAPE', 'UNDERGROUND', 'UNDER'}) and not (words & {'BATTLE', 'CHASE', 'MENACE'})


def temperament(tags):
    return next((t for t in TEMPERAMENTS if t in (tags or [])), None)


def za_records():
    schema = Schema((ZA_DIR / '0001_00_00.bfbs').read_bytes())
    rows = {}
    for path in sorted(ZA_DIR.glob('*.bin')):
        dev, form, _ = path.stem.split('_')
        rec = schema.decode(path.read_bytes())['root'][0]
        rows[f'{int(dev)}-{int(form)}'] = {'dev': int(dev), 'form': int(form), 'record': rec,
                                           'temperament': temperament(rec.get('aiTags'))}
    return schema, rows


def za_anime():
    schema = Schema((ANIME_DIR / '0001_00_00.bfbs').read_bytes())
    rows = {}
    for path in sorted(ANIME_DIR.glob('*.bin')):
        dev, form, _ = path.stem.split('_')
        root = schema.decode(path.read_bytes())['root']
        rows[f'{int(dev)}-{int(form)}'] = root[0] if root else None
    return schema, rows


class Model:
    """Categorical naive Bayes for the temperament, then nearest-neighbour choice of the exact Z-A record.

    Chosen by leave-one-out on the shared species: naive Bayes over the three most informative Violet
    features (both idle slots and the player reaction, alpha 1) beat k-NN, all-feature NB and the
    majority baseline. Neighbour similarity uses every feature, weighted by its information gain, with
    partial credit for shared words in action names (e.g. MENACE, INTEREST, ESCAPE).
    """

    NB_FEATURES = 3
    ALPHA = 1.0

    def __init__(self, train):
        self.train = train  # list of (key, features, temperament, za record)
        self.count = collections.Counter(tm for _, _, tm, _ in train)
        self.weight = {name: self._gain(name) for name in SV_FEATURES}
        self.nb = sorted(SV_FEATURES, key=lambda n: -self.weight[n])[:self.NB_FEATURES]
        self.values = {name: {str(f[name]) for _, f, _, _ in train} for name in self.nb}
        self.joint = collections.Counter((name, str(f[name]), tm) for _, f, tm, _ in train for name in self.nb)

    def _gain(self, name):
        total = len(self.train)
        base = -sum(n / total * math.log(n / total) for n in self.count.values())
        groups = collections.defaultdict(collections.Counter)
        for _, f, tm, _ in self.train:
            groups[str(f[name])][tm] += 1
        cond = 0.0
        for c in groups.values():
            size = sum(c.values())
            cond += size / total * -sum(n / size * math.log(n / size) for n in c.values())
        return base - cond

    def posterior(self, feats):
        total = len(self.train)
        scores = {}
        for tm, n in self.count.items():
            s = math.log(n / total)
            for name in self.nb:
                if str(feats[name]) not in self.values[name]:
                    continue  # unseen value: no evidence (smoothing would favour the smallest class)
                k = len(self.values[name]) + 1
                s += math.log((self.joint[(name, str(feats[name]), tm)] + self.ALPHA) / (n + self.ALPHA * k))
            scores[tm] = s
        top = max(scores.values())
        z = sum(math.exp(v - top) for v in scores.values())
        return {tm: math.exp(v - top) / z for tm, v in scores.items()}

    def similarity(self, a, b):
        sim = 0.0
        for name, w in self.weight.items():
            if str(a[name]) == str(b[name]):
                sim += w
            elif name in WORD_FEATURES:
                wa, wb = _words(a[name]), _words(b[name])
                if wa and wb:
                    sim += w * 0.5 * len(wa & wb) / len(wa | wb)
        return sim

    def assign(self, feats, force=None):
        post = self.posterior(feats)
        tm = force or max(post, key=post.get)
        near = sorted(((self.similarity(feats, f), key, rec) for key, f, otm, rec in self.train if otm == tm),
                      key=lambda r: (-r[0], r[1]))[:NEIGHBOURS]
        votes = collections.Counter()
        for sim, key, rec in near:
            votes[json.dumps(rec, sort_keys=True)] += sim + 1e-6
        best = votes.most_common(1)[0][0]
        analog = next(key for sim, key, rec in near if json.dumps(rec, sort_keys=True) == best)
        return tm, post[tm], json.loads(best), analog, [(round(s, 3), k) for s, k, _ in near[:3]]


def build():
    names = action_names()
    schema, za = za_records()
    sv = sv_records(names)
    train = [(k, sv[k]['features'], z['temperament'], z['record'])
             for k, z in za.items() if k in sv and z['temperament']]
    model = Model(train)

    # leave-one-out validation on the shared species
    hits = exact = rule_hits = 0
    confusion = collections.Counter()
    for key, toks, tm, rec in train:
        sub = Model([row for row in train if row[0] != key])
        got, _, record, _, _ = sub.assign(toks)
        hits += got == tm
        rule_hits += ('Cowardice' if sv_escapes(toks) else got) == tm
        exact += json.dumps(record, sort_keys=True) == json.dumps(rec, sort_keys=True)
        confusion[(tm, got)] += 1
    baseline = max(model.count.values())

    za_by_dev = collections.defaultdict(list)
    for key, z in za.items():
        if z['temperament']:
            za_by_dev[z['dev']].append(key)

    table = {}
    for key, s in sorted(sv.items(), key=lambda kv: (kv[1]['dev'], kv[1]['form'])):
        feats = s['features']
        entry = {'dev': s['dev'], 'form': s['form'], 'locomotion': locomotion(feats), 'sv_features': feats,
                 'sv_sha256': s['sha256']}
        if key in za and za[key]['temperament']:
            entry.update(source='za_native', temperament=za[key]['temperament'], record=za[key]['record'],
                         analog=key, confidence=1.0)
        elif za_by_dev.get(s['dev']):
            other = sorted(za_by_dev[s['dev']], key=lambda k: za[k]['form'])[0]
            entry.update(source='za_form', temperament=za[other]['temperament'], record=za[other]['record'],
                         analog=other, confidence=1.0)
        else:
            # Violet's own player reaction is an escape (run, burrow, dive) and not a battle or chase:
            # the species flees in Violet, so it flees here too (Cowardice, nearest Z-A coward's record).
            # The model alone almost never predicts Cowardice (Z-A uses it for 5% of species).
            flees = sv_escapes(feats)
            tm, p, record, analog, near = model.assign(feats, force='Cowardice' if flees else None)
            entry.update(source='learned', temperament=tm, record=record, analog=analog,
                         confidence=round(p, 3), nearest=near, rule='sv_escape' if flees else 'model')
        table[key] = entry

    # Keys Violet knows (AI species table) but gives no wild record: cosmetic/battle forms, story,
    # gift, starter and legendary species. Another SV form of the species wins; otherwise the most
    # common Z-A record of the same group (legendary, starter, other) is used.
    def mode(devs):
        recs = collections.Counter(json.dumps(z['record'], sort_keys=True) for z in za.values()
                                   if z['temperament'] and (devs is None or z['dev'] in devs))
        rec = recs.most_common(1)[0][0]
        analog = min((k for k, z in za.items() if json.dumps(z['record'], sort_keys=True) == rec
                      and (devs is None or z['dev'] in devs)), key=lambda k: tuple(map(int, k.split('-'))))
        return json.loads(rec), analog
    group = {'legendary': mode(LEGENDARY), 'starter': mode(STARTERS), 'other': mode(None)}

    def mode_of(tm):
        recs = collections.Counter(json.dumps(z['record'], sort_keys=True) for z in za.values() if z['temperament'] == tm)
        rec = recs.most_common(1)[0][0]
        analog = min((k for k, z in za.items() if json.dumps(z['record'], sort_keys=True) == rec),
                     key=lambda k: tuple(map(int, k.split('-'))))
        return json.loads(rec), analog
    extra = sorted({tuple(int(x) for x in p.stem.split('_')[:2]) for p in SV_SPECIES_DIR.glob('*.bin')})
    for dev, form in extra:
        key = f'{dev}-{form}'
        if key in table:
            continue
        entry = {'dev': dev, 'form': form, 'locomotion': None, 'sv_features': None, 'sv_sha256': None}
        siblings = sorted((e for e in table.values() if e['dev'] == dev and e['sv_features'] is not None),
                          key=lambda e: e['form'])
        if key in za and za[key]['temperament']:
            entry.update(source='za_native', temperament=za[key]['temperament'], record=za[key]['record'],
                         analog=key, confidence=1.0)
        elif za_by_dev.get(dev):
            other = sorted(za_by_dev[dev], key=lambda k: za[k]['form'])[0]
            entry.update(source='za_form', temperament=za[other]['temperament'], record=za[other]['record'],
                         analog=other, confidence=1.0)
        elif siblings:
            sib = siblings[0]
            entry.update(source='sv_form', temperament=sib['temperament'], record=sib['record'],
                         analog=sib['analog'], confidence=sib['confidence'], locomotion=sib['locomotion'],
                         sv_sibling=f"{sib['dev']}-{sib['form']}")
        else:
            name = 'legendary' if dev in LEGENDARY else 'starter' if dev in STARTERS else 'other'
            record, analog = group[name]
            entry.update(source='category', category=name, temperament=temperament(record['aiTags']),
                         record=record, analog=analog, confidence=None, locomotion=HAND_LOCOMOTION.get(dev))
        table[key] = entry
    for key, tm in HAND_TEMPERAMENT.items():
        if key in table and table[key]['source'] != 'za_native':
            record, analog = mode_of(tm)
            table[key].update(temperament=tm, record=record, analog=analog, hand=True)
    # Species past #1010 live in unused Z-A slots (W12_remap.py): give each slot its species' assignment.
    remap = SOURCE.workspace((STAGING_ROOT / 'w12')) / 'species-remap-01.json'
    if remap.exists():
        for sv_dev, slot in json.loads(remap.read_text(encoding='utf-8'))['map'].items():
            # every form the SV species has (W12_remap_forms.py places forms 1.. under the same slot)
            for form in sorted({e['form'] for e in table.values() if e['dev'] == int(sv_dev)}):
                src = table.get('%s-%d' % (sv_dev, form))
                if src and '%d-%d' % (slot, form) not in table:
                    table['%d-%d' % (slot, form)] = dict(src, dev=slot, form=form, source='remap:' + src['source'],
                                                         remap_of='%s-%d' % (sv_dev, form))
    # W18 custom Pokemon (W18_custom.py): new species slots take their model host's record, added forms
    # (Decorator Smeargle, Mosslax, Mega Flygon) their species' form-0 record.
    custom = SOURCE.workspace((STAGING_ROOT / 'w12')) / 'species-custom-01.json'
    if custom.exists():
        c = json.loads(custom.read_text(encoding='utf-8'))
        for key, entry in [('%s-0' % slot, e) for slot, e in c.get('species', {}).items()] + list(c.get('forms', {}).items()):
            src = table.get(entry['behavior_from'])
            dev, form = (int(x) for x in key.split('-'))
            if src and key not in table:
                table[key] = dict(src, dev=dev, form=form, source='custom:' + src['source'], custom_of=entry['behavior_from'])
    table = dict(sorted(table.items(), key=lambda kv: (kv[1]['dev'], kv[1]['form'])))

    # Movement media (walk / swim / fly) for the same keys.
    _, anime = za_anime()
    anime_by_dev = collections.defaultdict(list)
    for key, rec in anime.items():
        if rec:
            anime_by_dev[int(key.split('-')[0])].append(key)
    for key, entry in table.items():
        if anime.get(key):
            entry.update(anime=anime[key], anime_source='za_native')
        elif anime_by_dev.get(entry['dev']):
            other = sorted(anime_by_dev[entry['dev']], key=lambda k: int(k.split('-')[1]))[0]
            entry.update(anime=anime[other], anime_source='za_form', anime_analog=other)
        else:
            entry.update(anime=LOCOMOTION_ANIME[entry['locomotion'] or 'land'],
                         anime_source='locomotion:' + (entry['locomotion'] or 'land(default)'))

    stats = {
        'za_records': len(za), 'za_with_temperament': sum(1 for z in za.values() if z['temperament']),
        'sv_records': len(sv), 'sv_species_table_keys': len(extra), 'covered_keys': len(table),
        'shared_training_species': len(train),
        'loo_temperament_accuracy': round(hits / len(train), 3),
        'loo_exact_record_accuracy': round(exact / len(train), 3),
        'majority_baseline': round(baseline / len(train), 3),
        'loo_temperament_accuracy_with_escape_rule': round(rule_hits / len(train), 3),
        'escape_rule_on_shared_species': dict(collections.Counter(tm for _, f, tm, _ in train if sv_escapes(f))),
        'learned_rules': dict(collections.Counter(e.get('rule') for e in table.values() if e['source'] == 'learned')),
        'nb_features': model.nb,
        'feature_gain': {k: round(v, 3) for k, v in sorted(model.weight.items(), key=lambda kv: -kv[1])},
        'loo_confusion': {f'{a}->{b}': n for (a, b), n in sorted(confusion.items())},
        'sources': dict(collections.Counter(e['source'] for e in table.values())),
        'temperament_by_source': {src: dict(collections.Counter(e['temperament'] for e in table.values()
                                                                if e['source'] == src))
                                  for src in SOURCES},
        'anime_sources': dict(collections.Counter(e['anime_source'].split(':')[0] for e in table.values())),
        'anime_locomotion': dict(collections.Counter(e['anime_source'] for e in table.values()
                                                     if e['anime_source'].startswith('locomotion'))),
        'locomotion_learned': dict(collections.Counter(e['locomotion'] for e in table.values()
                                                       if e['source'] == 'learned')),
    }
    return schema, za, table, stats


def stage(schema, za, table):
    """Write generated records for every non-native SV key plus the merged catalogue; verify each."""
    if OVERLAY.exists():
        shutil.rmtree(OVERLAY)
    stock_stems = Walk(ZA_CATALOGUE.read_bytes()).root()['f0']
    if Walk(catalogue(stock_stems)).root()['f0'] != stock_stems or stock_stems != sorted(stock_stems):
        raise SystemExit('catalogue writer does not reproduce the sorted stock catalogue')
    files = []
    added = []
    kept_stock = 0
    for key, entry in table.items():
        if entry['source'] == 'za_native':
            continue
        stem = f"{entry['dev']:04d}_{entry['form']:02d}_00"
        if stem in stock_stems or (ZA_DIR / (stem + '.bin')).exists():
            kept_stock += 1  # never replace a stock Z-A record (e.g. Mega forms with empty tags)
            continue
        body = wild_single_db(entry['record'])
        back = schema.decode(body)['root'][0]
        if json.dumps(back, sort_keys=True) != json.dumps(entry['record'], sort_keys=True):
            raise SystemExit(f'{key}: generated record does not decode back through the game schema')
        logical = LOGICAL_DIR + stem + '.bin'
        files.append((logical, body))
        if stem not in stock_stems:
            added.append(stem)
    stems = sorted(set(stock_stems) | set(added))  # stock list is sorted; keep it sorted
    cat = catalogue(stems)
    if Walk(cat).root()['f0'] != stems:
        raise SystemExit('merged catalogue does not read back')
    files.append((LOGICAL_CATALOGUE, cat))
    generated = len(files) - 1

    anime_schema, anime = za_anime()
    stock_anime = Walk(ANIME_CATALOGUE.read_bytes()).root()['f0']
    if Walk(catalogue(stock_anime)).root()['f0'] != stock_anime or stock_anime != sorted(stock_anime):
        raise SystemExit('anime catalogue writer does not reproduce the sorted stock catalogue')
    anime_added = []
    for key, entry in table.items():
        stem = f"{entry['dev']:04d}_{entry['form']:02d}_00"
        if entry['anime_source'] == 'za_native' or stem in stock_anime or (ANIME_DIR / (stem + '.bin')).exists():
            continue
        body = chara_anime_db(entry['anime'])
        if anime_schema.decode(body)['root'][0] != entry['anime']:
            raise SystemExit(f'{key}: generated chara_anime does not decode back through the game schema')
        files.append((LOGICAL_ANIME_DIR + stem + '.bin', body))
        anime_added.append(stem)
    anime_stems = sorted(set(stock_anime) | set(anime_added))
    anime_cat = catalogue(anime_stems)
    if Walk(anime_cat).root()['f0'] != anime_stems:
        raise SystemExit('merged anime catalogue does not read back')
    files.append((LOGICAL_ANIME_CATALOGUE, anime_cat))
    rows = []
    for logical, body in files:
        relative = f'mods/{MOD}/romfs/{logical}'
        target = OVERLAY / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
        rows.append({'logical_path': logical, 'relative_file': relative, 'size': len(body),
                     'sha256': hashlib.sha256(body).hexdigest()})
    manifest = {'kind': 'w16_overworld_behavior_overlay', 'mod': MOD, 'files': rows,
                'generated_records': generated, 'catalogue_stems': len(stems),
                'generated_anime_records': len(anime_added), 'anime_catalogue_stems': len(anime_stems),
                'stock_anime_catalogue_stems': len(stock_anime),
                'catalogue_added_stems': len(added), 'stock_catalogue_stems': len(stock_stems),
                'stock_records_kept': kept_stock}
    if SOURCE.game:
        manifest['sv_identity'] = SOURCE.identity()
    (OVERLAY / 'overlay-manifest.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    return manifest


PROBE = PRIVATE / 'probe'
PROBE_MOD = 'w16-behavior-probe'
PROBE_TARGET = '661-0'   # Fletchling: stock Gentle1, common in Lumiose wild zones
PROBE_DONOR = '921-0'    # Lokix: SV-only, assigned Warlike by the learned model


def stage_probe(schema, za, table):
    """Test-only overlay: replace one stock record with a writer-produced SV assignment.

    Proves in a stock Lumiose wild zone (where live spawns already work) that the native loader
    accepts our bytes and that the tags change behavior: Fletchling should charge the player.
    """
    if PROBE.exists():
        shutil.rmtree(PROBE)
    donor = table[PROBE_DONOR]
    if za[PROBE_TARGET]['temperament'] == donor['temperament']:
        raise SystemExit('probe donor must change the temperament')
    body = wild_single_db(donor['record'])
    if schema.decode(body)['root'][0] != donor['record']:
        raise SystemExit('probe record does not decode back')
    dev, form = (int(x) for x in PROBE_TARGET.split('-'))
    logical = f'{LOGICAL_DIR}{dev:04d}_{form:02d}_00.bin'
    relative = f'mods/{PROBE_MOD}/romfs/{logical}'
    (PROBE / relative).parent.mkdir(parents=True, exist_ok=True)
    (PROBE / relative).write_bytes(body)
    manifest = {'kind': 'w16_behavior_probe_overlay', 'mod': PROBE_MOD, 'target': PROBE_TARGET,
                'target_stock_tags': za[PROBE_TARGET]['record']['aiTags'], 'donor': PROBE_DONOR,
                'donor_tags': donor['record']['aiTags'],
                'files': [{'logical_path': logical, 'relative_file': relative, 'size': len(body),
                           'sha256': hashlib.sha256(body).hexdigest()}]}
    (PROBE / 'overlay-manifest.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    return manifest


def self_test():
    schema, za = za_records()
    for key, z in za.items():
        raw = (ZA_DIR / f"{z['dev']:04d}_{z['form']:02d}_00.bin").read_bytes()
        if schema.decode(wild_single_db(z['record'])) != schema.decode(raw):
            raise SystemExit(f'writer round trip failed for {key}')
    stems = Walk(ZA_CATALOGUE.read_bytes()).root()['f0']
    assert Walk(catalogue(stems)).root()['f0'] == stems, 'catalogue does not read back'
    assert len(catalogue(stems)) == len(ZA_CATALOGUE.read_bytes()), 'catalogue size differs'
    print(json.dumps({'self_test': 'ok', 'za_records_round_tripped': len(za), 'catalogue_stems': len(stems)}))


def main(argv):
    if '--self-test' in argv:
        self_test()
        return
    schema, za, table, stats = build()
    TABLE.parent.mkdir(parents=True, exist_ok=True)
    receipt = {'stats': stats, 'table': table}
    if SOURCE.game:
        receipt['sv_identity'] = SOURCE.identity()
    TABLE.write_text(json.dumps(receipt, indent=1, ensure_ascii=False), encoding='utf-8')
    manifest = stage(schema, za, table)
    stats['probe'] = {k: v for k, v in stage_probe(schema, za, table).items() if k != 'files'}
    stats['overlay'] = {k: v for k, v in manifest.items() if k != 'files'}
    stats['table'] = str(TABLE)
    print(json.dumps(stats, indent=1))


if __name__ == '__main__':
    main(sys.argv)

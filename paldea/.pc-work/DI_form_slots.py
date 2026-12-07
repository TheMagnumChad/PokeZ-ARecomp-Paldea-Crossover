"""Planned W12 -03b identities and W16 v6 coverage for encounter consumers."""

from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil

from W16_flatwalk import Walk


PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
V6 = PRIVATE / 'w16/overlay-v6'
V6_SHA = '960941c09f168c04ee27c23aa01967e5f682713ce82c35228239427942446158'
TABLE_SHA = '9f3c8e45b12c693f0ece560910f4ce4b1bac152daea6f4a335ebc2fe055bc580'
WILD_CATALOG = 'param_chr/catalog/bin/sources/flatbuffers/character/pokemon/wild_single.data.bin'


def key_of(slot):
    return f'{slot[0]}-{slot[1]}'


def verified(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f'Changed form admission input: {path}')
    return raw


class FormSlots:
    def __init__(self, identity):
        from W12_build_03b import CS_PLAN, NAME, W22_FORMS, make_plan

        self.manifest = json.loads(verified(V6 / 'overlay-manifest.json', V6_SHA))
        forms = self.manifest['forms']
        census = json.loads(verified(CS_PLAN, forms['inputs']['cs']))
        verified(W22_FORMS, forms['inputs']['w22'])
        plan = make_plan(dry=True)
        if plan['sv_identity'] != identity or census['sv_identity'] != identity:
            raise ValueError('W12 -03b plan and W16 v6 must match the selected SV source')
        self.slots = {}
        self.models = {}
        self.pending_models = set()
        for key, row in census['forms'].items():
            target = tuple(row['target'])
            self.slots[key] = target
            self.models[target] = {
                model['gender']: f'{stem[:6]}/{stem}/{stem}.trmdl'
                for model in row['models'] for stem in (model['stem'],)
            }
            self.pending_models.update(model['stem'] for model in row['models']
                                       if not model['baseline_model'] and not model['stock_za_model'])
        for row in plan['add']:
            target = tuple(row['target'])
            self.slots[key_of(row['sv'])] = target
            self.models[target] = {0: row['model']}
        table = json.loads(verified(V6 / 'W16-behavior-table.json', TABLE_SHA))['table']
        for source, target in self.slots.items():
            if forms['slots'].get(source) != key_of(target) or key_of(target) not in table:
                raise ValueError(f'W16 v6 disagrees with W12 -03b for {source}')
        row, = (r for r in self.manifest['files'] if r['logical_path'] == WILD_CATALOG)
        self.wild_stems = set(Walk(verified(V6 / row['relative_file'], row['sha256'])).root()['f0'])
        self.receipt = {'mod': NAME, 'sv_identity': identity, 'cs_sha256': forms['inputs']['cs'],
                        'plan_sha256': sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest(),
                        'w16_sha256': V6_SHA}

    def apply(self, baseline, *, wild=False):
        def admit(dev, form):
            target = self.slots.get(key_of((dev, form)))
            if target is None:
                slot, za_form, refusal = baseline(dev, form)
            else:
                slot, za_form = target
                refusal = None
            if wild and not refusal and f'{slot:04d}_{za_form:02d}_00' not in self.wild_stems:
                refusal = 'w16_v6_wild_stem_unadmitted'
            return slot, za_form, refusal
        return admit

    def sealed(self):
        from W12_build_03b import CATALOG, DEST, PERSONAL, RECEIPT, catalog_rows, personal_rows

        receipt = json.loads(RECEIPT.read_bytes())
        if (receipt['mod'], receipt['sv_identity']) != (self.receipt['mod'], self.receipt['sv_identity']):
            raise ValueError('W12 -03b seal belongs to a different SV source')
        manifest = json.loads(verified(DEST / 'overlay-manifest.json', receipt['manifest_sha256']))
        files = {row['relative_file']: row for row in manifest['files']}
        cat_rel, personal_rel = ('romfs/' + rel for rel in (CATALOG['za'], PERSONAL))
        cat = catalog_rows(verified(DEST / cat_rel, files[cat_rel]['sha256']))
        personal = personal_rows(verified(DEST / personal_rel, files[personal_rel]['sha256']))
        for target, expected in self.models.items():
            actual = {row['gender']: row['model'] for row in cat.get(target, ())}
            if actual != expected or not personal.get(target, {}).get('present'):
                raise ValueError(f'Final W12 -03b differs from the planned form at {target}')
        return DEST, files, personal_rel


@lru_cache(maxsize=1)
def load(identity_json):
    return FormSlots(json.loads(identity_json))


def planned(identity):
    return load(json.dumps(identity, sort_keys=True))


def mount(data, receipt):
    """Lead only. Validate the final slot map, then mount both sealed overlays in fresh QA data."""
    forms = planned(receipt['sv_identity'])
    if receipt != forms.receipt:
        raise ValueError('Encounter stage was built from a different form plan')
    root, files, personal = forms.sealed()
    mods = Path(data) / 'mods'
    target = mods / 'w12-sv-pokemon'
    behavior = mods / forms.manifest['mod']
    if target.exists() or behavior.exists():
        raise ValueError('W12 or W16 is already mounted')
    for rel, row in files.items():
        source = root / rel
        if source.stat().st_size != row['size']:
            raise ValueError(f'W12 -03b file changed size: {rel}')
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if rel == personal:
            shutil.copyfile(source, dest)
        else:
            os.link(source, dest)
    for row in forms.manifest['files']:
        rel = row['relative_file']
        raw = verified(V6 / rel, row['sha256'])
        dest = Path(data) / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as stream:
            stream.write(raw)
    return {'w12_files': len(files), 'w16_files': len(forms.manifest['files'])}

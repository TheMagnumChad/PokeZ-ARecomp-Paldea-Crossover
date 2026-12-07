"""MA: house-01 = JY's p1_ekhm root-scene additions re-applied over KA's bedroom root scenes (JY/KA conflict).

JY ek6-tf21 writes a reduced p1_ekhm root scene (shell, terrain, NPC container) plus ONE addition: a SubScene object
linking its Nemona container (../p1_ekhm/sub_scene/p1_ekhm_ek_npc_/p1_ekhm_ek_npc.trscn) and the matching dep entry.
KA's wb/wc root scenes (kn-03 carries wc's bytes) hold the full bedroom: the same shell and terrain plus the eventwall,
curtain and 24-hour transition objects. Neither layer's root contains the other's additions, and a mount keeps only
one copy per path. So the composed root = KA's root with JY's SubScene object appended and its dep entry added.

  python -B MA_house.py stage    write private/ma/house-01/{wb,wc}/romfs/.../p1_ekhm_/p1_ekhm.trscn + p1_ekhm_0.trscn
  python -B MA_house.py check    rebuild and compare, and re-prove that each layer's own objects survive

Static only. Private D: only (the scenes carry SV assets). Controlled fixture, not live gameplay.
"""
import json
import os
import sys
from hashlib import sha256
from pathlib import Path

os.environ.setdefault('BX_SV_FIXTURE', '1')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import W4_scene_write as sc  # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = PRIVATE / 'ma/house-01'
ROOT = 'world/ik_scene/field/area/p1_ekhm_/'
NAMES = ('p1_ekhm.trscn', 'p1_ekhm_0.trscn')
JY_ROOT = PRIVATE / 'jy/ek6-tf21/overlay/mods/ek5/romfs'
KA_ROOT = {'wb': PRIVATE / 'ka-01/wb/romfs', 'wc': PRIVATE / 'ka-01/wc/romfs'}
KN_ROOT = PRIVATE / 'kn-03/p1_ekhm/romfs'
LINK = '../p1_ekhm/sub_scene/p1_ekhm_ek_npc_/p1_ekhm_ek_npc.trscn'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def jy_addition():
    """The SubScene object and dep JY adds over the shell/terrain both layers share."""
    scene = sc.parse((JY_ROOT / ROOT / NAMES[0]).read_bytes())
    require((JY_ROOT / ROOT / NAMES[0]).read_bytes() == (JY_ROOT / ROOT / NAMES[1]).read_bytes(),
            'JY root scenes differ from each other')
    links = [o for o in scene['objects'] if o['type'] == 'SubScene']
    require(len(links) == 1 and scene['deps'] == [LINK], 'JY root additions changed')
    require(sc.write(scene) == (JY_ROOT / ROOT / NAMES[0]).read_bytes(), 'scene writer does not round-trip JY root')
    return links[0], scene


def compose(variant):
    link, jy = jy_addition()
    raws = {n: (KA_ROOT[variant] / ROOT / n).read_bytes() for n in NAMES}
    require(raws[NAMES[0]] == raws[NAMES[1]], f'KA {variant} root scenes differ from each other')
    if variant == 'wc':
        require(raws[NAMES[0]] == (KN_ROOT / ROOT / NAMES[0]).read_bytes(), 'kn-03 no longer carries KA wc root bytes')
    ka = sc.parse(raws[NAMES[0]])
    require(sc.write(ka) == raws[NAMES[0]], f'scene writer does not round-trip KA {variant} root')
    require(not [o for o in ka['objects'] if o['type'] == 'SubScene'] and not ka['deps'], 'KA root already has links')
    mine = dict(ka, objects=[*ka['objects'], link], deps=[*ka['deps'], LINK])
    body = sc.write(mine)
    back = sc.parse(body)
    require(back == mine, 'composed root did not read back')
    # nothing of either layer is lost: KA's objects keep order, JY's shell/terrain objects are all in KA's root
    require(back['objects'][:-1] == ka['objects'] and back['objects'][-1] == link, 'object order changed')
    names = lambda s: {bytes(o['payload']) for o in s['objects'] if o['type'] != 'SubScene'}
    require(names(jy) <= names(ka), 'JY shell/terrain objects are not all in the KA root')
    return {ROOT + n: body for n in NAMES}, dict(objects=len(back['objects']), deps=back['deps'],
                                                  ka_sha256=digest(raws[NAMES[0]]), jy_sha256=digest(
                                                      (JY_ROOT / ROOT / NAMES[0]).read_bytes()))


def build():
    files, facts = {}, {}
    for variant in KA_ROOT:
        body, facts[variant] = compose(variant)
        files.update({f'{variant}/romfs/{k}': v for k, v in body.items()})
    manifest = dict(kind='ma-house', revision='house-01', native_verified=False, private=True, packaged=False,
                    variants=facts, replaces={'jy-story:ek6-tf21': [ROOT + n for n in NAMES],
                                              'ka-house': [ROOT + n for n in NAMES],
                                              'kn-rooms': [ROOT + n for n in NAMES]},
                    files={k: dict(bytes=len(v), sha256=digest(v)) for k, v in sorted(files.items())})
    files['manifest.json'] = (json.dumps(manifest, indent=1, sort_keys=True) + '\n').encode()
    return files, manifest


def stage():
    require(not OUT.exists(), f'{OUT} exists; layers are never overwritten')
    files, manifest = build()
    for rel, raw in files.items():
        dest = OUT / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)
    print(json.dumps(manifest['variants']))


def check():
    files, manifest = build()
    present = {p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file()}
    require(present == set(files), 'staged file list differs from the rebuild')
    for rel, raw in files.items():
        require((OUT / rel).read_bytes() == raw, f'staged bytes differ from the rebuild: {rel}')
    print(json.dumps(manifest['variants']))


if __name__ == '__main__':
    require(sys.argv[1:] in (['stage'], ['check']), __doc__)
    {'stage': stage, 'check': check}[sys.argv[1]]()

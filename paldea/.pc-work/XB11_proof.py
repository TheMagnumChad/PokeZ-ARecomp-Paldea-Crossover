"""Preflight three private round trips using slices of the consolidated early layer."""
import os
from pathlib import Path
import sys

import XB3_proof as old
import XB9_shop_proof as city
from XB10_early import P,T,STAGE,ce

KEY='xb11_early'
ROUTES={'a_t01_i01':('p1_wrlv','p1_ekhm'),
        'a_t01_i02':('p1_wrlv','p1_um06'),
        'a_sch_entrance01':('p1_msc1','p1_acad')}
REG=P/'xb10-early-registry-01'


def overlay_members(which):
    candidate=old.xb.group(city.LAYERS)
    group=candidate/'romfs'
    pin=ce.read_json(old.SHARED/'current.json')
    base_roots=[group, *(Path(root)/'romfs' for root in pin['mods'].values())]

    def effective(logical):
        return next((root/logical for root in base_roots if (root/logical).is_file()), group/logical)
    report=ce.read_json(STAGE/'manifest.json')
    reg=ce.read_json(REG/'manifest.json')
    if reg['base_group']!=candidate.name:
        raise ValueError('Early registry companion was built against a different candidate group')
    files={}
    area,room=ROUTES[which]
    if which=='a_t01_i01':
        _, house=old.materials('player')
        files.update({rel:body for rel,body in house.items() if isinstance(body,Path)
                      and rel not in {*ce.aliases(ce.leaf_path(room)), *ce.aliases(ce.leaf_path(area)), *ce.aliases(ce.root_path(area))}})
    files[reg['file']]=ce.verified(REG/'romfs'/reg['file'],reg)
    for side in (area,room):
        contact,=[r for r in report['doors'][side] if r['route']==which]
        for logical in ce.aliases(ce.leaf_path(side)):
            patch=ce.scene.parse((STAGE/'romfs'/logical).read_bytes())['objects']
            obj,=[o for o in patch if ce.objects.name(o)==contact['key']]
            source=effective(logical)
            base=ce.scene.parse(source.read_bytes())['objects'] if source.is_file() else []
            files[logical]=ce.leaf([o for o in base if ce.objects.name(o)!=contact['key']]+[obj])
        roots=ce.aliases(ce.root_path(side))
        found=False
        for path in roots:
            source=files.get(path) or effective(path)
            if not source.is_file():
                continue
            found=True
            body=source.read_bytes()
            deps=ce.scene.parse(body)['deps']
            if not any(dep.endswith('/ce_doors.trscn') for dep in deps):
                files[path]=ce.add_leaf(body,side)
        if not found:
            raise ValueError(f'No root to compose for {side}')
    outside,=[r for r in report['doors'][area] if r['route']==which]
    x,y,z=outside['arrival_xyz']
    files.update(old.route(area,[x,y+.25,z]))
    mem=ce.read_json(old.MEM/'vq-wh-pc.json')
    for logical,stamp in mem['variants']['pc6gc'].items():
        files[logical]=ce.verified(old.MEM/'pc6gc/romfs'/logical,{'size':stamp['bytes'],'sha256':stamp['sha256']})
    return files


def overlay(value,romfs):
    for logical,body in overlay_members(value).items():
        target=Path(romfs)/logical
        target.parent.mkdir(parents=True,exist_ok=True)
        if isinstance(body,Path):
            os.link(body,target)
        else:
            with target.open('xb') as stream:
                stream.write(body)


def run(path,check):
    plan=ce.read_json(path)
    if plan.get('candidate_layers')!=city.LAYERS or plan.get('shared_build') is not True:
        raise ValueError('Expected proven build, then early candidates, then proof overlay')
    files=overlay_members(plan[KEY])
    if check:
        print(f'{plan[KEY]}: {len(files)} overlay files checked')
        return 0
    if (old.xb.QA/plan['label']).exists() or os.environ.get('VP_TEST_HOST')!='za-mh-75':
        raise ValueError('Expected fresh QA path on mh-75')
    import run_unified_za_qa as qa
    sys.modules['XB11_proof']=sys.modules[__name__]
    qa.LAYERS[KEY]='XB11_proof'
    result=qa.main(path)
    if result:return result
    log=(old.xb.QA/plan['label']/'romfs-reads.log').read_text(errors='replace')
    if not all(any(root in log for root in ce.aliases(ce.root_path(area))) for area in ROUTES[plan[KEY]]):
        raise ValueError('Native exterior or interior scene read missing')
    return 0


if __name__=='__main__':
    raise SystemExit(run(Path(sys.argv[-1]),'--check' in sys.argv))



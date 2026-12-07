"""Collect the static evidence for the FA coverage report without opening a native runner."""
import json
import os
import subprocess
import sys
from pathlib import Path

import FA_w16_pairs as audit
import FA_w16_run as fa

P = audit.P
TEMP = Path('D:/Games/Paldea/temp')


def prerequisites(base, plan, job, control):
    import W4_area_mount as areas
    fa.configure_launch_anchor(base)
    label = plan['label']
    qa = P/'unified-za-qa'
    if (qa/label).exists() or (P/'runs'/job['label']).exists():
        raise ValueError('QA label already used')
    seed = plan.get('qa_save_seed')
    source = qa/seed if seed else qa/'_supplied-saves'/plan.get('supplied_save_seed','')
    if seed or plan.get('supplied_save_seed'):
        (source/'save/save_0/main').stat()
    if base.startswith(('CV_', 'W6F_cv', 'CL_')):
        import CL_raids as cl
        if base.startswith('CL_'):
            cl.preflight()
            cl.require_native_prerequisites()
        else:
            import CV_raids as cv
            v = plan.get('cv_ingredient') or plan['w24_sv_ingredient']['base']
            cv.replay_check(v['stage'], v['manifest_sha256'])
            if base.startswith('W6F_'):
                import W24_sv_layer as layer
                layer.dry_check(plan['w24_sv_ingredient'])
            cl.require_native_prerequisites(('w6c-npc-proof-03', 'w9-absol-t1cfg-09'))
            raise ValueError('Source spec also holds for visually confirmed trainer battle')
    elif base.startswith('W24_'):
        script = fa.source_job(base)['command'][2]
        r = subprocess.run([sys.executable,'-B',script,str(control),'--dry-check'],capture_output=True,text=True)
        if r.returncode:
            raise ValueError(r.stderr.strip().splitlines()[-1])
    elif base.startswith('EU_'):
        import EU_boss_progression as eu
        eu.members(eu.ARENA)
    elif base.startswith('CU_'):
        import CU_starmobile as cu
        cu.input_manifest()
        cu.move_manifest()
        (cu.PORT/'overlay-manifest.json').stat()
    elif base.startswith('ds-'):
        import DS_dlc_run as ds
        ds.read_stage(ds.NAMES['probe'])
        Path(job['required_manifest_path']).stat()
    elif base.startswith('ED_'):
        import ED_wild_battle as ed
        ed.preflight(plan[ed.LAYER])
        ed.prior_w5r_proof()
        from unittest.mock import patch
        with patch.object(sys,'argv',[ed.__file__,'--check',str(control)]):
            ed.main()
    elif base.startswith(('W5D_', 'DI_w5d')):
        import W5D_native as d
        value = plan[d.LAYER]
        state = d.preflight(value)
        (areas.STAGING/d.D.REGIONS[value['region']]['area']/'overlay/overlay-manifest.json').stat()
        if 'w12_03b' in state['plan']:
            import DI_form_slots as di
            di.planned(state['plan']['sv_identity']).sealed()
    elif base.startswith(('AO_', 'AC_', 'DI_ac')):
        import AC_w5_native as ac
        import AO_w5_native as ao
        (areas.STAGING/ac.AREA/'overlay/overlay-manifest.json').stat()
        if base.startswith('AO_'):
            ao.preflight()
        elif base.startswith('AC_'):
            ac.fixture(ac.SMOKE, ac.preflight()[0])
        else:
            import W12_build_03b as w
            (w.DEST/'overlay-manifest.json').stat()
    else:
        import W5R_native as r
        reg = 'reg-04' if base.startswith('W5R') else 'reg-03' if base.startswith('DM_m8') else 'reg-02'
        r.preflight(reg)
        (areas.STAGING/r.AREA/'overlay/overlay-manifest.json').stat()
        if base.startswith('W5R'):
            import W5R_lottery_build as lottery
            lottery.check('03')
        elif base.startswith(('W5SV_mh','DM_m8')):
            import W5SV_mh07_run as mh
            from importlib import reload
            mh = reload(mh)
            if base.startswith('DM_m8'):
                mh.select_mh08()
            run = mh.runner_module()
            old = fa.read(Path(fa.source_job(base)['command'][-1]))['label']
            _, source, mode, table = mh.PLANS[old]
            mh.PLANS[label] = (control.name, source, mode, table)
            with mh.v4_bound() as v4:
                mh.check_plan(control,v4,run)
            run.runner({})
            if not run.host_pin():
                raise ValueError(f'{mh.HOST_JOB} host receipt absent')
            if base.startswith('DM_m8'):
                prior = 'dm8-obs' if base.endswith('stock') else 'dm8-stock'
                proof = fa.read(P/'runs'/('paldea-unified-za-'+prior)/'profile.json')
                if proof.get('status') != 'passed':
                    raise ValueError('Awaiting '+prior)
        else:
            import W5SV_v4_build as v4
            v4.point()
            v4.check_stage()
            v4.V1.host()
            v4.V1.runner_source()


def main():
    import W6C_build as trainers
    results = {}
    all_keys = audit.party_pairs(trainers.AD_TRDATA)
    stock, ez = audit.catalogs()
    for base,label in fa.BASES.items():
        control = fa.HERE/('FA_'+label+'.json')
        spec = control.with_name(control.stem+'-spec.json')
        job,plan = fa.read(spec),fa.read(control)
        source=fa.source_job(base)
        old=fa.read(next(Path(a) for a in source['command'][3:] if a.endswith('.json')))
        assert plan==dict(old,label=label)
        assert all(job.get(k)==source.get(k) for k in ('timeout_seconds','env','required_manifest_path','purpose'))
        keys = audit.pairs(base,plan)
        if not keys:
            raise ValueError('No identities for '+label)
        all_keys.update(keys)
        stems = {f'{d:04}_{f:02}_00' for d,f in keys}
        lint = subprocess.run([sys.executable,'-B',str(fa.HERE/'BF_spec_lint.py'),str(spec)],capture_output=True,text=True)
        result=dict(base=base, stock=len(stems & stock),ez=len(stems-stock),missing=sorted(stems-stock-ez),
                    pairs=sorted(stems),lint=lint.stdout.strip(),ready=False,reason='')
        results[label]=result
        if lint.returncode:
            result['reason']=lint.stdout.strip().splitlines()[0]
            continue
        env=os.environ.copy()
        try:
            os.environ.update(job.get('env',{}))
            prerequisites(base,plan,job,control)
            result['ready']=True
        except Exception as exc:
            result['reason']=str(exc)
        finally:
            os.environ.clear()
            os.environ.update(env)
    fa.ez.di.verified(fa.ez.REV/'overlay-manifest.json',fa.EZ_SHA)
    fa.ez.check(fa.ez.REV,all_keys)
    (TEMP/'fa-static.json').write_text(json.dumps(results,indent=2),encoding='utf8')
    (TEMP/'fa-ready.txt').write_text(''.join((fa.HERE/('FA_'+label+'-spec.json')).as_posix()+'\n'
        for label,row in results.items() if row['ready']),encoding='utf8')
    print(len(results),'specs;',sum(r['ready'] for r in results.values()),'ready;',len(all_keys),'distinct pairs')
    

if __name__ == '__main__':
    main()

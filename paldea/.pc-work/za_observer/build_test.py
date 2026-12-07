"""Compile/test the private observer against an authored Windows PE fixture only."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.dont_write_bytecode=True
P=Path(r"D:\Games\Paldea\pc-agent-20261114")
OUT=P/'private/za-judge-profiler-observer-05'
SOURCE=Path(r"C:\Users\sjbel\OneDrive\Documents\ChatGPT\Pokemon Legends Paldea\.pc-work\za_observer")
HEADERS=Path(r"D:\Games\PokeZA\Lumiose Online Release\runtime")
COMPILER=P/'private/toolchain-unlinked-ucrt64-smoke-01/bin/clang.exe'
assert not OUT.exists() and COMPILER.is_file()
OUT.mkdir()
for name in ('observer.c','fixture_game.c','fixture_host.c','observer_abi.h'):
    shutil.copyfile(SOURCE/name,OUT/name)
env=os.environ.copy()
env['PATH']=str(COMPILER.parent)+os.pathsep+env.get('PATH','')
env['LP_ZA_JUDGE_REPORT']=str(OUT/'fixture-observer.jsonl')
args=[str(COMPILER),'-std=gnu17','-O1','-Wall','-Wextra','-Werror','-I',str(HEADERS)]
steps=[]
def run(name,command,deadline=45):
    started=time.monotonic()
    with (OUT/(name+'.stdout')).open('w') as out,(OUT/(name+'.stderr')).open('w') as err:
        result=subprocess.run(command,cwd=OUT,env=env,stdout=out,stderr=err,timeout=deadline,creationflags=subprocess.CREATE_NO_WINDOW)
    steps.append({'name':name,'exit_code':result.returncode,'elapsed_seconds':round(time.monotonic()-started,3)})
    print(json.dumps(steps[-1]),flush=True)
    if result.returncode:
        print((OUT/(name+'.stderr')).read_text(errors='replace')[-3000:],flush=True)
    assert result.returncode==0,name
    return (OUT/(name+'.stdout')).read_text(errors='replace')

run('host',args+[str(OUT/'fixture_host.c'),'-Wl,--out-implib,'+str(OUT/'host.dll.a'),'-o',str(OUT/'lasrecomp.exe')])
run('fixture',args+['-shared',str(OUT/'fixture_game.c'),str(OUT/'host.dll.a'),'-o',str(OUT/'fixture_game.dll')])
config=OUT/'fixture-config.h'
config.write_text('#define LP_ORIGINAL_LIBRARY L'+json.dumps(str(OUT/'fixture_game.dll'))+'\n')
run('observer',args+['-shared','-include',str(config),str(OUT/'observer.c'),'-luser32','-o',str(OUT/'observer.dll')])
result=run('selftest',[str(OUT/'lasrecomp.exe'),str(OUT/'observer.dll'),'fixture_game.dll'])
parsed=json.loads(result)
assert parsed['passed'] and parsed['checks']==7
events=[json.loads(line) for line in (OUT/'fixture-observer.jsonl').read_text().splitlines()]
assert events[0]['event']=='observer_installed' and events[0]['game_functions_replaced']==0
assert events[0]['judge_and_accessor_present'] and sum(e['event']=='profiler_heartbeat' for e in events)==1
results=[e for e in events if e['event']=='judge_result']
assert len(results)==1 and results[0]['captured']==1 and results[0]['shakes']==3
assert results[0]['parameter_bytes_unchanged'] and results[0]['indicator_bits']==[0x3f800000]*12
assert any(e['event']=='judge_enter' and not e['receiver_readable'] for e in events)
report={'passed':True,'steps':steps,'native_fixture_checks':7,'result_field_controls':5,
        'game_code_loaded_or_executed':False,'original_binaries_or_profiles_modified':False,
        'game_functions_replaced':0,'native_game_observation_not_yet_proven':True,
        'native_FP_x87_MXCSR_XMM_preserved':True,'real_PE_import_redirection_on_owned_fixture_only':True,
        'source_sha256':{n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in ('observer.c','fixture_game.c','fixture_host.c')}}
(P/'reports/za-judge-profiler-observer-fixture-05.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='source_sha256'}),flush=True)

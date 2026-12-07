import json, sys, os
os.environ['BX_SV_FIXTURE']='1'
sys.argv=[sys.argv[0],'--stock','--tf22','--doubles','skip','--w12','03b']
sys.path.insert(0,'.')
import DK_league as dk
m=json.loads((dk.STAGES/'stock'/'manifest.json').read_bytes())
print(list(m)[:12])
for a in m['actors']:
    print(a['role'], {k:a[k] for k in a if k in('za_xyz','xyz','za_rot','tile','kind')})
a=m['actors'][0]; print(list(a)); print({k:(v if not isinstance(v,(dict,list)) or len(str(v))<200 else str(v)[:200]) for k,v in a.items()})

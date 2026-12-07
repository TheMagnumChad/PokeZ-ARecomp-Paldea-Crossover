import sys; sys.stdout.reconfigure(encoding="utf-8")
import sys
from struct import unpack_from
sys.path.insert(0,'.')
from W4_area_import import resolve
from add_delibitite_messages import labels, message
B='message/dat/English/common/'
c=[B+n+e for n in ('ymap_point_name','ymap_place_name','place_name') for e in ('.dat','.tbl')]
r=resolve(c,limit=128<<20)
for n in ('ymap_point_name','ymap_place_name','place_name'):
    dat=r[B+n+'.dat'][1]; tbl=r[B+n+'.tbl'][1]
    cnt=unpack_from('<H',dat,2)[0]
    for i,(k,_) in enumerate(labels(tbl)[:cnt]):
        if 'su1' in k.lower() or 'su2' in k.lower() or 'dlc' in k.lower() or 'fly' in k.lower():
            print(n,k,'=',message(dat,i)[0].split('\0',1)[0][:50])

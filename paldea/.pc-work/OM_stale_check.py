import os
B='D:/Games/Paldea/pc-agent-20261114/private/claude2/w4-staging/'
def walk(p):
    for r,d,f in os.walk(p):
        for x in f:
            try: s=os.lstat(os.path.join(r,x))
            except OSError: continue
            yield s
n=sz=multi=multisz=0; ino=set()
for s in walk(B+'p1_wrlv.stale-20261202'):
    n+=1; sz+=s.st_size; ino.add(s.st_ino)
    if s.st_nlink>1: multi+=1; multisz+=s.st_size
shared=0; sharedsz=0
for s in walk(B+'p1_wrlv'):
    if s.st_ino in ino: shared+=1; sharedsz+=s.st_size
print('stale files',n,'%.2fGB'%(sz/2**30),'nlink>1',multi,'%.2fGB'%(multisz/2**30),'shared inodes with p1_wrlv',shared,'%.2fGB'%(sharedsz/2**30))

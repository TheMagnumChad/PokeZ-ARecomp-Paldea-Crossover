"""Local call-site notes from bounded, already decoded functions. Linear notes are not control-flow proof."""
import json,sys
from pathlib import Path
path=Path(sys.argv[1]);assert path.is_relative_to(Path(r'D:\Games\Paldea\pc-agent-20261114\private'))
for f in json.loads(path.read_text())['functions']:
    print('\nROLE '+f['role'])
    registers={i:('self' if i==0 else 'arg'+str(i)) for i in range(f['parameters'])};methods={}
    def value(r):return registers.get(r,'R'+str(r))
    def constant(i):
        c=f['constants'][i];return repr(c['value']) if 'value' in c else 'K'+str(i)
    def put(r,s):registers[r]=s[:155];methods.pop(r,None)
    for ins in f['instructions']:
        pc,op,a,b,c,k,bx=(ins[x] for x in ('pc','op','A','B','C','k','Bx'))
        if op=='MOVE':put(a,value(b))
        elif op=='LOADK':put(a,constant(bx))
        elif op=='LOADI':put(a,str(bx-65535))
        elif op=='LOADNIL':
            for r in range(a,a+b+1):put(r,'nil')
        elif op in ('LOADTRUE','LOADFALSE'):put(a,'true' if op=='LOADTRUE' else 'false')
        elif op=='GETUPVAL':put(a,'upvalue'+str(b))
        elif op=='GETTABUP':put(a,constant(c))
        elif op=='GETFIELD':put(a,value(b)+'.'+constant(c))
        elif op=='GETTABLE':put(a,value(b)+'['+value(c)+']')
        elif op=='GETI':put(a,value(b)+'['+str(c)+']')
        elif op=='SELF':
            receiver=value(b);name=constant(c) if k else value(c);put(a,receiver+'.'+name);put(a+1,receiver);methods[a]=(receiver,name)
        elif op=='NEWTABLE':put(a,'table@'+str(pc))
        elif op=='CLOSURE':put(a,'closure@'+str(pc))
        elif op in ('CALL','TAILCALL'):
            args=[value(r) for r in range(a+1,a+b)] if b else ['...MULTRET']
            if a in methods:
                receiver,name=methods[a];call=receiver+':'+name+'('+','.join(args[1:])+')'
            else:call=value(a)+'('+','.join(args)+')'
            print(str(pc)+': '+call)
            for i in range(max(c-1,1)):put(a+i,'v'+str(pc)+(('.'+str(i)) if i else ''))
        elif op in ('SETI','SETFIELD','SETTABLE'):
            key=str(b) if op=='SETI' else constant(b) if op=='SETFIELD' else value(b)
            print(str(pc)+': SET '+value(a)+'['+key+'] = '+(constant(c) if k else value(c)))
        elif op=='JMP':print(str(pc)+': JUMP '+str(pc+1+ins['sJ']))
        elif op.startswith('OP_'):put(a,'op'+op[3:]+'@'+str(pc))

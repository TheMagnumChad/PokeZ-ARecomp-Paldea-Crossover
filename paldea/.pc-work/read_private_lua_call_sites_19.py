"""Human-readable local call-site notes from an already bounded private Lua body; never executes bytecode."""
import json
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
data=json.loads((P/'private/evolution-item-context-bodies-19.json').read_text())
f=next(f for f in data['functions'] if f['role']=='ExpItem_SetTargetParam')
registers={i:('self' if i==0 else 'arg'+str(i)) for i in range(f['parameters'])};methods={}
def value(register):return registers.get(register,'R'+str(register))
def constant(index):
    c=f['constants'][index]
    return repr(c['value']) if 'value' in c else 'K'+str(index)
def put(register,text):registers[register]=text[:140];methods.pop(register,None)
for ins in f['instructions']:
    pc,op,a,b,c,k,bx=(ins[x] for x in ('pc','op','A','B','C','k','Bx'))
    if op=='MOVE':
        put(a,value(b))
    elif op=='LOADK':put(a,constant(bx))
    elif op=='LOADI':put(a,str(bx-65535))
    elif op=='LOADNIL':
        for r in range(a,a+b+1):put(r,'nil')
    elif op in ('LOADTRUE','LOADFALSE'):put(a,'true' if op=='LOADTRUE' else 'false')
    elif op=='GETUPVAL':put(a,'upvalue'+str(b))
    elif op=='GETTABUP':put(a,constant(c))
    elif op=='GETFIELD':put(a,value(b)+'.'+constant(c))
    elif op=='GETI':put(a,value(b)+'['+str(c)+']')
    elif op=='SELF':
        receiver=value(b);name=constant(c) if k else value(c)
        put(a,receiver+'.'+name);put(a+1,receiver);methods[a]=(receiver,name)
    elif op=='NEWTABLE':put(a,'table@'+str(pc))
    elif op=='CLOSURE':put(a,'closure@'+str(pc))
    elif op in ('CALL','TAILCALL'):
        args=[value(r) for r in range(a+1,a+b)] if b else ['...MULTRET']
        if a in methods:
            receiver,name=methods[a];call=receiver+':'+name+'('+','.join(args[1:])+')'
        else:call=value(a)+'('+','.join(args)+')'
        print(str(pc)+': '+call)
        for index in range(max(c-1,1)):put(a+index,'v'+str(pc)+(('.'+str(index)) if index else ''))
    elif op in ('SETI','SETFIELD'):
        key=str(b) if op=='SETI' else constant(b)
        print(str(pc)+': SET '+value(a)+'['+key+'] = '+(constant(c) if k else value(c)))
    elif op=='JMP':print(str(pc)+': JUMP '+str(pc+1+ins['sJ']))
    elif op.startswith('OP_'):
        put(a,'op'+op[3:]+'@'+str(pc))

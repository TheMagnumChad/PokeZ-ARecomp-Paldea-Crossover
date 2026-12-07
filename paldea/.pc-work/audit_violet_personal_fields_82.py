"""Bounded private inspection of the native-decoded personal table; no inferred capture field is enabled."""
import argparse,hashlib,json,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
parser=argparse.ArgumentParser();parser.add_argument('--tag',default='82');args=parser.parse_args()
assert args.tag.replace('-','').isalnum()
proof=json.loads((P/'reports/violet-personal-native-read-81.json').read_text());assert proof['passed']
data=(P/'private/violet-personal-native-81/session/game/dump/lp_violet_personal.bin').read_bytes()
assert len(data)==proof['unpacked_bytes'] and hashlib.sha256(data).hexdigest()==proof['private_table_sha256']
def read(fmt,at):
    n=struct.calcsize('<'+fmt);assert 0<=at<=len(data)-n
    return struct.unpack_from('<'+fmt,data,at)[0]
class Table:
    def __init__(self,at):
        self.at=at;vt=at-read('i',at);n=read('H',vt);self.size=read('H',vt+2)
        assert n>=4 and not n%2 and n<=260 and 4<=self.size<=512 and at+self.size<=len(data)
        self.slots=[read('H',vt+4+i*2) for i in range((n-4)//2)]
        assert all(x==0 or 4<=x<self.size for x in self.slots)
    def scalar(self,slot,fmt):
        off=self.slots[slot] if slot<len(self.slots) else 0
        if not off:return 0
        assert off+struct.calcsize('<'+fmt)<=self.size
        return read(fmt,self.at+off)
    def vector(self,slot,width,limit):
        assert slot<len(self.slots) and self.slots[slot]
        at=self.at+self.slots[slot];v=at+read('I',at);n=read('I',v)
        assert n<=limit and v+4+n*width<=len(data)
        return v+4,n
rt=Table(read('I',0));vp,count=rt.vector(0,4,4096)
assert 900<=count<=4000
keys=set();duplicates=[];duplicate_count=0;selected=[];evolution_entries=0;slot_counts={}
for i in range(count):
    at=vp+4*i;row=Table(at+read('I',at))
    # Slot0 is a packed four-byte species/form value; slot1 is a separate field.
    packed_key=row.scalar(0,'I')
    key=(packed_key&65535,packed_key>>16)
    if key in keys:
        duplicate_count+=1
        if len(duplicates)<64:duplicates.append({'row_index':i,'key_candidate':key})
    keys.add(key)
    slot_counts[len(row.slots)]=slot_counts.get(len(row.slots),0)+1
    ev=[]
    if len(row.slots)>23 and row.slots[23]:
        ep,en=row.vector(23,16,256);evolution_entries+=en
        for k in range(en):
            ev.append(list(struct.unpack_from('<8H',data,ep+16*k)))
    if key[0] in (1,25,129,906,907,915,916,917,918,919):
        values=[]
        for slot,offset in enumerate(row.slots):
            item={'slot':slot,'present':bool(offset),'offset':offset}
            if offset:
                item['raw_u8']=row.scalar(slot,'B')
                if offset+2<=row.size:item['raw_u16']=row.scalar(slot,'H')
                if offset+4<=row.size:item['raw_u32']=row.scalar(slot,'I')
            values.append(item)
        selected.append({'native_table_key':key,'row_index':i,'object_bytes':row.size,'fields':values,'evolution_struct_words':ev})
starter_matches=any(x['native_table_key']==(906,0) and any(e[0]==16 and e[1]==4 and e[6]==907 and e[7]==0
    for e in x['evolution_struct_words']) for x in selected)
private={'rows':count,'native_keys_unique':not duplicate_count,'duplicate_rows':duplicates,'slot_counts':slot_counts,'selected':selected,
    'unknown_scalars_are_raw_not_assigned_semantics':True}
(P/'private'/('violet-personal-fields-'+args.tag+'.json')).write_text(json.dumps(private,indent=2)+'\n')
report={'passed':True,'native_rows':count,'unique_native_species_form_keys':len(keys),
    'selected_rows':len(selected),'evolution_entries':evolution_entries,'slot_counts':slot_counts,
    'duplicate_key_candidates':duplicate_count,
    'known_starter_level_and_target_match_native_evolution_fixture':starter_matches,
    'capture_rate_field_identified_or_live_data_mapping_enabled':False,
    'raw_values_private_D_only_never_packaged':True,'game_started':False}
(P/'reports'/('violet-personal-fields-'+args.tag+'.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)

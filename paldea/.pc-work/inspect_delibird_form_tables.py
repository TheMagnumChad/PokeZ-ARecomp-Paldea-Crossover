"""Describe only the local native rows needed for the authored Mega and its new item."""
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), r'D:\Games\Paldea\PokeZ-ARecomp-Paldea-Crossover\tools\za']
from content_mod import FB
from violet_scene_dependencies import _Budget, _Reader
from story_avatar_rest_probe import inline_spans
from story_avatar_binding_probe import direct_name, child_rows

ROOT = Path(r'D:\Games\Paldea\pc-agent-20261114\private\mega-delibird-integration-01')
index = json.loads((ROOT / 'source-index.json').read_text())


def describe(table, depth=0):
    result = dict(size=table.byte_size, fields={})
    for slot, (at, width) in inline_spans(table).items():
        raw = bytes(table.reader.data[at:at+width])
        item = dict(width=width, hex=raw.hex(), u8=list(raw),
                    u16=list(struct.unpack('<' + 'H' * (width//2), raw[:width//2*2])),
                    u32=list(struct.unpack('<' + 'I' * (width//4), raw[:width//4*4])))
        text = direct_name(table, slot)
        if text:
            item['text'] = text
        elif depth < 2:
            children = child_rows(table, slot)
            if children and len(children) <= 8:
                item['tables'] = [describe(c,depth+1) for c in children]
            else:
                try:
                    child = table.child(slot, required=True)
                    if child.at >= table.at + table.byte_size:
                        item['table'] = describe(child,depth+1)
                except ValueError:
                    pass
        result['fields'][slot] = item
    return result


def main():
    result = {}
    for member in index['members']:
        if member['private_file'].endswith('.bfbs'):
            continue
        if not any(k in member['owner'] for k in ('tokusei','donutflavor','shop_item_lineup')):
            continue
        raw = Path(member['private_file']).read_bytes()
        try:
            fb = FB(raw)
            rows = fb.rows()
            if not rows or len(rows)>5000:
                continue
            r = _Reader(memoryview(raw), _Budget())
            ids = [fb.u32(t + fb.fields(t)[0][0]) if 0 in fb.fields(t) else 0 for t in rows]
            chosen = []
            if member['path'] == 'avalon/data/personal_array.bin':
                chosen = [(key, t) for key,t in zip(ids,rows) if key&65535 in (225,460,362,6,282)]
                extras = dict(delibird_forms=[i>>16 for i in ids if i&65535==225],
                              row_count=len(rows), all_keys_unique=len(set(ids))==len(ids))
            elif member['path'] and '/item_data/' in member['path']:
                chosen = [(key,t) for key,t in zip(ids,rows) if key in (657,666,674,660,2618) or key==max(ids)]
                extras = dict(row_count=len(rows), maximum_id=max(ids), all_ids=ids)
            else:
                chosen = list(zip(ids,rows))[:3]
                extras = dict(row_count=len(rows))
            extras['rows'] = [dict(key=key, index=rows.index(t), layout=describe(r.table(t))) for key,t in chosen]
            result[member['path'] or member['key']] = extras
        except (ValueError,KeyError,struct.error):
            continue
    dest = ROOT / 'form-table-layouts.json'
    assert not dest.exists()
    dest.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(table_layouts=str(dest), tables=[dict(name=k,rows=v['row_count']) for k,v in result.items()])),flush=True)


if __name__ == '__main__':
    main()

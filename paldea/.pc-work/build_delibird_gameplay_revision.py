"""Stage the Delibitite sprite and actor-scale candidate for isolated gameplay QA."""
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_delibird_native_assets import DEST_FOLDER, NATIVE, ROOT, SOURCE_FOLDER, STEM, child_offsets
from delibird_user_test import GAME
from delibitite_icon import ICON, encode_icon
from register_delibird_mega import FB, P_MEGA, SOURCE, mega
from violet_scene_dependencies import fnv

OUT = ROOT/'gameplay-revision-03'
INSTALLED = ROOT/'MegaDelibird_PrivateMod/romfs'


def cfg_scale(stock, factor):
    fb = FB(stock)
    root = fb.u32(0)
    fields = fb.fields(root)
    result = bytearray(stock)
    for slot, original in ((1, .945), (2, 1.155)):
        offset, width = fields[slot]
        assert width == 4 and abs(struct.unpack_from('<f', stock, root+offset)[0]-original) < 1e-6
        struct.pack_into('<f', result, root+offset, original*factor)
    return bytes(result)


def unscale_bounds(source, mesh=False):
    fb = FB(source)
    root = fb.u32(0)
    result = bytearray(source)
    table_slots = (1, 9) if mesh else (5, 6)
    rows = child_offsets(fb, root, 1) if mesh else [root]
    seen = set()
    for row in rows:
        fields = fb.fields(row)
        bounds = fb.ind(row+fields[table_slots[0]][0])
        groups = [(row+fields[table_slots[1]][0], 4)]
        groups.extend((bounds+offset, 3) for offset, width in fb.fields(bounds).values() if width >= 12)
        assert len(groups) == 3
        for at, count in groups:
            if at in seen:
                continue
            seen.add(at)
            values = struct.unpack_from(f'<{count}f', source, at)
            struct.pack_into(f'<{count}f', result, at, *(v/1.25 for v in values))
    return bytes(result)


def main():
    index = json.loads((NATIVE/'reference-index.json').read_text())['za']['members']
    by_key = {int(row['key'], 16): Path(row['private_file']) for row in index}
    cfg = by_key[fnv(SOURCE_FOLDER+STEM+'.trpokecfg')].read_bytes()
    skeleton = by_key[fnv(SOURCE_FOLDER+STEM+'.trskl')].read_bytes()
    icon, preview = encode_icon(GAME/'romfs.bin')
    files = {ICON: icon, DEST_FOLDER+STEM+'.trpokecfg': cfg_scale(cfg, 1.25),
             DEST_FOLDER+STEM+'.trskl': skeleton}
    for path in (INSTALLED/DEST_FOLDER).glob('*.trmsh'):
        files[DEST_FOLDER+path.name] = unscale_bounds(path.read_bytes(), mesh=True)
    for path in (INSTALLED/DEST_FOLDER).glob('*.trmdl'):
        files[DEST_FOLDER+path.name] = unscale_bounds(path.read_bytes())

    mega_entry, = [e for e in json.loads((SOURCE/'index.json').read_text())['members'] if e['path'] == P_MEGA]
    files[P_MEGA] = mega(Path(mega_entry['private_file']).read_bytes(), presentation_species=334)

    OUT.mkdir()
    for relative, payload in files.items():
        path = OUT/'romfs'/relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    preview.save(OUT/'Delibitite.png')
    print(json.dumps(dict(output=str(OUT), files=list(files), native_bind_pose=True,
                          form_size_factor=1.25, presentation_candidate='stock flying Mega timelines')), flush=True)


if __name__ == '__main__':
    main()

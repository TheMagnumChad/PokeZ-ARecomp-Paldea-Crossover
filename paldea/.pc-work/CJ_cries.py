"""Prepare the W12 -02 cry overlay from the selected local game pair or the Violet QA fixture."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

from sv_source import PRIVATE, fixture_or_selected, game_paths


BASE = PRIVATE / 'chatgpt/CJ'
BANK_DIR = 'audio/wwise/bin/Switch/'
VOICE = BANK_DIR + 'PM_VOICE.bnk'
PM = BANK_DIR + 'PM.bnk'
PV = 0x617715CB
FORM_GROUP = 0xAFB11067
ADPCM = 0x00020001
VORBIS = 0x00040001
PLAY = 0x0403
SOUND, ACTION, EVENT, RANDOM, SWITCH, MIXER = 2, 3, 4, 5, 6, 7
NODE_TYPES = {SOUND, RANDOM, SWITCH}
# W18's authored cry ancestry. Form-only W18 entries share their species event.
CUSTOM_CRY = {881: 9, 882: 3, 883: 26}


def u32(data, at=0):
    return struct.unpack_from('<I', data, at)[0]


def words(*ids):
    return struct.pack(f'<{len(ids)}I', *ids)


def short_id(name):
    value = 2166136261
    for char in name.lower().encode('ascii'):
        value = ((value * 16777619) & 0xffffffff) ^ char
    return value


def event_id(species):
    return short_id(f'PLAY_PV_{species:04d}')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(body):
    return sha256(body).hexdigest()


def read_at(stream, offset, size):
    stream.seek(offset)
    body = stream.read(size)
    require(len(body) == size, 'Truncated RomFS member')
    return body


def bank(data):
    chunks = {}
    at = 0
    while at < len(data):
        tag, size = struct.unpack_from('<4sI', data, at)
        at += 8
        require(tag not in chunks and at + size <= len(data), 'Invalid Wwise chunk')
        chunks[tag] = data[at:at + size]
        at += size
    return chunks


def hirc(body, *, unique=True):
    result = {}
    at = 4
    for _ in range(u32(body)):
        kind, size, oid = struct.unpack_from('<BII', body, at)
        end = at + 5 + size
        require(size >= 4 and end <= len(body) and (not unique or oid not in result), 'Invalid HIRC object')
        result[oid] = (kind, body[at + 9:end])
        at = end
    require(at == len(body), 'HIRC count differs from section size')
    return result


def objects_bytes(objects):
    return words(len(objects)) + b''.join(
        struct.pack('<BII', kind, len(body) + 4, oid) + body
        for oid, (kind, body) in objects.items())


def ids_in(body, offset, count):
    return struct.unpack_from(f'<{count}I', body, offset)


def actions(objects, eid):
    kind, body = objects[eid]
    require(kind == EVENT and body and len(body) == 1 + 4 * body[0], 'Invalid cry event')
    for aid in ids_in(body, 1, body[0]):
        action_kind, action = objects[aid]
        require(action_kind == ACTION and struct.unpack_from('<H', action)[0] == PLAY,
                'Cry action is not Play')
        yield aid, u32(action, 2)


def switch_layout(body, objects):
    """The v140 and v145 switch tails share child, case and node-parameter tables."""
    matches = []
    for start in range(13, len(body) - 13):
        mode, group, default, continuous, count = struct.unpack_from('<BIIBI', body, start)
        pos = start + 14 + 4 * count
        if mode > 1 or continuous > 1 or not 1 <= count <= 64 or pos + 4 > len(body):
            continue
        offsets = list(range(start + 14, pos, 4))
        children = {u32(body, p) for p in offsets}
        if len(children) != count or any(objects.get(c, (0,))[0] not in NODE_TYPES for c in children):
            continue
        case_count = u32(body, pos)
        pos += 4
        if not 1 <= case_count <= 64:
            continue
        cases = {}
        for _ in range(case_count):
            if pos + 8 > len(body):
                break
            case, n = ids_in(body, pos, 2)
            pos += 8
            end = pos + 4 * n
            if n > count or end > len(body) or case in cases:
                break
            keys = list(range(pos, end, 4))
            cases[case] = [u32(body, p) for p in keys]
            if set(cases[case]) - children:
                break
            offsets.extend(keys)
            pos = end
        else:
            if pos + 4 <= len(body) and default in cases and len(body) == pos + 4 + 14 * u32(body, pos):
                parameters = list(range(pos + 4, len(body), 14))
                if all(u32(body, p) in children for p in parameters):
                    matches.append((start, group, default, children, offsets + parameters, cases))
    require(len(matches) == 1, 'Unrecognized or ambiguous cry switch')
    return matches[0]


def random_layout(body, objects):
    for count in range(1, 65):
        start = len(body) - (6 + 12 * count)
        if start < 56 or u32(body, start) != count:
            continue
        offsets = list(range(start + 4, start + 4 + 4 * count, 4))
        children = {u32(body, p) for p in offsets}
        n_at = start + 4 + 4 * count
        if struct.unpack_from('<H', body, n_at)[0] != count:
            continue
        order = list(range(n_at + 2, len(body), 8))
        if (len(children) == count and {u32(body, p) for p in order} == children
                and all(objects.get(c, (0,))[0] in NODE_TYPES for c in children)):
            return start, children, offsets + order
    raise ValueError('Unrecognized cry random container')


def relative_media(chunks, path=VOICE):
    data_at = 0
    for tag, body in chunks.items():
        if tag == b'DATA':
            break
        data_at += 8 + len(body)
    result = {}
    for mid, at, length in struct.iter_unpack('<III', chunks.get(b'DIDX', b'')):
        require(mid not in result and at + length <= len(chunks[b'DATA']), 'Invalid DIDX range')
        result[mid] = (path, data_at + 8 + at, length)
    return result


def package_media(stream, row):
    base, size = row['offset'], row['size']
    magic, hsize, version, lang, banks, streams = struct.unpack('<4s5I', read_at(stream, base, 24))
    require(magic == b'AKPK' and version == 1 and 20 + lang + banks + streams <= hsize <= size - 8,
            'Invalid AKPK header')
    head = read_at(stream, base + 8, hsize)
    start = 20 + lang + banks
    for pos, length in ((start, streams), (start + streams, hsize - start - streams)):
        if length == 0:
            continue
        require(length >= 4, 'Invalid AKPK table')
        count = u32(head, pos)
        stride, remainder = divmod(length - 4, count or 1)
        require(remainder == 0 and (not count and stride == 0 or stride in (20, 24)), 'Invalid AKPK entries')
        for i in range(count):
            mid, block, size_bytes, offset, language = struct.unpack_from(
                '<QIIII' if stride == 24 else '<IIIII', head, pos + 4 + i * stride)
            offset *= block or 1
            require(offset + size_bytes <= size, 'AKPK entry is outside the package')
            if language == 0:
                yield mid, (row['path'], offset, size_bytes)


def romfs_index(path):
    from probe_world_resources import index_romfs

    return {r['path']: r for r in index_romfs(path) if r['path'].startswith(BANK_DIR)}


def take(stream, index, ref):
    path, start, length = ref
    row = index[path]
    require(start >= 0 and length > 0 and start + length <= row['size'], 'Invalid media range')
    return read_at(stream, row['offset'] + start, length)


def species_map(workspace):
    def load(name):
        return json.loads((workspace / name).read_bytes())

    direct = load('port-report-01.json')
    remap = load('species-remap-01.json')['mapping']
    custom = load('species-custom-01.json')
    forms = load('species-remap-forms-w12-sv-pokemon-02.json')['forms']
    rows = {int(src): int(src) for src, row in direct.items() if row['ok']}
    require(len(rows) == 463 and len(remap) == 15 and all(r['ok'] for r in remap.values()),
            'W12 -02 species reports are incomplete')
    for src, row in remap.items():
        target = row['slot']
        require(target not in rows, 'W12 collision in remapped slot')
        rows[target] = int(src)
    for target, donor in CUSTOM_CRY.items():
        row = custom['species'][str(target)]
        require(target not in rows and custom['status'][row['key']], 'W18 cry ancestry is incomplete')
        rows[target] = donor
    require(len(forms) == 15 and all(row['ok'] for row in forms.values()), 'W12 -02 form reports are incomplete')
    form_rows = {r['slot_form']: r['sv'] for r in forms.values()}
    form_rows.update({target: row['behavior_from'] for target, row in custom['forms'].items()})
    return rows, form_rows


def stock_templates(objects, *, cues=False):
    if cues:
        # PM is a stock-loaded SFX bank. Use a short v145 switch under its own actor mixer.
        candidates = [(len(b), oid, b) for oid, (t, b) in objects.items()
                      if t == SWITCH and len(b) > 32 and objects.get(u32(b, 9), (0,))[0] == MIXER]
        for _, _, switch in sorted(candidates):
            try:
                switch_at = switch_layout(switch, objects)[0]
            except ValueError:
                continue
            if switch_at == 32:
                break
        else:
            raise ValueError('No neutral Z-A PM switch template')
        mixer_id = u32(switch, 9)
    else:
        # A neutral Z-A cry switch belonging to the mixer shared by most SV cry nodes.
        mixer_id = 398232960
        switch = next(body for kind, body in objects.values() if kind == SWITCH and len(body) >= 46
                      and u32(body, 9) == mixer_id and body[32] == 0 and u32(body, 33) == PV)
        require(switch_layout(switch, objects)[0] == 32, 'Unexpected Z-A cry switch template')
    mixer = objects[mixer_id][1]
    require(objects[mixer_id][0] == MIXER, 'Expected the stock cry mixer')
    ends = [i for i in range(13, len(mixer) - 3) if i + 4 + 4 * u32(mixer, i) == len(mixer)
            and u32(mixer, i) and all(k in objects for k in ids_in(mixer, i + 4, u32(mixer, i)))]
    require(len(ends) == 1, 'Unexpected Z-A cry mixer layout')
    sound = next(body for kind, body in objects.values() if kind == SOUND and len(body) == 46
                 and u32(body) == (VORBIS if cues else ADPCM) and body[4] == 0 and body[13] == 0)
    random = next(body for kind, body in objects.values() if kind == RANDOM and len(body) == 86)
    random_at, _, _ = random_layout(random, objects)
    require(random_at == 56, 'Unexpected Z-A random template')
    action = next(body for kind, body in objects.values() if kind == ACTION
                  and len(body) == 18 and struct.unpack_from('<H', body)[0] == PLAY)
    return mixer_id, ends[0], switch[:32], sound, random[:56], action


def project(za, sv, event_pairs, reserved, source_media, *, cues=False):
    mixer, mixer_at, switch_shell, sound_shell, random_shell, action_shell = stock_templates(za, cues=cues)
    objects, media, memo, roots = {}, {}, {}, set()
    available = iter(range(0xF0000000, 0xFFFFFFFF))

    def allocate():
        oid = next(n for n in available if n not in reserved)
        reserved.add(oid)
        return oid

    def clone(old, parent, active):
        require(old not in active, 'Cycle in SV cry graph')
        key = (old, parent)
        if key in memo:
            return memo[key]
        oid = memo[key] = allocate()
        kind, body = sv[old]
        if kind == SOUND:
            plugin, stream_type, original, _ = struct.unpack_from('<IBII', body)
            require(plugin in (ADPCM, VORBIS) and stream_type in (0, 2), 'Unsupported SV audio source')
            if original not in media:
                ref, length, media_hash = source_media(original, stream_type)
                media[original] = {'target': allocate(), 'source': ref, 'size': length, 'sha256': media_hash}
            m = media[original]
            new = bytearray(sound_shell)
            struct.pack_into('<IBII', new, 0, plugin, 0, m['target'], m['size'])
            struct.pack_into('<I', new, 23, parent)
        else:
            if kind == SWITCH:
                at, _, _, children, offsets, _ = switch_layout(body, sv)
                shell = switch_shell
            elif kind == RANDOM:
                at, children, offsets = random_layout(body, sv)
                shell = random_shell
            else:
                raise ValueError(f'Unsupported cry object {kind}')
            mapped = {k: clone(k, oid, active | {old}) for k in sorted(children)}
            tail = bytearray(body[at:])
            for offset in offsets:
                struct.pack_into('<I', tail, offset - at, mapped[u32(body, offset)])
            new = bytearray(shell) + tail
            struct.pack_into('<I', new, 9, parent)
        objects[oid] = (kind, bytes(new))
        return oid

    for eid, donor in sorted(event_pairs.items()):
        converted = []
        for _, root in actions(sv, donor):
            action = allocate()
            new_root = clone(root, mixer, set())
            roots.add(new_root)
            objects[action] = (ACTION, action_shell[:2] + words(new_root) + action_shell[6:])
            converted.append(action)
        require(converted, f'SV donor {donor} has no Play action')
        objects[eid] = (EVENT, bytes([len(converted)]) + words(*converted))

    mixer_body = za[mixer][1]
    count = u32(mixer_body, mixer_at)
    objects[mixer] = (MIXER, mixer_body[:mixer_at] + words(count + len(roots))
                      + mixer_body[mixer_at + 4:] + words(*sorted(roots)))
    return objects, media


CUE_TOKEN = re.compile(rb'(?<![a-zA-Z0-9_])(?:PLAY|STOP|START|SET)_[a-zA-Z0-9_]{3,95}(?=\0)')


def animation_cues(files, root, sv_pm, za_events):
    names = {}
    for row in files:
        rel = row['relative_file']
        if not rel.endswith('.traef'):
            continue
        body = (root / rel).read_bytes()
        require(len(body) == row['size'] and digest(body) == row['sha256'], 'A W12 animation effect file changed')
        for hit in CUE_TOKEN.finditer(body):
            name = hit[0].decode()
            eid = short_id(name)
            if eid not in za_events and sv_pm.get(eid, (0,))[0] == EVENT:
                names[eid] = name
    return names


def cue_events(names, objects):
    """Admit self-contained one-shots. Stateful ride loops need their native control path."""
    stop_targets = {u32(body, 2) for kind, body in objects.values()
                    if kind == ACTION and len(body) >= 6 and body[1] == 1}

    def check(oid, active):
        require(oid not in active, 'Cycle in audio cue')
        kind, body = objects.get(oid, (0, b''))
        if kind == SOUND:
            require(u32(body) in (ADPCM, VORBIS) and body[4] in (0, 2), 'Unsupported cue media')
            return
        if kind == SWITCH:
            _, _, _, children, _, _ = switch_layout(body, objects)
        elif kind == RANDOM:
            _, children, _ = random_layout(body, objects)
        else:
            raise ValueError(f'Unsupported cue node type {kind}')
        for child in children:
            check(child, active | {oid})

    accepted, pending = {}, {}
    for eid, name in sorted(names.items()):
        try:
            require(name.startswith(('PLAY_', 'START_')) and 'LOOP' not in name and not name.endswith('_LP'),
                    'Requires SV stop, loop or RTPC routing')
            roots = [root for _, root in actions(objects, eid)]
            require(roots and not set(roots) & stop_targets, 'Targets a node stopped by SV ride control')
            for root in roots:
                check(root, set())
        except (KeyError, ValueError) as error:
            pending[name] = str(error)
        else:
            accepted[eid] = name
    return accepted, pending


def inputs():
    import W17_w12_02 as w12

    source = fixture_or_selected()
    za_romfs = (Path(game_paths()[0].romfs) if source.game else
                PRIVATE / 'world-integration-inputs-01/za/romfs.bin')
    manifest, manifest_hash = w12.checked_manifest()
    path = w12.SOURCE / 'romfs' / VOICE
    body = path.read_bytes()
    row = next(r for r in manifest['files'] if r['relative_file'] == 'romfs/' + VOICE)
    require(len(body) == row['size'] and digest(body) == row['sha256'], 'W12 cry bank changed')
    stage_base = source.workspace(BASE).resolve()
    require(stage_base.is_relative_to(BASE.resolve()), 'CJ staging must stay under the configured private root')
    return source, za_romfs, body, manifest, manifest_hash, stage_base / 'cj-w12-cries-02'


def prepare():
    source, za_romfs, w12_body, w12_manifest, w12_hash, stage = inputs()
    workspace = source.workspace(PRIVATE / 'w12')
    rows, forms = species_map(workspace)
    sv_index, za_index = romfs_index(source.romfs), romfs_index(za_romfs)
    za_bank = bank(w12_body)
    za_objects = hirc(za_bank[b'HIRC'])
    reserved = set(za_objects)
    with za_romfs.open('rb') as dst, source.romfs.open('rb') as src:
        sv_bank = bank(take(src, sv_index, (VOICE, 0, sv_index[VOICE]['size'])))
        source_pm = bank(take(src, sv_index, (PM, 0, sv_index[PM]['size'])))
        pm_body = take(dst, za_index, (PM, 0, za_index[PM]['size']))
        stock_pm = bank(pm_body)
        require((u32(za_bank[b'BKHD']), u32(sv_bank[b'BKHD'])) == (145, 140), 'Unexpected cry bank versions')
        require((u32(stock_pm[b'BKHD']), u32(source_pm[b'BKHD'])) == (145, 140), 'Unexpected PM bank versions')
        for name, row in za_index.items():
            if name.endswith('.bnk'):
                chunks = bank(take(dst, za_index, (name, 0, row['size'])))
                reserved.update(hirc(chunks[b'HIRC'], unique=False) if b'HIRC' in chunks else ())
                reserved.update(mid for mid, _, _ in struct.iter_unpack('<III', chunks.get(b'DIDX', b'')))
            elif name.endswith('.pck'):
                reserved.update(mid for mid, _ in package_media(dst, row))
        voice_embedded = relative_media(sv_bank)
        pm_embedded = relative_media(source_pm, PM)
        streamed = defaultdict(set)
        for name, row in sv_index.items():
            if name.endswith('.pck'):
                for mid, ref in package_media(src, row):
                    streamed[mid].add(ref)

        def source_media(mid, stream_type, embedded=voice_embedded):
            refs = sorted(streamed[mid]) if stream_type == 2 else [embedded[mid]]
            require(refs, f'SV cry media {mid} has no source')
            bodies = [take(src, sv_index, ref) for ref in refs]
            payload = bodies[0]
            require(all(payload == b for b in bodies) and payload[:4] == b'RIFF' and payload[8:12] == b'WAVE',
                    f'SV cry media {mid} has conflicting or invalid sources')
            return refs[0], len(payload), digest(payload)

        sv_objects = hirc(sv_bank[b'HIRC'])
        pm_objects = hirc(source_pm[b'HIRC'])
        mod_root = workspace / 'mods/w12-sv-pokemon-02'
        names = animation_cues(w12_manifest['files'], mod_root, pm_objects, reserved)
        accepted, pending = cue_events(names, pm_objects)

        event_pairs = {event_id(target): event_id(donor) for target, donor in rows.items()}
        require(all(za_objects.get(eid, (0,))[0] == EVENT for eid in event_pairs), 'W12 target cry event missing')
        objects, media = project(za_objects, sv_objects, event_pairs, reserved, source_media)
        aliases = {}
        for target, donor in rows.items():
            if donor <= 1010:
                continue
            eid = event_id(donor)
            require(eid not in reserved, f'SV animation cry alias collision for {donor}')
            objects[eid] = objects[event_id(target)]
            reserved.add(eid)
            aliases[str(donor)] = eid
        reserved.update(accepted)
        effects, effect_media = project(hirc(stock_pm[b'HIRC']), pm_objects, {k: k for k in accepted}, reserved,
                                        lambda mid, mode: source_media(mid, mode, pm_embedded), cues=True)

    def event_row(target, donor):
        return {'target': target, 'donor': donor, 'event': f'PLAY_PV_{target:04d}',
                'short_id': event_id(target), 'sv_event': f'PLAY_PV_{donor:04d}'}

    mapping = {'species': [event_row(target, donor) for target, donor in sorted(rows.items())], 'animation_aliases': aliases,
               'forms': [{'target': target, 'donor': donor, 'short_id': event_id(int(target.split('-')[0]))}
                         for target, donor in sorted(forms.items())],
               'pm_cues': {name: eid for eid, name in accepted.items()}, 'pm_cues_pending': pending}

    def recipe(nodes, media_rows):
        return {'hirc': {oid: [kind, body.hex()] for oid, (kind, body) in nodes.items()}, 'media': media_rows}

    payloads = {'recipe.json': {VOICE: recipe(objects, media), PM: recipe(effects, effect_media)},
                'species-events.json': mapping}
    stage.mkdir(parents=True, exist_ok=False)
    manifest = {'version': 2, 'w12_manifest_sha256': w12_hash, 'w12_voice_sha256': digest(w12_body),
                'sv_edition': source.edition, 'sv_identity': source.identity(), 'za_version': 145, 'sv_version': 140,
                'za_pm_sha256': digest(pm_body), 'bank_paths': [VOICE, PM], 'files': {}}
    for name, payload in payloads.items():
        body = json.dumps(payload, separators=(',', ':')).encode()
        (stage / name).write_bytes(body)
        manifest['files'][name] = {'size': len(body), 'sha256': digest(body)}
    (stage / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return {'stage': stage.as_posix(), 'species': len(rows), 'form_rows': len(forms), 'aliases': len(aliases),
            'cry_ranges': len(media), 'pm_cues': len(accepted), 'pm_ranges': len(effect_media), 'pm_pending': len(pending)}


def assemble():
    source, za_romfs, w12_body, _, w12_hash, stage = inputs()
    manifest = json.loads((stage / 'manifest.json').read_bytes())
    require(manifest['version'] == 2 and manifest['w12_manifest_sha256'] == w12_hash
            and manifest['w12_voice_sha256'] == digest(w12_body) and manifest['sv_edition'] == source.edition
            and manifest['sv_identity'] == source.identity() and manifest['bank_paths'] == [VOICE, PM],
            'CJ stage belongs to a different W12 or SV source')

    def load(name):
        body = (stage / name).read_bytes()
        row = manifest['files'][name]
        require(len(body) == row['size'] and digest(body) == row['sha256'], f'CJ stage file changed: {name}')
        return json.loads(body)

    recipes, mapping = load('recipe.json'), load('species-events.json')
    za_index = romfs_index(za_romfs)
    with za_romfs.open('rb') as stream:
        pm_body = take(stream, za_index, (PM, 0, za_index[PM]['size']))
    require(digest(pm_body) == manifest['za_pm_sha256'], 'Z-A PM bank changed since staging')
    indexed = romfs_index(source.romfs)
    with source.romfs.open('rb') as stream:
        banks = {path: render(body, recipes[path], stream, indexed) for path, body in ((VOICE, w12_body), (PM, pm_body))}
    return banks, mapping


def render(base, recipe, stream, indexed):
    chunks = bank(base)
    updated = hirc(chunks[b'HIRC'])
    updated.update({int(k): (t, bytes.fromhex(b)) for k, (t, b) in recipe['hirc'].items()})
    index, data = bytearray(chunks[b'DIDX']), bytearray(chunks[b'DATA'])
    for row in recipe['media'].values():
        body = take(stream, indexed, row['source'])
        require(len(body) == row['size'] and digest(body) == row['sha256'], 'SV audio media changed since staging')
        data.extend(bytes(-len(data) % 16))
        index.extend(words(row['target'], len(data), len(body)))
        data.extend(body)
    # Preserve the original stock DATA offsets and sort the DIDX directory by short ID.
    chunks[b'DIDX'] = b''.join(words(*row) for row in sorted(struct.iter_unpack('<III', index)))
    chunks[b'DATA'], chunks[b'HIRC'] = data, objects_bytes(updated)
    return b''.join(struct.pack('<4sI', tag, len(body)) + body for tag, body in chunks.items())


def self_test():
    assert short_id('pV') == PV and short_id('Form00') == 0xCC3EB73F
    obj = {1: (SOUND, b''), 2: (SOUND, b'')}
    suffix = struct.pack('<BIIB', 0, PV, 9, 0) + words(2, 1, 2, 2, 9, 1, 1, 10, 0, 0)
    layout = switch_layout(bytes(32) + suffix, obj)
    assert layout[0] == 32 and layout[-1] == {9: [1], 10: []}
    body = bytes(56) + words(2, 1, 2) + struct.pack('<H', 2) + words(2, 50000, 1, 50000)
    assert random_layout(body, obj) == (56, {1, 2}, [60, 64, 70, 78])
    obj.update({3: (ACTION, struct.pack('<HI', PLAY, 2)), 4: (EVENT, b'\1' + words(3))})
    assert list(actions(hirc(objects_bytes(obj)), 4)) == [(3, 2)]
    try:
        switch_layout(bytes(32) + suffix[:-1], obj)
    except ValueError:
        pass
    else:
        raise AssertionError('Truncated fixture accepted')
    return {'fixture_checks': 'passed'}


def check_bank(payload, event_ids):
    chunks = bank(payload)
    objects = hirc(chunks[b'HIRC'])
    embedded = relative_media(chunks)
    checked = set()

    def walk(oid):
        if oid in checked:
            return
        checked.add(oid)
        kind, body = objects[oid]
        if kind == SOUND:
            plugin, stream_type, mid, length = struct.unpack_from('<IBII', body)
            require(plugin in (ADPCM, VORBIS) and stream_type == 0 and embedded[mid][2] == length,
                    'Materialized cry media reference is invalid')
            return
        if kind == SWITCH:
            _, _, _, children, _, _ = switch_layout(body, objects)
        else:
            require(kind == RANDOM, 'Unexpected materialized cry node')
            _, children, _ = random_layout(body, objects)
        for child in children:
            child_kind, child_body = objects[child]
            require(u32(child_body, 23 if child_kind == SOUND else 9) == oid, 'Cry parent mismatch')
            walk(child)

    for eid in event_ids:
        for _, root in actions(objects, eid):
            walk(root)
    return objects, len(checked)


def check():
    banks, mapping = assemble()
    cry_ids = [r['short_id'] for r in mapping['species']] + list(mapping['animation_aliases'].values())
    objects, cry_nodes = check_bank(banks[VOICE], cry_ids)
    _, pm_nodes = check_bank(banks[PM], mapping['pm_cues'].values())
    for dev in (998, 999):
        _, root = next(actions(objects, event_id(dev)))
        _, group, _, _, _, cases = switch_layout(objects[root][1], objects)
        require(group == FORM_GROUP and all(cases[short_id(f'Form{i:02d}')] for i in range(5)),
                'Missing ride form switch case')
    return {'bank_bytes': {k: len(v) for k, v in banks.items()}, 'bank_sha256': {k: digest(v) for k, v in banks.items()},
            'species': len(mapping['species']), 'forms': len(mapping['forms']), 'cry_nodes': cry_nodes, 'pm_nodes': pm_nodes,
            'animation_aliases': len(mapping['animation_aliases']), 'pm_cues': len(mapping['pm_cues']),
            'pm_cues_pending': len(mapping['pm_cues_pending'])}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('prepare', 'check', 'self-test'))
    args = cli.parse_args()
    if args.action == 'self-test':
        result = self_test()
    elif args.action == 'prepare':
        result = prepare()
    else:
        result = check()
    print(json.dumps(result))


if __name__ == '__main__':
    main()

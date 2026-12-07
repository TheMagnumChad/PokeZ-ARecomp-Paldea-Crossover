"""W7S: convert Violet's opening-chapter events into Z-A event data (static, read-only on both game copies).

Inputs
  - Violet message banks (message/dat/English/script/<stem>.dat/.tbl) from the user's local Violet copy
    (W4_area_import.resolve, the same reader Task X used).
  - Z-A message banks (ik_message/dat/<lang>/script/<stem>) from the user's Z-A copy (W9_archive.Game('za')),
    used only for the tag census that decides which SV message tags survive.
  - Task X's private 12-stage plan (private/chatgpt/X/opening_steps_04.json): stage -> steps with exact
    [bank, label] talk operands where X verified them.
Outputs (private, D: only; never packaged or committed)
  - private/w7s/<run>/w7s_story.dat/.tbl : one Z-A message bank (W17_msg format) holding every converted SV row
    under label msg_w7s_<sv label> (mint-free: labels hash with Trinity FNV-1a 64 like any native label).
  - private/w7s/<run>/events.json        : the 12 opening stages + the authored beat-1 event as W7 step lists
    with Z-A operands (bank 'script/w7s_story', row label) and blockers carried over from X.
  - private/w7s/<run>/report.json        : tag census, per-row tag decisions, digests. No dialogue text.
Usage: W7S_convert.py [run-name]      (default beat1-01)
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W17_msg import Msg, read_dat, read_tbl, write_dat, write_tbl  # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
X_PLAN = PRIVATE / 'chatgpt/X/opening_steps_04.json'
SV_PREFIX = 'message/dat/English/script/'
ZA_CENSUS = [f'ik_message/dat/{lang}/script/{stem}' for lang in ('English', 'French', 'Spanish', 'German')
             for stem in ('t1', 'taxi', 'byebye')]
BANK = 'w7s_story'                       # Z-A side: ik_message/dat/<lang>/script/w7s_story
STORY_FLAG = 'FSYS_UI_SCHOOL_MAP_ENTRANCE'  # real Violet name, row in the registered 1,892-row W7 table

# Beat 1: the Academy front desk, before any class is open (the true state at the start of SV's story).
BEAT1 = {
    'event': 'w7s_academy_desk_first',
    'area': 'p1_acad',
    'trigger': {'kind': 'talk', 'actor': 'w7s_desk_talker'},
    'requires': [],
    'steps': [{'talk': ['school_reception', 'school_reception_00'], 'npc': 'w7s_desk_talker'},
              {'set_flag': STORY_FLAG, 'once': True}],
}

# Message tag policy (tag = 0x10, n, cmd, args...).  'keep' needs the cmd in the Z-A census as well.
#   0100 player name, 0101 Pokemon name slot, 0114 speaker/voice end mark, 1100 gendered word pair
#   BE00/BE01 scroll / page break, BD06 / BD0A text-speed/control, BDFF empty-row marker.
FORCE_DROP = {0x0101}   # needs a script-supplied value Z-A's talk will not set for our rows
LIVE_VERIFIED = {0x0100}  # player name: rendered live in Z-A (run cl-drv-t3, Driver greeting)


def tags(units):
    out, i = [], 0
    while i < len(units):
        if units[i] == 0x10 and i + 2 < len(units):
            n = units[i + 1]
            out.append((units[i + 2], tuple(units[i + 3:i + 2 + n])))
            i += 2 + n
            continue
        i += 1
    return out


def convert_units(units, allowed):
    """Return (new units, kept cmds, dropped cmds). Unknown tags are removed; 1100 falls back to its first form."""
    out, kept, dropped, i = [], [], [], 0
    while i < len(units):
        c = units[i]
        if c == 0x10 and i + 2 < len(units):
            n, cmd = units[i + 1], units[i + 2]
            whole = list(units[i:i + 2 + n])
            if cmd in allowed and cmd not in FORCE_DROP:
                out += whole
                kept.append(cmd)
                i += 2 + n
                continue
            dropped.append(cmd)
            i += 2 + n
            if cmd == 0x1100 and n >= 3:       # (FF, lens): lo byte = first form length, hi byte = second form
                lens = units[i - 1]
                first, second = lens & 0xFF, lens >> 8
                out += list(units[i:i + first])
                i += first + second
            continue
        out.append(c)
        i += 1
    return tuple(out), kept, dropped


def za_census():
    from W9_archive import Game
    seen, banks = Counter(), {}
    with Game('za') as game:
        for stem in ZA_CENSUS:
            dat, tbl = game.read(stem + '.dat'), game.read(stem + '.tbl')
            if dat is None or tbl is None:
                continue
            lines = read_dat(dat)
            read_tbl(tbl)
            banks[stem] = {'rows': len(lines), 'dat_sha256': sha256(dat).hexdigest()}
            for units, _ in lines:
                seen.update(cmd for cmd, _ in tags(units))
    return seen, banks


def sv_banks(stems):
    from W4_area_import import resolve
    paths = [SV_PREFIX + s + ext for s in stems for ext in ('.tbl', '.dat')]
    found = resolve(paths, seconds=20, limit=4 << 20)
    out = {}
    for stem in stems:
        (_, tbl, r1), (_, dat, r2) = found[SV_PREFIX + stem + '.tbl'], found[SV_PREFIX + stem + '.dat']
        if tbl is None or dat is None:
            raise ValueError(f'Violet bank unavailable: {stem} ({r1 or r2})')
        out[stem] = (Msg(dat, tbl), sha256(dat).hexdigest(), sha256(tbl).hexdigest())
    return out


def talk_refs(events):
    for event in events:
        for step in event.get('steps', []):
            if 'talk' in step:
                yield tuple(step['talk'])


def main(run='beat1-01'):
    plan = json.loads(X_PLAN.read_text(encoding='utf-8'))
    events = [dict(e['w7_event'], stage=e['stage'], blockers=e.get('admission_blockers', []))
              for e in plan['events']] + [dict(BEAT1, stage='academy_desk_beat1', blockers=[])]
    refs = list(dict.fromkeys(talk_refs(events)))
    census, za = za_census()
    allowed = set(census) | LIVE_VERIFIED
    banks = sv_banks(sorted({bank for bank, _ in refs}))

    labels, lines, rows = [], [], {}
    for bank, label in refs:
        msg, dat_sha, _ = banks[bank]
        line = msg.get(label)
        if line is None:
            raise ValueError(f'Missing Violet row {bank}/{label}')
        units, kept, dropped = convert_units(line[0], allowed)
        if not units or units[-1] != 0:
            units = units + (0,)
        za_label = f'msg_w7s_{label}'
        labels.append(za_label)
        lines.append((units, line[1]))
        rows[za_label] = {'source': [bank, label], 'source_dat_sha256': dat_sha, 'units': len(units),
                          'kept_tags': sorted({f'{c:04X}' for c in kept}),
                          'dropped_tags': sorted({f'{c:04X}' for c in dropped})}
    labels_max = labels + [f'msg_{BANK}_max']
    dat, tbl = write_dat(lines), write_tbl(labels_max)
    check = Msg(dat, tbl)
    if check.labels != labels or [l for l, _ in check.lines] != [u for u, _ in lines]:
        raise ValueError('Converted bank failed its own round trip')

    for event in events:
        for step in event.get('steps', []):
            if 'talk' in step:
                step['za_talk'] = {'bank': f'script/{BANK}', 'label': f"msg_w7s_{step['talk'][1]}"}

    out = PRIVATE / 'w7s' / run
    out.mkdir(parents=True, exist_ok=True)
    (out / f'{BANK}.dat').write_bytes(dat)
    (out / f'{BANK}.tbl').write_bytes(tbl)
    (out / 'events.json').write_text(json.dumps({'schema': 'w7s-events-1', 'flag': STORY_FLAG,
                                                 'events': events}, indent=1), encoding='utf-8')
    report = {'schema': 'w7s-report-1', 'x_plan_sha256': sha256(X_PLAN.read_bytes()).hexdigest(),
              'za_census_banks': za, 'za_tag_census': {f'{c:04X}': n for c, n in census.most_common()},
              'sv_banks': {b: {'dat_sha256': v[1], 'tbl_sha256': v[2], 'rows': len(v[0].labels)}
                           for b, v in banks.items()},
              'rows': rows, 'bank': {'dat_sha256': sha256(dat).hexdigest(), 'tbl_sha256': sha256(tbl).hexdigest(),
                                     'rows': len(labels)},
              'events': len(events), 'events_with_talk': sum(any('talk' in s for s in e['steps']) for e in events)}
    (out / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(json.dumps({'out': str(out), 'rows': len(labels), 'events': len(events),
                      'za_tags': sorted(report['za_tag_census']),
                      'dropped': sorted({t for r in rows.values() for t in r['dropped_tags']}),
                      'beat1_row': rows.get('msg_w7s_school_reception_00')}))


def overlay_row(za_dat, za_tbl, label, units):
    """Replace one row of a native Z-A bank (labels untouched). Used for beat 1 on the talker's own bank."""
    msg = Msg(za_dat, za_tbl)
    i = msg.index[label]
    lines = list(msg.lines)
    lines[i] = (tuple(units), lines[i][1])
    return write_dat(lines)


if __name__ == '__main__':
    main(*sys.argv[1:2])

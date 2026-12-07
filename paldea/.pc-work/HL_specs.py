"""HL Olive Roll legs for zero, one (gate 1 or gate 2) and two shortcut fights, plus a player-in-goal refusal.

Controls are derived from HD's generated Cortondo controls (same ET/PG ingredient, boot inputs, frame layout) and
run through HL_run.py, which adds the HL olive layer. Seeds come from the HD chain (hd-mushi-start, -gate1, -gate2)
or from an earlier HL leg. Output: D:/Games/Paldea/temp/hl/ and the ordered list D:/Games/Paldea/temp/hl-ready.txt.
Run with the project Python, -B. Static only.
"""
import copy
from hashlib import sha256
import json
from pathlib import Path

import HL_olive as H
import IR_tf21 as IR

HD = IR.out('hd')
OUT = IR.out('hl')
READY = IR.ready('hl-ready.txt')
PY = 'C:\\Users\\sjbel\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\python\\python.exe'
WORK = 'C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/.pc-work'
G = 'CROSSOVER_SV_GYMTEST_MUSHI_'
T, G1, G2, GOAL, PASS = 'CROSSOVER_W25_MUSHI_TALKED', G + 'GATE1_OPEN', G + 'GATE2_OPEN', G + 'OLIVE_GOAL', G + 'PASSED'
BOOT = '900:A:10,1850:PLUS:10,2080:Y:10,2280:DOWN:10,2380:DOWN:10,2680:A:10,3010:A:10'
SAVE = '11250:X:10,11370:R:10,11510:A:10,11650:A:10'
# Inside SV's goal box (half 5 x 5 x 1 about (1393.17, -1846.27)), on the 108.98 course floor, away from the olive.
GOAL_FLOOR = [1393.17, 108.98, -1846.27]


def hd(name):
    return json.loads((HD / f"{IR.label(f'hd-mushi-{name}')}.json").read_bytes())


def leg(label, template, seed, expect, note, **changes):
    c = copy.deepcopy(hd(template))
    label, seed = IR.label(label), IR.label(seed)
    c.update(label=label, qa_save_seed=seed, w25_expect=expect, hd_observation=note, **changes)
    c['w6t_ingredient']['qa_label'] = label
    c['hl_stage'] = dict(stage=H.STAGE, manifest_sha256=sha256((H.OUT / 'manifest.json').read_bytes()).hexdigest())
    return c


def legs():
    out = []
    roll = lambda label, seed, on, off, note: leg(label, 'roll', seed, dict(  # noqa: E731
        before_set=on, before_clear=off + [GOAL], after_set=[GOAL], after_clear=off + [PASS]), note)
    report = lambda label, seed: leg(label, 'pass', seed, dict(  # noqa: E731
        before_set=[GOAL], before_clear=[PASS], after_set=[PASS], after_clear=[]), 'pass')
    # zero shortcut fights: staff talk only (hd-mushi-start), both Smoliv walls closed
    out += [roll('hl-mushi-r0-roll', 'hd-mushi-start', [T], [G1, G2], 'roll-no-shortcut'),
            report('hl-mushi-r0-pass', 'hl-mushi-r0-roll')]
    # one fight: gate 1 only (hd-mushi-gate1)
    out += [roll('hl-mushi-r1a-roll', 'hd-mushi-gate1', [T, G1], [G2], 'roll-gate1-only'),
            report('hl-mushi-r1a-pass', 'hl-mushi-r1a-roll')]
    # one fight: gate 2 only (fight gate 2 from hd-mushi-start)
    out += [leg('hl-mushi-r1b-g2', 'gate2', 'hd-mushi-start', dict(
                before_set=[T], before_clear=[G1, G2], after_set=[G2], after_clear=[G1, PASS]), 'gate2-only'),
            roll('hl-mushi-r1b-roll', 'hl-mushi-r1b-g2', [T, G2], [G1], 'roll-gate2-only'),
            report('hl-mushi-r1b-pass', 'hl-mushi-r1b-roll')]
    # two fights (hd-mushi-gate2): the HD route on the bound SV olive
    out += [roll('hl-mushi-r2-roll', 'hd-mushi-gate2', [T, G1, G2], [], 'roll-both-shortcuts'),
            report('hl-mushi-r2-pass', 'hl-mushi-r2-roll')]
    # refusal: the player stands and walks inside the goal box with the host on; the olive stays at its stand
    no = leg('hl-mushi-nogoal', 'roll', 'hd-mushi-gate2', dict(
        before_set=[T, G1, G2], before_clear=[GOAL, PASS], after_set=[], after_clear=[GOAL, PASS]),
        'player-in-goal-refused', input=f'{BOOT},9200:STICK_UP:240,9500:STICK_DOWN:240,9800:STICK_LEFT:180,'
                                         f'10040:STICK_RIGHT:180,{SAVE}')
    no['w6t_ingredient']['travel_position'] = GOAL_FLOOR
    out.append(no)
    return out


def spec(c):
    return dict(label=f'paldea-unified-za-{c["label"]}', purpose=c['hd_observation'], cwd=WORK,
                timeout_seconds=3600, command=[PY, '-B', f'{WORK}/HL_run.py', '--stock', '--doubles', 'skip',
                                               '--w12', '03b', IR.FLAG, str(OUT / f'{c["label"]}.json').replace('\\', '/')],
                env={'PYTHONIOENCODING': 'utf-8', 'BX_SV_FIXTURE': '1', **IR.ENV})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    for c in legs():
        (OUT / f'{c["label"]}.json').write_text(json.dumps(c, indent=1), encoding='utf-8')
        s = OUT / f'{c["label"]}-spec.json'
        s.write_text(json.dumps(spec(c), indent=1), encoding='utf-8')
        lines.append(str(s).replace('/', '\\'))
    READY.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(len(lines), max(len(x) for x in lines))


if __name__ == '__main__':
    main()

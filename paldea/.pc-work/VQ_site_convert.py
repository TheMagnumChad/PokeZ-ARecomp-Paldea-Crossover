"""VQ93: site-start ("Continue at the Cabo Poco court") twins of queued teaser-class VH specs, written as NEW files
<label>s-spec.json (plan beside the original's plan); the lead swaps them in only after the site proof (vhn-91fxs vs
vhn-91fx) shows the same loading class and results. Never edits a queued spec.

  VQ_site_convert.py [--site vq-court-75] [--write]     (default: dry list of who qualifies and why not)

A spec qualifies when its save would be the site's: seed vq-bis-b-01 with the SAME record env as the site source vhn-9s00
(VH_RECORD_PRESET sprig-starter-v1, slot 0, blank 1-5, kusa, VH_HOUR seed, no VH_RECORD / VH_RECORD_PATCH), the stock
travel prefix (inputs < f3100 identical to 9s00's), first later input at f9300, no capture in f3100-8899 (arrival
evidence), not a travel/load/terrain-stall proof, not regression (9r*), no time-keyed env (LARECOMP_SAMPLE seconds,
HFR ticks) and no frame-keyed env other than VH_PROFILE / LARECOMP_DEBUG_FRAME (shifted here).
Plans go through WF_site_save.convert (cut 9300, keep < 1850, ready 2700: delta -6600). Score with
VQ_run_score.py --delta -6600 LABEL (the battle window and the arrival check move by delta; VH's own prof/pace summaries
keep their fixed f9000-16900 window, so read those from VQ_run_score / the raw *-lines.txt instead).
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import WF_site_save as WF  # noqa: E402

VH = Path('D:/Games/Paldea/temp/vh')
QA = Path('D:/Games/Paldea/pc-agent-20261114/private')
CUT, KEEP, READY = 9300, 1850, 2700
DELTA = READY - CUT
SRC = json.loads((VH / 'vhn-9s00-spec.json').read_text(encoding='utf-8'))
SRC_PLAN = json.loads(Path(SRC['command'][-1]).read_text(encoding='utf-8'))
PREFIX = SRC_PLAN['input']
RECORD_KEYS = ('VH_SEED', 'VH_RECORD_PRESET', 'VH_RECORD_SLOT', 'VH_RECORD_BLANK', 'VH_CHOICE', 'VH_HOUR', 'VH_TEASER')
NO_KEYS = ('VH_RECORD', 'VH_RECORD_PATCH', 'VH_SITE', 'LARECOMP_SAMPLE', 'LARECOMP_HFR', 'LARECOMP_INPUT_KEY')
PROOF_WORDS = re.compile(r'travel stall|stall|stuck|loading class|load proof|hung|85c2|arrival', re.I)


def why_not(spec, plan, first3):
    e = spec['env']
    if spec['label'] in first3:
        return 'in the first three queue lines'
    if (QA / 'runs' / spec['label']).exists() or (QA / 'unified-za-qa' / spec['label']).exists():
        return 'already ran'
    if spec['label'].startswith('vhn-9r') or spec['label'] == 'vhn-9s00':
        return 'regression / seed run'
    if plan.get('supplied_save_seed') != 'vq-bis-b-01':
        return f"seed {plan.get('supplied_save_seed') or plan.get('qa_save_seed')}"
    bad = [k for k in RECORD_KEYS if e.get(k) != SRC['env'].get(k)] + [k for k in NO_KEYS if k in e]
    if bad:
        return 'save/record or time-keyed env differs: ' + ','.join(bad)
    ev = plan['input'].split(',')
    if ','.join(x for x in ev if int(x.split(':')[0]) < 3100) != PREFIX:
        return 'travel prefix differs'
    later = [int(x.split(':')[0]) for x in ev if int(x.split(':')[0]) >= 3100]
    if not later or later[0] != CUT:
        return f'first input after the travel at f{later[0] if later else "-"}, not f{CUT}'
    if any(3100 <= f < 8900 for f in plan['capture_frames']):
        return 'captures during the arrival (f3100-8899)'
    if PROOF_WORDS.search(spec.get('purpose', '')):
        return 'travel/load proof (purpose)'
    return None


def twin(spec, plan, site):
    label = spec['label'] + 's'
    new = WF.convert(plan, site, CUT, KEEP, label, site={'ready_frame': READY, 'plan_staging_sha256': None})
    e = dict(spec['env'], VH_SITE=site)
    if 'VH_PROFILE' in e:
        a, b = (int(x) for x in e['VH_PROFILE'].split(':'))
        e['VH_PROFILE'] = f'{a + DELTA}:{b + DELTA}'
    if 'LARECOMP_DEBUG_FRAME' in e:
        e['LARECOMP_DEBUG_FRAME'] = str(int(e['LARECOMP_DEBUG_FRAME']) + DELTA)
    pp = Path(spec['command'][-1]).with_name(f'{label}.json')
    out = dict(spec, label=label, env=e, command=spec['command'][:-1] + [pp.as_posix()],
               purpose=f'VQ93 SITE TWIN of {spec["label"]} (Continue at the court from site-{site}; frames {DELTA:+d} after '
                       f'f{KEEP}; score with VQ_run_score.py --delta {DELTA}). Swap in only after the site proof. '
                       + spec.get('purpose', ''))
    return out, new, pp


def main(argv):
    site = argv[argv.index('--site') + 1] if '--site' in argv else 'vq-court-75'
    write = '--write' in argv
    only = [a for a in argv if a.startswith('vhn-')]
    q = [ln.strip() for ln in Path('D:/Games/Paldea/temp/lead-q2.txt').read_text(encoding='utf-8').splitlines() if ln.strip()]
    hold = q.index('HOLD') if 'HOLD' in q else len(q)
    queued = [ln for ln in q[:hold] if ln.endswith('.json') and '/vh/vhn-' in ln]
    first3 = {Path(x).name.removesuffix('-spec.json') for x in q[:3]}
    paths = [VH / f'{x}-spec.json' for x in only] if only else [Path(x) for x in queued]
    ok = []
    for p in paths:
        spec = json.loads(p.read_text(encoding='utf-8-sig'))
        plan = json.loads(Path(spec['command'][-1]).read_text(encoding='utf-8'))
        why = None if only else why_not(spec, plan, first3)
        if why:
            print(f'  no  {spec["label"]}: {why}')
            continue
        out, new, pp = twin(spec, plan, site)
        dst = p.with_name(f'{out["label"]}-spec.json')
        ok.append(out['label'])
        print(f'  YES {spec["label"]} -> {out["label"]} (stop {new["stop_frame"]})')
        if write:
            if dst.exists() or pp.exists():
                print(f'      {dst.name} exists: left as is')
                continue
            pp.write_text(json.dumps(new, indent=1), encoding='utf-8')
            dst.write_text(json.dumps(out, indent=1), encoding='utf-8')
    print('qualify:', ' '.join(ok) or '-')


if __name__ == '__main__':
    main(sys.argv[1:])

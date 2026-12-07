"""WL: emit D:/Games/Paldea/temp/wl-queue.txt from wl/*-wl-spec.json that passed lint (wl/lint.json).
Order: story order by label prefix (PRIO), one spec per feature first, then the variants. A '#' line above each group says the
feature and what the reviewer must see (first sentence of the spec purpose). Wall estimate = 1 min prep + 2.5 min boot +
stop_frame/3600 min of game at 60 fps (no speed key set) + 0.5 min for captures."""
import json, re
from pathlib import Path
W = Path('D:/Games/Paldea/temp/wl')
PRIO = ['jy-', 'ek5', 'ka-ek5', 'oa-ek5', 'ob-ek5', 'os-ek5', 'oy-ek5', 'pk-ek5', 'qm-ek5', 'td-ek5', 'ci-mesa', 'ps-', 'uz-', 'ue-']
lint = json.loads((W / 'lint.json').read_text(encoding='utf-8'))


def prio(label):
    return next((i for i, p in enumerate(PRIO) if label.startswith(p)), len(PRIO))


rows = []
for f, probs in lint.items():
    if probs:
        continue
    s = json.loads(Path(f).read_bytes())
    plan = json.loads(Path(s['command'][-1]).read_bytes())
    est = round(1 + 2.5 + plan.get('stop_frame', 0) / 3600 + 0.5, 1)
    fam = re.sub(r'-(wd|we|a|b|idle|talk|anim|ctl|op|a01|nem|poco|vil-face)$', '', s['label'])
    rows.append((prio(s['label']), s['label'], f.replace('\\', '/'), est, s.get('purpose', '').split('old full mount). ')[-1].split('. ')[0][:240], fam))
rows.sort()
seen, first, rest = set(), [], []
for r in rows:
    (rest if r[5] in seen else first).append(r)
    seen.add(r[5])
out = ['# WL queue: shared-build specs (VP_shared + WF_fast fail_fast_boot_s 300, stall_s 180). Breadth first, then variants.']
total = 0
for title, grp in (('FIRST PASS: one per feature', first), ('VARIANTS', rest)):
    out.append(f'# ===== {title} =====')
    for _, label, path, est, why, _ in grp:
        out.append(f'# {label}: ~{est} min. Reviewer must see: {why}')
        out.append(path)
        total += est
(Path('D:/Games/Paldea/temp/wl-queue.txt')).write_text('\n'.join(out) + '\n', encoding='utf-8')
print(len(rows), 'specs, ~', round(total), 'min total')

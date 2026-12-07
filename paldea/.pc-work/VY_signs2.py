"""VY: signs.tsv v2 = VY_signs rows filtered to bg_event sheets (signs/boards/machines), label resolved against SV's bank
message/dat/English/script/bg_event (.tbl labels + .dat lines). Empty labels: SV's bank only has kanban_tNN_old /
spot_kanban_NN_old placeholders (text = one empty VAR), i.e. SV boards carry no readable text (inference: the town name is
the board texture). The 68 event_category_npc rows (easyTalkInfo.messageLabel empty) are NPC talk, not signs: dropped.
Usage: VY_signs.py first, then VY_signs2.py"""
import csv
import W4V_layers as L
import W17_msg as M
from VY_signs import OUT, main as scan

BANK = 'message/dat/English/script/bg_event'

if __name__ == '__main__':
    scan()
    got = L.violet([BANK + '.tbl', BANK + '.dat'])
    text = {k: M.text(v[0]) for k, v in zip(M.read_tbl(bytes(got[BANK + '.tbl'])), M.read_dat(bytes(got[BANK + '.dat'])))}
    rows = [r for r in csv.reader(open(OUT), delimiter='\t')]
    head, body = rows[0], [r for r in rows[1:] if r[3] == 'event_category_bg_event']
    for r in body:
        r.append(text.get(r[5], '') if r[5] else 'EMPTY label; bank has only kanban_t01_old-style empty placeholders')
    with open(OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, delimiter='\t'); w.writerow(head + ['sv_text_english']); w.writerows(body)
    print(len(body), 'bg_event rows')

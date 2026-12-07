"""W6C Fix 11 runner (t1 site A/B): run_unified_za_qa with W6C_t1_layer under the usual w6c_ingredient key.

  W6C_t1_run.py <control.json>               run (lead slot only: hidden, muted, private save copy)
  W6C_t1_run.py <control.json> --dry-check   static: stage SHAs, staged t1 root, travel tables retarget to t1
  W6C_t1_run.py --specs                      (re)write W6C_w6c-yng1-a14{,-spec}.json next to this file
  W6C_t1_run.py --specs a15                  (re)write W6C_w6c-yng1-a15{a,b,c}{,-spec}.json (Fix 12 A/B)
  W6C_t1_run.py --specs a16                  (re)write W6C_w6c-yng1-a16{a,b,c}{,-spec}.json (Fix 14 A/B + stock control)
  W6C_t1_run.py --specs a17                  (re)write W6C_w6c-yng1-a17{a,b}{,-spec}.json (Fix 15: battle-NPC group)
  W6C_t1_run.py --specs a18                  (re)write W6C_w6c-yng1-a18{,b,c}{,-spec}.json (Fix 16: trainer shape)
  W6C_t1_run.py --specs a19                  (re)write W6C_w6c-yng1-a19{,b}{,-spec}.json (Fix 17: short trid + control)
  W6C_t1_run.py --specs a20                  (re)write W6C_w6c-yng1-a20{,b,c}{,-spec}.json (Fix 18: party slot / s14)
  W6C_t1_run.py --specs a21                  (re)write W6C_w6c-yng1-a21{,b,c}{,-spec}.json (Fix 19: legal party)
  W6C_t1_run.py --specs a23                  (re)write W6C_w6c-yng1-a23h{,-spec}.json (HZ: stock pre-battle call)
  W6C_t1_run.py --specs a22                 (re)write W6C_w6c-yng1-a22{a,b,c}{,-spec}.json (Fix 20: lead controls)
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from W6C_run import BOOT, PY, SEED, T0, talk_close  # noqa: E402

LABEL = 'w6c-yng1-a14'
PURPOSE = (
    'W6C Fix 11 (a13 review). Fix 10 works natively: talk -> "Let\'s battle!/I\'d rather not" menu (f9490) -> pick -> '
    'kind-10 -> 23 -> ee140/141, court, board, ee130 trail, then the same stall as a08-a12 (no partner base.trmdt, '
    'no cmn_pokeball_dummy, no btl_app_trainer_ball; the Spinarak partner is never visible). p1_wrld loads no navmesh '
    'or ai_influence pack. Site A/B: stage w6c-13 = w6c-12 with the same schoolkid (trid, event, btl row, court) moved '
    'to stock Lumiose beside the t1_a2_blue landing (loose stock t1_0.trscn + W6 container link; court also under '
    't1_event_battle_area). The taxi route is the usual boot; its private jump row is retargeted to t1. Same talk taps '
    'as a13 with a capture after every tap. Expect a speech bubble with text (t1 bank resident), Spinarak beside the '
    'kid, prompt + menu, then court, pm0167 base.trmdt, ball effect, btl_app_trainer_ball, VS/send-out. Readout: battle '
    '-> imported p1_wrld site is the blocker (navmesh/influence); same stall -> our trainer/partner data; not at the '
    'blue plaza at f4220/f8900 -> the t1 retarget failed (read nothing else).')


A15 = {  # Fix 12 (a14 review): variant -> (stage attr, what differs from the others)
    'a': ('TRAINER_STAGE_14A', 'STOCK trid Ev_sub_004_010 + its STOCK court bae_Ev_sub_004_010'),
    'b': ('TRAINER_STAGE_14B', 'OUR trid paldea_w6_area01_trainer_tanpan + the same STOCK court'),
    'c': ('TRAINER_STAGE_14C', 'OUR trid + the same STOCK court + btl s13 12 (stock talk battles) instead of 15'),
}


def a15_purpose(v):
    return (f'W6C Fix 12 variant {v} (a14 review). a14 in stock Lumiose: bubble text shows, menu, court '
            'bae_pld_w6_a01_tr01 read, then the same stall as p1_wrld (no ball/VS), so the site is ruled out. Same '
            'schoolkid, Fix 10 event/menu/kind-10 rows and btl id, standing on the stock court bae_Ev_sub_004_010 '
            '(battle_pos_group centre -289.55/1.6/-671.52; landing 1 u +x, same taps as a14). This variant: '
            f'{A15[v][1]}. Readout (W6C_trainer_battles.md Fix 12): a battles, b stalls -> our TrainerData row '
            '(moneyRate 0, WAZA_NULL lead); b stalls, c battles -> btl s13 15 (rank-up) under 23; all stall -> '
            'our btl row / NPC / event path, not the trainer data or court. Not at the court at f4220/f8900 -> '
            'the landing failed (read nothing else).')


A16 = {  # Fix 14 (a15 review): variant -> (stage attr or None = stock control, what this run tests)
    'a': ('TRAINER_STAGE_15A', 'our NPC/event/menu, kind-10 result runs the WHOLE stock btl row 23 btl_npc_sub04_0001 '
                               '(s2 npc_sub004_001, spawned 11.8 u away in the seed)'),
    'b': ('TRAINER_STAGE_15B', 'our NPC/event/menu/btl row as a15a, but NO placementNpcInfo on our spawner entry'),
    'c': (None, 'STOCK control: stock npc_sub004_001, stock Ev_sub_004_010 -> kind-10 -> 23 btl_npc_sub04_0001; '
                'only mod = one trigger_sub_0004 row [QUEST_4 == 255] -> 22 Ev_sub_004_010 (seed has 255) + the t1 '
                'travel row; no W6C/W12/W16'),
}


def a16_purpose(v):
    return (f'W6C Fix 14 variant {v} (a15 review). a14/a15a/b/c all stop after cmn_pokeball_dummy_00 (no lead '
            'base.trmdt, no btl_app_trainer_ball), whatever trid/court/s13; the old man + Salamence on the court are '
            f'stock scenery. This run: {A16[v][1]}. Same boot and taps as a15; captures after the talk tap, after the '
            'menu pick, then every 150 frames for 1500 frames. Readout (W6C_trainer_battles.md Fix 14): the lead '
            'pm#### base.trmdt then btl_app_trainer_ball after cmn_pokeball_dummy_00 = battle started. c is the '
            'stock read order; if c also stalls, the QA route (seed/harness) is the blocker, not our data.')


A17 = {  # Fix 15 (a16 review): variant -> (stage attr, what this run tests)
    'a': ('TRAINER_STAGE_16A', 'FULL Fix 15: OUR trid + OUR npc id in the btl row (stock talk-row shape, s13 12), our '
                               'NPC registered in the placement battle-NPC group (values[1], as every stock btl s2)'),
    'b': ('TRAINER_STAGE_16B', 'the stock row btl_npc_sub04_0001 with ONLY s2 swapped to our NPC (stock trid, court, '
                               's13, s14, s20), our NPC registered in the battle-NPC group'),
}


def a17_purpose(v):
    return (f'W6C Fix 15 variant {v} (a16 review). a16c (stock control) and a16a (our NPC/event running the whole stock '
            'row) battle; a16b (our btl row) stops after cmn_pokeball_dummy_00 before ee120_1/m_short_npc. All 135 stock '
            'btl s2 npc ids sit in placement_npc_spawner_data values[1] (objectName == id, createScenePath ./); ours did '
            f'not. This run: {A17[v][1]}. Same boot, taps and captures as a16. Readout (W6C_trainer_battles.md Fix 15): '
            'ee120_1 + m_short_npc after cmn_pokeball_dummy_00, then the lead base.trmdt / a send-out line = battle '
            'started. a+b battle: fixed. b only: our trid row is next. Neither: the group entry is not the lookup.')


A18 = {  # Fix 16 (a17 review): variant -> (stage attr, what this run tests)
    '': ('TRAINER_STAGE_17', 'FULL Fix 16: a17a with every W6C TrainerData row in the stock talk shape (template '
                             'Ev_sub_004_010: moneyRate 12, learnset lead moves, IV/EV 0, aiHigh/aiExpert); party '
                             'Spinarak + W12 Tarountula L5'),
    'b': ('TRAINER_STAGE_17B', 'A/B: our trid = Distan (Ev_sub_004_010) whole row header with OUR a17a party as is '
                               '(WAZA_NULL, IV 5 / EV 10, Spinarak + W12 Tarountula)'),
    'c': ('TRAINER_STAGE_17C', 'A/B: Fix 16 row with the party cut to the stock lead Spinarak (no W12 species)'),
}


def a18_purpose(v):
    return (f'W6C Fix 16 variant a18{v} (a17 review). a17b (stock trid, our NPC) battles; a17a (our trid row) walks '
            'the NPC to the spot but no Pokemon and no send-out; its reads match a17b up to the log end except slot 2 '
            '(W12 Tarountula: loose trpokecfg only, never its trmdt/model). Ours differs from all 259 stock btl-started '
            f'trids: moneyRate 0 and WAZA_NULL x4. This run: {A18[v][1]}. Same boot, taps and captures as a17. '
            'Readout (W6C_trainer_battles.md Fix 16): a Pokemon at the opponent spot + a send-out line = battle. '
            'a18 battles: fixed. a18 stalls, a18c battles: W12 species blocks. a18b battles, a18 stalls: party fields.')


A19 = {  # Fix 17 (a18 review): variant -> (stage attr, what this run tests)
    '': ('TRAINER_STAGE_18', 'FULL Fix 17: a18 (-17) with every W6C trid renamed to a short pld_w6_* id (<= 21 chars; '
                             'the A/B trid is pld_w6_a01_tanpan, 17) in TrainerData, btl s1 and placementNpcInfo'),
    'b': ('TRAINER_STAGE_18B', 'CONTROL: a17b with ONLY the trid string changed: our long trid '
                               'paldea_w6_area01_trainer_tanpan (31) whose TrainerData row is the whole Distan stock row '
                               '(header + Binacle/Fletchling/Skiddo), btl s14 TRID_EV_SUB_004_010_LOSE, stock court, '
                               's13 12, our NPC'),
}


def a19_purpose(v):
    return (f'W6C Fix 17 variant a19{v} (a18 review). Only a17b (stock trid Ev_sub_004_010) sent out; every run with '
            'our trid (a17a, a18, a18b Distan header, a18c stock Spinarak only) walked the NPC to the spot and stopped. '
            'No stock trid-keyed table is held by all stock btl trids except TrainerData; the one universal property '
            f'ours lack is length <= 27 (ours 31). This run: {A19[v][1]}. Same boot, taps and captures as a18. '
            'Readout (W6C_trainer_battles.md Fix 17): a19 battles + a19b stalls: trid length; both battle: content; '
            'a19 stalls + a19b battles: Distan row/s14; both stall: trid string but not length.')


A20 = {  # Fix 18 (a19 review): variant -> (stage attr, what this run tests)
    '': ('TRAINER_STAGE_19', 'FULL Fix 18: a19 (-18, short trid, our header, s14 TRID_TRAINER_0001_LOSE) with stock-'
                             'shaped party slots: Spinarak + Tarountula L5, Distan slot profile (Hardy, Poke Ball, '
                             'DEFAULT sex, IV/EV 0), explicit learnset moves'),
    'b': ('TRAINER_STAGE_19B', 'MINIMAL SPECIES DELTA: a19b (battles) with ONLY poke1 devId Binacle -> Spinarak '
                               '(Distan moves Water Gun/Bubble Beam, L16, s14 TRID_EV_SUB_004_010_LOSE kept)'),
    'c': ('TRAINER_STAGE_19C', 'S14 CONTROL: a19b (battles) with ONLY btl s14 -> TRID_TRAINER_0001_LOSE (the lose '
                               'label every non-battling run had)'),
}


A21 = {  # Fix 19 (a20b/a20c review): variant -> (stage attr, what this run tests)
    '': ('TRAINER_STAGE_20', 'FULL Fix 19: our setup (short trid, our header, our s14, Fix 18 slots) with a legal '
                             'stock-pack party: W12 Tarountula dropped, Spinarak L5 [Poison Sting, String Shot, Absorb]'),
    'b': ('TRAINER_STAGE_20B', 'CLEAN SPECIES TEST: a20b (Distan whole row, poke1 Spinarak L16) with legal moves '
                               '[Absorb, Infestation, Shadow Sneak, X-Scissor] = stock Ev_m03_1300 Spinarak'),
    'c': ('TRAINER_STAGE_20C', 'HEADER TEST: a21 with Distan trtype/trtype2/moneyRate on the A/B row'),
}


def a21_purpose(v):
    return (f'W6C Fix 19 variant a21{v} (a20 review). a20c (Distan row, our s14) battles; a20b (Distan row, poke1 '
            'Spinarak with Binacle moves Water Gun/Bubble Beam, not learnable) stalls. Spinarak is stock trainer-usable '
            f'(Ev_m03_1300). This run: {A21[v][1]}. Same boot, taps and captures as a20. Readout '
            '(W6C_trainer_battles.md Fix 19): a21b battles: move legality, not species; a21 battles: ship W6L; a21 '
            'stalls + a21c battles: header.')


A22 = {  # Fix 20 (a21b review): variant -> (stage attr, what this run tests)
    'a': ('TRAINER_STAGE_21A', 'STOCK SPINARAK TRAINER: our NPC/talk/menu/court, the a17b-shaped btl row starting '
                               'the stock TrainerData row Ev_m03_1300 unchanged (Spinarak L16, Sableye L16, Scraggy '
                               'L17) with its own lose label TRID_EV_M03_1300_LOSE'),
    'b': ('TRAINER_STAGE_21B', 'OTHER LEAD: a21b with poke1 = Pidgey L16 (read at the t1 landing in every run) and '
                               'its legal level moves [Tackle, Growl, Gust, Quick Attack]'),
    'c': ('TRAINER_STAGE_21C', 'BINACLE, a21b SLOT: Distan row, Binacle L16 with the a21b non-species slot fields and '
                               'its four legal level moves [Infestation, Rock Throw, Bubble Beam, Rock Blast]'),
}


def a22_purpose(v):
    return (f'W6C Fix 20 variant a22{v} (a21b review). a21b (Distan row, Spinarak L16 with legal moves) stalls; '
            'a20c/a19b (Binacle) battle; reads after cmn_pokeball_dummy_00 differ only in the lead wild_single and '
            f'move effects. This run: {A22[v][1]}. Same boot, taps and captures as a21. Readout '
            '(W6C_trainer_battles.md Fix 20): a22a stalls: stock Spinarak trainer cannot battle in our setup; '
            'a22b stalls: any non-Binacle lead stalls; a22c stalls: the four-move set, not the species.')


A23 = {  # HZ (battle-start diff, HZ_battle_start.md): variant -> (stage attr, what this run tests)
    'h': ('TRAINER_STAGE_23H', 'PRE-BATTLE CALL: a17b (-16b: stock trid/court/s13/s14/s20, our NPC as s2) built '
                               'unchanged, with ONLY the stock API.SFF1F87E112A4234D(7) call added to our W25C menu '
                               'block after the window closes (as stock Ev_sub_004_010 does before its result)'),
    'i': ('TRAINER_STAGE_20B_TF21', "DISTAN ROW + SPINARAK: a21b (-20b: Distan's whole row, poke1 Spinarak L16 with "
                                    'legal moves; it stalled) with ONLY the same pre-battle call added (IE_tf21.md)'),
}


def a23_purpose(v):
    return (f'HZ variant a23{v} (CORRECTION 2026-12-01: only a16c ever battled; every W25C-menu run talks, warps the '
            'player onto the court and stops, with no prebattle transition read and no ee300 intro). This run: '
            f'{A23[v][1]}. Same boot, taps and captures as a17. Readout (HZ_battle_start.md): a fade to black after '
            'the pick, then the NPC on the court and a send-out = the missing pre-battle call is the blocker; the '
            'same court warp with no battle = not this call alone.')


def plan23(v):
    import W6C_build as B
    return plan17(v, f'w6c-yng1-a23{v}', getattr(B, A23[v][0]))


def plan22(v):
    import W6C_build as B
    return plan17(v, f'w6c-yng1-a22{v}', getattr(B, A22[v][0]))


def plan21(v):
    import W6C_build as B
    return plan17(v, f'w6c-yng1-a21{v}', getattr(B, A21[v][0]))


def a20_purpose(v):
    return (f'W6C Fix 18 variant a20{v} (a19 review). a19b (our long trid, Distan whole row, s14 Distan lose label) '
            'battles; a19/a18/a18b/a18c (s14 TRID_TRAINER_0001_LOSE) do not. Raw slot layout equals stock; the a18c '
            f'Spinarak slot is stock-valid; party and s14 are confounded. This run: {A20[v][1]}. Same boot, taps and '
            'captures as a19. Readout (W6C_trainer_battles.md Fix 18): a20b battles + a20c stalls: s14; a20b stalls '
            '+ a20c battles: party slot; a20 battles: Fix 18 slots suffice.')


def plan20(v):
    import W6C_build as B
    return plan17(v, f'w6c-yng1-a20{v}', getattr(B, A20[v][0]))


def plan19(v):
    import W6C_build as B
    return plan17(v, f'w6c-yng1-a19{v}', getattr(B, A19[v][0]))


def plan18(v):
    import W6C_build as B
    return plan17(v, f'w6c-yng1-a18{v}', getattr(B, A18[v][0]))


def plan17(v, label=None, stage=None):
    import W6C_build as B
    label = label or f'w6c-yng1-a17{v}'
    c = plan(label, stage or getattr(B, A17[v][0]), B.FIX12_LANDING)
    caps = [4220, 8900, T0 + 280, T0 + 320, T0 + 400,
            *range(T0 + 550, T0 + 2051, 150), T0 + 3000, T0 + 6500]
    assert len(caps) <= 18 and max(caps) < c['stop_frame'] <= 15800 and caps == sorted(set(caps))
    c['capture_frames'] = caps
    return label, c


def plan16(v):
    import W6C_build as B
    label = f'w6c-yng1-a16{v}'
    attr = A16[v][0]
    if attr:
        c = plan(label, getattr(B, attr), B.FIX12_LANDING)
    else:
        import W6C_ctl
        c = plan(label, B.TRAINER_STAGE_14A, W6C_ctl.LANDING)
        c['w6c_ingredient'] = {'area': B.FIX11_AREA, 'travel_position': list(W6C_ctl.LANDING), 'control': W6C_ctl.CONTROL}
    caps = [4220, 8900, T0 + 280, T0 + 320, T0 + 400,             # talk (STICK_RIGHT A f9464), menu pick, after
            *range(T0 + 550, T0 + 2051, 150), T0 + 3000, T0 + 6500]
    assert len(caps) <= 18 and max(caps) < c['stop_frame'] <= 15800 and caps == sorted(set(caps))
    c['capture_frames'] = caps
    return label, c


def plan(label=LABEL, stage=None, landing=None):
    import W6C_build as B
    stage = stage or B.TRAINER_STAGE_13
    landing = list(landing or B.FIX11_POINT[1])
    from W6C_run import fight
    keys = [BOOT, *talk_close(T0), *(f'{t}:A:10' for t in range(T0 + 520, T0 + 1100, 60)),   # menu, intro / VS text
            *fight(T0 + 1200, T0 + 4600),                                                      # as a13
            *(f'{t}:A:10' for t in range(T0 + 4700, T0 + 6500, 80))]                         # win text, recovery
    caps = [4220, 8900, T0 + 40, T0 + 100, T0 + 160, T0 + 220, T0 + 280, T0 + 340, T0 + 400, T0 + 460,
            T0 + 550, T0 + 700, T0 + 850, T0 + 1150, T0 + 1400, T0 + 2600, T0 + 4200, T0 + 6500]
    stop = T0 + 6600
    assert len(caps) <= 18 and 30 <= stop <= 17200 and max(caps) < stop and caps == sorted(set(caps))
    return {'label': label, 'stop_frame': stop, 'capture_frames': caps, 'input': ','.join(keys), 'trace_reads': True,
            'supplied_save_seed': SEED,
            'w6c_ingredient': {'area': B.FIX11_AREA, 'travel_position': landing, 'w6c': stage}}


def specs(which='a14'):
    import W6C_build as B
    if which == 'a14':
        return write_spec(LABEL, plan(), PURPOSE)
    if which == 'a23i':
        label, c = plan23('i')
        return write_spec(label, c, a23_purpose('i'))
    if which == 'a23':
        out = []
        for v in A23:
            label, c = plan23(v)
            out += write_spec(label, c, a23_purpose(v))
        return out
    if which == 'a22':
        out = []
        for v in A22:
            label, c = plan22(v)
            out += write_spec(label, c, a22_purpose(v))
        return out
    if which == 'a21':
        out = []
        for v in A21:
            label, c = plan21(v)
            out += write_spec(label, c, a21_purpose(v))
        return out
    if which == 'a20':
        out = []
        for v in A20:
            label, c = plan20(v)
            out += write_spec(label, c, a20_purpose(v))
        return out
    if which == 'a19':
        out = []
        for v in A19:
            label, c = plan19(v)
            out += write_spec(label, c, a19_purpose(v))
        return out
    if which == 'a18':
        out = []
        for v in A18:
            label, c = plan18(v)
            out += write_spec(label, c, a18_purpose(v))
        return out
    if which == 'a17':
        out = []
        for v in A17:
            label, c = plan17(v)
            out += write_spec(label, c, a17_purpose(v))
        return out
    if which == 'a16':
        out = []
        for v in A16:
            label, c = plan16(v)
            out += write_spec(label, c, a16_purpose(v))
        return out
    out = []
    for v, (attr, _) in A15.items():
        label = f'w6c-yng1-a15{v}'
        out += write_spec(label, plan(label, getattr(B, attr), B.FIX12_LANDING), a15_purpose(v))
    return out


def write_spec(label, c, purpose):
    path, spec = HERE / f'W6C_{label}.json', HERE / f'W6C_{label}-spec.json'
    path.write_text(json.dumps(c, indent=2) + '\n')
    spec.write_text(json.dumps({'label': f'paldea-unified-za-{label}', 'purpose': purpose, 'cwd': HERE.as_posix(),
                                'timeout_seconds': 2400,
                                'command': [PY, '-B', (HERE / 'W6C_t1_run.py').as_posix(), path.as_posix()],
                                'env': {'PYTHONIOENCODING': 'utf-8'}}, indent=2) + '\n')
    return [spec.name, path.name]


if __name__ == '__main__':
    if sys.argv[1:2] == ['--specs']:
        print('\n'.join(specs(*sys.argv[2:3])))
        raise SystemExit(0)
    path = Path(sys.argv[1])
    control_value = json.loads(path.read_bytes())
    if len(sys.argv) > 2 and sys.argv[2] == '--dry-check':
        import W6C_t1_layer
        print(json.dumps(W6C_t1_layer.dry_check(control_value['w6c_ingredient'])))
        raise SystemExit(0)
    import run_unified_za_qa as qa
    qa.LAYERS['w6c_ingredient'] = 'W6C_t1_layer'
    raise SystemExit(qa.main(path))

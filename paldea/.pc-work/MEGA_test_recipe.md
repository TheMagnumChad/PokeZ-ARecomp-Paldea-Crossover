# Mega Evolution test recipe (Z-A wild battle, hidden native runs) - task NO, 2026-12-02

Confirmed by lh-abs-mega-nm-04 (Mega Absol visible) and lh-fly-mega-nm-04 (Mega Flygon: panel HP 285->325 = custom base HP 100).
Generate a new run with `MEGA_make.py` (writes an NM-style control + slot spec; runner stays `NM_run.py`). Details/evidence: LH_mega_diag.md, NL_mega_clone.md.

## Controls that matter (pad names as in the scripted-input tokens)
| Action | Input | Notes |
|---|---|---|
| Send the partner out | **D-pad UP** (`UP:10`) | Post-dawn the partner is in its ball. The up glyph under the party slot is the prompt. f5340 in the recipe. |
| Lock on | **ZL held** | Must be one *continuous* hold. Partner appears in the HUD (HP panel, move palette, Mega gauge ring). |
| Attack | X / A (moves under lock) | Hits fill the Mega gauge ring (4 segments, pink = full; ~4 landed hits). |
| Mega Evolve | **Right-stick click** (`RSTICK:6`, R3) | Only when the ring is full and glowing, partner out, ZL held. The "R" glyph under the ring is the prompt text; the actual trigger is R3 (nm-04: click f7920 -> Mega portrait by f7960; the later `R` press did nothing). |

## Test recipe (nm-05 timeline, frames)
1. ND lead-in route to the Wild Zone 1 encounter: `900:A, 2200:STICK_UP:100, 2500:A, 2840:STICK_UP:38, 3160:RSTICK_LEFT:15, 3340:ZL:650, 3478:ZR:24` (the pre-dawn ball throw is part of the lead-in; no ZR afterwards).
2. `5340:UP:10` sends the partner out; `5600:STICK_UP:120`, `5730:STICK_45:24` face the road.
3. `5760:ZL:3900` one continuous lock (to f9660); walk in under the lock (`5800:STICK_UP:150`, `6080:STICK_UP:60`) so the partner engages.
4. Fixed Lv100 **Skarmory 227** target via the exact-form encounter table (Leer/Growl/Harden/Iron Defense, status only, strengthenValue hp 500). It soaks many hits and cannot phaze or KO the partner.
5. X at 6100, 6400 ... and A at 6210, 6510 ... (every 300) until about f7600, check the ring is full (capture f7230, f7650).
6. `RSTICK:6` at 7700 (retries 7920, 8150, 8700, 9200). Expect: portrait turns Mega, ring switches to active state; custom Mega = changed stats.
7. Captures every ~60 frames after each click; `function_profile` 7600-9000 on 70003aa940 as corroboration. Keep the camera on the partner.
Seed `stock-wild-target-01` (party slot 2 = Lv100 partner holding its stone), hidden + muted, private save copy.

## What failed and why
- **Lv12 Fletchling target / Alpha encounters (nd-01, nj-01b, route-03):** the Alpha Fletchling attacks off-screen and the partner never gets deployed; Absol/Flygon one-shot a Lv12 target so the gauge never fills. Fix: fixed Lv100 Skarmory.
- **Whirlwind/Roar target moves:** repeatedly forced the partner out / back to the ball, so no move palette and no Mega. Fix: status-only moveset, no Whirlwind/Roar.
- **R to send out:** R (`FIELD_ITTEKOI`) at nj-01b f5340 / nd-01 f5750 deployed nothing; **D-pad UP** is the send-out. ZL lock alone only deploys the partner before dawn; post-dawn it stays in the ball.
- **ZR:** opens the catch-ball throw and spends a ball. Never press ZR while locked on or after the lead-in (NM_run asserts this).
- **R as the Mega button:** the ring shows an "R" glyph, but R presses did nothing; the **right-stick click** triggered Mega (nm-04). Earlier clicks (nm-02 f9560) failed only because the ring was not full / partner not out / too early.
- **Pressing the click with the ring below full:** no effect (nm-02 ring was 3/4 until the late X hits; full by f9310).
- **ZL re-press (hold boundary, nm-04):** the lock jumped to a Lv3 Fletchling by the cafe and the camera followed it to a building, hiding the Mega Flygon. Fix: one continuous ZL hold (nm-05).
- **B (dodge/roll) under lock (nm-03):** B/Y without a lock-safe context rolls and turned the camera off the target, losing the lock. Use X/A for moves in the script.
- **Walking into the taxi / flower stall:** player pinned or lock lost (nj-01b f5710-6830, nm-02 f8710); keep the nm-05 walk-in short and re-check route captures.
- **Gauge ring "stuck at 3/4":** not save-persisted, it just needs landed hits (nm-02 filled f8410-f9310).
- **Portrait stuck on base Flygon (nm-04):** W12's own pm0330_51_00 icon was mounted; AR custom Mega Flygon icons need AR_apply_icons with include_custom=True (lead decision; NF_icons_mount uses False).
- NL: cloning the W9 t2p-08 story fight does not work: its Mega partner is the lent Lucario, not a party member.

## Reuse for other (custom) Megas
- `python MEGA_make.py --partner absol|flygon [--n N] [--layer KEY=VAL] [--attack-until F] [--clicks a,b,c]` -> `NM_<partner>_mega_NN.json` + `_spec.json` (fresh label, next free NN >= 6, refuses to overwrite).
- Other species need a `LH_run.VARIANTS` entry and a party-record builder (LH_run hard-codes the Absol and Flygon slot-2 records); `MEGA_make.py --partner <name> --species .. --stone ..` writes `MEGA_partner_request_<name>.json` listing exactly what to add and exits 2.
- The Mega must exist in Z-A's megaevo_data (row [species, stone, form 1]), the stone must be in the item/bag data, and the Mega form's model/icon must be mounted (W18/AR layers); see AS_w18_mega.md.
- Check before queueing: `NM_run.py --check CONTROL.json` + `BF_spec_lint.py`; fresh `private/unified-za-qa/<label>` and `private/runs/paldea-unified-za-<label>`; lead holds the native slot.

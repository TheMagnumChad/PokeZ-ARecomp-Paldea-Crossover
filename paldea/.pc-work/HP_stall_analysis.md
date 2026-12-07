# HP · Lumiose t1 trainer stall (Distan row): static analysis

*Claude research child (T3), 2026-12-01. Static only: no game, lock, compiler, build or commit. No fix stage and no a22g spec were made, because hypothesis (1) is false (see 1).*

## Ranked conclusion

1. **Hypothesis (1), a per-move "usable in Z-A" flag, is FALSE.** All 12 moves are `Enabled` in Z-A's `waza_array` (`CanUseMove`, BN ledger rows 16/33/45/55/61/71/88/98/350/404/425/611 = "Enabled · Stock"). Each also has an ordinary `WazaParam` row (GW). So no Z-A availability filter is warranted, and W6L's legal moves are not the problem.
2. **No WazaParam field separates the battling moves from the stalling ones.** From the decoded `w9/za/decoded/.../waza_param_array.json`:

   | | WG | BB | TK | GR | GU | QA | **IN** | **RT** | **RB** | **AB** | SS | XS |
   |---|---|---|---|---|---|---|---|---|---|---|---|---|
   | playWazaMoveType | 3 | 3 | 1 | 1 | 3 | 1 | 1 | 3 | 3 | 1 | 1 | 1 |
   | rangeMax | 99 | 99 | 1.5 | 2.5 | 99 | 6.5 | 2 | 99 | 99 | 3 | 7.5 | 2 |
   | effectiveRange | 12 | 5 | 99 | 1.5 | 99 | 5.5 | 99 | 99 | 12 | 99 | 6.5 | 99 |

   Rock Throw and Rock Blast share move type and range with Water Gun and Gust, and Infestation shares them with Tackle. A set that adds only Rock Throw and Rock Blast to {WG, BB} (a22e) stalls, so a move-property explanation would need Rock Throw or Rock Blast to be "bad". Nothing in the record supports that.
3. **The read traces show no missing load.** I compared `romfs-reads.log` path and offset sets (first divergence):
   - a21b and a22e read **every** (path, offset) that both battling runs (a20c, a22b) read. a22a misses 4 arc offsets, a22c 2 audio offsets and a22f 3 audio offsets, none of them common to all stalls.
   - No offset is read by all five non-stock stalls and by neither battling run.
   - The trdata read lands at the same point in every run (lines 678–686). The counts after it (arc ≈1800, anime 655, audio ≈250) match.
   - In `game.log`, normalized (digits stripped), the only differences are thread, draw and snapshot noise. Thread counts (47 in every run) and the last frame (≈15740) match. The stall is runtime logic after loading, not a missing or failed asset.
4. **Hypothesis (3): the a20c control is not on the same base as the stalls (the main confound).** From the spec `w6c` field and `W6C_build.py`:

   | Run | Stage | Base and path | Result |
   |---|---|---|---|
   | a20c / a20r | **-19c** | -18b with only s14 → `TRID_TRAINER_0001_LOSE`; Distan's **untouched** stock Binacle slot, no W6L pass | battled |
   | a22b | -21b | -18b + `fix20_trdata` + `W6L.legalize_rows` (Pidgey, W6L-filled moves) | battled |
   | a22c | -21c | same path, Binacle, W6L-filled 4 moves | stall |
   | a22e / a22f | -22e / -22f | same path, Binacle, GW_MOVES | stall |
   | a21b | -20b | Spinarak via W6L | stall |
   | a22a / a22d | -21a / -21d | stock `Ev_m03_1300` row, unchanged (own court for -21d) | stall |

   Every stalling Binacle run is on the `fix20_trdata`/W6L path. The only Binacle run that battles is the untouched stock row. On that path, -21b and -21c differ only in `poke1` (devId and moves; FIX20_WANT diff `['poke1','trid']`). The stock Spinarak trainer stalls even with no edits (a22a, a22d). So "the stall follows the moves" is not established. The stall/battle split matches **"stock Distan Binacle slot, or Pidgey"** vs **"anything else"**, and could also be non-determinism.

## Recommended next tests (lead; in order)

1. **a20r (already queued):** an exact a20c rerun. If it stalls, the outcome is non-deterministic. All single-run verdicts (a20c, a22b) are then suspect, so rerun a22b before any more bisecting.
2. **If a20r battles, a22g = -21c base with poke1 moves = a20c's exact moves [Water Gun, Bubble Beam]** (add `TRAINER_STAGE_22G: ['WAZA_MIZUDEPPOU','WAZA_BABURUKOUSEN']` to `GW_MOVES`).
   - a22g battles: the moves are the trigger, so bisect {Rock Throw, Rock Blast} vs {Infestation}.
   - a22g stalls: the `fix20_trdata`/W6L rewrite path is the trigger. Byte-diff the a22g and -19c `trdata_array.bin` Distan rows (any field besides moves: PP, isPlusWaza, a dropped default scalar, field order).

   I did not write this spec. The brief said to write a22g only if (1) held, and it needs a shared-generator edit plus a stage build.
3. a22a/a22d (stock Spinarak trainer, unchanged) stall, which points to something per-trainer or per-party in our t1 setup, beyond our own edits. Keep that in mind if (2) clears the W6L path.

## Not done

- No W6L Z-A-availability mode: the flag it would filter on marks all of these moves usable.
- `D:/Games/Paldea/temp/hp-ready.txt` was not written (no spec).
- Party-usage counts of "Z-A-unavailable" moves were skipped. The BN ledger already lists the 366 disabled and 19 absent IDs, and none of them is in these runs.

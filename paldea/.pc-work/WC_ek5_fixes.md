# WC EK5 rival battle

The private revision is `D:/Games/Paldea/pc-agent-20261114/private/ek5-tf21-wc`. Build with `python .pc-work/EK5_stage.py --tf21 --wc --stage` and verify with the same command using `--check`. The byte-for-byte rebuild passed for 631 ROMFS members and the SV map trigger variant.

The sealed `ek5-tf21` files pass their manifest hashes. A rebuild with WC disabled and `--legacy-holder` still differs from that manifest because the current house builder emits 42 additional model members and two changed house scenes.

- The player’s starter suffix selects the same `rival_01_<suffix>` in the private SV data. Nemona gets Quaxly for `kusa`, Sprigatito for `hono` and Fuecoco for `mizu`. The final TrainerData encode restores the source’s weak-AI flag after ZA header shaping.
- In RF’s table, `0xb98` is the `kusa` row’s scalar `s13 = 12`. The untyped walker treats it as a forward offset and rejects `0xba4` as an unrecognizable target. EK5 now emits the rival’s `s14` label on the donor-shaped row before setting `s13`. All 11 ZA locale banks resolve the new labels to the corresponding SV lines.
- The keyed kind-13 rows precede the stock wildcard. They use the stock command 61 and `BATTLE_LOSE_STAY` sequence to return beside Nemona without setting completion flags. **The loss and retry behavior is untested natively.**

For an EK5 court test, select the new revision’s `overlay` as the EK5 layer, retaining the usual W12/W16 dependencies and the SV map trigger variant when testing the real starter parties.

For an RF/VH beach test, create a fresh overlay. Use the new TrainerData and merge the new `common/trmsg` labels into the effective language banks if the stack supplies its own banks. In RF’s battle table build, use `EK5_stage.lose_label(tid)` for the three first-battle rows before the existing `s13` patch, preserving the second-battle rows. Replace the old first-battle loss rows with the kind-13 rows from `EK5_stage.result_rows(landing, yaw)` in WC mode, using RF’s `estate_geometry.land_beach` and yaw `-90`. Insert ahead of the first result wildcard and retain RF’s other results. Have the VH owner bypass its trainer correction and trainer-message injection for this overlay so the dry and mount paths both exercise the generated data.
